# Kịch bản 04 – Va chạm và nhân đôi CW

## 1. Mục đích
Thấy va chạm thật khi hai nút trùng khe backoff, không có ACK, và cơ chế **nhân đôi CW** rồi phát lại.

## 2. Topo và luồng gửi
Topo chung: A, B, C nghe nhau (A–B 300 m, A–C = B–C ≈ 522 m); C, D nghe nhau (700 m); D cách A, B ≈ 1210 m nên **không nghe A, B**.

- A và C cùng gửi B lúc 1 ms. A, B, C nghe nhau.
- Seed được chọn để A và C rút **cùng 13 khe**.

## 3. Cơ chế CSMA/CA
- Hai nút đếm về 0 cùng lúc → phát cùng lúc → hai DATA chồng lấn tại B.
- B thu hỏng (SNIR thấp) nên không gửi ACK.
- Bên gửi không nhận ACK trong thời gian chờ → coi là thất bại.
- **CW nhân đôi**: 31 → 63 (tối đa 1023), rút backoff mới trong khoảng rộng hơn → khó trùng lại.
- Phát lại thành công thì CW trở về 31.

## 4. Giản đồ lý thuyết
![Giản đồ S04](img/S04_theory.png)

*Cùng 13 khe → va chạm tại B; cả hai hết giờ ACK, CW = 63; C rút số nhỏ hơn nên phát lại trước. Trục thời gian là sơ đồ, không theo tỉ lệ.*

**Giản đồ nguồn–đích (cột dọc):** mỗi nút một cột, thời gian chạy từ trên xuống. Mỗi khung là một dải xiên từ bên phát sang bên nhận (màu như tia trong Qtenv), độ xiên tượng trưng trễ lan truyền; DIFS, SIFS, backoff, NAV là ô nhỏ bám bên cột; dải đỏ có dấu × là khung bị thu hỏng.

![Giản đồ cột dọc S04](img/S04_ladder.png)

## 5. Mô phỏng chạy lần lượt
Thời điểm lấy từ log mô phỏng thật (`results/timelines/`).
1. 1,310 ms: A và C cùng phát DATA (50 µs + 13 × 20 µs).
2. 1,623 ms: B thu **hỏng** (ERROR, tia đỏ nét đứt).
3. 1,624 ms: D thu hỏng DATA của C.
4. 1,844 ms: A và C hết giờ chờ ACK → **RETRY cw=63**.
5. 2,026 ms: C phát lại trước; 2,028 ms A nghe C → FREEZE.
6. 2,340 ms: B nhận DATA của C; A thu xong DATA và chuyển sang NAV, backoff vẫn đóng băng.
7. 2,350 ms: B gửi ACK cho C; 2,655 ms C nhận ACK.
8. 3,125 ms: A đếm hết phần còn lại, phát lại DATA; 3,438 ms B nhận thành công.
9. 3,448 ms: B gửi ACK cho A; 3,753 ms A nhận ACK → kết thúc.

## 6. Quan sát trong Qtenv
Thanh trắng trên cùng: thời gian mô phỏng và ĐANG PHÁT / ĐANG CHỜ… (dấu chấm nhảy theo từng khe 20 µs: mô phỏng vẫn đang chạy, cứ đợi). Tia màu: **RTS cam, CTS tím, DATA xanh dương, ACK xanh lá**; tia tới nút đích dày và có mũi tên, gói thu hỏng thành nét đứt đỏ. Nhãn trên nút: BACKOFF, FREEZE, BUSY, NAV, TX, RX, WAIT ACK/CTS, ERROR, RETRY. NAV (cam đậm) ưu tiên hơn FREEZE khi backoff đang đóng băng mà NAV còn hiệu lực. FREEZE chỉ hiện khi backoff đóng băng vì đang nghe khung mà chưa có NAV, hoặc NAV đã hết.

- Hai tia DATA xuất phát cùng lúc từ A và C.
- Nhãn RETRY cw=63 trên A và C sau va chạm.
- Sau khi C thành công, cw của C về 31 (nhãn cw biến mất).

## 7. Cách chạy
Nhấp đúp trong thư mục `chay_kich_ban\`: `S04_Collision.cmd`, rồi bấm **Run** trong Qtenv. Lệnh cơ bản: `./run.sh Qtenv Scenario04_Collision`; thêm `-r 33` cho S12, `-r 0`/`-r 1` cho lượt a/b của S10 và S11.

## 8. Câu hỏi
1. Vì sao A và C không thể tránh va chạm bằng cảm nhận sóng mang?
2. Tại sao nhân đôi CW giảm khả năng va chạm lần sau?
