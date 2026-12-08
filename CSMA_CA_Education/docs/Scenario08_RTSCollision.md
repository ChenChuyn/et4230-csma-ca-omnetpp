# Kịch bản 08 – Va chạm RTS

## 1. Mục đích
Thấy khi bật RTS/CTS, va chạm (nếu có) chỉ phá **khung RTS ngắn**, rẻ hơn nhiều so với phá DATA.

## 2. Topo và luồng gửi
Topo chung: A, B, C nghe nhau (A–B 300 m, A–C = B–C ≈ 522 m); C, D nghe nhau (700 m); D cách A, B ≈ 1210 m nên **không nghe A, B**.

- A và C cùng gửi B lúc 1 ms, bật RTS/CTS.
- Bật `backoffOptimization`: kênh đã rỗi lâu nên cả hai phát ngay, không backoff → RTS trùng nhau.

## 3. Cơ chế CSMA/CA
- Hai RTS chồng lấn tại B → B thu hỏng, không trả CTS.
- Bên gửi hết giờ chờ CTS → CW nhân đôi (63), rút backoff mới.
- Chỉ mất ≈ 207 µs RTS. Ở đây DATA ngắn (≈ 312 µs) cho dễ xem; với DATA dài (vài ms) khoản tiết kiệm này rất lớn.
- Lần sau, một nút thắng, gửi RTS → CTS → DATA → ACK; nút kia nghe RTS/CTS nên NAV.

## 4. Giản đồ lý thuyết
![Giản đồ S08](img/S08_theory.png)

*Va chạm chỉ xảy ra trên khung RTS; lần thử sau A thắng, C phải chờ. Trục thời gian là sơ đồ, không theo tỉ lệ.*

**Giản đồ nguồn–đích (cột dọc):** mỗi nút một cột, thời gian chạy từ trên xuống. Mỗi khung là một dải xiên từ bên phát sang bên nhận (màu như tia trong Qtenv), độ xiên tượng trưng trễ lan truyền; DIFS, SIFS, backoff, NAV là ô nhỏ bám bên cột; dải đỏ có dấu × là khung bị thu hỏng.

![Giản đồ cột dọc S08](img/S08_ladder.png)

## 5. Mô phỏng chạy lần lượt
Thời điểm lấy từ log mô phỏng thật (`results/timelines/`).
1. 1,000 ms: A và C cùng phát RTS cho B.
2. 1,208 ms: B thu **hỏng** (ERROR).
3. 1,209 ms: D thu hỏng RTS của C.
4. 1,429 ms: A và C hết giờ chờ CTS → RETRY cw=63.
5. 2,267 ms: A phát RTS lại; 2,269 ms C nghe A → FREEZE.
6. 2,476 ms: C thu xong RTS của A và chuyển sang NAV, backoff vẫn đóng băng.
7. 2,485 ms: B gửi CTS; 2,800 ms A phát DATA; 3,123 ms B gửi ACK.
8. 4,199 ms: C gửi RTS, rồi CTS → DATA → ACK cho C.

## 6. Quan sát trong Qtenv
Thanh trắng trên cùng: thời gian mô phỏng và ĐANG PHÁT / ĐANG CHỜ… (dấu chấm nhảy theo từng khe 20 µs: mô phỏng vẫn đang chạy, cứ đợi). Tia màu: **RTS cam, CTS tím, DATA xanh dương, ACK xanh lá**; tia tới nút đích dày và có mũi tên, gói thu hỏng thành nét đứt đỏ. Nhãn trên nút: BACKOFF, FREEZE, BUSY, NAV, TX, RX, WAIT ACK/CTS, ERROR, RETRY. NAV (cam đậm) ưu tiên hơn FREEZE khi backoff đang đóng băng mà NAV còn hiệu lực. FREEZE chỉ hiện khi backoff đóng băng vì đang nghe khung mà chưa có NAV, hoặc NAV đã hết.

- Hai tia cam (RTS) cùng xuất phát rồi tia đỏ nét đứt ở B.
- Khoảng trống sau va chạm khá dài: INET đặt NAV theo Duration của chính RTS đã phát (xem README).

## 7. Cách chạy
Nhấp đúp trong thư mục `chay_kich_ban\`: `S08_RTSCollision.cmd`, rồi bấm **Run** trong Qtenv. Lệnh cơ bản: `./run.sh Qtenv Scenario08_RTSCollision`; thêm `-r 33` cho S12, `-r 0`/`-r 1` cho lượt a/b của S10 và S11.

## 8. Câu hỏi
1. So sánh thời gian lãng phí của va chạm RTS và va chạm DATA (S04).
2. Khi nào nên bật RTS/CTS?
