# Kịch bản 02 – Kênh bận

## 1. Mục đích
Thấy quy tắc *nghe trước khi nói*: nút có gói khi kênh đang bận phải hoãn, chờ kênh rỗi rồi mới DIFS + backoff.

## 2. Topo và luồng gửi
Topo chung: A, B, C nghe nhau (A–B 300 m, A–C = B–C ≈ 522 m); C, D nghe nhau (700 m); D cách A, B ≈ 1210 m nên **không nghe A, B**.

- A gửi B lúc 1 ms; C gửi B lúc 1,4 ms (khi A đang phát).
- A, B, C nghe nhau. D chỉ nghe C.

## 3. Cơ chế CSMA/CA
- Cảm nhận sóng mang (CCA): năng lượng trên kênh vượt ngưỡng → kênh **bận**.
- Có gói mà kênh bận → **hoãn** (defer), không phát.
- Kênh rỗi trở lại (sau DATA và ACK của người khác) → chờ DIFS rồi mới đếm backoff.
- Nghe được DATA của người khác → đặt NAV tới hết ACK.

## 4. Giản đồ lý thuyết
![Giản đồ S02](img/S02_theory.png)

*Gói của C đến giữa lúc A đang phát DATA; C hoãn, rồi chờ DIFS + 20 khe backoff. Trục thời gian là sơ đồ, không theo tỉ lệ.*

**Giản đồ nguồn–đích (cột dọc):** mỗi nút một cột, thời gian chạy từ trên xuống. Mỗi khung là một dải xiên từ bên phát sang bên nhận (màu như tia trong Qtenv), độ xiên tượng trưng trễ lan truyền; DIFS, SIFS, backoff, NAV là ô nhỏ bám bên cột; dải đỏ có dấu × là khung bị thu hỏng.

![Giản đồ cột dọc S02](img/S02_ladder.png)

## 5. Mô phỏng chạy lần lượt
Thời điểm lấy từ log mô phỏng thật (`results/timelines/`).
1. 1,230 ms: A (backoff 9 khe) phát DATA cho B.
2. 1,400 ms: gói của C đến, kênh bận → C **BUSY** (hoãn).
3. 1,543 ms: B thu xong DATA của A; 1,544 ms C thu xong DATA, đặt NAV và đóng băng backoff (nhãn NAV).
4. 1,553 ms: B gửi ACK; 1,858 ms A nhận ACK.
5. 1,859 ms: kênh rỗi, C bắt đầu DIFS + backoff (20 khe).
6. 2,309 ms: C phát DATA cho B (tia tới A, B và cả D).
7. 2,622 ms: B thu thành công DATA của C.
8. 2,623 ms: D thu xong DATA của C và đặt NAV.
9. 2,632 ms: B gửi ACK cho C; 2,938 ms C nhận ACK.

## 6. Quan sát trong Qtenv
Thanh trắng trên cùng: thời gian mô phỏng và ĐANG PHÁT / ĐANG CHỜ… (dấu chấm nhảy theo từng khe 20 µs: mô phỏng vẫn đang chạy, cứ đợi). Tia màu: **RTS cam, CTS tím, DATA xanh dương, ACK xanh lá**; tia tới nút đích dày và có mũi tên, gói thu hỏng thành nét đứt đỏ. Nhãn trên nút: BACKOFF, FREEZE, BUSY, NAV, TX, RX, WAIT ACK/CTS, ERROR, RETRY. NAV (cam đậm) ưu tiên hơn FREEZE khi backoff đang đóng băng mà NAV còn hiệu lực. FREEZE chỉ hiện khi backoff đóng băng vì đang nghe khung mà chưa có NAV, hoặc NAV đã hết.

- C hiện BUSY trong lúc tia DATA của A còn đang chạy.
- DATA của C có tia tới D, còn DATA của A thì không.

## 7. Cách chạy
Nhấp đúp trong thư mục `chay_kich_ban\`: `S02_BusyChannel.cmd`, rồi bấm **Run** trong Qtenv. Lệnh cơ bản: `./run.sh Qtenv Scenario02_BusyChannel`; thêm `-r 33` cho S12, `-r 0`/`-r 1` cho lượt a/b của S10 và S11.

## 8. Câu hỏi
1. Vì sao C không phát ngay khi gói đến lúc 1,4 ms?
2. D có biết A đang phát không? Vì sao?
3. Sau khi kênh rỗi, tại sao C vẫn phải chờ backoff chứ không phát ngay?
