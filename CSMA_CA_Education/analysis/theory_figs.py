"""Giản đồ lý thuyết CSMA/CA cho 12 kịch bản, vẽ mới bằng TikZ (không lấy hình từ tài liệu nào).
Trình tự trong từng giản đồ lấy theo log mô phỏng đã chạy (docs/ScenarioXX.md mục 6), trục thời gian
là sơ đồ, không theo tỉ lệ. Chạy tại thư mục project:  python analysis/theory_figs.py
-> docs/img/SXX_theory.png (cần xelatex + PyMuPDF)."""
import os, subprocess, pymupdf as fitz

W, X0 = 16.0, 1.3  # bề rộng hình (cm), lề trái cho tên nút
STY = {  # kiểu khối -> (style TikZ, chú thích)
    "difs": ("fill=gray!25", "DIFS"), "bo": ("fill=yellow!55", "backoff"), "frz": ("fill=yellow!15,dashed", "đóng băng backoff"),
    "data": ("fill=blue!30", "phát DATA"), "rts": ("fill=cyan!35", "phát RTS"), "cts": ("fill=teal!35", "phát CTS"),
    "ack": ("fill=green!50", "phát ACK"), "rx": ("fill=green!12", "đang thu"), "bad": ("fill=red!35", "thu hỏng (va chạm)"),
    "nav": ("fill=orange!12,draw=orange!80!black,dashed", "NAV"), "busy": ("fill=orange!35", "kênh bận, hoãn"),
    "wait": ("fill=white,dotted", "chờ ACK/CTS"),
}


def topo(L, y, nodes, ranges=(), links=()):
    """Trục vị trí 0..1400 m, các nút, mũi tên luồng gửi và thanh vùng cảm nhận sóng mang."""
    px = lambda m: X0 + m / 1400 * (W - X0 - 0.3)
    L.append(rf"\draw[gray] ({px(0)},{y}) -- ({px(1400)},{y});")
    for m in range(0, 1401, 200):
        L.append(rf"\draw[gray] ({px(m)},{y}) -- ++(0,-0.08) node[below,font=\tiny,gray] {{{m} m}};")
    pos = dict(nodes)
    for n, m in nodes:
        L.append(rf"\fill ({px(m)},{y}) circle (0.09) node[above=2pt,font=\bfseries\small] {{{n}}};")
    for a, b in links:
        bend = "left" if pos[a] < pos[b] else "right"
        L.append(rf"\draw[-stealth,thick,blue!70!black] ({px(pos[a])},{y+0.5}) to[bend {bend}=25] ({px(pos[b])},{y+0.5});")
    yy = y - 0.6
    for n, r, txt in ranges:
        a, b = max(0, pos[n] - r), min(1400, pos[n] + r)
        L.append(rf"\draw[|-|,orange!80!black,thick] ({px(a)},{yy}) -- ({px(b)},{yy}) node[midway,below,font=\scriptsize] {{{txt}}};")
        yy -= 0.65
    return yy - 0.75


def panel(L, y, rows, tmax, marks=(), sub=None):
    """rows: [(nút, [(t0, t1, kiểu, nhãn), ...])]; marks: [(nút, t, 'x'|'v', chữ)]. Trả về y kế tiếp và các kiểu đã dùng."""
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


def figure(title, nodes, ranges, links, panels):
    L = [r"\begin{tikzpicture}"]
    L.append(rf"\node[anchor=west,font=\bfseries\large] at (0,1.75) {{{title}}};")
    y = topo(L, 0, nodes, ranges, links)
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


