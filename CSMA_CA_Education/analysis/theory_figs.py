"""Giản đồ lý thuyết CSMA/CA cho 12 kịch bản, vẽ mới bằng TikZ (không lấy hình từ tài liệu nào).
Topo cố định (omnetpp.ini): A, B, C nghe nhau; C, D nghe nhau; D không nghe A, B.
Trình tự trong từng giản đồ lấy theo log mô phỏng đã chạy (results/timelines/*.txt, tạo bằng
analysis/timelines.sh); trục thời gian là sơ đồ, không theo tỉ lệ.
Chạy tại thư mục project:  python analysis/theory_figs.py  -> docs/img/SXX_theory.png (cần xelatex + PyMuPDF)."""
import os, subprocess, pymupdf as fitz

W, X0 = 16.0, 1.3  # bề rộng hình (cm), lề trái cho tên nút
STY = {  # kiểu khối -> (style TikZ, chú thích)
    "difs": ("fill=gray!25", "DIFS"), "bo": ("fill=yellow!55", "backoff"), "frz": ("fill=yellow!15,dashed", "đóng băng backoff"),
    "data": ("fill=blue!30", "phát DATA"), "rts": ("fill=orange!45", "phát RTS"), "cts": ("fill=violet!30", "phát CTS"),
    "ack": ("fill=green!50", "phát ACK"), "rx": ("fill=green!12", "đang thu"), "bad": ("fill=red!35", "thu hỏng (va chạm)"),
    "nav": ("fill=orange!12,draw=orange!80!black,dashed", "NAV"), "busy": ("fill=orange!35", "kênh bận, hoãn"),
    "wait": ("fill=white,dotted", "chờ ACK/CTS"), "out": ("fill=white,draw=gray!50", "ngoài tầm, không nghe"),
}
POS = {"A": (200, 150), "B": (200, 450), "C": (700, 300), "D": (1400, 300)}  # như omnetpp.ini (m)
HEAR = [("A", "B"), ("A", "C"), ("B", "C"), ("C", "D")]  # cặp trong tầm giải mã (< 790 m)


