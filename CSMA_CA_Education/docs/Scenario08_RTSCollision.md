# Kịch bản 08 – Va chạm RTS khi phát ngay

## 1. Mục đích
Thấy khi hai nút cùng phát ngay (không backoff), va chạm chỉ phá **khung RTS**, rẻ hơn phá DATA.

## 2. Topo và luồng gửi
Topo chung: A, B, C nghe nhau (A–B 300 m, A–C = B–C ≈ 522 m); C, D nghe nhau (700 m); D cách A, B ≈ 1210 m nên **không nghe A, B**.

- A và C cùng gửi B lúc 1 ms.
- Bật `backoffOptimization`: kênh đã rỗi lâu nên cả hai phát ngay, không backoff → RTS trùng nhau.

## 3. Cơ chế CSMA/CA
- Hai RTS chồng lấn tại B → B thu hỏng, không trả CTS.
- Bên gửi hết giờ chờ CTS → CW nhân đôi (63), rút backoff mới.
- Chỉ mất ≈ 272 µs RTS. Ở đây DATA ngắn (≈ 312 µs) cho dễ xem; với DATA dài (vài ms) khoản tiết kiệm này rất lớn.
- Lần sau, một nút thắng, gửi RTS → CTS → DATA → ACK; nút kia nghe RTS/CTS nên NAV.

## 4. Giản đồ lý thuyết
![Giản đồ S08](img/S08_theory.png)

*Va chạm chỉ xảy ra trên khung RTS; lần thử sau A thắng, C phải chờ. Trục thời gian là sơ đồ, không theo tỉ lệ.*

**Giản đồ nguồn–đích (cột dọc):** mỗi nút một cột, thời gian chạy từ trên xuống. Mỗi khung là một dải xiên từ bên phát sang bên nhận (màu như tia trong Qtenv), độ xiên tượng trưng trễ lan truyền; DIFS, SIFS, backoff, NAV là ô nhỏ bám bên cột; dải đỏ có dấu × là khung bị thu hỏng.

![Giản đồ cột dọc S08](img/S08_ladder.png)

## 5. Mô phỏng chạy lần lượt
Thời điểm lấy từ log mô phỏng thật (`results/timelines/`).
1. 1,000 ms: A và C cùng phát RTS cho B.
2. 1,273 ms: B thu **hỏng** (ERROR).
3. 1,274 ms: D thu hỏng RTS của C.
4. 1,494 ms: A và C **CTS TIMEOUT** (222 µs sau cuối RTS), cw = 63.
5. 2,332 ms: A phát RTS lại; 2,334 ms C nghe A → FREEZE.
6. 2,606 ms: C thu xong RTS của A và chuyển sang NAV, backoff vẫn đóng băng.
7. 2,615 ms: B gửi CTS; 2,930 ms A phát DATA; 3,253 ms B gửi ACK.
8. 4,329 ms: C gửi RTS, rồi CTS → DATA → ACK cho C.

## 6. Quan sát trong Qtenv
Thanh trắng trên cùng: thời gian mô phỏng, ĐANG PHÁT / ĐANG CHỜ… (dấu chấm nhảy theo từng khe 20 µs: mô phỏng vẫn đang chạy, cứ đợi), rồi trạng thái **cả 4 nút** lúc đó, kèm `[muốn phát→X]` nếu nút có gói chờ gửi cho X. Dưới mỗi nút có 2 dòng. Dòng 1 là trạng thái MAC kèm **đồng hồ đếm ngược**: `DIFS còn 30 µs, rồi 15 khe`, `BACKOFF còn 12 khe`, `FREEZE, giữ 17 khe`, `NAV còn 650 µs`, `WAIT CTS, hết giờ sau 180 µs` (hết giờ CTS/ACK = SIFS + 1 khe + 192 µs PLCP = 222 µs sau cuối khung), `SIFS` (giữa các khung của chính trao đổi, kể cả bên nhận trước khi trả CTS/ACK), `TX RTS/CTS/DATA/ACK`, `RX`, `BUSY`, `ERROR`. Đồng hồ WAIT là hạn để **bắt đầu thu** phản hồi; đã bắt đầu thu thì hiện `(đang thu)` và chờ thu xong. Khi hết giờ thật, nút hiện `CTS TIMEOUT` / `ACK TIMEOUT` (thêm `(ACK thu hỏng)` hoặc `(thu khung khác)` nếu nguyên nhân là vậy) kèm đồng hồ NAV/DIFS/backoff của lần phát lại, dòng dưới, ví dụ `CTS TIMEOUT` rồi `BACKOFF còn 40 khe`; `cw=63` hiện khi CW đã tăng. Dòng 2: `muốn phát → X` hoặc `không có gói`. Tia màu: **RTS cam, CTS tím, DATA xanh dương, ACK xanh lá**; tia tới nút đích dày và có mũi tên, gói thu hỏng thành nét đứt đỏ. NAV (cam đậm) ưu tiên hơn FREEZE khi backoff đang đóng băng mà NAV còn hiệu lực.

- Hai tia cam (RTS) cùng xuất phát rồi tia đỏ nét đứt ở B.
- Khoảng trống dài sau va chạm: INET đặt NAV theo Duration của chính RTS vừa phát (xem README).

## 7. Cách chạy
Nhấp đúp trong thư mục `chay_kich_ban\`: `S08_RTSCollision.cmd`, rồi bấm **Run** trong Qtenv. Lệnh cơ bản: `./run.sh Qtenv Scenario08_RTSCollision`; thêm `-r 33` cho S12, `-r 0`/`-r 1` cho lượt a/b của S10 và S11.

## 8. Câu hỏi
1. So với S04, vì sao ở đây hai nút phát cùng lúc mà không cần trùng khe?
2. Khi nào RTS/CTS không đáng dùng?