CS = "vùng cảm nhận sóng mang của {} (≈1115 m)"
P4 = [("A", 100), ("B", 400), ("C", 700), ("D", 1000)]
FIGS = {
"S01": figure("S01 — Kênh rỗi: DIFS + backoff → DATA → SIFS → ACK", P4, [], [("A", "B")], [dict(tmax=11, rows=[
    ("A", [(0, 1, "difs", "DIFS"), (1, 3.5, "bo", "backoff 15 khe"), (3.5, 8.5, "data", "DATA → B"), (8.5, 10.3, "rx", "thu ACK")]),
    ("B", [(3.5, 8.5, "rx", "thu DATA"), (8.9, 10.3, "ack", "ACK")]),
    ("C", [(3.5, 8.5, "rx", "nghe DATA của A"), (8.5, 10.3, "nav", "NAV")]),
    ("D", [(3.5, 8.5, "busy", "cảm nhận kênh bận"), (8.9, 10.3, "rx", "thu ACK")])],
    marks=[("A", 0, "v", "gói đến"), ("B", 8.7, "v", "SIFS")])]),
"S02": figure("S02 — Kênh bận: C hoãn đến khi kênh rỗi, rồi DIFS + backoff", P4, [], [("A", "B"), ("C", "B")], [dict(tmax=19, rows=[
    ("A", [(0, 1, "difs", "DIFS"), (1, 2.5, "bo", "BO 9"), (2.5, 7.5, "data", "DATA → B"), (7.9, 8.9, "rx", "ACK")]),
    ("B", [(2.5, 7.5, "rx", "thu DATA của A"), (7.9, 8.9, "ack", "ACK"), (12.4, 17.4, "rx", "thu DATA của C"), (17.8, 18.8, "ack", "ACK")]),
    ("C", [(4, 7.5, "busy", "kênh bận → hoãn"), (7.5, 8.9, "nav", "NAV"), (8.9, 9.9, "difs", "DIFS"), (9.9, 12.4, "bo", "BO 20"), (12.4, 17.4, "data", "DATA → B")])],
    marks=[("C", 4, "v", "gói của C đến")])]),
"S03": figure("S03 — Backoff ngẫu nhiên: số khe nhỏ thắng, bên kia đóng băng phần còn lại", P4, [], [("A", "B"), ("C", "B")], [dict(tmax=19, rows=[
    ("A", [(0, 1, "difs", "DIFS"), (1, 2.2, "bo", "BO 3"), (2.2, 7.2, "data", "DATA → B"), (7.6, 8.6, "rx", "ACK")]),
    ("B", [(2.2, 7.2, "rx", "thu DATA của A"), (7.6, 8.6, "ack", "ACK"), (12.1, 17.1, "rx", "thu DATA của C"), (17.5, 18.5, "ack", "ACK")]),
    ("C", [(0, 1, "difs", "DIFS"), (1, 2.2, "bo", "20→17"), (2.2, 7.2, "frz", "đóng băng, còn 17 khe"), (7.2, 8.6, "nav", "NAV"),
           (8.6, 9.6, "difs", "DIFS"), (9.6, 12.1, "bo", "17 khe còn lại"), (12.1, 17.1, "data", "DATA → B")])],
    marks=[("A", 0, "v", "A, C cùng có gói"), ("C", 8.6, "v", "không rút số mới")])]),
"S04": figure("S04 — Trùng khe backoff: va chạm, hết giờ ACK, CW 31 → 63, phát lại", P4, [], [("A", "B"), ("C", "B")], [dict(tmax=28, rows=[
    ("A", [(0, 1, "difs", "DIFS"), (1, 2.6, "bo", "BO 13"), (2.6, 7.6, "data", "DATA"), (7.6, 9, "wait", "chờ ACK"),
           (9, 10, "difs", ""), (10, 11.5, "bo", "12/52"), (11.5, 17.9, "frz", "đóng băng, còn 40"), (17.9, 18.9, "difs", "DIFS"),
           (18.9, 21, "bo", "40"), (21, 26, "data", "DATA phát lại")]),
    ("B", [(2.6, 7.6, "bad", "va chạm → hỏng"), (11.5, 16.5, "rx", "thu DATA của C"), (16.9, 17.9, "ack", "ACK"),
           (21, 26, "rx", "thu DATA của A"), (26.4, 27.4, "ack", "ACK")]),
    ("C", [(0, 1, "difs", "DIFS"), (1, 2.6, "bo", "BO 13"), (2.6, 7.6, "data", "DATA"), (7.6, 9, "wait", "chờ ACK"),
           (9, 10, "difs", ""), (10, 11.5, "bo", "12/12"), (11.5, 16.5, "data", "DATA phát lại"), (16.9, 17.9, "rx", "ACK")])],
    marks=[("A", 9, "x", "hết giờ ACK, CW=63"), ("C", 9, "x", "hết giờ ACK, CW=63")])]),
"S05": figure("S05 — Nút ẩn: A và C không nghe nhau, va chạm tại B", [("A", 100), ("B", 700), ("C", 1300)],
    [("A", 1115, CS.format("A") + " — không tới C"), ("C", 1115, CS.format("C") + " — không tới A")], [("A", "B"), ("C", "B")], [dict(tmax=12, rows=[
    ("A", [(0, 1, "difs", "DIFS"), (1, 2, "bo", "BO"), (2, 7, "data", "DATA → B"), (7, 8.5, "wait", "chờ ACK")]),
    ("B", [(2, 3.4, "rx", "thu A"), (3.4, 9.4, "bad", "DATA A + DATA C chồng lấn → hỏng, không ACK")]),
    ("C", [(2.4, 3.4, "difs", "DIFS"), (3.4, 8.4, "data", "DATA → B"), (8.4, 9.9, "wait", "chờ ACK")])],
    marks=[("C", 2.4, "v", "C thấy kênh RỖI (không nghe A)"), ("A", 8.5, "x", "hết giờ ACK"), ("C", 9.9, "x", "hết giờ ACK")])]),
"S06": figure("S06 — Nút lộ: C nghe B nên hoãn, dù phát cho D không gây hại", [("A", 100), ("B", 300), ("C", 1100), ("D", 1300)],
    [("B", 1115, CS.format("B") + " — phủ tới C")], [("B", "A"), ("C", "D")], [
    dict(sub="(a) cs=on — DCF chuẩn: C hoãn, hai luồng phát luân phiên", tmax=17, rows=[
        ("A", [(2, 7, "rx", "thu DATA của B"), (7.4, 8.4, "ack", "ACK")]),
        ("B", [(0, 1, "difs", "DIFS"), (1, 2, "bo", "BO"), (2, 7, "data", "DATA → A"), (7.4, 8.4, "rx", "ACK")]),
        ("C", [(3, 8.4, "busy", "nghe B → hoãn (bị lộ)"), (8.4, 9.4, "difs", "DIFS"), (9.4, 10.2, "bo", "BO"), (10.2, 15.2, "data", "DATA → D")]),
        ("D", [(10.2, 15.2, "rx", "thu DATA của C"), (15.6, 16.6, "ack", "ACK")])],
        marks=[("C", 3, "v", "gói của C đến")]),
    dict(sub="(b) cs=off — đối chứng: C bỏ qua B, hai luồng phát song song, A và D vẫn thu tốt", tmax=17, rows=[
        ("A", [(2, 7, "rx", "thu DATA của B"), (7.4, 8.4, "ack", "ACK")]),
        ("B", [(0, 1, "difs", "DIFS"), (1, 2, "bo", "BO"), (2, 7, "data", "DATA → A")]),
        ("C", [(3, 3.6, "difs", ""), (3.6, 8.6, "data", "DATA → D")]),
        ("D", [(3.6, 8.6, "rx", "thu DATA của C"), (9, 10, "ack", "ACK")])])]),
"S07": figure("S07 — RTS/CTS chống nút ẩn: C nghe CTS của B nên đặt NAV", [("A", 100), ("B", 700), ("C", 1300)],
    [("A", 1115, CS.format("A") + " — không tới C")], [("A", "B")], [dict(tmax=17, rows=[
    ("A", [(0, 1, "difs", "DIFS"), (1, 2, "bo", "BO"), (2, 3, "rts", "RTS"), (3.4, 4.4, "rx", "CTS"), (4.8, 9.8, "data", "DATA → B"), (10.2, 11.2, "rx", "ACK")]),
    ("B", [(2, 3, "rx", "RTS"), (3.4, 4.4, "cts", "CTS"), (4.8, 9.8, "rx", "thu DATA"), (10.2, 11.2, "ack", "ACK")]),
    ("C", [(3.4, 4.4, "rx", "nghe CTS"), (4.4, 11.2, "nav", "NAV từ Duration của CTS → im lặng"), (11.2, 12.2, "difs", "DIFS"),
           (12.2, 13, "bo", "BO"), (13, 14, "rts", "RTS"), (14.4, 15.4, "rx", "CTS"), (15.8, 17, "data", "DATA…")])],
    marks=[("C", 3.8, "v", "gói của C đến")])]),
"S08": figure("S08 — Va chạm RTS: mất ít thời gian hơn va chạm DATA", P4, [], [("A", "B"), ("C", "B")], [dict(tmax=16, rows=[
    ("A", [(0, 1, "rts", "RTS"), (1, 2.2, "wait", "chờ CTS"), (2.2, 4, "nav", "NAV tự đặt"), (4, 5, "difs", "DIFS"), (5, 5.5, "bo", "3"),
           (5.5, 6.5, "rts", "RTS"), (6.9, 7.9, "rx", "CTS"), (8.3, 13.3, "data", "DATA → B"), (13.7, 14.7, "rx", "ACK")]),
    ("B", [(0, 1, "bad", "va chạm"), (5.5, 6.5, "rx", "RTS"), (6.9, 7.9, "cts", "CTS"), (8.3, 13.3, "rx", "thu DATA của A"), (13.7, 14.7, "ack", "ACK")]),
    ("C", [(0, 1, "rts", "RTS"), (1, 2.2, "wait", "chờ CTS"), (2.2, 4, "nav", "NAV tự đặt"), (4, 5, "difs", "DIFS"), (5, 5.5, "bo", "59…"),
           (5.5, 6.9, "frz", "đóng băng"), (6.9, 14.7, "nav", "NAV (nghe RTS/CTS) → sau đó C mới phát RTS")])],
    marks=[("A", 2.2, "x", "hết giờ CTS, CW=63"), ("C", 2.2, "x", "hết giờ CTS, CW=63")])]),
"S09": figure("S09 — Mất ACK: A phát lại, B nhận bản trùng và loại bỏ", P4[:2], [], [("A", "B")], [dict(tmax=18, rows=[
    ("A", [(0, 1, "difs", "DIFS"), (1, 2, "bo", "BO"), (2, 7, "data", "DATA (Retry=0)"), (7.4, 8.4, "bad", "hỏng"), (8.4, 9, "wait", ""),
           (9, 10, "difs", "DIFS"), (10, 11, "bo", "BO"), (11, 16, "data", "DATA (Retry=1, cùng SeqNo)"), (16.4, 17.4, "rx", "ACK")]),
    ("B", [(2, 7, "rx", "thu DATA → giao lên app"), (7.4, 8.4, "ack", "ACK"), (11, 16, "rx", "thu bản trùng → loại bỏ"), (16.4, 17.4, "ack", "ACK")])],
    marks=[("A", 9, "x", "hết giờ ACK, CW=63"), ("B", 7.0, "v", "gói lên app")])]),
"S10": figure("S10 — Gần–xa: B khóa vào tín hiệu tới trước, không bắt lại tín hiệu mạnh tới sau",
    [("A", 100), ("B", 800), ("C", 850)], [], [("A", "B"), ("C", "B")], [
    dict(sub="(a) offset 0,1 µs — tín hiệu mạnh của C tới B trước", tmax=11, rows=[
        ("A", [(0, 5, "data", "DATA (yếu tại B)"), (5, 6.5, "wait", "chờ ACK")]),
        ("B", [(0.15, 5.15, "rx", "khóa vào C, A chỉ là nhiễu → C thành công"), (5.55, 6.55, "ack", "ACK → C")]),
        ("C", [(0.15, 5.15, "data", "DATA (mạnh tại B)"), (5.55, 6.55, "rx", "ACK")])],
        marks=[("A", 6.5, "x", "hết giờ ACK → phát lại sau")]),
    dict(sub="(b) offset 2,4 µs — tín hiệu yếu của A tới B trước", tmax=11, rows=[
        ("A", [(0, 5, "data", "DATA (yếu tại B)"), (5, 6.5, "wait", "chờ ACK")]),
        ("B", [(0, 5, "bad", "khóa vào A, C là nhiễu mạnh → A hỏng, C bị bỏ qua")]),
        ("C", [(0.4, 5.4, "data", "DATA (mạnh tại B)"), (5.4, 6.9, "wait", "chờ ACK")])],
        marks=[("A", 6.5, "x", "hết giờ ACK"), ("C", 6.9, "x", "hết giờ ACK")])]),
"S11": figure("S11 — Trễ lan truyền τ: C chỉ cảm nhận A sau τ ≈ 3,34 µs", [("A", 100), ("B", 600), ("C", 1100)],
    [], [("A", "B"), ("C", "B")], [
    dict(sub="(a) δ = 1 µs < τ — sóng của A chưa tới C, C thấy kênh rỗi → va chạm tại B", tmax=11, rows=[
        ("A", [(0, 5, "data", "DATA → B"), (5, 6.5, "wait", "chờ ACK")]),
        ("B", [(0.5, 5.8, "bad", "hai DATA chồng lấn → hỏng")]),
        ("C", [(0.3, 5.3, "data", "DATA → B"), (5.3, 6.8, "wait", "chờ ACK")])],
        marks=[("C", 1.0, "v", "sóng A tới C (τ)"), ("A", 6.5, "x", "hết giờ ACK")]),
    dict(sub="(b) δ = 10 µs > τ — C đã cảm nhận A, hoãn phát", tmax=11, rows=[
        ("A", [(0, 5, "data", "DATA → B"), (5.4, 6.4, "rx", "ACK")]),
        ("B", [(0.5, 5.5, "rx", "thu DATA của A"), (5.9, 6.9, "ack", "ACK"), (7.9, 11, "rx", "thu DATA của C")]),
        ("C", [(1.0, 6.9, "busy", "kênh bận → hoãn"), (6.9, 7.9, "difs", "DIFS"), (7.9, 11, "data", "DATA → B")])],
        marks=[("C", 1.0, "v", "sóng A tới"), ("C", 2.5, "v", "gói của C đến")])]),
"S12": figure("S12 — Bão hòa: nhiều trạm tranh chấp, đóng băng, va chạm khi trùng khe, CW tăng gấp đôi",
    [("A", 100), ("B", 400), ("C", 700), ("D", 1000)], [], [("A", "B"), ("C", "B"), ("D", "B")], [dict(tmax=17, rows=[
    ("A", [(0, 1, "difs", "DIFS"), (1, 2, "bo", "BO 5"), (2, 7, "data", "DATA"), (7, 8, "wait", ""), (8, 9, "difs", "DIFS"), (9, 9.6, "bo", ""), (9.6, 15.9, "frz", "đóng băng (CW=63)")]),
    ("B", [(2, 7, "bad", "A và D trùng khe → hỏng"), (9.6, 14.6, "rx", "thu DATA của C"), (15, 16, "ack", "ACK")]),
    ("C", [(0, 1, "difs", "DIFS"), (1, 2, "bo", "8→3"), (2, 7, "frz", "đóng băng, còn 3"), (7, 8, "busy", ""), (8, 9, "difs", "DIFS"), (9, 9.6, "bo", "3"),
           (9.6, 14.6, "data", "DATA"), (15, 16, "rx", "ACK")]),
    ("D", [(0, 1, "difs", "DIFS"), (1, 2, "bo", "BO 5"), (2, 7, "data", "DATA"), (7, 8, "wait", ""), (8, 9, "difs", "DIFS"), (9, 9.6, "bo", ""), (9.6, 15.9, "frz", "đóng băng (CW=63)")])],
    marks=[("A", 8, "x", "hết giờ ACK, CW 31→63"), ("D", 8, "x", "hết giờ ACK, CW 31→63")])]),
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
