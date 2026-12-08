# Kịch bản 01 – Kênh rỗi

## 1. Mục đích
Thấy một lần truy nhập kênh trọn vẹn khi không ai tranh chấp: DIFS → backoff → DATA → SIFS → ACK.

## 2. Topo và luồng gửi
Topo chung: A, B, C nghe nhau (A–B 300 m, A–C = B–C ≈ 522 m); C, D nghe nhau (700 m); D cách A, B ≈ 1210 m nên **không nghe A, B**.

- A gửi 1 gói (100 B) cho B lúc 1 ms. C, D không gửi.
- C nghe được cả A và B; D ở ngoài tầm, không nghe thấy gì.

## 3. Cơ chế CSMA/CA
- Trước khi phát, nút nghe kênh; kênh phải rỗi liên tục **DIFS = 50 µs**.
- Sau DIFS, nút đếm lùi **backoff** ngẫu nhiên trong [0, CW] khe (CW = 31, khe 20 µs).
- Đếm về 0 thì phát DATA.
- Bên nhận thu đúng thì chờ **SIFS = 10 µs** rồi gửi **ACK**. SIFS ngắn hơn DIFS nên ACK luôn được ưu tiên.
- Nút khác nghe được khung sẽ đặt **NAV** theo trường Duration và im lặng tới hết ACK.

## 4. Giản đồ lý thuyết
![Giản đồ S01](img/S01_theory.png)

*A rút 15 khe; C nghe DATA nên đặt NAV tới hết ACK; D không biết gì về cuộc trao đổi. Trục thời gian là sơ đồ, không theo tỉ lệ.*

**Giản đồ nguồn–đích (cột dọc):** mỗi nút một cột, thời gian chạy từ trên xuống. Mỗi khung là một dải xiên từ bên phát sang bên nhận (màu như tia trong Qtenv), độ xiên tượng trưng trễ lan truyền; DIFS, SIFS, backoff, NAV là ô nhỏ bám bên cột; dải đỏ có dấu × là khung bị thu hỏng.

![Giản đồ cột dọc S01](img/S01_ladder.png)

## 5. Mô phỏng chạy lần lượt
Thời điểm lấy từ log mô phỏng thật (`results/timelines/`).
1. 1,000 ms: gói đến A, kênh rỗi → A chờ DIFS + backoff (nhãn BACKOFF).
2. 1,350 ms: A hết 50 µs DIFS + 15 khe × 20 µs, bắt đầu phát DATA (tia xanh dương tới B và C, tia tới B dày).
3. 1,351 ms: B bắt đầu thu (RX); 1,352 ms C bắt đầu thu. D không nhận được gì.
4. 1,662 ms: A phát xong (DATA dài ≈ 312 µs), chuyển sang WAIT ACK.
5. 1,663 ms: B thu thành công; 1,664 ms C thu xong DATA và đặt NAV.
6. 1,673 ms: sau SIFS, B phát ACK (tia xanh lá tới A và C).
7. 1,978 ms: A nhận ACK → kết thúc, A về rỗi.

## 6. Quan sát trong Qtenv
Thanh trắng trên cùng: thời gian mô phỏng và ĐANG PHÁT / ĐANG CHỜ… (dấu chấm nhảy theo từng khe 20 µs: mô phỏng vẫn đang chạy, cứ đợi). Tia màu: **RTS cam, CTS tím, DATA xanh dương, ACK xanh lá**; tia tới nút đích dày và có mũi tên, gói thu hỏng thành nét đứt đỏ. Nhãn trên nút: BACKOFF, FREEZE, BUSY, NAV, TX, RX, WAIT ACK/CTS, ERROR, RETRY. NAV (cam đậm) ưu tiên hơn FREEZE khi backoff đang đóng băng mà NAV còn hiệu lực. FREEZE chỉ hiện khi backoff đóng băng vì đang nghe khung mà chưa có NAV, hoặc NAV đã hết.

- Tia DATA của A chỉ tới B và C, không tới D.
- C đổi sang NAV sau khi nghe DATA.
- Khoảng trống rất ngắn (10 µs) giữa DATA và ACK chính là SIFS.

## 7. Cách chạy
Nhấp đúp trong thư mục `chay_kich_ban\`: `S01_IdleChannel.cmd`, rồi bấm **Run** trong Qtenv. Lệnh cơ bản: `./run.sh Qtenv Scenario01_IdleChannel`; thêm `-r 33` cho S12, `-r 0`/`-r 1` cho lượt a/b của S10 và S11.

## 8. Câu hỏi
1. Tại sao B chỉ chờ SIFS mà không chờ DIFS trước khi gửi ACK?
2. Nếu A rút được 0 khe thì A phát lúc nào?
3. C không phải bên nhận, vì sao C vẫn đặt NAV?
