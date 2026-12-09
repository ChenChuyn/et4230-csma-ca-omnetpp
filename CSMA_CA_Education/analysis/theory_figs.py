"""Giản đồ lý thuyết CSMA/CA cho 12 kịch bản, vẽ mới bằng TikZ (không lấy hình từ tài liệu nào).
Topo cố định (omnetpp.ini): A, B, C nghe nhau; C, D nghe nhau; D không nghe A, B.
Trình tự trong từng giản đồ lấy theo log mô phỏng đã chạy (results/timelines/*.txt, tạo bằng
analysis/timelines.sh); trục thời gian là sơ đồ, không theo tỉ lệ.
Chạy tại thư mục project:  python analysis/theory_figs.py  -> docs/img/SXX_theory.png (cần xelatex + PyMuPDF)."""
import os, subprocess, pymupdf as fitz

W, X0 = 16.0, 1.3  # bề rộng hình (cm), lề trái cho tên nút
STY = {  # kiểu khối -> (style TikZ, chú thích)
    "difs": ("fill=gray!25", "DIFS"), "bo": ("fill=yellow!55", "backoff"), "frz": ("fill=yellow!15,dashed", "đóng băng backoff"),
    "eifs": ("fill=gray!45", "EIFS"),
    "data": ("fill=blue!30", "phát DATA"), "rts": ("fill=orange!45", "phát RTS"), "cts": ("fill=violet!30", "phát CTS"),
    "ack": ("fill=green!50", "phát ACK"), "rx": ("fill=green!12", "đang thu"), "bad": ("fill=red!35", "thu hỏng"),
    "nav": ("fill=orange!12,draw=orange!80!black,dashed", "NAV"), "busy": ("fill=orange!35", "kênh bận, hoãn"),
    "wait": ("fill=white,dotted", "chờ ACK/CTS"), "out": ("fill=white,draw=gray!50", "ngoài tầm, không nghe"),
}
POS = {"A": (200, 150), "B": (200, 450), "C": (700, 300), "D": (1400, 300)}  # như omnetpp.ini (m)
HEAR = [("A", "B"), ("A", "C"), ("B", "C"), ("C", "D")]  # cặp trong tầm giải mã (< 790 m)


DL = 1.0  # độ dài vẽ của một DATA, bằng ACK/CTS/RTS (vẽ dài 1): mô phỏng DATA ≈ 312, ACK/CTS ≈ 304, RTS ≈ 272 µs


def warp(spans):
    """Hàm co trục thời gian: mỗi cụm khung DATA (spans chồng lấn gộp lại) co về dài DL; phần còn lại giữ nguyên."""
    segs = []
    for a, b in sorted(spans):
        if segs and a < segs[-1][1]:
            segs[-1][1] = max(segs[-1][1], b); segs[-1][2] = max(segs[-1][2], b - a)
        else:
            segs.append([a, b, b - a])

    def w(t):
        r = t
        for a, b, m in segs:
            f = min(1.0, DL / m)
            r -= (b - a) * (1 - f) if t >= b else max(0.0, t - a) * (1 - f)
        return r
    return w


def topo(L, y, links=(), note=""):
    """Topo 2D: đường xám = hai nút nghe nhau, nét đứt đỏ = không nghe, mũi tên xanh = luồng gửi của kịch bản."""
    px = lambda x: X0 + 0.5 + (x - 200) / 1200 * 8.5
    py = lambda v: y - (v - 150) / 300 * 1.6
    P = {n: (px(x), py(v)) for n, (x, v) in POS.items()}
    for a, b in HEAR:
        L.append(rf"\draw[gray!60,thick] {P[a]} -- {P[b]};")
    L.append(rf"\draw[red!60,dashed] {P['A']} -- {P['D']} node[pos=0.6,above,sloped,font=\tiny,red!70!black] {{không nghe nhau}};")
    L.append(rf"\draw[red!60,dashed] {P['B']} -- {P['D']};")
    for n, (x, v) in P.items():
        side = "left" if n in "AB" else ("above" if n == "C" else "right")
        L.append(rf"\fill {(x, v)} circle (0.1) node[{side}=3pt,font=\bfseries] {{{n}}};")
    for a, b in links:
        L.append(rf"\draw[-stealth,very thick,blue!70!black,shorten >=5pt,shorten <=5pt] {P[a]} to[bend left=18] {P[b]};")
    if note:
        L.append(rf"\node[anchor=north west,font=\scriptsize,text width=4.6cm] at ({W-4.8},{y+0.1}) {{{note}}};")
    return y - 2.5


