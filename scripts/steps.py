"""Trích các bước gửi bản tin MAC 802.11 từ log Cmdenv của INET (đã bỏ mã màu ANSI) thành bảng LaTeX.
Mỗi hàng là một sự kiện thật của mô phỏng: gói vào hàng đợi, rút backoff, chờ DIFS, phát khung, nhận khung, NAV,
hết thời gian chờ ACK/CTS và nhân đôi CW. Chạy:
  python steps.py all   (sinh mọi bảng report/figs/steps_*.tex, chạy tại gốc dự án)
  python steps.py <log.txt> <t0_ms> <t1_ms> <out.tex> [nút1,nút2,...] [--arrivals]
Chỉ giữ sự kiện của các nút được liệt kê (mặc định: mọi nút)."""
import re, sys

BANNER = re.compile(r"^\*\* Event #\d+\s+t=([0-9.e-]+)\s+on .*?\s+in (\S+) \(")
FRAME = re.compile(r"(UdpBasicAppData-\d+|WlanAck|RTS|CTS)")


def kind(name):
    if name.startswith("UdpBasicAppData"):
        return "DATA"
    return {"WlanAck": "ACK"}.get(name, name)


def parse(path, t0, t1, nodes=None, arrivals=False):
    rows, t, node, mod = [], 0.0, "", ""
    last_sender = None   # trạm vừa phát DATA/RTS, đang chờ ACK/CTS
    pending = {}         # nút -> số khe backoff còn lại đã lên lịch (để nhận ra đóng băng)
    drawn = {}           # nút -> số khe đã rút ở lần tranh chấp hiện tại
    last_tx = {}         # nút -> thời điểm phát khung gần nhất
    sched = {}           # nút -> chỉ số hàng "Kênh rỗi" gần nhất, xóa nếu bị lên lịch lại mà chưa đếm được khe nào
    for line in open(path, encoding="utf8", errors="replace"):
        m = BANNER.match(line)
        if m:
            t, mod = float(m.group(1)), m.group(2)
            node = mod.split(".")[1]
            continue
        if not (t0 <= t <= t1) or (nodes and node not in nodes):
            # vẫn cập nhật trạng thái người gửi để lọc đúng bên nhận
            if "Transmission started:" in line:
                f = FRAME.search(line)
                if f and kind(f.group(1)) in ("DATA", "RTS"):
                    last_sender = node
            continue
        def add(text):
            sched.pop(node, None)
            rows.append(((t - t0) * 1e6, node, text))
        if arrivals and "received from higher layer" in line and mod.endswith(".mac"):
            add(f"Gói {FRAME.search(line).group(1).split('-')[1]} từ UDP vào hàng đợi MAC")
        elif "Starting contention:" in line:
            cw, slots = re.search(r"cw = (\d+), slots = (\d+)", line).groups()
            add(f"Bắt đầu tranh chấp: CW $= {cw}$, rút ngẫu nhiên {slots} khe backoff")
            drawn[node] = int(slots)
        elif "Scheduling contention end:" in line:
            k, w = re.search(r"backoffslots = (\d+).*waitInterval = ([0-9]+\.?[0-9]*(?:e-?[0-9]+)?)", line).groups()
            k, w = int(k), float(w) * 1e6
            if node in sched and pending.get(node) == k:
                rows[sched[node]] = None  # kênh bận lại ngay (vd. ACK sau SIFS) nên lần chờ trước không có tác dụng
            ifs = w - 9 * k  # phần chờ trước khi đếm khe: DIFS, EIFS (sau khi thu khung lỗi) hoặc phần DIFS còn lại
            wait = ("chờ EIFS (88~$\\mu$s, vì vừa thu khung lỗi)" if abs(ifs - 88) < 0.5 else
                    "chờ DIFS (28~$\\mu$s)" if abs(ifs - 28) < 0.5 else
                    f"chờ nốt {ifs:.0f}~$\\mu$s còn lại của DIFS")
            if w == 0:
                add("Kênh đã rỗi lâu hơn DIFS: được phát ngay, không backoff")
            elif k < drawn.get(node, k + 1):
                add(f"Kênh rỗi trở lại: {wait} rồi đếm tiếp {k} khe còn lại ($= {w:.0f}$~$\\mu$s)")
            else:
                add(f"Kênh rỗi: {wait} + {k} khe $\\times$ 9~$\\mu$s $= {w:.0f}$~$\\mu$s")
            pending[node] = k
            sched[node] = len(rows) - 1
        elif "Channel granted" in line:
            pending.pop(node, None)
        elif "Transmission started:" in line:
            f = FRAME.search(line).group(1)
            dur = re.search(r"\((\d+) us", line).group(1)
            k = kind(f)
            if k in ("DATA", "RTS"):
                last_sender = node
            last_tx[node] = t
            add(f"\\textbf{{Phát {k}}} ({dur}~$\\mu$s)" + (f", gói {f.split('-')[1]}" if k == "DATA" else ""))
        elif "Reception ended: successfully" in line:
            k = kind(FRAME.search(line).group(1))
            if (k in ("DATA", "RTS") and node.startswith("sink")) or (k in ("ACK", "CTS") and node == last_sender):
                add(f"Nhận đúng {k}")
        elif "Reception ended: unsuccessfully" in line and node.startswith("sink"):
            add(f"\\textcolor{{red}}{{Thu lỗi {kind(FRAME.search(line).group(1))} do chồng tín hiệu (va chạm)}}")
        elif "Setting NAV to" in line and node != last_sender and not node.startswith("sink") \
                and t - last_tx.get(node, -1) > 60e-6:  # trạm vừa tự phát (va chạm) không coi NAV là của mình
            v = float(line.split("Setting NAV to")[1]) * 1e6
            if v >= 100:
                if node in sched and rows[sched[node]] and rows[sched[node]][0] == (t - t0) * 1e6:
                    rows[sched[node]] = None  # kênh "rỗi" sau RTS chỉ thoáng qua: NAV đặt ngay cùng thời điểm  # NAV dài do RTS/CTS; NAV 44 µs (chờ ACK) của khung DATA bỏ qua cho gọn
                add(f"Đặt NAV {v:.0f}~$\\mu$s: coi kênh bận, không tranh chấp")
        elif "transmission failed" in line:
            what = "CTS" if line.lstrip("[INFO]\t ").startswith("RTS") else "ACK"
            add(f"\\textcolor{{red}}{{Hết thời gian chờ {what}: lần phát thất bại}}")
    return [r for r in rows if r]


