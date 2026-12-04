"""Trích các khoảng phát (transmissionState = 2) của từng nút từ vector OMNeT++ (CSV-R) để vẽ giản đồ thời gian.
Chạy: python trace.py <csv> [t0 t1] -> in khoảng chồng lấn A/C; với t0 t1 ghi <csv>_<nút>.dat cho PGFPlots."""
import csv, sys

def intervals(path, name="transmissionState:vector", on=2.0):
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

if __name__ == "__main__":
    tx = intervals(sys.argv[1])
    ov = [(max(a0, c0), min(a1, c1)) for a0, a1 in tx["staA"] for c0, c1 in tx["staC"] if a0 < c1 and c0 < a1]
    print("chồng lấn A/C:", len(ov), [f"{a*1e3:.4f}-{b*1e3:.4f} ms" for a, b in ov[:5]])
    if len(sys.argv) > 3:
        t0, t1 = float(sys.argv[2]), float(sys.argv[3])
        base = sys.argv[1][:-4]
        for node, iv in tx.items():
            with open(f"{base}_{node}.dat", "w") as f:
                f.write("t0 t1\n")
                for a, b in iv:
                    if b > t0 and a < t1:
                        f.write(f"{(a - t0)*1e6:.2f} {(b - t0)*1e6:.2f}\n")  # µs tính từ t0


def tikz(path, t0, t1, out, rts):
    """Sinh giản đồ thời gian TikZ trực tiếp từ vector mô phỏng (khoảng phát của staA, staC, sink).
    Nhãn khung suy từ độ dài: > 100 µs là DATA; khung ngắn của trạm là RTS; khung ngắn của sink là CTS/ACK xen kẽ (RTS bật) hoặc ACK."""
    tx = intervals(path)
    rows = [("staA", 2, "blue!25"), ("staC", 1, "red!25"), ("sink", 0, "orange!35")]
    sc = 0.016  # cm mỗi µs
    L = [r"\begin{tikzpicture}[font=\scriptsize]"]
    for node, y, col in rows:
        L.append(rf"\node[anchor=east,font=\footnotesize\bfseries] at (-0.1,{y*0.9+0.25}) {{{node}}};")
        L.append(rf"\draw[gray] (0,{y*0.9}) -- ({(t1-t0)*1e6*sc:.2f},{y*0.9});")
        short = 0
        for a, b in tx.get(node, []):
            if b <= t0 or a >= t1:
                continue
            a, b = (max(a, t0) - t0) * 1e6, (min(b, t1) - t0) * 1e6
            if b - a > 100:
                lab = "DATA"
            elif node == "sink":
                lab = ("CTS", "ACK")[short % 2] if rts else "ACK"; short += 1
            else:
                lab = "RTS"
            L.append(rf"\draw[fill={col}] ({a*sc:.3f},{y*0.9}) rectangle ({b*sc:.3f},{y*0.9+0.5}) node[midway] {{{lab}}};")
    end = (t1 - t0) * 1e6 * sc
    L.append(rf"\draw[->] (0,-0.35) -- ({end:.2f},-0.35) node[above left] {{$t-{t0*1e3:g}$~ms ($\mu$s)}};")
    # khoảng staA và staC cùng phát: tín hiệu chồng nhau tại sink -> va chạm
    for a0, a1 in tx["staA"]:
        for c0, c1 in tx["staC"]:
            a, b = max(a0, c0, t0), min(a1, c1, t1)
            if a < b:
                a, b = (a - t0) * 1e6 * sc, (b - t0) * 1e6 * sc
                L.append(rf"\fill[pattern=north east lines,pattern color=red] ({a:.3f},0.0) rectangle ({b:.3f},0.5);")
                L.append(rf"\node[red,font=\scriptsize\bfseries,fill=white,inner sep=1pt] at ({(a+b)/2:.3f},0.75) {{va chạm tại sink}};")
    for us in range(0, int((t1 - t0) * 1e6) + 1, 100):
        L.append(rf"\draw ({us*sc:.2f},-0.3) -- ({us*sc:.2f},-0.4) node[below] {{{us}}};")
    L.append(r"\end{tikzpicture}")
    open(out, "w", encoding="utf8").write("\n".join(L) + "\n")
