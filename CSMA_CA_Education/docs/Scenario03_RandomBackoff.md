# Kịch bản 03 – Backoff ngẫu nhiên và đóng băng

## 1. Mục đích
Thấy backoff ngẫu nhiên phân xử hai nút cùng muốn phát, và cơ chế **đóng băng** backoff giữ lại số khe còn lại.

## 2. Topo và luồng gửi
Topo chung: A, B, C nghe nhau (A–B 300 m, A–C = B–C ≈ 522 m); C, D nghe nhau (700 m); D cách A, B ≈ 1210 m nên **không nghe A, B**.

- A và C cùng có gói gửi B lúc 1 ms. A, B, C nghe nhau.

## 3. Cơ chế CSMA/CA
- Mỗi nút rút ngẫu nhiên số khe backoff trong [0, CW].
- Nút có số khe nhỏ hơn đếm về 0 trước và phát.
- Nút còn lại nghe thấy kênh bận → **đóng băng** bộ đếm (giữ số khe còn lại).
- Khi kênh rỗi lại: chờ DIFS rồi **đếm tiếp** số khe còn lại, không rút số mới.
- Nhờ vậy nút đã chờ lâu sẽ dần được ưu tiên (công bằng).

## 4. Giản đồ lý thuyết
![Giản đồ S03](img/S03_theory.png)

*A rút 3 khe, C rút 20 khe; C đóng băng còn 17 khe và dùng tiếp 17 khe đó. Trục thời gian là sơ đồ, không theo tỉ lệ.*

**Giản đồ nguồn–đích (cột dọc):** mỗi nút một cột, thời gian chạy từ trên xuống. Mỗi khung là một dải xiên từ bên phát sang bên nhận (màu như tia trong Qtenv), độ xiên tượng trưng trễ lan truyền; DIFS, SIFS, backoff, NAV là ô nhỏ bám bên cột; dải đỏ có dấu × là khung bị thu hỏng.

![Giản đồ cột dọc S03](img/S03_ladder.png)

## 5. Mô phỏng chạy lần lượt
Thời điểm lấy từ log mô phỏng thật (`results/timelines/`).
1. 1,000 ms: A và C cùng bắt đầu DIFS + backoff.
2. 1,110 ms: A hết 3 khe, phát DATA cho B.
3. ≈ 1,112 ms: C nghe A → **FREEZE**, còn 17 khe.
4. 1,423 ms: B thu xong DATA; 1,424 ms C thu xong DATA, chuyển từ FREEZE sang NAV.
5. 1,433 ms: B gửi ACK; 1,738 ms A nhận ACK.
6. 1,739 ms: C chờ DIFS rồi đếm tiếp 17 khe (50 µs + 17 × 20 µs = 390 µs).
7. 2,129 ms: C phát DATA; 2,442 ms B nhận DATA của C.
8. 2,452 ms: B gửi ACK cho C; 2,758 ms C nhận ACK.

## 6. Quan sát trong Qtenv
Thanh trắng trên cùng: thời gian mô phỏng và ĐANG PHÁT / ĐANG CHỜ… (dấu chấm nhảy theo từng khe 20 µs: mô phỏng vẫn đang chạy, cứ đợi). Tia màu: **RTS cam, CTS tím, DATA xanh dương, ACK xanh lá**; tia tới nút đích dày và có mũi tên, gói thu hỏng thành nét đứt đỏ. Nhãn trên nút: BACKOFF, FREEZE, BUSY, NAV, TX, RX, WAIT ACK/CTS, ERROR, RETRY. NAV (cam đậm) ưu tiên hơn FREEZE khi backoff đang đóng băng mà NAV còn hiệu lực. FREEZE chỉ hiện khi backoff đóng băng vì đang nghe khung mà chưa có NAV, hoặc NAV đã hết.

- C chuyển từ BACKOFF sang FREEZE khi tia DATA của A tới C, rồi sang NAV khi thu xong DATA; backoff vẫn đóng băng.
- Thời gian chờ thứ hai của C ngắn hơn lần đầu vì chỉ còn 17 khe.

## 7. Cách chạy
Nhấp đúp trong thư mục `chay_kich_ban\`: `S03_RandomBackoff.cmd`, rồi bấm **Run** trong Qtenv. Lệnh cơ bản: `./run.sh Qtenv Scenario03_RandomBackoff`; thêm `-r 33` cho S12, `-r 0`/`-r 1` cho lượt a/b của S10 và S11.

## 8. Câu hỏi
1. Nếu C rút số mới sau khi kênh rỗi thì điều gì có thể xảy ra với C?
2. Thời gian C chờ lần hai (390 µs) gồm những phần nào?
