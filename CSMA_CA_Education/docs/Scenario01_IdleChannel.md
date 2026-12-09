# Kịch bản 01 – Kênh rỗi

## 1. Mục đích
Thấy một lần truy nhập kênh trọn vẹn của CSMA/CA khi không ai tranh chấp: DIFS → backoff → RTS → CTS → DATA → ACK.

## 2. Topo và luồng gửi
Topo chung: A, B, C nghe nhau (A–B 300 m, A–C = B–C ≈ 522 m); C, D nghe nhau (700 m); D cách A, B ≈ 1210 m nên **không nghe A, B**.

- A gửi 1 gói (100 B) cho B lúc 1 ms. C, D không gửi.
- C nghe được cả A và B; D ở ngoài tầm, không nghe thấy gì.

## 3. Cơ chế CSMA/CA
- Trước khi phát, nút nghe kênh; kênh phải rỗi liên tục **DIFS = 50 µs**.
- Sau DIFS, nút đếm lùi **backoff** ngẫu nhiên trong [0, CW] khe (CW = 31, khe 20 µs).
- Đếm về 0 thì phát **RTS** xin kênh; bên nhận chờ **SIFS = 10 µs** rồi trả **CTS**.
- Có CTS, bên gửi chờ SIFS rồi phát **DATA**; bên nhận chờ SIFS rồi gửi **ACK**. SIFS ngắn hơn DIFS nên không ai chen vào giữa.
- Nút khác nghe được RTS/CTS/DATA đặt **NAV** theo trường Duration và im lặng tới hết ACK.

## 4. Giản đồ lý thuyết
![Giản đồ S01](img/S01_theory.png)

*A rút 15 khe, phát RTS; B trả CTS; A phát DATA; B trả ACK. C nghe RTS nên đặt NAV tới hết ACK; D không biết gì. Trục thời gian là sơ đồ, không theo tỉ lệ.*

**Giản đồ nguồn–đích (cột dọc):** mỗi nút một cột, thời gian chạy từ trên xuống. Mỗi khung là một dải xiên từ bên phát sang bên nhận (màu như tia trong Qtenv), độ xiên tượng trưng trễ lan truyền; DIFS, SIFS, backoff, NAV là ô nhỏ bám bên cột; dải đỏ có dấu × là khung bị thu hỏng.

![Giản đồ cột dọc S01](img/S01_ladder.png)

## 5. Mô phỏng chạy lần lượt
Thời điểm lấy từ log mô phỏng thật (`results/timelines/`).
1. 1,000 ms: gói đến A (A: `muốn phát → B`), kênh rỗi → A chờ DIFS + backoff (BACKOFF).
2. 1,350 ms: A hết 50 µs DIFS + 15 khe × 20 µs, phát **RTS** (≈ 272 µs, tia cam tới B và C).
3. 1,622 ms: A phát xong RTS → WAIT CTS; 1,624 ms C thu xong RTS → **NAV**.
4. 1,633 ms: sau SIFS, B phát **CTS** (tia tím tới A và C).
5. 1,948 ms: sau SIFS, A phát **DATA** (≈ 312 µs).
6. 2,261 ms: B thu thành công DATA; 2,271 ms B gửi **ACK**.
7. 2,576 ms: A nhận ACK → kết thúc, A về `không có gói`.

## 6. Quan sát trong Qtenv
Thanh trắng trên cùng: thời gian mô phỏng, ĐANG PHÁT / ĐANG CHỜ… (dấu chấm nhảy theo từng khe 20 µs: mô phỏng vẫn đang chạy, cứ đợi), rồi trạng thái **cả 4 nút** lúc đó, kèm `[muốn phát→X]` nếu nút có gói chờ gửi cho X. Dưới mỗi nút có 2 dòng. Dòng 1 là trạng thái MAC kèm **đồng hồ đếm ngược**: `DIFS còn 30 µs, rồi 15 khe`, `BACKOFF còn 12 khe`, `FREEZE, giữ 17 khe`, `NAV còn 650 µs`, `WAIT CTS, hết giờ sau 180 µs` (hết giờ CTS/ACK = SIFS + 1 khe + 192 µs PLCP = 222 µs sau cuối khung), `SIFS` (giữa các khung của chính trao đổi, kể cả bên nhận trước khi trả CTS/ACK), `TX RTS/CTS/DATA/ACK`, `RX`, `BUSY`, `ERROR`. Đồng hồ WAIT là hạn để **bắt đầu thu** phản hồi; đã bắt đầu thu thì hiện `(đang thu)` và chờ thu xong. Khi hết giờ thật, nút hiện `CTS TIMEOUT` / `ACK TIMEOUT` (thêm `(ACK thu hỏng)` hoặc `(thu khung khác)` nếu nguyên nhân là vậy) kèm đồng hồ NAV/DIFS/backoff của lần phát lại, dòng dưới, ví dụ `CTS TIMEOUT` rồi `BACKOFF còn 40 khe`; `cw=63` hiện khi CW đã tăng. Dòng 2: `muốn phát → X` hoặc `không có gói`. Tia màu: **RTS cam, CTS tím, DATA xanh dương, ACK xanh lá**; tia tới nút đích dày và có mũi tên, gói thu hỏng thành nét đứt đỏ. NAV (cam đậm) ưu tiên hơn FREEZE khi backoff đang đóng băng mà NAV còn hiệu lực.

- Đủ 4 màu tia theo thứ tự cam → tím → xanh dương → xanh lá.
- C đổi sang NAV ngay sau RTS của A.
- Khoảng trống ngắn (10 µs) giữa các khung là SIFS.

## 7. Cách chạy
Nhấp đúp trong thư mục `chay_kich_ban\`: `S01_IdleChannel.cmd`, rồi bấm **Run** trong Qtenv. Lệnh cơ bản: `./run.sh Qtenv Scenario01_IdleChannel`; thêm `-r 33` cho S12, `-r 0`/`-r 1` cho lượt a/b của S10 và S11.

## 8. Câu hỏi
1. Tại sao B chỉ chờ SIFS mà không chờ DIFS trước khi gửi CTS và ACK?
2. Nếu A rút được 0 khe thì A phát RTS lúc nào?
3. C không phải bên nhận, vì sao C vẫn đặt NAV?
