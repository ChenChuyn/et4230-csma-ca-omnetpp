# Kịch bản 06 – Nút lộ

## 1. Mục đích
Thấy hành vi *nghe thấy bận thì hoãn* làm một nút phải chờ dù đích của nó ở chỗ khác: **nút lộ**.

## 2. Topo và luồng gửi
Topo chung: A, B, C nghe nhau (A–B 300 m, A–C = B–C ≈ 522 m); C, D nghe nhau (700 m); D cách A, B ≈ 1210 m nên **không nghe A, B**.

- B gửi A từ 1 ms; C muốn gửi D từ 1,5 ms (khi B đang phát). Mỗi nút gửi 5 gói, cách nhau 1 ms.
- C nghe B (522 m). D ở ngoài vùng của B.

## 3. Cơ chế CSMA/CA
- C cảm nhận được sóng của B → kênh bận → C hoãn.
- Nhưng đích của C là D, ở ngoài vùng của B: phát cho D không làm hỏng việc D nhận.
- Đó là **nút lộ**: lãng phí cơ hội phát song song.
- Trong topo này A cũng nghe C, nên việc C hoãn **không hoàn toàn thừa** (C có thể gây nhiễu tại A). Kịch bản chỉ minh họa hành vi hoãn; topo này không tách được một lượt đối chứng.

## 4. Giản đồ lý thuyết
![Giản đồ S06](img/S06_theory.png)

*C chờ B phát xong DATA và nhận ACK rồi mới tới lượt mình gửi D. Trục thời gian là sơ đồ, không theo tỉ lệ.*

**Giản đồ nguồn–đích (cột dọc):** mỗi nút một cột, thời gian chạy từ trên xuống. Mỗi khung là một dải xiên từ bên phát sang bên nhận (màu như tia trong Qtenv), độ xiên tượng trưng trễ lan truyền; DIFS, SIFS, backoff, NAV là ô nhỏ bám bên cột; dải đỏ có dấu × là khung bị thu hỏng.

![Giản đồ cột dọc S06](img/S06_ladder.png)

## 5. Mô phỏng chạy lần lượt
Thời điểm lấy từ log mô phỏng thật (`results/timelines/`).
1. 1,350 ms: B phát DATA cho A (tia tới A và C).
2. 1,500 ms: gói của C đến, kênh bận → C **BUSY** (bị lộ).
3. 1,663 ms: A thu xong DATA của B.
4. 1,664 ms: C thu xong DATA và đặt NAV.
5. 1,673 ms: A gửi ACK cho B.
6. 1,979 ms: C thu xong ACK, chờ DIFS; C rút 0 khe.
7. 2,029 ms: C phát DATA cho D (tia tới A, B, D); 2,030 ms B đang backoff cho gói tiếp theo nên FREEZE.
8. 2,342 ms: B thu xong DATA của C và chuyển sang NAV, backoff vẫn đóng băng.
9. 2,343 ms: D thu thành công; 2,353 ms D gửi ACK cho C.

## 6. Quan sát trong Qtenv
Thanh trắng trên cùng: thời gian mô phỏng và ĐANG PHÁT / ĐANG CHỜ… (dấu chấm nhảy theo từng khe 20 µs: mô phỏng vẫn đang chạy, cứ đợi). Tia màu: **RTS cam, CTS tím, DATA xanh dương, ACK xanh lá**; tia tới nút đích dày và có mũi tên, gói thu hỏng thành nét đứt đỏ. Nhãn trên nút: BACKOFF, FREEZE, BUSY, NAV, TX, RX, WAIT ACK/CTS, ERROR, RETRY. NAV (cam đậm) ưu tiên hơn FREEZE khi backoff đang đóng băng mà NAV còn hiệu lực. FREEZE chỉ hiện khi backoff đóng băng vì đang nghe khung mà chưa có NAV, hoặc NAV đã hết.

- C hiện BUSY dù tia của B không tới D.
- Tia ACK của D chỉ tới C (D không nghe A, B).

## 7. Cách chạy
Nhấp đúp trong thư mục `chay_kich_ban\`: `S06_ExposedTerminal.cmd`, rồi bấm **Run** trong Qtenv. Lệnh cơ bản: `./run.sh Qtenv Scenario06_ExposedTerminal`; thêm `-r 33` cho S12, `-r 0`/`-r 1` cho lượt a/b của S10 và S11.

## 8. Câu hỏi
1. Nút lộ khác nút ẩn ở điểm nào?
2. RTS/CTS có giúp C phát song song với B không? Vì sao?
