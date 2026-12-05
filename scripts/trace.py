"""Giản đồ thời gian TikZ sinh trực tiếp từ vector transmissionState (CSV-R) của mô phỏng.
Chạy:  python scripts/trace.py all                       (sinh mọi report/figs/trace_*.tex, tại gốc dự án)
       python scripts/trace.py <csv> <t0_ms> <t1_ms> <out.tex> <nút1,nút2,...> [--no-clash]"""
import csv, sys

COLORS = ["blue!25", "red!25", "green!30", "violet!25", "cyan!25", "yellow!40", "brown!25"]


def intervals(path, name="transmissionState:vector", on=2.0):
    """{nút: [(bắt đầu, kết thúc), ...]} các khoảng radio đang phát (trạng thái 2 = TRANSMITTING)."""
    out = {}
    for r in csv.DictReader(open(path, encoding="utf8")):
        if r["type"] != "vector" or r["name"] != name:
            continue
        t = [float(x) for x in r["vectime"].split()]; v = [float(x) for x in r["vecvalue"].split()]
        iv, start = [], None
        for ti, vi in zip(t, v):
            if vi == on and start is None:
                start = ti
            elif vi != on and start is not None:
                iv.append((start, ti)); start = None
        out[r["module"].split(".")[1]] = iv
    return out


def label(node, a, b, tx):
    """Tên khung suy từ độ dài: > 100 µs là DATA. Khung ngắn của trạm là RTS; khung ngắn của nút thu
    là CTS nếu ngay trước đó (SIFS) có trạm vừa phát RTS, ngược lại là ACK."""
    if b - a > 100e-6:
        return "DATA"
    if not node.startswith("sink"):
        return "RTS"
    after_rts = any(0 < a - e < 15e-6 and e - s <= 100e-6 for n, iv in tx.items() if not n.startswith("sink") for s, e in iv)
    return "CTS" if after_rts else "ACK"


def tikz(path, t0, t1, out, nodes, clash=True, width=14.0):
    """Mỗi nút một hàng. clash=True: mọi trạm gửi tới cùng một nút thu, nên hai trạm phát chồng nhau
    là va chạm tại nút thu (đánh dấu đỏ). clash=False cho mạng có hai nút thu riêng (nút lộ)."""
    tx = intervals(path)
    span = (t1 - t0) * 1e6
    sc = width / span  # cm mỗi µs
    L = [r"\begin{tikzpicture}[font=\scriptsize]"]
    ys = {n: (len(nodes) - 1 - i) * 0.9 for i, n in enumerate(nodes)}
    for i, node in enumerate(nodes):
        y = ys[node]
        L.append(rf"\node[anchor=east,font=\footnotesize\bfseries] at (-0.1,{y+0.25}) {{{node}}};")
        L.append(rf"\draw[gray] (0,{y}) -- ({width:.2f},{y});")
        for a, b in tx.get(node, []):
            if b <= t0 or a >= t1:
                continue
            lab = label(node, a, b, tx)
            x0, x1 = (max(a, t0) - t0) * 1e6 * sc, (min(b, t1) - t0) * 1e6 * sc
            txt = lab if x1 - x0 > 0.3 else ""  # khung quá hẹp trên hình thì bỏ chữ
            col = "orange!35" if node.startswith("sink") else COLORS[i % len(COLORS)]
            L.append(rf"\draw[fill={col}] ({x0:.3f},{y}) rectangle ({x1:.3f},{y+0.5}) node[midway] {{{txt}}};")
    if clash:  # hai trạm phát chồng nhau -> tín hiệu chồng nhau tại nút thu
        sink = next((n for n in nodes if n.startswith("sink")), None)
        sta = [n for n in nodes if not n.startswith("sink")]
        seen = []
        for i, p in enumerate(sta):
            for q in sta[i + 1:]:
                for a0, a1 in tx.get(p, []):
                    for c0, c1 in tx.get(q, []):
                        a, b = max(a0, c0, t0), min(a1, c1, t1)
                        if a < b and sink and not any(abs(a - s) < 1e-6 for s in seen):
                            seen.append(a)
                            x0, x1 = (a - t0) * 1e6 * sc, (b - t0) * 1e6 * sc
                            y = ys[sink]
                            L.append(rf"\fill[pattern=north east lines,pattern color=red] ({x0:.3f},{y}) rectangle ({x1:.3f},{y+0.5});")
                            L.append(rf"\node[red,font=\scriptsize\bfseries,fill=white,inner sep=1pt] at ({(x0+x1)/2:.3f},{y+0.25}) {{va chạm}};")
    step = 100 if span <= 1200 else 250 if span <= 3000 else 1000
    L.append(rf"\draw[->] (0,-0.35) -- ({width:.2f},-0.35) node[above left] {{$t-{t0*1e3:g}$~ms ($\mu$s)}};")
    for us in range(0, int(span) + 1, step):
        L.append(rf"\draw ({us*sc:.2f},-0.3) -- ({us*sc:.2f},-0.4) node[below] {{{us}}};")
    L.append(r"\end{tikzpicture}")
    open(out, "w", encoding="utf8").write("\n".join(L) + "\n")


# Giản đồ dùng trong báo cáo: tên -> (CSV trong results/steps, t0_ms, t1_ms, các hàng, có đánh dấu va chạm)
# Cửa sổ trùng với bảng diễn biến ở Phụ lục B (scripts/steps.py) để đọc hình và bảng song song.
JOBS = {
    "s1": ("S1_N5", 6.60, 7.70, ["sta[1]", "sta[3]", "sink"], True),
    "s2": ("S2_L2", 3.80, 4.80, ["sta[8]", "sta[5]", "sta[9]", "sink"], True),
    "s3a": ("S3_cw7", 7.20, 7.85, ["sta[1]", "sta[3]", "sink"], True),
    "s3b": ("S3_cw255", 6.60, 9.00, ["sta[0]", "sta[1]", "sta[3]", "sink"], True),
    "s4a": ("S4_rts", 6.60, 6.95, ["sta[1]", "sink"], True),
    "s4b": ("S4_rts", 5.80, 6.15, ["sta[9]", "sta[1]", "sink"], True),
    "hidden_basic": ("S5_basic", 15.00, 15.80, ["staA", "staC", "staD", "sink"], True),
    "hidden_rts": ("S5_rts", 1.55, 2.40, ["staA", "staC", "staD", "sink"], True),
    "s6a": ("S6_d200", 6.10, 7.10, ["sinkB", "staB", "staC", "sinkC"], False),
    "s6b": ("S6_d350", 6.10, 7.10, ["sinkB", "staB", "staC", "sinkC"], False),
}

if __name__ == "__main__" and sys.argv[1:] == ["all"]:
    for name, (log, t0, t1, nodes, clash) in JOBS.items():
        f = f"results/steps/{log}.csv"
        tx = intervals(f)
        assert all(n in tx for n in nodes), (name, set(nodes) - set(tx))
        tikz(f, t0 / 1e3, t1 / 1e3, f"report/figs/trace_{name}.tex", nodes, clash)
        print(name, sum(1 for n in nodes for a, b in tx[n] if t0 / 1e3 < b and a < t1 / 1e3), "khung")
elif __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    tikz(a[0], float(a[1]) / 1e3, float(a[2]) / 1e3, a[3], a[4].split(","), "--no-clash" not in sys.argv)
