# Kịch bản 10 – Gần–xa (bắt tín hiệu)

## 1. Mục đích
Thấy máy thu **khóa vào tín hiệu tới trước**: tín hiệu mạnh tới trước thì thắng; tín hiệu yếu tới trước thì cả hai cùng mất.

## 2. Topo và luồng gửi
Topo chung: A, B, C nghe nhau (A–B 300 m, A–C = B–C ≈ 522 m); C, D nghe nhau (700 m); D cách A, B ≈ 1210 m nên **không nghe A, B**.

- A và C cùng gửi B, mỗi nút 1 gói/vòng, 20 vòng cách nhau 20 ms. Riêng kịch bản này: A phát 40 mW, C 10 mW → tại B, A mạnh hơn C 10,8 dB.
- C phát RTS lúc 1 ms; A phát trễ 0,1 µs (lượt a) hoặc 1,2 µs (lượt b). Trễ A–C là 1,74 µs nên không ai kịp nghe ai.
- Vì A phát 40 mW, riêng ở S10 D *cảm nhận* được A (−85,7 dBm > ngưỡng −88 dBm) nhưng không giải mã được (< −85 dBm); D không có gói nên không ảnh hưởng kết quả.

## 3. Cơ chế CSMA/CA
- Máy thu bắt đầu giải mã tín hiệu tới trước; tín hiệu tới sau chỉ là nhiễu.
- Nếu tín hiệu đang giải mã đủ mạnh so với nhiễu (SNIR đủ lớn) → thu thành công dù có chồng lấn.
- INET 4.7 không chuyển sang tín hiệu mạnh hơn tới sau (không có late capture).
- Bên thua không nhận CTS → phát lại với CW = 63.

## 4. Giản đồ lý thuyết
![Giản đồ S10](img/S10_theory.png)

*(a) RTS mạnh của A tới trước → B trả CTS cho A. (b) RTS yếu của C tới trước → B khóa vào C, C hỏng vì nhiễu mạnh của A. Trục thời gian là sơ đồ, không theo tỉ lệ.*

**Giản đồ nguồn–đích (cột dọc):** mỗi nút một cột, thời gian chạy từ trên xuống. Mỗi khung là một dải xiên từ bên phát sang bên nhận (màu như tia trong Qtenv), độ xiên tượng trưng trễ lan truyền; DIFS, SIFS, backoff, NAV là ô nhỏ bám bên cột; dải đỏ có dấu × là khung bị thu hỏng.

![Giản đồ cột dọc S10](img/S10_ladder.png)

## 5. Mô phỏng chạy lần lượt
Thời điểm lấy từ log mô phỏng thật (`results/timelines/`).
1. **Lượt a (0,1 µs):** 1,000 ms C phát RTS; A phát RTS sau 0,1 µs.
2. Tín hiệu A tới B trước (≈ 1,1 µs so với ≈ 1,74 µs của C) → B khóa vào A.
3. 1,273 ms: B thu **thành công** RTS của A; 1,283 ms B trả CTS cho A.
4. 1,589 ms: C nghe CTS dành cho A, không phải cho mình → **CTS TIMEOUT (thu khung khác)** lúc CTS đó thu xong, cw = 63.
5. 1,598 ms: A phát DATA; 1,921 ms B gửi ACK; 3,457 ms C phát lại RTS.
6. **Lượt b (1,2 µs):** 1,000 ms C phát RTS; 1,001 ms A phát RTS (trễ 1,2 µs).
7. Tín hiệu C (yếu) tới B trước → B khóa vào C, A chỉ là nhiễu.
8. 1,274 ms: B thu **hỏng** RTS của C, không trả CTS.
9. 1,494 ms: C **CTS TIMEOUT**, cw = 63; 1,495 ms A cũng CTS TIMEOUT, cw = 63.
10. 2,332 ms: C phát lại RTS; 2,334 ms A đóng băng backoff (FREEZE) rồi NAV.
11. 2,616 ms: B gửi CTS; 2,931 ms C phát DATA; 3,255 ms B gửi ACK.

## 6. Quan sát trong Qtenv
Thanh trắng trên cùng: thời gian mô phỏng, ĐANG PHÁT / ĐANG CHỜ… (dấu chấm nhảy theo từng khe 20 µs: mô phỏng vẫn đang chạy, cứ đợi), rồi trạng thái **cả 4 nút** lúc đó, kèm `[muốn phát→X]` nếu nút có gói chờ gửi cho X. Dưới mỗi nút có 2 dòng. Dòng 1 là trạng thái MAC kèm **đồng hồ đếm ngược**: `DIFS còn 30 µs, rồi 15 khe`, `BACKOFF còn 12 khe`, `FREEZE, giữ 17 khe`, `NAV còn 650 µs`, `WAIT CTS, hết giờ sau 180 µs` (hết giờ CTS/ACK = SIFS + 1 khe + 192 µs PLCP = 222 µs sau cuối khung), `SIFS` (giữa các khung của chính trao đổi, kể cả bên nhận trước khi trả CTS/ACK), `TX RTS/CTS/DATA/ACK`, `RX`, `BUSY`, `ERROR`. Đồng hồ WAIT là hạn để **bắt đầu thu** phản hồi; đã bắt đầu thu thì hiện `(đang thu)` và chờ thu xong. Khi hết giờ thật, nút hiện `CTS TIMEOUT` / `ACK TIMEOUT` (thêm `(ACK thu hỏng)` hoặc `(thu khung khác)` nếu nguyên nhân là vậy) kèm đồng hồ NAV/DIFS/backoff của lần phát lại, dòng dưới, ví dụ `CTS TIMEOUT` rồi `BACKOFF còn 40 khe`; `cw=63` hiện khi CW đã tăng. Dòng 2: `muốn phát → X` hoặc `không có gói`. Tia màu: **RTS cam, CTS tím, DATA xanh dương, ACK xanh lá**; tia tới nút đích dày và có mũi tên, gói thu hỏng thành nét đứt đỏ. NAV (cam đậm) ưu tiên hơn FREEZE khi backoff đang đóng băng mà NAV còn hiệu lực.

- Lượt a: không có tia đỏ, B trả CTS cho A.
- Lượt b: tia đỏ nét đứt ở B, cả A và C hiện CTS TIMEOUT.
- Khoảng lặng dài sau CTS TIMEOUT: INET giữ NAV theo Duration của chính RTS vừa phát (~728 µs, xem README).
- Tia của C không tới D vì C chỉ phát 10 mW, D không giải mã được C.

## 7. Cách chạy
Nhấp đúp trong thư mục `chay_kich_ban\`: `S10a_NearFar_0.1us.cmd` (lượt a), `S10b_NearFar_1.2us.cmd` (lượt b), rồi bấm **Run** trong Qtenv. Lệnh cơ bản: `./run.sh Qtenv Scenario10_NearFar`; thêm `-r 33` cho S12, `-r 0`/`-r 1` cho lượt a/b của S10 và S11.

## 8. Câu hỏi
1. Vì sao chỉ lệch 1,1 µs mà kết quả hoàn toàn khác?
2. Với topo chung (cùng 20 mW), chênh lệch tại B chỉ 4,8 dB: điều gì xảy ra?
