"""Gắn hình vào docs/ScenarioXX.md: giản đồ lý thuyết (mục 6) và ảnh Qtenv + diễn biến từng bước (cuối mục 8).
Chạy lại được nhiều lần (khối cũ giữa các dấu <!-- fig:... --> được thay). Chạy tại thư mục project:
python analysis/theory_figs.py && python analysis/embed_figs.py"""
import glob, re, shutil

SNAP = "results/qtenv_snapshots"
# kịch bản -> ([(ảnh Qtenv, chú thích)], [các bước khi bấm Run])
S = {
"S01": ([("S01_IdleChannel", "t = 2 ms: A đang phát DATA (TX), B và C thu (RX), D ở xa hơn vùng giải mã nên chỉ thấy kênh bận (BUSY).")], [
    "t = 1 ms: A có gói, nhãn **BACKOFF** (DIFS 50 µs + 15 khe × 20 µs).",
    "t = 1,35 ms: A chuyển **TX**, sóng xanh lan từ A; B, C hiện **RX**, D hiện **BUSY**.",
    "t ≈ 3,80 ms: DATA kết thúc, mũi tên A → B xuất hiện (B nhận thành công); C đọc trường Duration và hiện **NAV**.",
    "Sau SIFS 10 µs: B chuyển **TX** để gửi ACK, A hiện **RX**.",
    "t ≈ 4,11 ms: ACK xong, mọi nút về trạng thái rỗi (không nhãn)."]),
"S02": ([("S02_BusyChannel", "A đang phát (TX), B thu (RX); gói của C đã đến nhưng kênh bận nên C hiện BUSY.")], [
    "t = 1 ms: A **BACKOFF** 9 khe rồi **TX** lúc 1,23 ms; B **RX**, C **RX**.",
    "t = 2 ms: gói của C đến giữa lúc A đang phát → C hiện **BUSY** (hoãn, chưa đếm khe nào).",
    "t ≈ 3,68 ms: A xong DATA, mũi tên A → B; C hiện **NAV** trong lúc B gửi ACK.",
    "t ≈ 3,99 ms: kênh rỗi, C **BACKOFF** (DIFS + 20 khe = 450 µs).",
    "t ≈ 4,44 ms: C **TX**, sóng đỏ lan từ C; B **RX**; kết thúc bằng mũi tên C → B và ACK."]),
"S03": ([("S03_RandomBackoff", "A rút ít khe hơn nên phát trước (TX); C đóng băng phần backoff còn lại (FREEZE).")], [
    "t = 1 ms: A và C cùng **BACKOFF** (A rút 3 khe, C rút 20 khe).",
    "t = 1,11 ms: A đếm về 0 trước → **TX**; B **RX**.",
    "Khoảng 2 µs sau, sóng của A tới C → C chuyển **FREEZE** (còn 17 khe, không rút số mới).",
    "Sau DATA của A (mũi tên A → B) và ACK của B, C hiện **NAV** rồi **BACKOFF** lại: DIFS + 17 khe = 390 µs.",
    "t ≈ 4,26 ms: C **TX**, B **RX**; kết thúc bằng mũi tên C → B."]),
"S04": ([("S04_Collision_retry", "Sau va chạm, A và C đều hết giờ chờ ACK: nhãn RETRY cw=63 (cửa sổ tranh chấp đã nhân đôi).")], [
    "t = 1 ms: A và C cùng **BACKOFF** 13 khe (seed 30).",
    "t = 1,31 ms: cả hai **TX** cùng lúc, hai vòng sóng xanh và đỏ chồng nhau tại B; B hiện **RX** nhưng thu hỏng nên **không có mũi tên**.",
    "t ≈ 3,98 ms: hết giờ ACK → A và C hiện **RETRY cw=63** (ảnh trên).",
    "C rút 12 khe, A rút 52 khe: C **TX** trước, A **FREEZE**; mũi tên C → B, ACK, cw của C về 31.",
    "A đếm tiếp 40 khe còn lại → **TX**; mũi tên A → B, cw của A về 31."]),
"S05": ([("S05_HiddenTerminal", "A và C cùng phát (TX) vì không nghe nhau; B nằm giữa nhận chồng hai tín hiệu. Vòng tròn xanh là vùng giải mã của từng nút.")], [
    "t = 1,35 ms: A **TX**, B **RX**. Tín hiệu A tới C chỉ −88,7 dBm, dưới ngưỡng cảm nhận −88 dBm → C không thấy gì.",
    "t = 1,80 ms: gói của C đến, C thấy kênh rỗi → **TX** lúc 1,85 ms (ảnh trên: sóng đỏ chồng sóng xanh tại B).",
    "t ≈ 3,80 ms: B thu hỏng, **không có mũi tên**, không gửi ACK.",
    "A rồi C lần lượt hết giờ ACK → **RETRY**, cw tăng; vòng va chạm/phát lại lặp lại nhiều lần.",
    "Trong 50 ms, B chỉ nhận 3/6 gói (7 lần thu hỏng) — so sánh với S07."]),
"S06": ([("S06_Exposed_csOn", "cs=on: B phát cho A; C (và D) nghe B nên BUSY — C bị lộ, phải hoãn dù phát cho D không gây hại."),
         ("S06_Exposed_csOff", "cs=off (đối chứng): C bỏ qua B và phát cho D cùng lúc; A và D vẫn thu tốt.")], [
    "cs=on, t = 1,35 ms: B **TX** → A **RX**; tín hiệu B tới C là −85,1 dBm, trên ngưỡng −88 dBm → C **BUSY**.",
    "cs=on, t = 1,80 ms: gói của C đến nhưng C vẫn **BUSY**; chỉ phát (**TX** → D **RX**) sau khi B xong DATA + ACK.",
    "cs=on: B và C phát luân phiên, gói thứ 10 tới đích lúc 30,6 ms.",
    "cs=off, t = 1,85 ms: C **TX** ngay trong lúc B đang phát; A và D đều **RX** và có mũi tên B → A, C → D (SNIR ≈ 14 dB > 4 dB).",
    "cs=off: hai luồng chạy song song, gói thứ 10 tới đích lúc 20,0 ms."]),
"S07": ([("S07_RTS_CTS", "A phát DATA (TX) sau khi trao đổi RTS/CTS; C đã nghe CTS của B nên NAV và im lặng.")], [
    "t = 1,35 ms: A **TX** khung RTS, B **RX**; C ở ngoài tầm A nên không biết.",
    "t = 1,57 ms: B **TX** khung CTS; lần này C nghe được (**RX**).",
    "t ≈ 1,88 ms: C đọc Duration của CTS → **NAV** 2,77 ms; A **TX** DATA (ảnh trên).",
    "t ≈ 4,33 ms: mũi tên A → B, B gửi ACK; NAV của C hết lúc 4,65 ms.",
    "C bắt đầu phiên RTS/CTS của mình; sau đó có 1 lần RTS va chạm (8,4 ms) nhưng cả 6/6 gói đều đến B."]),
"S08": ([("S08_RTSCollision", "t ≈ 1 ms: A và C cùng phát RTS (TX), B nhận chồng hai RTS.")], [
    "t = 1 ms: A và C cùng **TX** khung RTS dài 207 µs (ảnh trên).",
    "B thu hỏng, không gửi CTS → **không có mũi tên**.",
    "t = 1,429 ms: hết giờ chờ CTS → A và C hiện **RETRY cw=63** (chỉ mất 0,43 ms thay vì cả khung DATA).",
    "A rút 3 khe, C rút 59 khe: A gửi lại RTS lúc 4,40 ms, B trả CTS, C nghe RTS/CTS → **NAV**.",
    "A gửi DATA, mũi tên A → B (7,39 ms); sau đó C gửi RTS/CTS/DATA, mũi tên C → B (11,85 ms)."]),
"S09": ([("S09_ACKLoss", "B gửi ACK cho bản phát lại (TX); A vẫn mang nhãn RETRY cw=63 vì đang ở lượt phát lại (cw đã nhân đôi).")], [
    "t = 1,63 ms: A **TX** DATA (Retry = 0), B **RX**.",
    "t ≈ 4,08 ms: mũi tên A → B, gói được giao lên ứng dụng của B; B **TX** ACK.",
    "ACK tới A bị hỏng (lỗi có kiểm soát chỉ ở máy thu của A): A **RX** nhưng không nhận được ACK hợp lệ, hết giờ lúc 4,30 ms → **RETRY cw=63**.",
    "t ≈ 4,74 ms: A **TX** lại cùng số thứ tự, cờ Retry = 1; B nhận nhưng loại bỏ vì trùng, vẫn gửi ACK.",
    "t ≈ 7,51 ms: A nhận ACK lần 2 → xong. Ứng dụng của B chỉ nhận đúng 1 gói."]),
"S10": ([("S10_NearFar", "Lượt offset = 2,4 µs, t = 2,5 ms: A (xa) và C (gần B) cùng phát; B đã khóa vào tín hiệu yếu của A tới trước.")], [
    "Lượt 0,1 µs: C (cách B 50 m) bắt đầu gần như cùng lúc với A, tín hiệu C tới B trước → B **RX** khóa vào C.",
    "Lượt 0,1 µs: C thành công (SNIR +22,9 dB), mũi tên C → B; A hết giờ ACK → **RETRY** rồi phát lại thành công.",
    "Lượt 2,4 µs: tín hiệu yếu của A tới B trước → B khóa vào A; C phát sau 2,4 µs (ảnh trên).",
    "Lượt 2,4 µs: tín hiệu C mạnh cộng vào nhiễu → A hỏng (SNIR −22,9 dB); C bị bỏ qua vì INET không bắt lại tín hiệu mạnh tới sau.",
    "Lượt 2,4 µs: cả A và C đều **RETRY**, không có mũi tên ở lượt đầu."]),
"S11": ([("S11_PropagationDelay", "Lượt δ = 1 µs, t = 2 ms: C phát khi sóng của A chưa tới nên cả hai cùng TX, B nhận chồng.")], [
    "t = 1 ms: A **TX**, sóng xanh bắt đầu lan; cần τ ≈ 3,34 µs để tới C (cách 1000 m).",
    "Lượt δ = 1 µs: gói của C đến lúc 1,001 ms, sóng A chưa tới → C thấy kênh rỗi → **TX** (ảnh trên).",
    "Lượt δ = 1 µs: B thu hỏng (SNIR ≈ 0 dB), không có mũi tên; A, C **RETRY** rồi phát lại thành công.",
    "Lượt δ = 10 µs: sóng A đã tới C lúc 1,0033 ms → khi có gói lúc 1,010 ms, C hiện **BUSY** và hoãn.",
    "Lượt δ = 10 µs: mũi tên A → B, ACK; sau DIFS C **TX**, mũi tên C → B. Không va chạm."]),
"S12": ([("S12_Saturation", "N = 3, tải bão hòa: C đang phát (TX) cho B; A và D đóng băng backoff (FREEZE); mũi tên A → B là khung vừa nhận thành công.")], [
    "A, C, D luôn có gói trong hàng đợi, liên tục **BACKOFF** → nút nào đếm về 0 trước thì **TX**.",
    "Các nút còn lại hiện **FREEZE** khi nghe thấy kênh bận, đếm tiếp sau khi kênh rỗi + DIFS.",
    "Khi hai nút rút trùng khe (ví dụ A và D lúc 0,500223 s) → cùng **TX**, B thu hỏng → hai nút **RETRY cw=63**.",
    "Mỗi khung thành công hiện mũi tên nguồn → B; cw về 31.",
    "Lặp lại trong 5 s; số liệu đo thông lượng, PDR, độ trễ, độ công bằng ở mục 9."]),
}

