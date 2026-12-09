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
    m = re.search(r"\[QUEUE\] ([A-D]) (.+?) t=([\d.e+-]+)s", line)
    if m:
        out.append((float(m.group(3)), f"{m.group(1)} queue {m.group(2)}")); continue
    m = re.search(r"\[TIMEOUT\] ([A-D]) (CTS|ACK) reason=(timeout|rxerror|unexpected) t=([\d.e+-]+)s", line)
    if m:
        out.append((float(m.group(4)), f"{m.group(1)} timeout {m.group(2)} reason={m.group(3)}")); continue
    m = re.search(r"\[BACKOFF\] ([A-D]) slots=(\d+) ifs=([\d.e+-]+)us end=([\d.e+-]+)s t=([\d.e+-]+)s", line)
    if m:
        n, k, ifs, end, t = m.groups()
        out.append((float(t), f"{n} backoff {k} slots ifs={float(ifs):.0f}us end={float(end)*1e6:.2f}us")); continue
    m = re.search(r"\[t=([\d.e+-]+) CSMA4Nodes\.([A-D])\.wlan\[0\]\.radio\] (Transmission started|Reception ended: (?:successfully|unsuccessfully)).*?\(inet::Packet\)(\S+)", line)
    # separateReceptionParts (S09): bỏ dòng thu xong riêng PREAMBLE/HEADER, chỉ giữ kết quả cả khung (WHOLE) hoặc phần DATA.
    if m and not re.search(r" (?:PREAMBLE|HEADER) as Reception", line):
        t, n, ev, pk = m.groups(); out.append((float(t), f"{n} radio {ev} {pk}"))
for t, s in out:
    print(f"{t*1e6:10.2f} us  {s}")
