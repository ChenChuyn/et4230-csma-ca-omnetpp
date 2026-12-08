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
1. 1,470 ms: A phát DATA cho C; 1,794 ms C gửi ACK.
2. 2,000 ms: gói của B đến khi B đang NAV (tới 2,097 ms).
3. 2,097 ms: NAV của B hết nhưng B vẫn đang nghe ACK → BUSY.
4. 2,099 ms: B thu xong ACK, chờ DIFS + 19 khe (50 µs + 19 × 20 µs = 430 µs).
5. 2,529 ms: B phát DATA; 2,530 ms A đóng băng backoff (FREEZE).
6. 2,842 ms: A thu xong DATA của B, chuyển sang NAV và vẫn đóng băng backoff.
7. 3,230 ms: D phát; 3,249 ms A phát (A không nghe D) → chồng lấn tại C.
8. 3,544 ms: C thu **hỏng** DATA của D; 3,562 ms B thu xong DATA của A, chuyển từ FREEZE sang NAV.
9. 3,764 ms: D hết giờ ACK → RETRY cw=63.
10. 3,783 ms: A hết giờ ACK → RETRY cw=63.
11. 4,006 ms: B phát; 4,166 ms D phát lại (không nghe B) → 4,320 ms C thu hỏng DATA của B.
12. 4,540 ms: B hết giờ ACK → RETRY cw=63.
13. 4,700 ms: D hết giờ ACK → RETRY cw=127.
14. 4,763 ms: A phát lại thành công … D cứ phát đè lên A hoặc B và hầu như luôn thua.

## 6. Quan sát trong Qtenv
Thanh trắng trên cùng: thời gian mô phỏng và ĐANG PHÁT / ĐANG CHỜ… (dấu chấm nhảy theo từng khe 20 µs: mô phỏng vẫn đang chạy, cứ đợi). Tia màu: **RTS cam, CTS tím, DATA xanh dương, ACK xanh lá**; tia tới nút đích dày và có mũi tên, gói thu hỏng thành nét đứt đỏ. Nhãn trên nút: BACKOFF, FREEZE, BUSY, NAV, TX, RX, WAIT ACK/CTS, ERROR, RETRY. NAV (cam đậm) ưu tiên hơn FREEZE khi backoff đang đóng băng mà NAV còn hiệu lực. FREEZE chỉ hiện khi backoff đóng băng vì đang nghe khung mà chưa có NAV, hoặc NAV đã hết.

- A và B gần như không bao giờ phát cùng lúc (luân phiên).
- Tia đỏ nét đứt xuất hiện liên tục ở C.
- A và B hiện FREEZE khi đang thu DATA của nhau, rồi chuyển sang NAV khi thu xong; backoff vẫn đóng băng.
- Nhãn cw trên các nút tăng dần.

## 7. Cách chạy
Nhấp đúp trong thư mục `chay_kich_ban\`: `S12_Saturation.cmd` (lượt 33; dòng lệnh: `./run.sh Qtenv Scenario12_Saturation -r 33`), rồi bấm **Run** trong Qtenv. Lệnh cơ bản: `./run.sh Qtenv Scenario12_Saturation`; thêm `-r 33` cho S12, `-r 0`/`-r 1` cho lượt a/b của S10 và S11.

## 8. Câu hỏi
1. Vì sao A và B ít khi va chạm với nhau còn D thì va chạm liên tục?
2. Bật RTS/CTS sẽ thay đổi điều gì ở kịch bản này?
