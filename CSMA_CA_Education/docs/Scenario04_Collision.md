# Kịch bản 04 – Va chạm và nhân đôi CW

## 1. Mục đích
Thấy va chạm thật khi hai nút trùng khe backoff, không có CTS, và cơ chế **nhân đôi CW** rồi phát lại.

## 2. Topo và luồng gửi
Topo chung: A, B, C nghe nhau (A–B 300 m, A–C = B–C ≈ 522 m); C, D nghe nhau (700 m); D cách A, B ≈ 1210 m nên **không nghe A, B**.

- A và C cùng gửi B lúc 1 ms. A, B, C nghe nhau.
- Seed được chọn để A và C rút **cùng 13 khe**.

## 3. Cơ chế CSMA/CA
- Hai nút đếm về 0 cùng lúc → phát RTS cùng lúc → hai RTS chồng lấn tại B.
- Tại B, RTS của A chỉ mạnh hơn RTS của C khoảng 4,8 dB (SNIR ≈ 4,8 dB): quá thấp cho RTS 2 Mbit/s, mô hình lỗi cho xác suất hỏng gần 100 % → B thu hỏng, không trả CTS.
- Bên gửi không nhận CTS trong thời gian chờ → coi là thất bại.
- **CW nhân đôi**: 31 → 63 (tối đa 1023), rút backoff mới trong khoảng rộng hơn → khó trùng lại.
- Va chạm chỉ phá RTS (≈ 272 µs), DATA chưa hề được phát. Phát thành công thì CW trở về 31.

## 4. Giản đồ lý thuyết
![Giản đồ S04](img/S04_theory.png)

*Cùng 13 khe → hai RTS va chạm tại B; cả hai hết giờ CTS, CW = 63; C rút số nhỏ hơn nên phát lại trước. Trục thời gian là sơ đồ, không theo tỉ lệ.*

**Giản đồ nguồn–đích (cột dọc):** mỗi nút một cột, thời gian chạy từ trên xuống. Mỗi khung là một dải xiên từ bên phát sang bên nhận (màu như tia trong Qtenv), độ xiên tượng trưng trễ lan truyền; DIFS, SIFS, backoff, NAV là ô nhỏ bám bên cột; dải đỏ có dấu × là khung bị thu hỏng.

![Giản đồ cột dọc S04](img/S04_ladder.png)

## 5. Mô phỏng chạy lần lượt
Thời điểm lấy từ log mô phỏng thật (`results/timelines/`).
1. 1,310 ms: A và C cùng phát RTS (50 µs + 13 × 20 µs).
2. 1,583 ms: B thu **hỏng** (ERROR, tia đỏ nét đứt); 1,584 ms D thu hỏng RTS của C.
3. 1,804 ms: A và C hết giờ chờ CTS → **CTS TIMEOUT**, cw = 63, rút backoff mới.
4. 2,622 ms: C phát lại RTS trước; 2,624 ms A nghe C → FREEZE; 2,896 ms A thu xong RTS → NAV.
5. 2,906 ms: B gửi CTS; 3,221 ms C phát DATA; 3,545 ms B gửi ACK; 3,851 ms C nhận ACK.
6. 4,320 ms: A đếm hết phần còn lại, phát lại RTS; 4,603 ms B gửi CTS; 4,918 ms A phát DATA.
7. 5,241 ms: B gửi ACK; 5,546 ms A nhận ACK → kết thúc.

## 6. Quan sát trong Qtenv
Thanh trắng trên cùng: thời gian mô phỏng, ĐANG PHÁT / ĐANG CHỜ… (dấu chấm nhảy theo từng khe 20 µs: mô phỏng vẫn đang chạy, cứ đợi), rồi trạng thái **cả 4 nút** lúc đó, kèm `[muốn phát→X]` nếu nút có gói chờ gửi cho X. Dưới mỗi nút có 2 dòng. Dòng 1 là trạng thái MAC kèm **đồng hồ đếm ngược**: `DIFS còn 30 µs, rồi 15 khe`, `BACKOFF còn 12 khe`, `FREEZE, giữ 17 khe`, `NAV còn 650 µs`, `WAIT CTS, hết giờ sau 180 µs` (hết giờ CTS/ACK = SIFS + 1 khe + 192 µs PLCP = 222 µs sau cuối khung), `SIFS` (giữa các khung của chính trao đổi, kể cả bên nhận trước khi trả CTS/ACK), `TX RTS/CTS/DATA/ACK`, `RX`, `BUSY`, `ERROR`. Đồng hồ WAIT là hạn để **bắt đầu thu** phản hồi; đã bắt đầu thu thì hiện `(đang thu)` và chờ thu xong. Khi hết giờ thật, nút hiện `CTS TIMEOUT` / `ACK TIMEOUT` (thêm `(ACK thu hỏng)` hoặc `(thu khung khác)` nếu nguyên nhân là vậy) kèm đồng hồ NAV/DIFS/backoff của lần phát lại, dòng dưới, ví dụ `CTS TIMEOUT` rồi `BACKOFF còn 40 khe`; `cw=63` hiện khi CW đã tăng. Dòng 2: `muốn phát → X` hoặc `không có gói`. Tia màu: **RTS cam, CTS tím, DATA xanh dương, ACK xanh lá**; tia tới nút đích dày và có mũi tên, gói thu hỏng thành nét đứt đỏ. NAV (cam đậm) ưu tiên hơn FREEZE khi backoff đang đóng băng mà NAV còn hiệu lực.

- Hai tia RTS cam xuất phát cùng lúc từ A và C.
- Nhãn CTS TIMEOUT trên A và C sau va chạm, rồi đồng hồ DIFS/BACKOFF với cw=63.
- Khoảng lặng dài sau CTS TIMEOUT: INET giữ NAV theo Duration của chính RTS vừa phát (~728 µs, xem README).
- Sau khi C thành công, cw của C về 31 (nhãn cw biến mất).

## 7. Cách chạy
Nhấp đúp trong thư mục `chay_kich_ban\`: `S04_Collision.cmd`, rồi bấm **Run** trong Qtenv. Lệnh cơ bản: `./run.sh Qtenv Scenario04_Collision`; thêm `-r 33` cho S12, `-r 0`/`-r 1` cho lượt a/b của S10 và S11.

## 8. Câu hỏi
1. Vì sao A và C không thể tránh va chạm bằng cảm nhận sóng mang?
2. Tại sao nhân đôi CW giảm khả năng va chạm lần sau?
3. Vì sao va chạm RTS rẻ hơn va chạm DATA?