def panel(L, y, rows, tmax, marks=(), sub=None):
    """rows: [(nút, [(t0, t1, kiểu, nhãn), ...])]; marks: [(nút, t, 'x'|'v', chữ)]. Trả về y kế tiếp và các kiểu đã dùng."""
    w = warp([(a, b) for _, bl in rows for a, b, k, _ in bl if k == "data"])
    rows = [(n, [(w(a), w(b), k, lab) for a, b, k, lab in bl]) for n, bl in rows]
    marks, tmax = [(n, w(t), k, txt) for n, t, k, txt in marks], w(tmax)
    sx = (W - X0) / tmax
    tx = lambda t: X0 + t * sx
    used = set()
    if sub:
        L.append(rf"\node[anchor=west,font=\small\itshape] at (0,{y}) {{{sub}}};"); y -= 0.75
    ys = {}
    for n, blocks in rows:
        ys[n] = y
        L.append(rf"\node[anchor=west,font=\bfseries] at (0,{y}) {{{n}}};")
        L.append(rf"\draw[gray!60] ({X0},{y-0.25}) -- ({W},{y-0.25});")
        for t0, t1, k, lab in blocks:
            used.add(k)
            L.append(rf"\draw[{STY[k][0]}] ({tx(t0):.3f},{y-0.25}) rectangle ({tx(t1):.3f},{y+0.25});")
            wcm = (t1 - t0) * sx  # khối hẹp: chữ nhỏ hơn, quá hẹp thì bỏ chữ
            if lab and wcm > 0.45:
                fs = r"\scriptsize" if wcm > 0.15 * len(lab) + 0.15 or len(lab) <= 2 else r"\tiny"
                L.append(rf"\node[font={fs}] at ({tx((t0+t1)/2):.3f},{y}) {{{lab}}};")
        y -= 1.05
    for n, t, kind, txt in marks:
        yy = ys[n]
        if kind == "x":
            L.append(rf"\node[red,font=\bfseries\large] at ({tx(t):.3f},{yy+0.4}) {{$\times$}};")
            L.append(rf"\node[red!70!black,font=\scriptsize,anchor=west,fill=white,inner sep=1pt] at ({tx(t)+0.15:.3f},{yy+0.45}) {{{txt}}};")
        else:
            L.append(rf"\draw[-stealth,thick] ({tx(t):.3f},{yy+0.68}) -- ({tx(t):.3f},{yy+0.27});")
            L.append(rf"\node[font=\scriptsize,anchor=west,fill=white,inner sep=1pt] at ({tx(t)+0.05:.3f},{yy+0.5}) {{{txt}}};")
    L.append(rf"\draw[-stealth] ({X0},{y+0.45}) -- ({W},{y+0.45}) node[below left,font=\scriptsize] {{thời gian (sơ đồ, không theo tỉ lệ)}};")
    return y - 0.35, used