def write(rows, out, caption, label):
    L = [r"\begin{table}[H]", r"\centering", rf"\caption{{{caption}}}\label{{{label}}}", r"\footnotesize",
         r"\begin{tabular}{rrlp{10.2cm}}", r"\toprule", r"Bước & $t$ ($\mu$s) & Nút & Sự kiện\\", r"\midrule"]
    for i, (t, node, text) in enumerate(rows, 1):
        L.append(rf"{i} & {t:.1f}".replace(".", ",") + rf" & \texttt{{{node}}} & {text}\\")
    L += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    open(out, "w", encoding="utf8").write("\n".join(L) + "\n")


# Các bảng dùng trong báo cáo: tên -> (log, t0_ms, t1_ms, nút, arrivals, chú thích)
JOBS = {
    "s1": ("S1_N5", 6.60, 7.70, None, False, "S1 ($N=5$, bão hòa, RTS/CTS tắt): diễn biến trao đổi khung từ $t_0=6{,}60$~ms"),
    "s2": ("S2_L2", 3.80, 4.80, None, True, "S2 ($N=10$, tải tổng 2~Mbit/s): các gói đầu tiên từ $t_0=3{,}80$~ms"),
    "s3a": ("S3_cw7", 7.40, 7.85, None, False, "S3 ($N=5$, $CW_{\\min}=7$): va chạm do rút trùng số khe, từ $t_0=7{,}40$~ms"),
    "s3b": ("S3_cw255", 6.60, 9.00, None, False, "S3 ($N=5$, $CW_{\\min}=255$): backoff dài, từ $t_0=6{,}60$~ms"),
    "s4a": ("S4_rts", 6.60, 6.95, {"sta[1]", "sink", "sta[3]", "sta[12]"}, False,
            "S4 ($N=20$, RTS/CTS bật): một trao đổi RTS--CTS--DATA--ACK thành công, từ $t_0=6{,}60$~ms (chỉ hiện 2 trạm đứng ngoài)"),
    "s4b": ("S4_rts", 5.80, 6.15, {"sta[9]", "sta[1]", "sink", "sta[3]"}, False,
            "S4 ($N=20$, RTS/CTS bật): hai khung RTS va chạm, từ $t_0=5{,}80$~ms"),
    "s5a": ("S5_basic", 15.00, 15.62, None, False, "S5 (nút ẩn, RTS/CTS tắt): va chạm do staA và staC không nghe nhau, từ $t_0=15{,}00$~ms"),
    "s5b": ("S5_rts", 1.55, 2.40, None, False, "S5 (nút ẩn, RTS/CTS bật): CTS của sink chặn trạm ẩn, từ $t_0=1{,}55$~ms"),
    "s6": ("S6_d200", 6.10, 7.10, None, False, "S6 (nút lộ, $d=200$~m, RTS/CTS tắt): staB và staC nghe nhau nên phát lần lượt, từ $t_0=6{,}10$~ms"),
}

if __name__ == "__main__" and sys.argv[1:] == ["all"]:
    for name, (log, t0, t1, nodes, arr, cap) in JOBS.items():
        rows = parse(f"results/steps/{log}.txt", t0 / 1e3, t1 / 1e3, nodes, arr)
        assert rows and any("Phát" in r[2] for r in rows), name  # cửa sổ phải có ít nhất một khung được phát
        write(rows, f"report/figs/steps_{name}.tex", cap, f"tab:steps-{name}")
        print(name, len(rows), "bước")
elif __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    nodes = set(a[4].split(",")) if len(a) > 4 else None
    rows = parse(a[0], float(a[1]) / 1e3, float(a[2]) / 1e3, nodes, "--arrivals" in sys.argv)
    for r in rows:
        print(f"{r[0]:9.1f}  {r[1]:8s} {r[2]}")