for md in sorted(glob.glob("docs/Scenario*.md")):
    k = "S" + re.search(r"Scenario(\d+)", md)[1]
    snaps, steps = S[k]
    t = open(md, encoding="utf8").read()
    t = re.sub(r"\n<!-- fig:(theory|run) -->.*?<!-- /fig -->\n", "\n", t, flags=re.S)  # xóa khối cũ
    theory = (f"\n<!-- fig:theory -->\n![Giản đồ lý thuyết {k}](img/{k}_theory.png)\n\n"
              f"*Giản đồ lý thuyết (vẽ mới bằng TikZ, `analysis/theory_figs.py`): trình tự theo kết quả mô phỏng, trục thời gian không theo tỉ lệ.*\n<!-- /fig -->\n")
    run = "\n<!-- fig:run -->\n### Ảnh mô phỏng và diễn biến\n\n"
    for name, cap in snaps:
        shutil.copy(f"{SNAP}/{name}.jpg", f"docs/img/{name}.jpg")
        run += f"![{name}](img/{name}.jpg)\n\n*{cap}*\n\n"
    run += "**Mô phỏng chạy lần lượt:**\n\n" + "\n".join(f"{i}. {s}" for i, s in enumerate(steps, 1)) + "\n<!-- /fig -->\n"
    h6 = re.search(r"^## 6\..*\n", t, re.M); assert h6, md
    t = t[:h6.end()] + theory + t[h6.end():]
    h9 = re.search(r"^## 9\.", t, re.M); assert h9, md
    t = t[:h9.start()].rstrip("\n") + "\n" + run + "\n" + t[h9.start():]
    open(md, "w", encoding="utf8").write(t)
    assert t.count("<!-- fig:") == 2 and sum(l.startswith("## ") for l in t.splitlines()) == 11, md
print("ok", len(S))