def figure(title, links, panels, note=""):
    L = [r"\begin{tikzpicture}"]
    L.append(rf"\node[anchor=west,font=\bfseries\large] at (0,0.9) {{{title}}};")
    y = topo(L, 0, links, note)
    used = set()
    for p in panels:
        y, u = panel(L, y, **p); used |= u; y -= 0.3
    keys = [k for k in STY if k in used]
    for i, k in enumerate(keys):  # chú giải, 5 mục mỗi hàng
        x, yy = (i % 5) * 3.25, y - (i // 5) * 0.5
        L.append(rf"\draw[{STY[k][0]}] ({x},{yy-0.13}) rectangle ({x+0.45},{yy+0.13});")
        L.append(rf"\node[anchor=west,font=\scriptsize] at ({x+0.5},{yy}) {{{STY[k][1]}}};")
    L.append(r"\end{tikzpicture}")
    s = "\n".join(L)
    for a, b in (("≈", r"$\approx$"), ("τ", r"$\tau$"), ("δ", r"$\delta$"), ("µ", r"$\mu$"), ("#", r"\#")):
        s = s.replace(a, b)  # ký hiệu không có trong font Latin Modern
    return s


OUT = ("out", "ngoài tầm")


def EX(t, s, r, hs=(), hr=(), cts_from=None):
    """Một trao đổi đầy đủ RTS → CTS → DATA → ACK bắt đầu lúc t (khung dài 1, SIFS vẽ 0,4); hết lúc t + 5,2.
    hs: nút nghe bên gửi (thu RTS rồi NAV); hr: nút chỉ nghe bên nhận (thu CTS rồi NAV)."""
    d = {s: [(t, t+1, "rts", "RTS"), (t+1.4, t+2.4, "rx", "CTS"), (t+2.8, t+3.8, "data", "DATA"), (t+4.2, t+5.2, "rx", "ACK")],
         r: [(t, t+1, "rx", "RTS"), (t+1.4, t+2.4, "cts", "CTS"), (t+2.8, t+3.8, "rx", "DATA"), (t+4.2, t+5.2, "ack", "ACK")]}
    for n in hs:
        d[n] = [(t, t+1, "rx", "RTS"), (t+1, t+5.2, "nav", "NAV")]
    for n in hr:
        if n not in hs:
            d[n] = [(t+1.4, t+2.4, "rx", "CTS"), (t+2.4, t+5.2, "nav", "NAV")]
    return d


def R(order, *parts):
    """Ghép các khối theo nút: parts là dict nút → [khối] (từ EX) hoặc (nút, [khối])."""
    rows = {n: [] for n in order}
    for p in parts:
        for n, bl in (p.items() if isinstance(p, dict) else [p]):
            rows[n] += bl
    return [(n, rows[n]) for n in order]


FIGS = {
"S01": figure("S01 — Kênh rỗi: DIFS + backoff → RTS → CTS → DATA → ACK", [("A", "B")], [dict(tmax=8.2, rows=R("ABCD",
    ("A", [(0, 1, "difs", "DIFS"), (1, 3, "bo", "backoff 15 khe")]), EX(3, "A", "B", hs="C"), ("D", [(3, 8.2, *OUT)])),
    marks=[("A", 0, "v", "gói đến"), ("B", 4.2, "v", "SIFS")])],
    note="C nghe RTS của A nên đặt NAV theo trường Duration tới hết ACK; D ở xa, không biết gì."),
"S02": figure("S02 — Kênh bận: C hoãn đến khi kênh rỗi, rồi DIFS + backoff", [("A", "B"), ("C", "B")], [dict(tmax=16.0, rows=R("ABCD",
    ("A", [(0, 1, "difs", "DIFS"), (1, 2, "bo", "BO 9")]), EX(2, "A", "B"),
    ("C", [(2, 2.5, "rx", "RTS"), (2.5, 3, "busy", "hoãn"), (3, 7.2, "nav", "NAV"), (7.2, 8.2, "difs", "DIFS"), (8.2, 10.8, "bo", "BO 20")]),
    EX(10.8, "C", "B", hs="AD"), ("D", [(2, 7.2, *OUT)])),
    marks=[("C", 2.5, "v", "gói của C đến")])]),
"S03": figure("S03 — Backoff ngẫu nhiên: số khe nhỏ thắng, bên kia đóng băng phần còn lại", [("A", "B"), ("C", "B")], [dict(tmax=17.4, rows=R("ABC",
    ("A", [(0, 1, "difs", "DIFS"), (1, 2, "bo", "BO 3")]), EX(2, "A", "B"),
    ("C", [(0, 1, "difs", "DIFS"), (1, 2, "bo", "20→17"), (2, 3, "frz", "còn 17"), (3, 7.2, "nav", "NAV"),
           (7.2, 8.2, "difs", "DIFS"), (8.2, 12.2, "bo", "17 khe còn lại")]), EX(12.2, "C", "B", hs="A")),
    marks=[("A", 0, "v", "A, C cùng có gói"), ("C", 7.2, "v", "không rút số mới")])]),
"S04": figure("S04 — Trùng khe backoff: va chạm RTS, hết giờ CTS, CW 31 → 63, phát lại", [("A", "B"), ("C", "B")], [dict(tmax=20.0, rows=R("ABC",
    ("A", [(0, 1, "difs", "DIFS"), (1, 2.6, "bo", "BO 13"), (2.6, 3.6, "rts", "RTS"), (3.6, 4.8, "wait", "chờ CTS"), (4.8, 5.8, "difs", "DIFS"),
           (5.8, 6.6, "bo", "23→21"), (6.6, 7.6, "frz", "còn 21"), (7.6, 11.8, "nav", "NAV"), (11.8, 12.8, "difs", "DIFS"), (12.8, 14.8, "bo", "21 khe")]),
    ("B", [(2.6, 3.6, "bad", "hỏng")]),
    ("C", [(0, 1, "difs", "DIFS"), (1, 2.6, "bo", "BO 13"), (2.6, 3.6, "rts", "RTS"), (3.6, 4.8, "wait", "chờ CTS"), (4.8, 5.8, "difs", "DIFS"), (5.8, 6.6, "bo", "BO 2")]),
    EX(6.6, "C", "B"), EX(14.8, "A", "B", hs="C")),
    marks=[("A", 4.8, "x", "hết giờ CTS, CW=63"), ("C", 4.8, "x", "hết giờ CTS, CW=63")])],
    note="Va chạm chỉ phá RTS; DATA chưa được phát."),
"S05": figure("S05 — Nút ẩn: A và D không nghe nhau, RTS của cả hai chồng lấn tại C", [("A", "C"), ("D", "C")], [dict(tmax=15.2, rows=R("ACD",
    ("A", [(0, 1, "difs", "DIFS"), (1, 2, "bo", "BO 15"), (2, 3, "rts", "RTS"), (3, 4.4, "wait", "chờ CTS"), (4.4, 5.4, "difs", "DIFS"),
           (5.4, 8.2, "bo", "BO 59→37"), (12, 13, "difs", "DIFS"), (13, 14.2, "bo", "37 khe"), (14.2, 15.2, "rts", "RTS")]),
    ("C", [(2, 3.8, "bad", "hỏng"), (14.2, 15.2, "rx", "RTS")]),
    ("D", [(2.2, 2.8, "difs", "DIFS"), (2.8, 3.8, "rts", "RTS"), (3.8, 5.2, "wait", "chờ CTS"), (5.2, 6.2, "difs", "DIFS"), (6.2, 6.8, "bo", "BO 3")]),
    EX(6.8, "D", "C", hr="A")),
    marks=[("D", 2.2, "v", "gói đến: BO 0"), ("A", 4.4, "x", "CW=63"), ("D", 5.2, "x", "CW=63"),
           ("A", 8.2, "v", "nghe CTS của C: đóng băng, còn 37 khe")])],
    note="A và D đều nghe C nhưng không nghe nhau: cảm nhận sóng mang không giúp được. Khi C đã trả CTS cho D thì A nghe CTS và đặt NAV."),
"S06": figure("S06 — Nút lộ: C nghe B đang phát nên phải hoãn, dù đích của C là D", [("B", "A"), ("C", "D")], [dict(tmax=13.4, rows=R("ABCD",
    ("B", [(0, 1, "difs", "DIFS"), (1, 2, "bo", "BO 15")]), EX(2, "B", "A"),
    ("B", [(7.2, 8.2, "difs", "DIFS"), (8.2, 9.2, "frz", "giữ 3 khe"), (9.2, 13.4, "nav", "NAV")]),
    ("C", [(2, 2.5, "rx", "RTS"), (2.5, 3, "busy", "hoãn"), (3, 7.2, "nav", "NAV"), (7.2, 8.2, "difs", "DIFS")]),
    ("D", [(2, 7.2, *OUT)]), EX(8.2, "C", "D", hs="A")),
    marks=[("C", 2.5, "v", "gói của C đến"), ("C", 8.2, "v", "BO = 0 khe"), ("B", 7.2, "v", "gói 2 của B")])],
    note="D nằm ngoài vùng của B, nhưng C vẫn phải chờ B xong. Trong topo này A cũng nghe C nên việc hoãn không hoàn toàn thừa."),
"S07": figure("S07 — RTS/CTS chống nút ẩn: D nghe CTS của C nên đặt NAV, không phát đè", [("A", "C"), ("D", "C")], [dict(tmax=17.4, rows=R("ACD",
    ("A", [(0, 1, "difs", "DIFS"), (1, 2, "bo", "BO 15"), (2, 3, "rts", "RTS"), (3.4, 4.4, "rx", "CTS"), (4.8, 9.8, "data", "DATA"), (10.2, 11.2, "rx", "ACK")]),
    ("C", [(2, 3, "rx", "RTS"), (3.4, 4.4, "cts", "CTS"), (4.8, 9.8, "rx", "thu DATA"), (10.2, 11.2, "ack", "ACK")]),
    ("D", [(2, 3, *OUT[:1], ""), (3.4, 4.4, "rx", "CTS"), (4.4, 11.2, "nav", "NAV theo CTS"), (11.2, 12.2, "difs", "DIFS")]),
    EX(12.2, "D", "C", hr="A")),
    marks=[("D", 3.9, "v", "gói của D đến (đang nghe CTS)"), ("D", 12.2, "v", "BO = 0 khe")])],
    note="D không nghe RTS của A nhưng nghe CTS của C."),
"S08": figure("S08 — Va chạm RTS: mất ít thời gian hơn va chạm DATA", [("A", "B"), ("C", "B")], [dict(tmax=17.2, rows=R("ABC",
    ("A", [(0, 1, "rts", "RTS"), (1, 2.2, "wait", "chờ CTS"), (2.2, 3.2, "difs", "DIFS"), (3.2, 3.8, "bo", "BO 3")]),
    ("B", [(0, 1, "bad", "va chạm")]),
    ("C", [(0, 1, "rts", "RTS"), (1, 2.2, "wait", "chờ CTS"), (2.2, 3.2, "difs", "DIFS"), (3.2, 3.8, "bo", "39→36"),
           (3.8, 4.8, "frz", "còn 36"), (4.8, 9, "nav", "NAV theo RTS"), (9, 10, "difs", "DIFS"), (10, 12, "bo", "36 khe")]),
    EX(3.8, "A", "B"), EX(12, "C", "B", hs="A")),
    marks=[("A", 0, "v", "A, C phát ngay"), ("A", 2.2, "x", "hết giờ CTS, CW=63"), ("C", 2.2, "x", "hết giờ CTS, CW=63")])],
    note="A, C cùng có gói, kênh rỗi đủ DIFS nên phát ngay. Va chạm chỉ phá khung RTS (≈ 272 µs). DATA ở đây ngắn cho dễ xem; với DATA dài vài ms, tránh va chạm DATA tiết kiệm nhiều thời gian."),
"S09": figure("S09 — Mất ACK: A làm lại RTS → CTS → DATA, B nhận bản trùng và loại bỏ", [("A", "B")], [dict(tmax=15.2, rows=R("AB",
    ("A", [(0, 1, "difs", "DIFS"), (1, 2, "bo", "BO 24")]),
    {"A": [(2, 3, "rts", "RTS"), (3.4, 4.4, "rx", "CTS"), (4.8, 5.8, "data", "Retry=0"), (6.2, 7.2, "bad", "hỏng"),
           (7.2, 9, "eifs", "EIFS"), (9, 10, "bo", "BO 28")],
     "B": [(2, 3, "rx", "RTS"), (3.4, 4.4, "cts", "CTS"), (4.8, 5.8, "rx", "lên app"), (6.2, 7.2, "ack", "ACK")]},
    {"A": [(10, 11, "rts", "RTS"), (11.4, 12.4, "rx", "CTS"), (12.8, 13.8, "data", "Retry=1"), (14.2, 15.2, "rx", "ACK")],
     "B": [(10, 11, "rx", "RTS"), (11.4, 12.4, "cts", "CTS"), (12.8, 13.8, "rx", "trùng (bỏ)"), (14.2, 15.2, "ack", "ACK")]}),
    marks=[("A", 7.2, "x", "hết giờ ACK, CW=63"), ("B", 5.8, "v", "gói lên app")])],
    note="Sau ACK hỏng: EIFS theo IEEE 802.11; INET 4.7 dùng DIFS."),
"S10": figure("S10 — Gần–xa: B khóa vào RTS tới trước, không bắt lại tín hiệu mạnh tới sau", [("A", "B"), ("C", "B")], [
    dict(sub="(a) A trễ 0,1 µs — RTS mạnh của A tới B trước", tmax=5.6, rows=R("ABC",
        ("A", [(0.1, 1.1, "rts", "RTS mạnh")]), ("B", [(0.15, 1.15, "rx", "khóa A")]),
        ("C", [(0, 1, "rts", "RTS yếu"), (1, 1.55, "wait", ""), (1.55, 2.55, "rx", "CTS"), (2.55, 5.35, "nav", "NAV theo CTS")]),
        {"A": [(1.55, 2.55, "rx", "CTS"), (2.95, 3.95, "data", "DATA"), (4.35, 5.35, "rx", "ACK")],
         "B": [(1.55, 2.55, "cts", "CTS → A"), (2.95, 3.95, "rx", "DATA"), (4.35, 5.35, "ack", "ACK")]}),
        marks=[("C", 2.55, "x", "CTS không dành cho C → NAV, CW=63")]),
    dict(sub="(b) A trễ 1,2 µs — RTS yếu của C tới B trước", tmax=5.6, rows=R("ABC",
        ("A", [(0.4, 1.4, "rts", "RTS mạnh"), (1.4, 2.25, "wait", "chờ CTS")]), ("B", [(0.2, 1.2, "bad", "khóa C → hỏng")]),
        ("C", [(0, 1, "rts", "RTS yếu"), (1, 1.85, "wait", "chờ CTS")])),
        marks=[("A", 2.25, "x", "hết giờ CTS, CW=63"), ("C", 1.85, "x", "hết giờ CTS, CW=63")])],
    note="Riêng S10: A 40 mW, C 10 mW → tại B, A mạnh hơn C 10,8 dB; D cảm nhận được cả A và C nhưng không giải mã được."),
"S11": figure("S11 — Trễ lan truyền τ: C chỉ cảm nhận A sau τ ≈ 1,74 µs", [("A", "B"), ("C", "B")], [
    dict(sub="(a) δ = 1 µs < τ — sóng của A chưa tới C, C thấy kênh rỗi → va chạm RTS tại B", tmax=11.4, rows=R("ABC",
        ("A", [(0, 1, "rts", "RTS"), (1, 1.85, "wait", "chờ CTS")]), ("B", [(0.3, 1.3, "bad", "hỏng")]),
        ("C", [(0.3, 1.3, "rts", "RTS"), (1.3, 2.15, "wait", "chờ CTS")])),
        marks=[("C", 0.3, "v", "sóng A chưa tới C"), ("A", 1.85, "x", "hết giờ CTS, CW=63"), ("C", 2.15, "x", "hết giờ CTS, CW=63")]),
    dict(sub="(b) δ = 10 µs > τ — C đã cảm nhận A, hoãn phát", tmax=11.4, rows=R("ABC",
        EX(0, "A", "B"), ("C", [(0.05, 0.5, "rx", ""), (0.5, 1, "busy", "hoãn"), (1, 5.2, "nav", "NAV"), (5.2, 6.2, "difs", "DIFS")]),
        EX(6.2, "C", "B", hs="A")),
        marks=[("C", 0.5, "v", "gói của C đến (sóng A đã tới)"), ("C", 6.2, "v", "BO = 0 khe")])]),
"S12": figure("S12 — Tải nặng: A, B luân phiên; D (ẩn) nghe CTS nên phần lớn NAV, khi phát đè thì va chạm RTS", [("A", "C"), ("B", "C"), ("D", "C")], [dict(tmax=21, rows=R("ABCD",
    ("A", [(0, 1, "difs", "DIFS"), (1, 2, "bo", "BO 21")]), ("D", [(2, 3, *OUT[:1], "")]), EX(2, "A", "C", hs="B", hr="D"),
    ("A", [(7.2, 8.2, "difs", "DIFS"), (8.2, 9, "bo", "23→4")]), ("B", [(7.2, 8.2, "difs", "DIFS"), (8.2, 9, "bo", "BO 19")]),
    ("D", [(8.6, 9.6, "difs", "DIFS"), (9.6, 10.4, "bo", "25→7")]), EX(9, "B", "C", hs="A", hr="D"),
    ("A", [(14.2, 15.2, "difs", "DIFS"), (15.2, 15.8, "bo", "4"), (15.8, 16.8, "rts", "RTS"), (16.8, 17.65, "wait", "chờ CTS")]),
    ("B", [(14.2, 15.2, "difs", "DIFS"), (15.2, 15.8, "bo", "24→20"), (15.8, 16.8, "frz", "nghe A"), (16.8, 21, "nav", "NAV theo RTS")]),
    ("C", [(15.8, 17.2, "bad", "A + D → hỏng")]),
    ("D", [(14.2, 15.2, "difs", "DIFS"), (15.2, 16.2, "bo", "7"), (16.2, 17.2, "rts", "RTS"), (17.2, 18.05, "wait", "chờ CTS")])),
    marks=[("D", 3.4, "v", "nghe CTS của C"), ("D", 8.6, "v", "gói của D đến"), ("A", 17.65, "x", "CW 31→63"), ("D", 18.05, "x", "CW 31→63")])],
    note="A và B nghe nhau nên luân phiên; D không nghe A, B, chỉ nghe C. Va chạm chỉ phá RTS, DATA được CTS bảo vệ. B giữ NAV đủ 950 µs là hành vi INET 4.7."),
}

if __name__ == "__main__":
    os.makedirs("docs/img", exist_ok=True)
    tex = ("\\documentclass[border=6pt]{standalone}\n\\usepackage{fontspec}\n\\usepackage{tikz}\n"
           "\\usetikzlibrary{arrows.meta}\n\\standaloneenv{tikzpicture}\n\\begin{document}\n" + "\n".join(FIGS.values()) + "\n\\end{document}\n")
    open("docs/img/theory.tex", "w", encoding="utf8").write(tex)
    r = subprocess.run(["xelatex", "-interaction=nonstopmode", "-halt-on-error", "-output-directory=docs/img", "docs/img/theory.tex"],
                       capture_output=True, text=True, encoding="utf8", errors="replace")
    assert r.returncode == 0, r.stdout[-3000:]
    doc = fitz.open("docs/img/theory.pdf")
    assert len(doc) == len(FIGS), (len(doc), len(FIGS))
    for page, name in zip(doc, FIGS):
        page.get_pixmap(dpi=170).save(f"docs/img/{name}_theory.png")
    for ext in ("aux", "log"):
        os.remove(f"docs/img/theory.{ext}")
    print("ok:", ", ".join(f"docs/img/{n}_theory.png" for n in FIGS))
