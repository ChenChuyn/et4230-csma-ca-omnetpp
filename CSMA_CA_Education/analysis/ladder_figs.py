"""Giản đồ cột dọc nguồn–đích cho 12 kịch bản, vẽ mới bằng TikZ (không lấy hình từ tài liệu nào).
Mỗi nút một cột dọc, thời gian chạy từ trên xuống. Mỗi khung (RTS/CTS/DATA/ACK) là một dải xiên từ cột phát sang
cột nhận; độ xiên tượng trưng cho trễ lan truyền. DIFS, SIFS, backoff, NAV... là ô nhỏ bám ngoài cột.
Trình tự như giản đồ ngang (theory_figs.py), lấy theo log mô phỏng (results/timelines/*.txt); thời gian là sơ đồ.
Chạy tại thư mục project:  python analysis/ladder_figs.py  -> docs/img/SXX_ladder.png"""
import os, subprocess, pymupdf as fitz
from theory_figs import STY, warp

K = 0.45   # cm cho mỗi đơn vị thời gian sơ đồ
SL = 0.8   # độ xiên mặc định (đơn vị thời gian)
BOX = dict(STY, difs=("fill=gray!15", "DIFS"), sifs=("fill=white", "SIFS"))
BAND = {"rts": ("orange!85", "RTS"), "cts": ("violet!70", "CTS"), "data": ("blue!65", "DATA"), "ack": ("green!55!black", "ACK")}


def ladder(L, x0, cols, events, tmax, sub=None, roles=None):
    """events: ("tx", nguồn, [đích], t0, t1, kiểu, {đích hỏng}, xiên) | ("blk", nút, t0, t1, kiểu, nhãn) | ("mark", nút, t, chữ, đỏ?)"""
    gap = 6.0 if len(cols) == 2 else 4.2
    X = {n: x0 + i * gap for i, n in enumerate(cols)}
    y = lambda t: -t * K
    used, top = set(), []  # top: chữ trong dải và dấu ×, vẽ sau cùng
    if sub:
        L.append(rf"\node[anchor=west,font=\small\itshape] at ({x0-1.6},1.45) {{{sub}}};")
    for n, x in X.items():
        L.append(rf"\node[font=\bfseries\large] at ({x},0.75) {{{n}}};")
        if roles and n in roles:
            L.append(rf"\node[font=\scriptsize,gray] at ({x},0.35) {{{roles[n]}}};")
        L.append(rf"\draw[black,thick] ({x},0.15) -- ({x},{y(tmax)});")
    for e in sorted(events, key=lambda e: e[0] == "blk"):  # dải khung trước, ô ghi chú và chữ đè lên trên
        if e[0] == "tx":
            _, s, dsts, t0, t1, k, bad, sl = e
            used.add(k)
            col, name = BAND[k]
            for dn in dsts:
                fail = dn in bad
                fill = "red!50" if fail else col
                xs, xd = X[s], X[dn]
                L.append(rf"\filldraw[fill={fill},draw=black!55] ({xs},{y(t0):.2f}) -- ({xd},{y(t0+sl):.2f}) -- "
                         rf"({xd},{y(t1+sl):.2f}) -- ({xs},{y(t1):.2f}) -- cycle;")
                top.append(rf"\node[font=\scriptsize\bfseries,text=white] at ({xs + (0.75 if abs(xd - xs) > 1.5 * gap else 0.5) * (xd - xs):.2f},{y((t0+t1+sl)/2):.2f}) {{{name}}};")
                if fail:
                    top.append(rf"\node[red!80!black,font=\bfseries\Large] at ({xd+(-0.35 if xd > xs else 0.35):.2f},{y((t0+t1)/2+sl):.2f}) {{$\times$}};")
        elif e[0] == "blk":
            _, n, t0, t1, k, lab = e
            used.add(k)
            d = -1 if n == cols[0] else 1  # cột đầu: ô bên trái; cột khác: ô bên phải
            a, b = X[n], X[n] + d * 1.4
            L.append(rf"\draw[{BOX[k][0]}] ({min(a, b):.2f},{y(t0):.2f}) rectangle ({max(a, b):.2f},{y(t1):.2f});")
            if lab:
                fs = r"\tiny" if (t1 - t0) * K < 0.5 or len(lab) > 10 else r"\scriptsize"
                L.append(rf"\node[font={fs},align=center,text width=1.3cm] at ({(a+b)/2:.2f},{y((t0+t1)/2):.2f}) {{{lab}}};")
        else:
            _, n, t, txt, red = e
            right = n != cols[0]
            L.append(rf"\node[anchor={'west' if right else 'east'},font=\scriptsize,{'red!75!black' if red else 'black'},inner sep=1pt,align=left]"
                     rf" at ({X[n] + (1.5 if right else -1.5):.2f},{y(t):.2f}) {{{txt}}};")
    L.extend(top)
    return X[cols[-1]] + 3.0, used


