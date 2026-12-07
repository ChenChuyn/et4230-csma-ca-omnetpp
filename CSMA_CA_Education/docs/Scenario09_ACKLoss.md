# Kịch bản 09 – Mất ACK và lọc bản trùng

## 1. Mục đích
Thấy cơ chế tin cậy của 802.11: không nhận ACK thì phát lại; bên nhận dùng số thứ tự để **lọc bản trùng**.

## 2. Topo và luồng gửi
Topo chung: A, B, C nghe nhau (A–B 300 m, A–C = B–C ≈ 522 m); C, D nghe nhau (700 m); D cách A, B ≈ 1210 m nên **không nghe A, B**.

- A gửi 1 gói cho B lúc 1 ms.
- Riêng bộ thu của A bị làm kém đi (lỗi có kiểm soát) để ACK từ B tới A bị hỏng.

## 3. Cơ chế CSMA/CA
- Mỗi khung DATA có **số thứ tự** (SeqNo).
- Bên gửi không nhận được ACK → hết giờ → CW nhân đôi → phát lại **cùng SeqNo**, bật cờ **Retry**.
- Bên nhận đã có gói đó → nhận bản trùng, **bỏ đi**, nhưng vẫn gửi ACK.
- Ứng dụng ở B chỉ nhận gói một lần.

## 4. Giản đồ lý thuyết
![Giản đồ S09](img/S09_theory.png)

*DATA tới B thành công nhưng ACK hỏng ở A; A phát lại, B loại bản trùng. Trục thời gian là sơ đồ, không theo tỉ lệ.*

**Giản đồ nguồn–đích (cột dọc):** mỗi nút một cột, thời gian chạy từ trên xuống. Mỗi khung là một dải xiên từ bên phát sang bên nhận (màu như tia trong Qtenv), độ xiên tượng trưng trễ lan truyền; DIFS, SIFS, backoff, NAV là ô nhỏ bám bên cột; dải đỏ có dấu × là khung bị thu hỏng.

![Giản đồ cột dọc S09](img/S09_ladder.png)

## 5. Mô phỏng chạy lần lượt
Thời điểm lấy từ log mô phỏng thật (`results/timelines/`).
1. 1,630 ms: A phát DATA (Retry = 0).
2. 4,079 ms: B thu thành công, giao gói lên ứng dụng; 4,089 ms B gửi ACK.
3. 4,282 ms: A thu ACK **hỏng**; 4,300 ms A hết giờ → RETRY cw=63.
4. 4,744 ms: A phát lại cùng SeqNo, cờ Retry = 1.
5. 7,193 ms: B nhận bản trùng → **bỏ đi** (log: Dropping duplicate packet); 7,203 ms B vẫn gửi ACK.
6. 7,508 ms: A nhận ACK → kết thúc.

## 6. Quan sát trong Qtenv
Thanh trắng trên cùng: thời gian mô phỏng và ĐANG PHÁT / ĐANG CHỜ… (dấu chấm nhảy theo từng khe 20 µs: mô phỏng vẫn đang chạy, cứ đợi). Tia màu: **RTS cam, CTS tím, DATA xanh dương, ACK xanh lá**; tia tới nút đích dày và có mũi tên, gói thu hỏng thành nét đứt đỏ. Nhãn trên nút: BACKOFF, FREEZE, BUSY, NAV, TX, RX, WAIT ACK/CTS, ERROR, RETRY.

- Tia ACK xanh lá của B tới A nhưng A vẫn chuyển sang RETRY.
- B nhận hai lần DATA nhưng ứng dụng ở B chỉ đếm 1 gói.

## 7. Cách chạy
Nhấp đúp trong thư mục `chay_kich_ban\`: `S09_ACKLoss.cmd`, rồi bấm **Run** trong Qtenv. Hoặc dùng `./run.sh Qtenv Scenario09_ACKLoss`.

## 8. Câu hỏi
1. Nếu B không lọc bản trùng thì ứng dụng sẽ gặp vấn đề gì?
2. Vì sao B vẫn phải gửi ACK cho bản trùng?
