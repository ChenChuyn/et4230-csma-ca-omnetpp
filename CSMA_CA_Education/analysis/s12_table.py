"""Bảng S12 cho báo cáo: trung bình 3 lần lặp của mỗi (senders, load) từ results/Scenario12_Saturation/*.sca.
Chạy tại thư mục project: python analysis/s12_table.py > ../report/data/S12_saturation.dat
okX: gói của nguồn X tới ứng dụng ở C (demux theo tên gói); txX: khung DATA X phát, gồm phát lại;
rtsX: khung RTS X phát, gồm phát lại;
dropX: gói X bỏ vì quá số lần thử. Mọi đại lượng tính sau warmup 0,5 s, trong 4,5 s đo."""
import glob, re, statistics as st
from collections import defaultdict

LOADS = {"low": (0, 0.02), "medium": (1, 0.08), "high": (2, 0.16), "saturated": (3, 1.6)}
RTS_B, DATA_B, T = 20, 164, 4.5  # byte RTS và DATA (100 B UDP) trên MAC; thời gian đo (s)


def scalars(path):
    v = {}
    for line in open(path, encoding="utf8"):
        m = re.match(r"scalar CSMA4Nodes\.(\S+) (\S+) ([-+\d.eE]+|nan|inf)$", line.strip())
        if m:
            v[(m.group(1), m.group(2))] = float(m.group(3))
    return v


runs = defaultdict(list)
for f in glob.glob("results/Scenario12_Saturation/*.sca"):
    m = re.search(r"senders=(\d),load=(\w+)-#\d+\.sca$", f)
    runs[(int(m.group(1)), m.group(2))].append(scalars(f))

cols = "senders loadidx offered_Mbps rx_mean rx_sd thr_Mbps thr_sd okA okB okD txA txB txD dropA dropB dropD rtsA rtsB rtsD"
print(cols)
for (n, load), rs in sorted(runs.items(), key=lambda kv: (kv[0][0], LOADS[kv[0][1]][0])):
    assert len(rs) == 3, (n, load, len(rs))
    rx = [r[("C.app[0]", "packetReceived:count")] for r in rs]
    thr = [x * 100 * 8 / T / 1e6 for x in rx]
    mean = lambda f: st.mean(f(r) for r in rs)
    ok = [mean(lambda r: r.get(("C.app[0]", f"Source{x}:packetReceived:count(demuxApp)"), 0)) for x in "ABD"]
    # packetSentToPeer gộp RTS và DATA: count = nRTS + nDATA, sum = 20 nRTS + 164 nDATA.
    tx = [mean(lambda r: (r[(f"{x}.wlan[0].mac.dcf", "packetSentToPeer:sum(packetBytes)")]
                          - RTS_B * r[(f"{x}.wlan[0].mac.dcf", "packetSentToPeer:count")]) / (DATA_B - RTS_B)) for x in "ABD"]
    rts = [mean(lambda r: r[(f"{x}.wlan[0].mac.dcf", "packetSentToPeer:count")]) for x in "ABD"]
    rts = [c - t for c, t in zip(rts, tx)]
    drop = [mean(lambda r: r[(f"{x}.wlan[0].mac.dcf", "packetDropRetryLimitReached:count")]) for x in "ABD"]
    idx, offered = LOADS[load]
    vals = [n, idx, offered, st.mean(rx), st.stdev(rx), st.mean(thr), st.stdev(thr), *ok, *tx, *drop, *rts]
    fmt = ["{}", "{}", "{:g}", "{:.1f}", "{:.1f}", "{:.4f}", "{:.4f}"] + ["{:.1f}"] * 12
    print(" ".join(f.format(v) for f, v in zip(fmt, vals)))
