# Kịch bản 07 – RTS/CTS chống nút ẩn

## 1. Mục đích
Thấy RTS/CTS giải quyết nút ẩn của S05: nút ẩn D nghe **CTS** của C và đặt NAV.

## 2. Topo và luồng gửi
Topo chung: A, B, C nghe nhau (A–B 300 m, A–C = B–C ≈ 522 m); C, D nghe nhau (700 m); D cách A, B ≈ 1210 m nên **không nghe A, B**.

- Như S05: A gửi C (từ 1 ms), D gửi C; mỗi nút gửi 3 gói, cách nhau 3 ms; A, D không nghe nhau. Gói đầu của D đến lúc 1,8 ms, đúng lúc C đang trả CTS cho A.
- Bật RTS/CTS cho mọi khung DATA.

## 3. Cơ chế CSMA/CA
- Bên gửi phát **RTS** ngắn xin kênh; bên nhận trả **CTS**.
- Cả RTS và CTS mang trường Duration = thời gian còn lại của cả trao đổi.
- Ai nghe CTS (kể cả nút ẩn với bên gửi) đặt **NAV** và im lặng tới hết ACK.
- Nếu có va chạm thì chỉ là va chạm RTS ngắn, không phải DATA dài.

## 4. Giản đồ lý thuyết
![Giản đồ S07](img/S07_theory.png)

*D không nghe RTS của A nhưng nghe CTS của C, nên im lặng suốt DATA và ACK. Trục thời gian là sơ đồ, không theo tỉ lệ.*

**Giản đồ nguồn–đích (cột dọc):** mỗi nút một cột, thời gian chạy từ trên xuống. Mỗi khung là một dải xiên từ bên phát sang bên nhận (màu như tia trong Qtenv), độ xiên tượng trưng trễ lan truyền; DIFS, SIFS, backoff, NAV là ô nhỏ bám bên cột; dải đỏ có dấu × là khung bị thu hỏng.

![Giản đồ cột dọc S07](img/S07_ladder.png)

## 5. Mô phỏng chạy lần lượt
Thời điểm lấy từ log mô phỏng thật (`results/timelines/`).
1. 1,350 ms: A phát RTS (≈ 207 µs) cho C.
2. 1,569 ms: C trả CTS (tia tím tới A, B và **D**).
3. 1,800 ms: gói của D đến khi D đang nghe CTS → hoãn.
4. 1,875 ms: D thu xong CTS → **NAV** tới hết trao đổi của A.
5. 1,884 ms: A phát DATA; 2,198 ms C thu thành công; 2,208 ms C gửi ACK.
6. 2,511 ms: NAV của D hết; D vẫn đang nghe ACK nên chưa đếm backoff.
7. 2,515 ms: D thu xong ACK, chờ DIFS với backoff 0 khe.
8. 2,565 ms: D gửi RTS; 2,784 ms C trả CTS; 3,100 ms D phát DATA; 3,425 ms C ACK cho D.

## 6. Quan sát trong Qtenv
Thanh trắng trên cùng: thời gian mô phỏng và ĐANG PHÁT / ĐANG CHỜ… (dấu chấm nhảy theo từng khe 20 µs: mô phỏng vẫn đang chạy, cứ đợi). Tia màu: **RTS cam, CTS tím, DATA xanh dương, ACK xanh lá**; tia tới nút đích dày và có mũi tên, gói thu hỏng thành nét đứt đỏ. Nhãn trên nút: BACKOFF, FREEZE, BUSY, NAV, TX, RX, WAIT ACK/CTS, ERROR, RETRY. NAV (cam đậm) ưu tiên hơn FREEZE khi backoff đang đóng băng mà NAV còn hiệu lực. FREEZE chỉ hiện khi backoff đóng băng vì đang nghe khung mà chưa có NAV, hoặc NAV đã hết.

- Đủ 4 màu tia: cam (RTS), tím (CTS), xanh dương (DATA), xanh lá (ACK).
- D đổi sang NAV ngay sau tia tím của C.
- Không còn tia đỏ ở C như S05.

## 7. Cách chạy
Nhấp đúp trong thư mục `chay_kich_ban\`: `S07_RTS_CTS.cmd`, rồi bấm **Run** trong Qtenv. Lệnh cơ bản: `./run.sh Qtenv Scenario07_RTS_CTS`; thêm `-r 33` cho S12, `-r 0`/`-r 1` cho lượt a/b của S10 và S11.

## 8. Câu hỏi
1. Vì sao CTS quan trọng hơn RTS trong việc chống nút ẩn?
2. RTS/CTS tốn thêm bao nhiêu thời gian cho mỗi gói?
