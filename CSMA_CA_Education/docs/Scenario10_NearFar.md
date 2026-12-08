# Kịch bản 10 – Gần–xa (bắt tín hiệu)

## 1. Mục đích
Thấy máy thu **khóa vào tín hiệu tới trước**: tín hiệu mạnh tới trước thì thắng; tín hiệu yếu tới trước thì cả hai cùng mất.

## 2. Topo và luồng gửi
Topo chung: A, B, C nghe nhau (A–B 300 m, A–C = B–C ≈ 522 m); C, D nghe nhau (700 m); D cách A, B ≈ 1210 m nên **không nghe A, B**.

- A và C cùng gửi B, mỗi nút 1 gói/vòng, 20 vòng cách nhau 20 ms. Riêng kịch bản này: A phát 40 mW, C 10 mW → tại B, A mạnh hơn C 10,8 dB.
- C phát lúc 1 ms; A phát trễ 0,1 µs (lượt a) hoặc 1,2 µs (lượt b). Trễ A–C là 1,74 µs nên không ai kịp nghe ai.

## 3. Cơ chế CSMA/CA
- Máy thu bắt đầu giải mã tín hiệu tới trước; tín hiệu tới sau chỉ là nhiễu.
- Nếu tín hiệu đang giải mã đủ mạnh so với nhiễu (SNIR đủ lớn) → thu thành công dù có chồng lấn.
- INET 4.7 không chuyển sang tín hiệu mạnh hơn tới sau (không có late capture).
- Bên thua không nhận ACK → phát lại với CW = 63.

## 4. Giản đồ lý thuyết
![Giản đồ S10](img/S10_theory.png)

*(a) A mạnh tới trước → B nhận A. (b) C yếu tới trước → B khóa vào C, C hỏng vì nhiễu mạnh của A, A bị bỏ qua. Trục thời gian là sơ đồ, không theo tỉ lệ.*

**Giản đồ nguồn–đích (cột dọc):** mỗi nút một cột, thời gian chạy từ trên xuống. Mỗi khung là một dải xiên từ bên phát sang bên nhận (màu như tia trong Qtenv), độ xiên tượng trưng trễ lan truyền; DIFS, SIFS, backoff, NAV là ô nhỏ bám bên cột; dải đỏ có dấu × là khung bị thu hỏng.

![Giản đồ cột dọc S10](img/S10_ladder.png)

## 5. Mô phỏng chạy lần lượt
Thời điểm lấy từ log mô phỏng thật (`results/timelines/`).
1. **Lượt a (0,1 µs):** 1,000 ms C phát; A phát sau 0,1 µs (cũng làm tròn thành 1,000 ms).
2. Tín hiệu A tới B trước (≈ 1,1 µs so với ≈ 1,74 µs của C) → B khóa vào A.
3. 1,313 ms: B thu **thành công** DATA của A; 1,323 ms B gửi ACK cho A.
4. 1,629 ms: C nghe xong ACK dành cho A → RETRY cw=63; 2,859 ms C phát lại.
5. **Lượt b (1,2 µs):** 1,000 ms C phát; 1,001 ms A phát (trễ 1,2 µs).
6. Tín hiệu C (yếu) tới B trước → B khóa vào C, A chỉ là nhiễu.
7. 1,314 ms: B thu **hỏng** DATA của C, không gửi ACK.
8. 1,534 ms: C hết giờ ACK → RETRY cw=63.
9. 1,535 ms: A hết giờ ACK → RETRY cw=63.
10. 1,736 ms: C phát lại; 1,738 ms A đóng băng backoff (FREEZE).
11. 2,050 ms: B nhận DATA của C; A thu xong DATA, chuyển sang NAV và vẫn đóng băng backoff; 3,535 ms A phát lại.

## 6. Quan sát trong Qtenv
Thanh trắng trên cùng: thời gian mô phỏng và ĐANG PHÁT / ĐANG CHỜ… (dấu chấm nhảy theo từng khe 20 µs: mô phỏng vẫn đang chạy, cứ đợi). Tia màu: **RTS cam, CTS tím, DATA xanh dương, ACK xanh lá**; tia tới nút đích dày và có mũi tên, gói thu hỏng thành nét đứt đỏ. Nhãn trên nút: BACKOFF, FREEZE, BUSY, NAV, TX, RX, WAIT ACK/CTS, ERROR, RETRY. NAV (cam đậm) ưu tiên hơn FREEZE khi backoff đang đóng băng mà NAV còn hiệu lực. FREEZE chỉ hiện khi backoff đóng băng vì đang nghe khung mà chưa có NAV, hoặc NAV đã hết.

- Lượt a: không có tia đỏ, B gửi ACK cho A.
- Lượt b: tia đỏ nét đứt ở B, cả A và C hiện RETRY.
- Tia của C không tới D vì C chỉ phát 10 mW, D không giải mã được C.
- A phát 40 mW nên D cảm nhận được năng lượng của A và hiện BUSY (ví dụ lượt b: 3,539 ms), dù không có tia từ A tới D.

## 7. Cách chạy
Nhấp đúp trong thư mục `chay_kich_ban\`: `S10a_NearFar_0.1us.cmd` (lượt a), `S10b_NearFar_1.2us.cmd` (lượt b), rồi bấm **Run** trong Qtenv. Lệnh cơ bản: `./run.sh Qtenv Scenario10_NearFar`; thêm `-r 33` cho S12, `-r 0`/`-r 1` cho lượt a/b của S10 và S11.

## 8. Câu hỏi
1. Vì sao chỉ lệch 1,1 µs mà kết quả hoàn toàn khác?
2. Với topo chung (cùng 20 mW), chênh lệch tại B chỉ 4,8 dB: điều gì xảy ra?
