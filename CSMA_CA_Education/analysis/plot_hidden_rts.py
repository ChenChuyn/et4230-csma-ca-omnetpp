"""Biểu đồ 6: nút ẩn với RTS/CTS tắt/bật. Đọc trực tiếp các .sca do analysis/hidden_rts.sh sinh ra.
Chạy tại thư mục project: python analysis/plot_hidden_rts.py  -> results/plots/hidden_rts.tex (+ .pdf nếu có pdflatex)"""
import re, glob, statistics, subprocess, shutil
from collections import defaultdict
T, BYTES = 2.0, 500  # thời gian mô phỏng (s), tải UDP mỗi gói

def scalars(path):
    v = {}
    for line in open(path, encoding="utf8"):
        m = re.match(r'scalar (\S+) ("[^"]*"|\S+) (\S+)$', line.strip())
        if m:
            v[(m[1], m[2])] = float(m[3])
    return v

data = defaultdict(list)  # (cfg, iv_ms) -> [(thr Mbit/s, pdr, retries)]
for f in glob.glob("results/hidden_cmp/*.sca"):
    cfg, iv, _ = re.search(r"(Scenario\d+)\w*-iv(\d+)ms-s(\d+)", f).groups()
    s = scalars(f)
    rx = s[("CSMA4Nodes.B.app[0]", "packetReceived:count")]
    tx = sum(s[(f"CSMA4Nodes.{n}.app[1]", "packetSent:count")] for n in "AC")
    data[(cfg, int(iv))].append((rx * BYTES * 8 / T / 1e6, rx / tx))
assert len(data) == 8 and all(len(x) == 3 for x in data.values()), data.keys()

rows = []
for (cfg, iv), xs in sorted(data.items()):
    load = 2 * BYTES * 8 / (iv * 1e-3) / 1e6  # tải tổng A + C, Mbit/s
    thr = statistics.mean(x[0] for x in xs); pdr = statistics.mean(x[1] for x in xs)
    rows.append((cfg, load, thr, pdr))
    print(f"{cfg:12s} tải tổng {load:.2f} Mbit/s  throughput {thr:.3f} Mbit/s  PDR {pdr:.3f}")

def plot(col, ylabel):
    s = ""
    for cfg, name in [("Scenario05", "RTS/CTS tắt (Scenario 05)"), ("Scenario07", "RTS/CTS bật (Scenario 07)")]:
        pts = " ".join(f"({r[1]:.3f},{r[col]:.4f})" for r in rows if r[0] == cfg)
        s += f"\\addplot+[mark=*] coordinates {{{pts}}};\n\\addlegendentry{{{name}}}\n"
    return (f"\\begin{{axis}}[width=8cm,height=6cm,grid=major,xlabel={{Tải tổng A+C (Mbit/s)}},ylabel={{{ylabel}}},"
            f"legend pos=south west,legend style={{font=\\footnotesize}}]\n{s}\\end{{axis}}\n")

tex = ("\\documentclass[border=5pt]{standalone}\n\\usepackage{fontspec}\n\\usepackage{pgfplots}\n\\pgfplotsset{compat=1.18}\n"
       "\\begin{document}\n\\begin{tikzpicture}\n" + plot(2, "Thông lượng tại B (Mbit/s)") +
       "\\end{tikzpicture}\\quad\\begin{tikzpicture}\n" + plot(3, "PDR") + "\\end{tikzpicture}\n\\end{document}\n")
open("results/plots/hidden_rts.tex", "w", encoding="utf8").write(tex)
if shutil.which("xelatex"):
    subprocess.run(["xelatex", "-interaction=nonstopmode", "-output-directory=results/plots", "results/plots/hidden_rts.tex"],
                   stdout=subprocess.DEVNULL, check=True)
    print("results/plots/hidden_rts.pdf")
