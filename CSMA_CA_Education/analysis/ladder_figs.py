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


def X(s, r, t, hs=(), hr=(), ack_bad=False, sl=SL):
    """Trao đổi đầy đủ RTS → CTS → DATA → ACK từ t; hs/hr: cột khác nghe bên gửi/bên nhận. Hết lúc t + 5,5 + 4·sl."""
    hs, hr = list(hs), list(hr)
    return [T(s, [r] + hs, t, t+1, "rts", sl=sl), B(r, t+1+sl, t+1.5+sl, "sifs"), T(r, [s] + hr, t+1.5+sl, t+2.5+sl, "cts", sl=sl),
            B(s, t+2.5+2*sl, t+3+2*sl, "sifs"), T(s, [r] + hs, t+3+2*sl, t+4+2*sl, "data", sl=sl),
            B(r, t+4+3*sl, t+4.5+3*sl, "sifs"), T(r, [s] + hr, t+4.5+3*sl, t+5.5+3*sl, "ack", [s] if ack_bad else (), sl=sl)]


SRC_DST = {"A": "nguồn", "B": "đích"}
LAD = {
"S01": fig("S01 — Kênh rỗi: RTS → CTS → DATA → ACK", [dict(cols=["A", "B"], roles=SRC_DST, tmax=11.5, events=[
    B("A", 0, 1, "difs"), B("A", 1, 2.5, "bo", "backoff 15 khe"), *X("A", "B", 2.5)])]),
"S02": fig("S02 — Kênh bận: C hoãn, NAV, rồi DIFS + backoff", [dict(cols=["A", "B", "C"], tmax=22.6, events=[
    B("A", 0, 1, "difs"), B("A", 1, 2, "bo", "BO 9"), *X("A", "B", 2, hs="C", hr="C"),
    M("C", 2.9, "gói của C đến"), B("C", 2.9, 3.8, "busy", "hoãn"), B("C", 3.8, 10.7, "nav", "NAV"),
    B("C", 10.7, 11.7, "difs"), B("C", 11.7, 13.7, "bo", "BO 20"), *X("C", "B", 13.7, hs="A", hr="A")])]),
"S03": fig("S03 — Backoff ngẫu nhiên và đóng băng", [dict(cols=["A", "B", "C"], tmax=22.2, events=[
    B("A", 0, 1, "difs"), B("A", 1, 1.6, "bo", "BO 3"), *X("A", "B", 1.6, hs="C", hr="C"),
    B("C", 0, 1, "difs"), B("C", 1, 2.4, "bo", "20→17"), B("C", 2.4, 3.4, "frz", "còn 17"), B("C", 3.4, 10.3, "nav", "NAV"),
    B("C", 10.3, 11.3, "difs"), B("C", 11.3, 13.3, "bo", "17 khe còn lại"), *X("C", "B", 13.3, hs="A", hr="A")])]),
"S04": fig("S04 — Va chạm RTS, CW 31 → 63, phát lại", [dict(cols=["A", "B", "C"], tmax=25.5, events=[
    B("A", 0, 2, "bo", "DIFS + BO 13"), B("C", 0, 2, "bo", "DIFS + BO 13"),
    T("A", ["B"], 2, 3, "rts", ["B"]), T("C", ["B"], 2, 3, "rts", ["B"]),
    B("A", 3, 5, "wait", "chờ CTS"), B("C", 3, 5, "wait", "chờ CTS"),
    M("A", 5.3, "hết giờ CTS\nCW = 63", True), M("C", 5.3, "hết giờ CTS, CW = 63", True),
    B("A", 5.8, 7.2, "bo", ""), B("C", 5.8, 6.4, "bo", ""), *X("C", "B", 6.4, hs="A", hr="A"),
    B("A", 7.2, 8.2, "frz", "đóng băng"), B("A", 8.2, 15.1, "nav", "NAV"),
    B("A", 15.1, 16.5, "bo", "DIFS + phần còn lại"), *X("A", "B", 16.5, hs="C", hr="C")])]),
"S05": fig("S05 — Nút ẩn: RTS của A và D chồng lấn tại C", [dict(cols=["A", "C", "D"], tmax=16.5, events=[
    B("A", 0, 2, "bo", "DIFS + BO"), T("A", ["C"], 2, 3, "rts", ["C"]),
    M("D", 2.3, "không nghe A\n→ thấy kênh rỗi"), B("D", 2.3, 2.8, "difs", ""), T("D", ["C"], 2.8, 3.8, "rts", ["C"]),
    B("A", 3, 5.2, "wait", "chờ CTS"), M("A", 5.5, "CW = 63", True), B("D", 3.8, 6, "wait", "chờ CTS"), M("D", 6.3, "CW = 63", True),
    B("D", 6.6, 7.4, "bo", ""), *X("D", "C", 7.4, hr="A"),
    B("A", 6, 10.5, "bo", "BO (CW = 63)"), B("A", 10.5, 11.5, "frz", "nghe CTS"), B("A", 11.5, 16.1, "nav", "NAV theo CTS")])]),
# Ô BO (0 khe) được nới rộng để đọc nhãn, không thêm thời gian chờ.
"S06": fig("S06 — Nút lộ: C nghe B nên phải chờ", [dict(cols=["A", "B", "C", "D"], tmax=21.2, events=[
    B("B", 0, 2, "bo", "DIFS + BO"), *X("B", "A", 2, hs="C", hr="C"),
    M("C", 2.9, "gói của C đến"), B("C", 2.9, 3.8, "busy", "hoãn"), B("C", 3.8, 10.7, "nav", "NAV"), M("D", 4.5, "không nghe B"),
    B("C", 10.7, 11.7, "difs"), B("C", 11.7, 12.3, "bo", "BO (0 khe)"), *X("C", "D", 12.3, hs="AB")])]),
"S07": fig("S07 — RTS/CTS: D nghe CTS của C nên đặt NAV", [dict(cols=["A", "C", "D"], tmax=19.5, events=[
    B("A", 0, 2, "bo", "DIFS + BO"), T("A", ["C"], 2, 3, "rts"), B("C", 3.8, 4.3, "sifs"),
    T("C", ["A", "D"], 4.3, 5.3, "cts"), M("D", 3.6, "không nghe RTS"), M("D", 5.2, "gói của D đến"),
    B("D", 5.2, 6.1, "busy", "hoãn"),
    B("A", 6.1, 6.6, "sifs"), T("A", ["C"], 6.6, 10.6, "data"), B("D", 6.1, 13.7, "nav", "NAV theo Duration của CTS"),
    B("C", 11.4, 11.9, "sifs"), T("C", ["A", "D"], 11.9, 12.9, "ack"),
    B("D", 13.7, 15.2, "bo", "DIFS + BO"), T("D", ["C"], 15.2, 16.2, "rts"), B("C", 17, 17.5, "sifs"), T("C", ["D"], 17.5, 18.5, "cts")])]),
"S08": fig("S08 — Va chạm RTS (khung ngắn)", [dict(cols=["A", "B", "C"], tmax=17.2, events=[
    T("A", ["B"], 0, 1, "rts", ["B"]), T("C", ["B"], 0, 1, "rts", ["B"]),
    B("A", 1, 2.5, "wait", "chờ CTS"), B("C", 1, 2.5, "wait", "chờ CTS"),
    M("A", 2.8, "hết giờ CTS\nCW = 63", True), M("C", 2.8, "hết giờ CTS, CW = 63", True),
    B("A", 3.4, 5, "bo", "BO mới"), T("A", ["B", "C"], 5, 6, "rts"), B("C", 3.4, 5.8, "bo", "BO mới"),
    B("B", 6.8, 7.3, "sifs"), T("B", ["A", "C"], 7.3, 8.3, "cts"), B("C", 5.8, 6.8, "frz", "nghe RTS"), B("C", 6.8, 16.7, "nav", "NAV theo RTS/CTS"),
    B("A", 9.1, 9.6, "sifs"), T("A", ["B", "C"], 9.6, 13.6, "data"), B("B", 14.4, 14.9, "sifs"), T("B", ["A", "C"], 14.9, 15.9, "ack")])]),
"S09": fig("S09 — Mất ACK, làm lại trao đổi, lọc bản trùng", [dict(cols=["A", "B"], roles=SRC_DST, tmax=22.4, events=[
    B("A", 0, 1, "difs"), B("A", 1, 2, "bo", "BO"), *X("A", "B", 2, ack_bad=True), M("B", 8.4, "giao gói lên app"),
    M("A", 10.7, "hết giờ ACK\nCW = 63", True), B("A", 10.7, 12.4, "eifs"), B("A", 12.4, 13.4, "bo", "BO"),
    *X("A", "B", 13.4), M("B", 19.8, "Retry = 1, cùng SeqNo\n→ bản trùng, bỏ")])]),
"S10": fig("S10 — Gần–xa: B khóa vào RTS tới trước", [
    dict(sub="(a) A (gần, mạnh) tới B trước", cols=["A", "B", "C"], tmax=9, events=[
        T("C", ["B"], 0, 1, "rts", ["B"], sl=1.2), T("A", ["B"], 0.1, 1.1, "rts", sl=0.6), M("B", 0.7, "khóa vào A"),
        B("B", 1.7, 2.2, "sifs"), T("B", ["A", "C"], 2.2, 3.2, "cts", sl=0.9), B("C", 1, 4.1, "wait", "chờ CTS"),
        B("C", 4.1, 8.3, "nav", "NAV theo CTS"), M("C", 4.1, "CTS không cho C\n→ phát lại sau", True),
        B("A", 4.1, 4.6, "sifs"), T("A", ["B"], 4.6, 5.6, "data", sl=0.6), B("B", 6.2, 6.7, "sifs"), T("B", ["A", "C"], 6.7, 7.7, "ack", sl=0.6)]),
    dict(sub="(b) C (xa, yếu) tới B trước", cols=["A", "B", "C"], tmax=9, events=[
        T("C", ["B"], 0, 1, "rts", ["B"], sl=1.2), T("A", ["B"], 0.8, 1.8, "rts", ["B"], sl=0.6), M("B", 1.2, "khóa vào C"),
        B("A", 1.8, 4.0, "wait", "chờ CTS"), B("C", 1, 3.4, "wait", "chờ CTS"), M("A", 4.0, "hết giờ", True), M("C", 3.4, "hết giờ", True)])]),
"S11": fig("S11 — Trễ lan truyền τ ≈ 1,74 µs", [
    dict(sub="(a) δ = 1 µs < τ: C chưa nghe A", cols=["A", "B", "C"], tmax=10, events=[
        T("A", ["B"], 0, 1, "rts", ["B"]), T("C", ["B"], 0.3, 1.3, "rts", ["B"]), M("C", -0.1, "kênh còn rỗi"),
        B("A", 1, 3.2, "wait", "chờ CTS"), B("C", 1.3, 3.5, "wait", "chờ CTS"), M("A", 3.6, "hết giờ", True), M("C", 3.9, "hết giờ", True)]),
    dict(sub="(b) δ = 10 µs > τ: C đã nghe A", cols=["A", "B", "C"], tmax=10.5, events=[
        *X("A", "B", 0, hs="C", hr="C"), M("C", 0.9, "gói đến, kênh bận"), B("C", 0.9, 1.8, "busy", "hoãn"),
        B("C", 1.8, 8.7, "nav", "NAV"), B("C", 8.7, 9.7, "difs"), B("C", 9.7, 10.3, "bo", "BO (0 khe)")])]),
"S12": fig("S12 — Tải nặng: D (ẩn) nghe CTS → NAV; phát đè thì va chạm RTS", [dict(cols=["B", "A", "C", "D"], tmax=16, events=[
    B("A", 0, 2, "bo", "DIFS + BO"), *X("A", "C", 2, hs="B", hr="BD"), M("B", 5.2, "gói của B đến"),
    B("B", 2.8, 3.8, "rx", "RTS"), B("B", 3.8, 10.7, "nav", "NAV"), M("D", 2.0, "không nghe A"), B("D", 5.1, 6.1, "rx", "CTS"), B("D", 6.1, 10.7, "nav", "NAV theo CTS"),
    B("A", 10.7, 12, "bo", "DIFS + BO"), B("D", 10.7, 12.3, "bo", "DIFS + BO"), B("B", 10.7, 12.8, "bo", "DIFS + BO"),
    T("A", ["C", "B"], 12, 13, "rts", ["C"]), T("D", ["C"], 12.3, 13.3, "rts", ["C"]), B("B", 12.8, 13.8, "frz", "nghe A"), B("B", 13.8, 16, "nav", "NAV theo RTS…"),
    B("A", 13, 15, "wait", "chờ CTS"), M("A", 15.3, "CW = 63", True), B("D", 13.3, 15.3, "wait", "chờ CTS"), M("D", 15.6, "CW = 63", True)])]),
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