DL = 1.4  # độ dài vẽ của một DATA (ACK, CTS, RTS vẽ dài 1): DATA mô phỏng ≈ 312 µs, ngang ACK/CTS ≈ 304 µs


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
                fs = r"\scriptsize" if wcm > 1.1 or len(lab) <= 2 else r"\tiny"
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
FIGS = {
"S01": figure("S01 — Kênh rỗi: DIFS + backoff → DATA → SIFS → ACK", [("A", "B")], [dict(tmax=11, rows=[
    ("A", [(0, 1, "difs", "DIFS"), (1, 3.5, "bo", "backoff 15 khe"), (3.5, 8.5, "data", "DATA → B"), (8.9, 10.3, "rx", "thu ACK")]),
    ("B", [(3.5, 8.5, "rx", "thu DATA"), (8.9, 10.3, "ack", "ACK")]),
    ("C", [(3.5, 8.5, "rx", "nghe DATA của A"), (8.5, 10.3, "nav", "NAV")]),
    ("D", [(3.5, 10.3, *OUT)])],
    marks=[("A", 0, "v", "gói đến"), ("B", 8.7, "v", "SIFS")])],
    note="C nghe được A và B nên đặt NAV theo trường Duration; D ở xa, không biết gì."),
"S02": figure("S02 — Kênh bận: C hoãn đến khi kênh rỗi, rồi DIFS + backoff", [("A", "B"), ("C", "B")], [dict(tmax=19, rows=[
    ("A", [(0, 1, "difs", "DIFS"), (1, 2.5, "bo", "BO 9"), (2.5, 7.5, "data", "DATA → B"), (7.9, 8.9, "rx", "ACK")]),
    ("B", [(2.5, 7.5, "rx", "thu A"), (7.9, 8.9, "ack", "ACK"), (12.4, 17.4, "rx", "thu C"), (17.8, 18.8, "ack", "ACK")]),
    ("C", [(4, 7.5, "busy", "hoãn"), (7.5, 8.9, "nav", "NAV"), (8.9, 9.9, "difs", "DIFS"), (9.9, 12.4, "bo", "BO 20"), (12.4, 17.4, "data", "DATA → B")]),
    ("D", [(2.5, 8.9, *OUT), (12.4, 17.4, "rx", "nghe C"), (17.4, 18.8, "nav", "NAV")])],
    marks=[("C", 4, "v", "gói của C đến")])]),
"S03": figure("S03 — Backoff ngẫu nhiên: số khe nhỏ thắng, bên kia đóng băng phần còn lại", [("A", "B"), ("C", "B")], [dict(tmax=19, rows=[
    ("A", [(0, 1, "difs", "DIFS"), (1, 2.2, "bo", "BO 3"), (2.2, 7.2, "data", "DATA → B"), (7.6, 8.6, "rx", "ACK")]),
    ("B", [(2.2, 7.2, "rx", "thu A"), (7.6, 8.6, "ack", "ACK"), (12.1, 17.1, "rx", "thu C"), (17.5, 18.5, "ack", "ACK")]),
    ("C", [(0, 1, "difs", "DIFS"), (1, 2.2, "bo", "20→17"), (2.2, 7.2, "frz", "còn 17"), (7.2, 8.6, "nav", "NAV"),
           (8.6, 9.6, "difs", "DIFS"), (9.6, 12.1, "bo", "17 khe còn lại"), (12.1, 17.1, "data", "DATA → B")])],
    marks=[("A", 0, "v", "A, C cùng có gói"), ("C", 8.6, "v", "không rút số mới")])]),
"S04": figure("S04 — Trùng khe backoff: va chạm, hết giờ ACK, CW 31 → 63, phát lại", [("A", "B"), ("C", "B")], [dict(tmax=28, rows=[
    ("A", [(0, 1, "difs", "DIFS"), (1, 2.6, "bo", "BO 13"), (2.6, 7.6, "data", "DATA"), (7.6, 9, "wait", "chờ ACK"),
           (9, 11.5, "bo", "BO mới"), (11.5, 17.9, "frz", "đóng băng"), (17.9, 18.9, "difs", "DIFS"),
           (18.9, 21, "bo", "còn lại"), (21, 26, "data", "phát lại")]),
    ("B", [(2.6, 7.6, "bad", "hỏng"), (11.5, 16.5, "rx", "thu C"), (16.9, 17.9, "ack", "ACK"),
           (21, 26, "rx", "thu A"), (26.4, 27.4, "ack", "ACK")]),
    ("C", [(0, 1, "difs", "DIFS"), (1, 2.6, "bo", "BO 13"), (2.6, 7.6, "data", "DATA"), (7.6, 9, "wait", "chờ ACK"),
           (9, 11.5, "bo", "BO mới"), (11.5, 16.5, "data", "phát lại"), (16.9, 17.9, "rx", "ACK")])],
    marks=[("A", 9, "x", "hết giờ ACK, CW=63"), ("C", 9, "x", "hết giờ ACK, CW=63")])]),
"S05": figure("S05 — Nút ẩn: A và D không nghe nhau, cùng gửi cho C → va chạm tại C", [("A", "C"), ("D", "C")], [dict(tmax=25.6, rows=[
    ("A", [(0, 1, "difs", "DIFS"), (1, 2, "bo", "BO"), (2, 7, "data", "DATA"), (7, 8.5, "wait", "chờ ACK"), (8.5, 16.4, "bo", "BO (CW=63), không nghe D"),
           (16.4, 17.4, "frz", "đóng băng"), (17.4, 18.4, "bo", "BO"), (18.4, 23.4, "data", "phát lại")]),
    ("C", [(2, 8, "bad", "hỏng"), (11, 16, "rx", "thu D"), (16.4, 17.4, "ack", "ACK"), (18.4, 23.4, "rx", "thu A"), (23.8, 24.8, "ack", "ACK")]),
    ("D", [(2.4, 3, "difs", ""), (3, 8, "data", "DATA"), (8, 9.5, "wait", "chờ ACK"), (9.5, 11, "bo", "BO"), (11, 16, "data", "phát lại"), (16.4, 17.4, "rx", "ACK")])],
    marks=[("D", 2.4, "v", "thấy kênh rỗi"), ("A", 8.5, "x", "hết giờ ACK, CW=63"), ("D", 9.5, "x", "CW=63")])],
    note="A và D đều nghe C nhưng không nghe nhau: cảm nhận sóng mang không giúp được."),
"S06": figure("S06 — Nút lộ: C nghe B đang phát nên phải hoãn, dù đích của C là D", [("B", "A"), ("C", "D")], [dict(tmax=17, rows=[
    ("A", [(2, 7, "rx", "thu B"), (7.4, 8.4, "ack", "ACK")]),
    ("B", [(0, 1, "difs", "DIFS"), (1, 2, "bo", "BO"), (2, 7, "data", "DATA → A"), (7.4, 8.4, "rx", "ACK")]),
    ("C", [(3, 7, "busy", "hoãn"), (7, 8.4, "nav", "NAV"), (8.4, 9.4, "difs", "DIFS"), (9.4, 10.2, "bo", "BO"), (10.2, 15.2, "data", "DATA → D")]),
    ("D", [(2, 8.4, *OUT), (10.2, 15.2, "rx", "thu C"), (15.6, 16.6, "ack", "ACK")])],
    marks=[("C", 3, "v", "gói của C đến")])],
    note="D nằm ngoài vùng của B, nhưng C vẫn phải chờ B xong. Trong topo này A cũng nghe C nên việc hoãn không hoàn toàn thừa."),
"S07": figure("S07 — RTS/CTS chống nút ẩn: D nghe CTS của C nên đặt NAV, không phát đè", [("A", "C"), ("D", "C")], [dict(tmax=17, rows=[
    ("A", [(0, 1, "difs", "DIFS"), (1, 2, "bo", "BO"), (2, 3, "rts", "RTS"), (3.4, 4.4, "rx", "CTS"), (4.8, 9.8, "data", "DATA → C"), (10.2, 11.2, "rx", "ACK")]),
    ("C", [(2, 3, "rx", "RTS"), (3.4, 4.4, "cts", "CTS"), (4.8, 9.8, "rx", "thu DATA"), (10.2, 11.2, "ack", "ACK"), (13, 14, "rx", "RTS"), (14.4, 15.4, "cts", "CTS")]),
    ("D", [(2, 3, *OUT[:1], ""), (3.4, 4.4, "rx", "CTS"), (4.4, 11.2, "nav", "NAV theo CTS"), (11.2, 12.2, "difs", "DIFS"),
           (12.2, 13, "bo", "BO"), (13, 14, "rts", "RTS"), (14.4, 15.4, "rx", "CTS"), (15.8, 17, "data", "DATA…")])],
    marks=[("D", 3.9, "v", "gói của D đến (đang nghe CTS)")])],
    note="D không nghe RTS của A nhưng nghe CTS của C."),
"S08": figure("S08 — Va chạm RTS: mất ít thời gian hơn va chạm DATA", [("A", "B"), ("C", "B")], [dict(tmax=16, rows=[
    ("A", [(0, 1, "rts", "RTS"), (1, 2.2, "wait", "chờ CTS"), (2.2, 5, "bo", "BO mới (CW=63)"),
           (5.5, 6.5, "rts", "RTS"), (6.9, 7.9, "rx", "CTS"), (8.3, 13.3, "data", "DATA → B"), (13.7, 14.7, "rx", "ACK")]),
    ("B", [(0, 1, "bad", "va chạm"), (5.5, 6.5, "rx", "RTS"), (6.9, 7.9, "cts", "CTS"), (8.3, 13.3, "rx", "thu A"), (13.7, 14.7, "ack", "ACK")]),
    ("C", [(0, 1, "rts", "RTS"), (1, 2.2, "wait", "chờ CTS"), (2.2, 5.5, "bo", "BO mới (CW=63)"),
           (5.5, 6.9, "frz", "đóng băng"), (6.9, 14.7, "nav", "NAV (nghe RTS/CTS)")])],
    marks=[("A", 2.2, "x", "hết giờ CTS"), ("C", 2.2, "x", "hết giờ CTS")])],
    note="Va chạm chỉ phá khung RTS (≈ 207 µs). DATA ở đây ngắn cho dễ xem; với DATA dài vài ms, tránh va chạm DATA tiết kiệm nhiều thời gian."),
"S09": figure("S09 — Mất ACK: A phát lại, B nhận bản trùng và loại bỏ", [("A", "B")], [dict(tmax=18, rows=[
    ("A", [(0, 1, "difs", "DIFS"), (1, 2, "bo", "BO"), (2, 7, "data", "Retry=0"), (7.4, 8.4, "bad", "hỏng"), (8.4, 9, "wait", ""),
           (9, 10, "difs", "DIFS"), (10, 11, "bo", "BO"), (11, 16, "data", "Retry=1"), (16.4, 17.4, "rx", "ACK")]),
    ("B", [(2, 7, "rx", "lên app"), (7.4, 8.4, "ack", "ACK"), (11, 16, "rx", "trùng → bỏ"), (16.4, 17.4, "ack", "ACK")])],
    marks=[("A", 9, "x", "hết giờ ACK, CW=63"), ("B", 7.0, "v", "gói lên app")])]),
"S10": figure("S10 — Gần–xa: B khóa vào tín hiệu tới trước, không bắt lại tín hiệu mạnh tới sau", [("A", "B"), ("C", "B")], [
    dict(sub="(a) A trễ 0,1 µs — tín hiệu mạnh của A tới B trước", tmax=11, rows=[
        ("A", [(0.1, 5.1, "data", "DATA (mạnh tại B)"), (5.5, 6.5, "rx", "ACK")]),
        ("B", [(0.15, 5.15, "rx", "khóa vào A → OK"), (5.55, 6.55, "ack", "ACK → A")]),
        ("C", [(0, 5, "data", "DATA (yếu tại B)"), (5, 6.5, "wait", "chờ ACK")])],
        marks=[("C", 6.5, "x", "hết giờ ACK → phát lại sau")]),
    dict(sub="(b) A trễ 1,2 µs — tín hiệu yếu của C tới B trước", tmax=11, rows=[
        ("A", [(0.4, 5.4, "data", "DATA (mạnh tại B)"), (5.4, 6.9, "wait", "chờ ACK")]),
        ("B", [(0, 5, "bad", "khóa vào C → hỏng")]),
        ("C", [(0, 5, "data", "DATA (yếu tại B)"), (5, 6.5, "wait", "chờ ACK")])],
        marks=[("A", 6.9, "x", "hết giờ ACK"), ("C", 6.5, "x", "hết giờ ACK")])],
    note="Riêng S10: A 40 mW, C 10 mW → tại B, A mạnh hơn C 10,8 dB."),
"S11": figure("S11 — Trễ lan truyền τ: C chỉ cảm nhận A sau τ ≈ 1,74 µs", [("A", "B"), ("C", "B")], [
    dict(sub="(a) δ = 1 µs < τ — sóng của A chưa tới C, C thấy kênh rỗi → va chạm tại B", tmax=11, rows=[
        ("A", [(0, 5, "data", "DATA → B"), (5, 6.5, "wait", "chờ ACK")]),
        ("B", [(0.3, 5.5, "bad", "chồng lấn → hỏng")]),
        ("C", [(0.3, 5.3, "data", "DATA → B"), (5.3, 6.8, "wait", "chờ ACK")])],
        marks=[("C", 0.8, "v", "sóng A tới C (τ)"), ("A", 6.5, "x", "hết giờ ACK")]),
    dict(sub="(b) δ = 10 µs > τ — C đã cảm nhận A, hoãn phát", tmax=11, rows=[
        ("A", [(0, 5, "data", "DATA → B"), (5.4, 6.4, "rx", "ACK")]),
        ("B", [(0.3, 5.3, "rx", "thu DATA của A"), (5.7, 6.7, "ack", "ACK"), (7.9, 11, "rx", "thu DATA của C")]),
        ("C", [(1.5, 6.7, "busy", "kênh bận → hoãn"), (6.7, 7.9, "difs", "DIFS"), (7.9, 11, "data", "DATA → B")])],
        marks=[("C", 1.5, "v", "gói của C đến (sóng A đã tới)")])]),
"S12": figure("S12 — Tải nặng: A, B tranh chấp có trật tự, D (ẩn) phát đè gây va chạm tại C", [("A", "C"), ("B", "C"), ("D", "C")], [dict(tmax=17, rows=[
    ("A", [(0, 1, "difs", "DIFS"), (1, 2, "bo", "BO"), (2, 7, "data", "DATA → C"), (7, 8, "wait", ""), (8, 9.6, "bo", "BO"), (9.6, 14.6, "frz", "đóng băng (nghe B)")]),
    ("B", [(3, 7, "busy", "nghe A → hoãn"), (7, 8, "nav", ""), (8, 9.6, "bo", "BO"), (9.6, 14.6, "data", "DATA → C")]),
    ("C", [(2, 4, "rx", "thu A"), (4, 7, "bad", "A+D → hỏng"), (9.6, 11, "rx", "thu B"), (11, 14.6, "bad", "B + D → hỏng")]),
    ("D", [(3, 4, "bo", ""), (4, 9, "data", "DATA → C"), (9, 10.5, "wait", ""), (10.5, 11, "bo", ""), (11, 16, "data", "DATA phát lại")])],
    marks=[("A", 8, "x", "hết giờ ACK, CW 31→63"), ("D", 10.5, "x", "CW=63")])],
    note="A và B nghe nhau nên luân phiên; D không nghe A, B nên vẫn phát đè (nút ẩn khi tải nặng)."),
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
