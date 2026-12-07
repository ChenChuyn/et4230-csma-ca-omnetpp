# Kịch bản 11 – Trễ lan truyền

## 1. Mục đích
Thấy vì sao CSMA/CA vẫn có va chạm dù mọi nút nghe nhau: sóng cần thời gian **τ** để tới nút khác.

## 2. Topo và luồng gửi
Topo chung: A, B, C nghe nhau (A–B 300 m, A–C = B–C ≈ 522 m); C, D nghe nhau (700 m); D cách A, B ≈ 1210 m nên **không nghe A, B**.

- A và C cùng gửi B. A phát lúc 1 ms; gói của C đến sau A một khoảng δ.
- Trễ lan truyền A–C: τ ≈ 1,74 µs (522 m). Bật `backoffOptimization` để nút phát ngay khi kênh rỗi.

## 3. Cơ chế CSMA/CA
- C chỉ biết A đang phát khi sóng của A **đã tới** C.
- δ < τ: C thấy kênh rỗi và phát → va chạm tại B.
- δ > τ: C đã nghe A → hoãn → không va chạm.
- Đó là lý do khe thời gian (20 µs) phải lớn hơn trễ lan truyền tối đa.

## 4. Giản đồ lý thuyết
![Giản đồ S11](img/S11_theory.png)

*(a) δ = 1 µs < τ → hai DATA chồng lấn tại B. (b) δ = 10 µs > τ → C hoãn tới khi A xong. Trục thời gian là sơ đồ, không theo tỉ lệ.*

**Giản đồ nguồn–đích (cột dọc):** mỗi nút một cột, thời gian chạy từ trên xuống. Mỗi khung là một dải xiên từ bên phát sang bên nhận (màu như tia trong Qtenv), độ xiên tượng trưng trễ lan truyền; DIFS, SIFS, backoff, NAV là ô nhỏ bám bên cột; dải đỏ có dấu × là khung bị thu hỏng.

![Giản đồ cột dọc S11](img/S11_ladder.png)

## 5. Mô phỏng chạy lần lượt
Thời điểm lấy từ log mô phỏng thật (`results/timelines/`).
1. **Lượt a (δ = 1 µs):** 1,000 ms A phát; 1,001 ms C phát (sóng A chưa tới C).
2. 3,449 ms: B thu **hỏng**; 3,670 ms A, C hết giờ ACK → RETRY cw=63.
3. 3,872 ms: A phát lại (C đóng băng); 6,321 ms B nhận A; 7,807 ms C phát lại.
4. **Lượt b (δ = 10 µs):** 1,000 ms A phát; 1,010 ms gói của C đến, kênh đã bận → C **BUSY**.
5. 3,449 ms: B nhận A; 3,459 ms B gửi ACK.
6. 3,815 ms: C phát DATA sau DIFS; 6,264 ms B nhận C, 6,274 ms gửi ACK.

## 6. Quan sát trong Qtenv
Thanh trắng trên cùng: thời gian mô phỏng và ĐANG PHÁT / ĐANG CHỜ… (dấu chấm nhảy theo từng khe 20 µs: mô phỏng vẫn đang chạy, cứ đợi). Tia màu: **RTS cam, CTS tím, DATA xanh dương, ACK xanh lá**; tia tới nút đích dày và có mũi tên, gói thu hỏng thành nét đứt đỏ. Nhãn trên nút: BACKOFF, FREEZE, BUSY, NAV, TX, RX, WAIT ACK/CTS, ERROR, RETRY.

- Lượt a: tia của C xuất phát khi tia của A còn chưa chạm C.
- Lượt b: C đổi sang BUSY ngay khi gói đến.

## 7. Cách chạy
Nhấp đúp trong thư mục `chay_kich_ban\`: `S11a_PropagationDelay_1us.cmd` (δ = 1 µs), `S11b_PropagationDelay_10us.cmd` (δ = 10 µs), rồi bấm **Run** trong Qtenv. Hoặc dùng `./run.sh Qtenv Scenario11_PropagationDelay`.

## 8. Câu hỏi
1. Nếu khoảng cách A–C tăng gấp đôi thì τ bằng bao nhiêu?
2. Vì sao khe backoff phải dài hơn τ?
