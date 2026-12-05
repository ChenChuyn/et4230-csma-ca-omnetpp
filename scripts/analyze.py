"""Tổng hợp kết quả OMNeT++ (CSV xuất bởi opp_scavetool, định dạng CSV-R) thành CSV cho PGFPlots.
Chỉ dùng thư viện chuẩn. Chạy: python analyze.py <thư_mục_results>
Mỗi điểm cấu hình: trung bình 5 lần lặp và nửa khoảng tin cậy 95% (phân phối t)."""
import csv, gzip, sys, os, statistics as st
from collections import defaultdict

T_MEAS = 10.0  # s: sim-time-limit 11 s trừ warm-up 1 s
T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262}


def load(path):
    """Trả về {run: {'iter': {...}, 's': [(module, name, value)]}}."""
    runs = defaultdict(lambda: {"iter": {}, "s": []})
    opener = gzip.open if path.endswith(".gz") else open  # repo lưu CSV dạng .csv.gz cho gọn
    with opener(path, "rt", newline="", encoding="utf8") as f:
        for r in csv.DictReader(f):
            if r["type"] == "itervar":
                runs[r["run"]]["iter"][r["attrname"]] = r["attrvalue"]
            elif r["type"] == "scalar" and r["value"] not in ("", "nan", "inf", "-inf"):
                runs[r["run"]]["s"].append((r["module"], r["name"], float(r["value"])))
            elif r["type"] == "histogram" and r["count"] not in ("", "0"):
                # endToEndDelay được INET ghi dạng histogram: lấy count và mean
                runs[r["run"]]["s"].append((r["module"], r["name"] + ":count", float(r["count"])))
                runs[r["run"]]["s"].append((r["module"], r["name"] + ":mean", float(r["mean"])))
    return runs


def jain(xs):
    return sum(xs) ** 2 / (len(xs) * sum(x * x for x in xs)) if any(xs) else 0.0


def metrics(run):
    s = run["s"]
    def tot(mod_pred, name):
        return sum(v for m, n, v in s if n == name and mod_pred(m))
    is_sta = lambda m: ".sta" in m
    is_sink_app = lambda m: ".sink" in m and ".app[" in m  # sink, hoặc sinkB/sinkC của S6
    flows = defaultdict(float)
    for m, n, v in s:
        if is_sink_app(m) and n == "packetReceived:sum(packetBytes)":
            flows[m] += v
    sent = tot(lambda m: is_sta(m) and ".app[" in m, "packetSent:count")
    rx = tot(is_sink_app, "packetReceived:count")
    rxb = tot(is_sink_app, "packetReceived:sum(packetBytes)")
    sc = {(m, n): v for m, n, v in s}
    # trễ trung bình có trọng số theo số gói của từng luồng
    dsum = sum(v * sc.get((m, "endToEndDelay:histogram:count"), 0) for m, n, v in s
               if is_sink_app(m) and n == "endToEndDelay:histogram:mean")
    dcnt = tot(is_sink_app, "endToEndDelay:histogram:count")  # thiếu histogram -> nan, không ghi 0
    # Số lần truy nhập kênh: khung DATA (RTS tắt) hoặc khung RTS (RTS bật; mỗi DATA thành công kèm 1 RTS thành công).
    # Bit Retry không được INET đặt cho RTS phát lại nên dùng: thất bại = truy nhập - thành công.
    frames = tot(lambda m: is_sta(m) and m.endswith(".mac.dcf"), "packetSentToPeer:count")
    rts_on = run["iter"].get("rts", "3000") == "0"
    att = frames - rx if rts_on else frames
    drop_rl = tot(lambda m: is_sta(m) and m.endswith(".mac.dcf"), "packetDropRetryLimitReached:count")
    out = {
        "thr": rxb * 8 / T_MEAS / 1e6,
        "pdr": rx / sent if sent else 0.0,
        "delay_ms": dsum / dcnt * 1e3 if dcnt else float("nan"),
        "retry": 1 - rx / att if att else 0.0,
        "drop_rl": drop_rl,
        "jain": jain(list(flows.values())),
    }
    for m, v in flows.items():  # thông lượng từng luồng: sink.app[k] -> flowk (S5), sinkB.app[0] -> flowB0 (S6)
        out["flow" + m.split(".sink")[1].split(".")[0] + m.split("app[")[1].split("]")[0]] = v * 8 / T_MEAS / 1e6
    return out


def aggregate(runs, keys):
    groups = defaultdict(list)
    for r in runs.values():
        groups[tuple(r["iter"].get(k, "") for k in keys)].append(metrics(r))
    rows = []
    for g, ms in sorted(groups.items(), key=lambda kv: [float(x) for x in kv[0]]):
        row = dict(zip(keys, g))
        row["n"] = len(ms)
        if len(ms) != 5:
            print("CẢNH BÁO: điểm", dict(zip(keys, g)), "có", len(ms), "lần chạy (cần 5)", file=sys.stderr)
        for name in ms[0]:
            vals = [m[name] for m in ms]
            row[name] = st.mean(vals)
            row[name + "_ci"] = T95[len(vals) - 1] * st.stdev(vals) / len(vals) ** 0.5 if len(vals) - 1 in T95 else float("nan")
        rows.append(row)
    return rows


def write(rows, path):
    with open(path, "w", newline="", encoding="utf8") as f:
        # số luồng khác nhau giữa các hàng (S1: N thay đổi) -> lấy hợp các cột, ô thiếu ghi nan
        cols = list(dict.fromkeys(k for r in rows for k in r))
        w = csv.DictWriter(f, fieldnames=cols, delimiter=" ", restval="nan")
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in r.items()})


if __name__ == "__main__":
    assert abs(jain([1, 1, 1]) - 1) < 1e-12 and abs(jain([1, 0]) - 0.5) < 1e-12
    res = sys.argv[1] if len(sys.argv) > 1 else "results"
    spec = {"S1_NumSta": ["rts", "N"], "S2_Load": ["L"], "S3_CW": ["N", "cw"],
            "S4_RtsSize": ["rts", "size"], "S5_Hidden": ["rts", "R"], "S6_Exposed": ["rts", "d"]}
    for cfg, keys in spec.items():
        src = os.path.join(res, cfg + ".csv")
        if not os.path.exists(src):
            src += ".gz"
        if os.path.exists(src):
            rows = aggregate(load(src), keys)
            write(rows, os.path.join(res, cfg + "_agg.dat"))
            if len(keys) == 2:  # tách theo biến nhóm để PGFPlots vẽ mỗi đường một tệp, vd S1_NumSta_rts0.dat
                for g in dict.fromkeys(r[keys[0]] for r in rows):
                    write([r for r in rows if r[keys[0]] == g], os.path.join(res, f"{cfg}_{keys[0]}{g}.dat"))
            print(cfg, len(rows), "điểm")
