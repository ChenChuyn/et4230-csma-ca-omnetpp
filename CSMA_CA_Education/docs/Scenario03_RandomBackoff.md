# Kịch bản 03 – Backoff ngẫu nhiên và đóng băng

## 1. Mục đích
Thấy backoff ngẫu nhiên phân xử hai nút cùng muốn phát, và cơ chế **đóng băng** backoff giữ lại số khe còn lại.

## 2. Topo và luồng gửi
Topo chung: A, B, C nghe nhau (A–B 300 m, A–C = B–C ≈ 522 m); C, D nghe nhau (700 m); D cách A, B ≈ 1210 m nên **không nghe A, B**.

- A và C cùng có gói gửi B lúc 1 ms. A, B, C nghe nhau.

## 3. Cơ chế CSMA/CA
- Mỗi nút rút ngẫu nhiên số khe backoff trong [0, CW].
- Nút có số khe nhỏ hơn đếm về 0 trước và phát RTS.
- Nút còn lại nghe thấy kênh bận → **đóng băng** bộ đếm (giữ số khe còn lại), rồi NAV theo RTS.
- Khi kênh rỗi lại: chờ DIFS rồi **đếm tiếp** số khe còn lại, không rút số mới.
- Nhờ vậy nút đã chờ lâu sẽ dần được ưu tiên (công bằng).

## 4. Giản đồ lý thuyết
![Giản đồ S03](img/S03_theory.png)

*A rút 3 khe, C rút 20 khe; C đóng băng còn 17 khe và dùng tiếp 17 khe đó. Trục thời gian là sơ đồ, không theo tỉ lệ.*

**Giản đồ nguồn–đích (cột dọc):** mỗi nút một cột, thời gian chạy từ trên xuống. Mỗi khung là một dải xiên từ bên phát sang bên nhận (màu như tia trong Qtenv), độ xiên tượng trưng trễ lan truyền; DIFS, SIFS, backoff, NAV là ô nhỏ bám bên cột; dải đỏ có dấu × là khung bị thu hỏng.

![Giản đồ cột dọc S03](img/S03_ladder.png)

## 5. Mô phỏng chạy lần lượt
Thời điểm lấy từ log mô phỏng thật (`results/timelines/`).
1. 1,000 ms: A và C cùng `muốn phát → B`, cùng bắt đầu DIFS + backoff.
2. 1,110 ms: A hết 3 khe, phát RTS cho B.
3. 1,112 ms: C nghe A → **FREEZE**, còn 17 khe.
4. 1,384 ms: C thu xong RTS của A → NAV (backoff vẫn đóng băng).
5. 1,393 ms: B gửi CTS; 1,708 ms A phát DATA; 2,031 ms B gửi ACK; 2,336 ms A nhận ACK.
6. 2,337 ms: C chờ DIFS rồi đếm tiếp 17 khe (50 µs + 17 × 20 µs = 390 µs).
7. 2,727 ms: C phát RTS; 3,010 ms B gửi CTS; 3,326 ms C phát DATA; 3,650 ms B gửi ACK; 3,956 ms C nhận ACK.

## 6. Quan sát trong Qtenv
Thanh trắng trên cùng: thời gian mô phỏng, ĐANG PHÁT / ĐANG CHỜ… (dấu chấm nhảy theo từng khe 20 µs: mô phỏng vẫn đang chạy, cứ đợi), rồi trạng thái **cả 4 nút** lúc đó, kèm `[muốn phát→X]` nếu nút có gói chờ gửi cho X. Dưới mỗi nút có 2 dòng. Dòng 1 là trạng thái MAC kèm **đồng hồ đếm ngược**: `DIFS còn 30 µs, rồi 15 khe`, `BACKOFF còn 12 khe`, `FREEZE, giữ 17 khe`, `NAV còn 650 µs`, `WAIT CTS, hết giờ sau 180 µs` (hết giờ CTS/ACK = SIFS + 1 khe + 192 µs PLCP = 222 µs sau cuối khung), `SIFS` (giữa các khung của chính trao đổi, kể cả bên nhận trước khi trả CTS/ACK), `TX RTS/CTS/DATA/ACK`, `RX`, `BUSY`, `ERROR`. Đồng hồ WAIT là hạn để **bắt đầu thu** phản hồi; đã bắt đầu thu thì hiện `(đang thu)` và chờ thu xong. Khi hết giờ thật, nút hiện `CTS TIMEOUT` / `ACK TIMEOUT` (thêm `(ACK thu hỏng)` hoặc `(thu khung khác)` nếu nguyên nhân là vậy) kèm đồng hồ NAV/DIFS/backoff của lần phát lại, dòng dưới, ví dụ `CTS TIMEOUT` rồi `BACKOFF còn 40 khe`; `cw=63` hiện khi CW đã tăng. Dòng 2: `muốn phát → X` hoặc `không có gói`. Tia màu: **RTS cam, CTS tím, DATA xanh dương, ACK xanh lá**; tia tới nút đích dày và có mũi tên, gói thu hỏng thành nét đứt đỏ. NAV (cam đậm) ưu tiên hơn FREEZE khi backoff đang đóng băng mà NAV còn hiệu lực.

- C chuyển BACKOFF → FREEZE khi tia RTS của A tới C, rồi NAV khi thu xong RTS; backoff vẫn đóng băng.
- Thời gian chờ thứ hai của C ngắn hơn lần đầu vì chỉ còn 17 khe.

## 7. Cách chạy
Nhấp đúp trong thư mục `chay_kich_ban\`: `S03_RandomBackoff.cmd`, rồi bấm **Run** trong Qtenv. Lệnh cơ bản: `./run.sh Qtenv Scenario03_RandomBackoff`; thêm `-r 33` cho S12, `-r 0`/`-r 1` cho lượt a/b của S10 và S11.

## 8. Câu hỏi
1. Nếu C rút số mới sau khi kênh rỗi thì điều gì có thể xảy ra với C?
2. Thời gian C chờ lần hai (390 µs) gồm những phần nào?
