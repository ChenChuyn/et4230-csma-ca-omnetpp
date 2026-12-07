# Kịch bản 12 – Tải nặng, nhiều nguồn

## 1. Mục đích
Thấy CSMA/CA khi nhiều nút liên tục có gói: tranh chấp, đóng băng, va chạm và CW tăng; nút ẩn làm tình hình tệ hơn.

## 2. Topo và luồng gửi
Topo chung: A, B, C nghe nhau (A–B 300 m, A–C = B–C ≈ 522 m); C, D nghe nhau (700 m); D cách A, B ≈ 1210 m nên **không nghe A, B**.

- Lượt minh họa: A, B, D cùng gửi C liên tục (tải bão hòa), bắt đầu 1 ms, 2 ms, 3 ms.
- A và B nghe nhau; D không nghe A, B (nút ẩn với cả hai).

## 3. Cơ chế CSMA/CA
- A và B nghe nhau → luân phiên: một bên phát thì bên kia đóng băng backoff.
- D không nghe A, B → D phát đè lên A hoặc B → va chạm tại C.
- Mỗi lần va chạm CW tăng gấp đôi, thời gian chờ dài ra, thông lượng giảm.
- Khi tải nặng, va chạm do nút ẩn gần như liên tục nếu không bật RTS/CTS.

## 4. Giản đồ lý thuyết
![Giản đồ S12](img/S12_theory.png)

*A phát, B nghe thấy nên hoãn; D không nghe A nên phát đè → C thu hỏng; sau đó B và D lại chồng lấn. Trục thời gian là sơ đồ, không theo tỉ lệ.*

**Giản đồ nguồn–đích (cột dọc):** mỗi nút một cột, thời gian chạy từ trên xuống. Mỗi khung là một dải xiên từ bên phát sang bên nhận (màu như tia trong Qtenv), độ xiên tượng trưng trễ lan truyền; DIFS, SIFS, backoff, NAV là ô nhỏ bám bên cột; dải đỏ có dấu × là khung bị thu hỏng.

![Giản đồ cột dọc S12](img/S12_ladder.png)

## 5. Mô phỏng chạy lần lượt
Thời điểm lấy từ log mô phỏng thật (`results/timelines/`).
1. 1,470 ms: A phát DATA cho C.
2. 2,000 ms: gói của B đến, B nghe A → BUSY.
3. 3,150 ms: D (không nghe A) phát DATA → chồng lấn với A tại C.
4. 3,920 ms: C thu **hỏng** DATA của A; 4,140 ms A RETRY cw=63.
5. 4,663 ms: B phát (A đóng băng); 5,962 ms D phát lại → lại chồng lấn với B.
6. 7,113 ms: C thu hỏng DATA của B; 7,576 ms A phát lại, 10,134 ms D phát đè … tiếp diễn.

## 6. Quan sát trong Qtenv
Thanh trắng trên cùng: thời gian mô phỏng và ĐANG PHÁT / ĐANG CHỜ… (dấu chấm nhảy theo từng khe 20 µs: mô phỏng vẫn đang chạy, cứ đợi). Tia màu: **RTS cam, CTS tím, DATA xanh dương, ACK xanh lá**; tia tới nút đích dày và có mũi tên, gói thu hỏng thành nét đứt đỏ. Nhãn trên nút: BACKOFF, FREEZE, BUSY, NAV, TX, RX, WAIT ACK/CTS, ERROR, RETRY.

- A và B gần như không bao giờ phát cùng lúc (luân phiên).
- Tia đỏ nét đứt xuất hiện liên tục ở C.
- Nhãn cw trên các nút tăng dần.

## 7. Cách chạy
Nhấp đúp trong thư mục `chay_kich_ban\`: `S12_Saturation.cmd`, rồi bấm **Run** trong Qtenv. Hoặc dùng `./run.sh Qtenv Scenario12_Saturation`.

## 8. Câu hỏi
1. Vì sao A và B ít khi va chạm với nhau còn D thì va chạm liên tục?
2. Bật RTS/CTS sẽ thay đổi điều gì ở kịch bản này?
