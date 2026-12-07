# Kịch bản 06 – Nút lộ

## 1. Mục đích
Thấy hành vi *nghe thấy bận thì hoãn* làm một nút phải chờ dù đích của nó ở chỗ khác: **nút lộ**.

## 2. Topo và luồng gửi
Topo chung: A, B, C nghe nhau (A–B 300 m, A–C = B–C ≈ 522 m); C, D nghe nhau (700 m); D cách A, B ≈ 1210 m nên **không nghe A, B**.

- B gửi A lúc 1 ms; C muốn gửi D lúc 1,8 ms.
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
2. 1,800 ms: gói của C đến, kênh bận → C **BUSY** (bị lộ).
3. 3,799 ms: A thu xong; 3,809 ms A gửi ACK cho B; C đặt NAV.
4. 4,115 ms: kênh rỗi → C DIFS + backoff.
5. 4,165 ms: C phát DATA cho D (tia tới A, B, D); B có gói tiếp theo nên FREEZE.
6. 6,615 ms: D thu thành công; 6,625 ms D gửi ACK cho C.

## 6. Quan sát trong Qtenv
Thanh trắng trên cùng: thời gian mô phỏng và ĐANG PHÁT / ĐANG CHỜ… (dấu chấm nhảy theo từng khe 20 µs: mô phỏng vẫn đang chạy, cứ đợi). Tia màu: **RTS cam, CTS tím, DATA xanh dương, ACK xanh lá**; tia tới nút đích dày và có mũi tên, gói thu hỏng thành nét đứt đỏ. Nhãn trên nút: BACKOFF, FREEZE, BUSY, NAV, TX, RX, WAIT ACK/CTS, ERROR, RETRY.

- C hiện BUSY dù tia của B không tới D.
- Tia ACK của D chỉ tới C (D không nghe A, B).

## 7. Cách chạy
Nhấp đúp trong thư mục `chay_kich_ban\`: `S06_ExposedTerminal.cmd`, rồi bấm **Run** trong Qtenv. Hoặc dùng `./run.sh Qtenv Scenario06_ExposedTerminal`.

## 8. Câu hỏi
1. Nút lộ khác nút ẩn ở điểm nào?
2. RTS/CTS có giúp C phát song song với B không? Vì sao?
