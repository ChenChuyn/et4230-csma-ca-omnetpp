"""Rút diễn biến gọn từ log Cmdenv chi tiết: python timeline.py <log>. Thời gian in theo µs."""
import re, sys
MAC = {}  # địa chỉ MAC -> tên nút
out = []
for line in open(sys.argv[1], encoding="utf8", errors="replace"):
    m = re.search(r"CSMA4Nodes\.([A-D])\.wlan\[0\].*address = ([0-9A-F-]{17})", line)
    if m: MAC.setdefault(m.group(2), m.group(1))
    m = re.search(r"\[STATE\] ([A-D]) (.+?) cw=(-?\d+) t=([\d.e+-]+)s", line)
    if m:
        out.append((float(m.group(4)), f"{m.group(1)} state {m.group(2)} (cw={m.group(3)})")); continue
    m = re.search(r"\[t=([\d.e+-]+) CSMA4Nodes\.([A-D])\.wlan\[0\]\.radio\] (Transmission started|Reception ended: (?:successfully|unsuccessfully)).*?\(inet::Packet\)(\S+)", line)
    if m:
        t, n, ev, pk = m.groups(); out.append((float(t), f"{n} radio {ev} {pk}"))
for t, s in out:
    print(f"{t*1e6:10.2f} us  {s}")