def warped(p):
    """Co trục thời gian để mỗi DATA dài ngang RTS/CTS/ACK như trong mô phỏng (xem theory_figs.warp)."""
    w = warp([(e[3], e[4]) for e in p["events"] if e[0] == "tx" and e[5] == "data"])
    ev = [e[:3] + (w(e[3]), w(e[4])) + e[5:] if e[0] == "tx" else
          e[:2] + (w(e[2]), w(e[3])) + e[4:] if e[0] == "blk" else e[:2] + (w(e[2]),) + e[3:] for e in p["events"]]
    return dict(p, events=ev, tmax=w(p["tmax"]))


def fig(title, panels):
    panels = [warped(p) for p in panels]
    L = [r"\begin{tikzpicture}"]
    used, x = set(), 0
    for p in panels:
        nx, u = ladder(L, x + 1.6, **p); used |= u; x = nx + 2.4
    L.insert(1, rf"\node[anchor=west,font=\bfseries\large] at (-0.2,2.2) {{{title}}};")
    yy = -max(p["tmax"] for p in panels) * K - 0.9
    keys = [k for k in BOX if k in used and k not in BAND]
    for i, k in enumerate(keys):
        cx, cy = (i % 5) * 3.0, yy - (i // 5) * 0.5
        L.append(rf"\draw[{BOX[k][0]}] ({cx},{cy-0.13}) rectangle ({cx+0.45},{cy+0.13});")
        L.append(rf"\node[anchor=west,font=\scriptsize] at ({cx+0.5},{cy}) {{{BOX[k][1]}}};")
    L.append(rf"\node[anchor=west,font=\scriptsize] at (0,{yy - 0.5 * ((len(keys) - 1) // 5 + 1)}) "
             r"{dải xiên = một khung truyền (độ xiên tượng trưng trễ lan truyền); dải đỏ có $\times$ = thu hỏng; thời gian là sơ đồ, không theo tỉ lệ};")
    L.append(r"\end{tikzpicture}")
    s = "\n".join(L)
    for a, b in (("≈", r"$\approx$"), ("τ", r"$\tau$"), ("δ", r"$\delta$"), ("µ", r"$\mu$"), ("#", r"\#")):
        s = s.replace(a, b)
    return s


def B(n, t0, t1, k, lab=None): return ("blk", n, t0, t1, k, BOX[k][1] if lab is None else lab)
def T(s, d, t0, t1, k, bad=(), sl=SL): return ("tx", s, d, t0, t1, k, set(bad), sl)
def M(n, t, txt, red=False): return ("mark", n, t, txt.replace("\n", r"\\"), red)


SRC_DST = {"A": "nguồn", "B": "đích"}
LAD = {
"S01": fig("S01 — Kênh rỗi", [dict(cols=["A", "B"], roles=SRC_DST, tmax=10, events=[
    B("A", 0, 1, "difs"), B("A", 1, 2.5, "bo", "backoff 15 khe"), T("A", ["B"], 2.5, 6.5, "data"),
    B("B", 7.3, 7.8, "sifs"), T("B", ["A"], 7.8, 8.8, "ack")])]),
"S02": fig("S02 — Kênh bận: C hoãn, rồi DIFS + backoff", [dict(cols=["A", "B", "C"], tmax=19.5, events=[
    B("A", 0, 1, "difs"), B("A", 1, 2, "bo", "BO 9"), T("A", ["B"], 2, 6, "data"),
    M("C", 2.9, "gói của C đến"), B("C", 3.2, 6.8, "busy", "nghe A → hoãn"),
    B("B", 6.8, 7.3, "sifs"), T("B", ["A"], 7.3, 8.3, "ack"), B("C", 6.8, 9.1, "nav", "NAV"),
    B("C", 9.1, 10.1, "difs"), B("C", 10.1, 12.1, "bo", "BO 20"), T("C", ["B"], 12.1, 16.1, "data"),
    B("B", 16.9, 17.4, "sifs"), T("B", ["C"], 17.4, 18.4, "ack")])]),
"S03": fig("S03 — Backoff ngẫu nhiên và đóng băng", [dict(cols=["A", "B", "C"], tmax=19, events=[
    B("A", 0, 1, "difs"), B("A", 1, 1.6, "bo", "BO 3"), T("A", ["B"], 1.6, 5.6, "data"),
    B("C", 0, 1, "difs"), B("C", 1, 1.6, "bo", "20→17"), B("C", 1.6, 6.4, "frz", "đóng băng, còn 17 khe"),
    B("B", 6.4, 6.9, "sifs"), T("B", ["A"], 6.9, 7.9, "ack"), B("C", 6.4, 8.7, "nav", "NAV"),
    B("C", 8.7, 9.7, "difs"), B("C", 9.7, 11.7, "bo", "17 khe còn lại"), T("C", ["B"], 11.7, 15.7, "data"),
    B("B", 16.5, 17, "sifs"), T("B", ["C"], 17, 18, "ack")])]),
"S04": fig("S04 — Va chạm, CW 31 → 63, phát lại", [dict(cols=["A", "B", "C"], tmax=26, events=[
    B("A", 0, 2, "bo", "DIFS + BO 13"), B("C", 0, 2, "bo", "DIFS + BO 13"),
    T("A", ["B"], 2, 6, "data", ["B"]), T("C", ["B"], 2, 6, "data", ["B"]),
    B("A", 6, 8.5, "wait", "chờ ACK"), B("C", 6, 8.5, "wait", "chờ ACK"),
    M("A", 8.8, "hết giờ ACK\nCW = 63", True), M("C", 8.8, "hết giờ ACK, CW = 63", True),
    B("A", 9.4, 10, "bo", ""), B("C", 9.4, 10, "bo", ""), T("C", ["B"], 10, 14, "data"),
    B("A", 10, 17.1, "frz", "đóng băng"), B("B", 14.8, 15.3, "sifs"), T("B", ["C"], 15.3, 16.3, "ack"),
    B("A", 17.1, 18.5, "bo", "DIFS + phần còn lại"), T("A", ["B"], 18.5, 22.5, "data"),
    B("B", 23.3, 23.8, "sifs"), T("B", ["A"], 23.8, 24.8, "ack")])]),
"S05": fig("S05 — Nút ẩn: A và D cùng gửi C", [dict(cols=["A", "C", "D"], tmax=26.6, events=[
    B("A", 0, 2, "bo", "DIFS + BO"), T("A", ["C"], 2, 6, "data", ["C"]),
    M("D", 2.0, "không nghe A\n→ thấy kênh rỗi"), B("D", 2.6, 3.4, "difs"), T("D", ["C"], 3.4, 7.4, "data", ["C"]),
    B("A", 6, 8.5, "wait", "chờ ACK"), M("A", 8.9, "CW = 63", True), B("D", 7.4, 9.9, "wait", "chờ ACK"), M("D", 10.3, "CW = 63", True),
    B("A", 9.2, 17.5, "bo", "BO, không nghe D"), B("D", 10.6, 11.4, "bo", ""), T("D", ["C"], 11.4, 15.4, "data"),
    B("C", 16.2, 16.7, "sifs"), T("C", ["A", "D"], 16.7, 17.7, "ack"), B("A", 17.5, 18.5, "frz", "đóng băng"),
    B("A", 18.5, 19.5, "bo", ""), T("A", ["C"], 19.5, 23.5, "data"), B("C", 24.3, 24.8, "sifs"), T("C", ["A"], 24.8, 25.8, "ack")])]),
"S06": fig("S06 — Nút lộ: C nghe B nên phải chờ", [dict(cols=["A", "B", "C", "D"], tmax=18, events=[
    B("B", 0, 2, "bo", "DIFS + BO"), T("B", ["A"], 2, 6, "data"), M("C", 2.9, "gói của C đến"),
    B("C", 3.2, 6.8, "busy", "nghe B → hoãn"), M("D", 4.5, "không nghe B"),
    B("A", 6.8, 7.3, "sifs"), T("A", ["B"], 7.3, 8.3, "ack"), B("C", 6.8, 9.1, "nav", "NAV"),
    B("C", 9.1, 10.5, "bo", "DIFS + BO"), T("C", ["D"], 10.5, 14.5, "data"),
    B("D", 15.3, 15.8, "sifs"), T("D", ["C"], 15.8, 16.8, "ack")])]),
"S07": fig("S07 — RTS/CTS: D nghe CTS của C nên đặt NAV", [dict(cols=["A", "C", "D"], tmax=19.5, events=[
    B("A", 0, 2, "bo", "DIFS + BO"), T("A", ["C"], 2, 3, "rts"), B("C", 3.8, 4.3, "sifs"),
    T("C", ["A", "D"], 4.3, 5.3, "cts"), M("D", 3.6, "không nghe RTS"), M("D", 4.6, "gói của D đến"),
    B("A", 6.1, 6.6, "sifs"), T("A", ["C"], 6.6, 10.6, "data"), B("D", 6.1, 13.7, "nav", "NAV theo Duration của CTS"),
    B("C", 11.4, 11.9, "sifs"), T("C", ["A", "D"], 11.9, 12.9, "ack"),
    B("D", 13.7, 15.2, "bo", "DIFS + BO"), T("D", ["C"], 15.2, 16.2, "rts"), B("C", 17, 17.5, "sifs"), T("C", ["D"], 17.5, 18.5, "cts")])]),
"S08": fig("S08 — Va chạm RTS (khung ngắn)", [dict(cols=["A", "B", "C"], tmax=17.2, events=[
    T("A", ["B"], 0, 1, "rts", ["B"]), T("C", ["B"], 0, 1, "rts", ["B"]),
    B("A", 1, 2.5, "wait", "chờ CTS"), B("C", 1, 2.5, "wait", "chờ CTS"),
    M("A", 2.8, "hết giờ CTS\nCW = 63", True), M("C", 2.8, "hết giờ CTS, CW = 63", True),
    B("A", 3.4, 5, "bo", "BO mới"), T("A", ["B"], 5, 6, "rts"), B("C", 3.4, 5.8, "bo", "BO mới"),
    B("B", 6.8, 7.3, "sifs"), T("B", ["A", "C"], 7.3, 8.3, "cts"), B("C", 5.8, 16.7, "nav", "nghe RTS/CTS → NAV"),
    B("A", 9.1, 9.6, "sifs"), T("A", ["B"], 9.6, 13.6, "data"), B("B", 14.4, 14.9, "sifs"), T("B", ["A"], 14.9, 15.9, "ack")])]),
"S09": fig("S09 — Mất ACK, phát lại, lọc bản trùng", [dict(cols=["A", "B"], roles=SRC_DST, tmax=19, events=[
    B("A", 0, 1, "difs"), B("A", 1, 2, "bo", "BO"), T("A", ["B"], 2, 6, "data"), M("B", 6.3, "giao gói lên app"),
    B("B", 6.8, 7.3, "sifs"), T("B", ["A"], 7.3, 8.3, "ack", ["A"]), M("A", 9.6, "hết giờ ACK\nCW = 63", True),
    B("A", 10, 11, "difs"), B("A", 11, 12, "bo", "BO"), T("A", ["B"], 12, 16, "data"), M("B", 15.6, "Retry = 1, cùng SeqNo\n→ bản trùng, bỏ"),
    B("B", 16.8, 17.3, "sifs"), T("B", ["A"], 17.3, 18.3, "ack")])]),
"S10": fig("S10 — Gần–xa: B khóa vào tín hiệu tới trước", [
    dict(sub="(a) A (gần, mạnh) tới B trước", cols=["A", "B", "C"], tmax=8, events=[
        T("C", ["B"], 0, 4, "data", ["B"], sl=1.2), T("A", ["B"], 0.1, 4.1, "data", sl=0.6), M("B", -0.1, "khóa vào A"),
        B("B", 4.7, 5.2, "sifs"), T("B", ["A"], 5.2, 6.2, "ack", sl=0.6), B("C", 4, 6.9, "wait", "chờ ACK"), M("C", 7.3, "hết giờ → phát lại", True)]),
    dict(sub="(b) C (xa, yếu) tới B trước", cols=["A", "B", "C"], tmax=8, events=[
        T("C", ["B"], 0, 4, "data", ["B"], sl=1.2), T("A", ["B"], 0.9, 4.9, "data", ["B"], sl=0.6), M("B", -0.1, "khóa vào C"),
        B("A", 4.9, 7, "wait", "chờ ACK"), B("C", 4, 6.9, "wait", "chờ ACK"), M("A", 7.4, "hết giờ", True), M("C", 7.3, "hết giờ", True)])]),
"S11": fig("S11 — Trễ lan truyền τ ≈ 1,74 µs", [
    dict(sub="(a) δ = 1 µs < τ: C chưa nghe A", cols=["A", "B", "C"], tmax=9, events=[
        T("A", ["B"], 0, 4, "data", ["B"]), T("C", ["B"], 0.3, 4.3, "data", ["B"]), M("C", -0.1, "kênh còn rỗi"),
        B("A", 4, 6.5, "wait", "chờ ACK"), B("C", 4.3, 6.8, "wait", "chờ ACK"), M("A", 6.9, "hết giờ", True), M("C", 7.2, "hết giờ", True)]),
    dict(sub="(b) δ = 10 µs > τ: C đã nghe A", cols=["A", "B", "C"], tmax=9, events=[
        T("A", ["B"], 0, 4, "data"), M("C", 1.0, "gói đến, kênh bận"), B("C", 1.3, 4.8, "busy", "hoãn"),
        B("B", 4.8, 5.3, "sifs"), T("B", ["A"], 5.3, 6.3, "ack"), B("C", 4.8, 7.1, "nav", "NAV"),
        B("C", 7.1, 8.1, "difs"), T("C", ["B"], 8.1, 9, "data")])]),
"S12": fig("S12 — Tải nặng: A, B luân phiên, D (ẩn) phát đè", [dict(cols=["A", "B", "C", "D"], tmax=15.5, events=[
    B("A", 0, 2, "bo", "DIFS + BO"), T("A", ["C"], 2, 6, "data", ["C"]), M("B", 2.4, "gói của B đến"),
    B("B", 2.8, 6.8, "busy", "nghe A → hoãn"), M("D", 2.0, "không nghe A"), B("D", 2.6, 3.5, "bo", ""),
    T("D", ["C"], 3.5, 7.5, "data", ["C"]), B("A", 6, 8, "wait", "chờ ACK"), M("A", 8.3, "CW = 63", True),
    B("B", 7, 8.5, "bo", "DIFS + BO"), T("B", ["C"], 8.5, 12.5, "data", ["C"]), B("A", 8.8, 13.3, "frz", "nghe B → đóng băng"),
    B("D", 7.5, 9.5, "wait", "chờ ACK"), M("D", 9.8, "CW = 63", True), B("D", 10, 10.6, "bo", ""), T("D", ["C"], 10.6, 14.6, "data", ["C"])])]),
}

if __name__ == "__main__":
    tex = ("\\documentclass[border=6pt]{standalone}\n\\usepackage{fontspec}\n\\usepackage{tikz}\n"
           "\\usetikzlibrary{arrows.meta}\n\\standaloneenv{tikzpicture}\n\\begin{document}\n" + "\n".join(LAD.values()) + "\n\\end{document}\n")
    open("docs/img/ladder.tex", "w", encoding="utf8").write(tex)
    r = subprocess.run(["xelatex", "-interaction=nonstopmode", "-halt-on-error", "-output-directory=docs/img", "docs/img/ladder.tex"],
                       capture_output=True, text=True, encoding="utf8", errors="replace")
    assert r.returncode == 0, r.stdout[-3000:]
    doc = fitz.open("docs/img/ladder.pdf")
    assert len(doc) == len(LAD), (len(doc), len(LAD))
    for page, name in zip(doc, LAD):
        page.get_pixmap(dpi=170).save(f"docs/img/{name}_ladder.png")
    for ext in ("aux", "log"):
        os.remove(f"docs/img/ladder.{ext}")
    print("ok:", len(LAD))
