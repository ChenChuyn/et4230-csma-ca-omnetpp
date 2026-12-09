# Kịch bản 12 – Tải nặng, nhiều nguồn

## 1. Mục đích
Thấy CSMA/CA khi nhiều nút liên tục có gói: tranh chấp, đóng băng, NAV, va chạm RTS và CW tăng; nút ẩn bị bỏ đói.

## 2. Topo và luồng gửi
Topo chung: A, B, C nghe nhau (A–B 300 m, A–C = B–C ≈ 522 m); C, D nghe nhau (700 m); D cách A, B ≈ 1210 m nên **không nghe A, B**.

- Lượt minh họa: A, B, D cùng gửi C liên tục (tải bão hòa), bắt đầu 1 ms, 2 ms, 3 ms.
- A và B nghe nhau; D không nghe A, B (nút ẩn với cả hai), nhưng nghe CTS của C.

## 3. Cơ chế CSMA/CA
- A và B nghe nhau → luân phiên: một bên phát thì bên kia đóng băng backoff, rồi NAV.
- D nghe CTS và ACK của C → phần lớn thời gian D giữ NAV, chỉ phát được khi C im lặng.
- Khi D phát RTS đúng lúc A hoặc B cũng phát RTS → va chạm RTS tại C, cả hai nhân đôi CW.
- Va chạm chỉ phá RTS, DATA luôn được bảo vệ; nhưng D thua liên tục nên hàng đợi của D dồn lên.

## 4. Giản đồ lý thuyết
![Giản đồ S12](img/S12_theory.png)

*A và B luân phiên; D nghe CTS nên phần lớn thời gian NAV; khi D phát RTS cùng lúc với A thì va chạm tại C. Trục thời gian là sơ đồ, không theo tỉ lệ.*

**Giản đồ nguồn–đích (cột dọc):** mỗi nút một cột, thời gian chạy từ trên xuống. Mỗi khung là một dải xiên từ bên phát sang bên nhận (màu như tia trong Qtenv), độ xiên tượng trưng trễ lan truyền; DIFS, SIFS, backoff, NAV là ô nhỏ bám bên cột; dải đỏ có dấu × là khung bị thu hỏng.

![Giản đồ cột dọc S12](img/S12_ladder.png)

## 5. Mô phỏng chạy lần lượt
Thời điểm lấy từ log mô phỏng thật (`results/timelines/`).
1. 1,470 ms: A phát RTS cho C; 1,754 ms C trả CTS; 2,069 ms A phát DATA; 2,393 ms C gửi ACK.
2. 3,129 ms: B phát RTS; 3,130 ms A đóng băng backoff (FREEZE).
3. 3,413 ms: C trả CTS; 3,415 ms D (có gói từ 3 ms) nghe CTS → đóng băng backoff rồi NAV.
4. 3,728 ms: B phát DATA; 4,052 ms C gửi ACK.
5. 4,488 ms: A phát RTS; 4,549 ms D phát RTS (D không nghe A) → 4,762 ms C thu **hỏng** RTS.
6. 4,982 ms: A **CTS TIMEOUT**, cw = 63; 5,043 ms D cũng CTS TIMEOUT, cw = 63.
7. 6,040 ms: A phát lại thành công (CTS 6,324 ms, DATA 6,639 ms, ACK 6,963 ms).
8. 7,379 ms: A phát RTS; 7,599 ms D phát RTS → 7,653 ms C lại thu hỏng; D lên cw=127 và hàng đợi của D dồn tới hàng chục gói.

## 6. Quan sát trong Qtenv
Thanh trắng trên cùng: thời gian mô phỏng, ĐANG PHÁT / ĐANG CHỜ… (dấu chấm nhảy theo từng khe 20 µs: mô phỏng vẫn đang chạy, cứ đợi), rồi trạng thái **cả 4 nút** lúc đó, kèm `[muốn phát→X]` nếu nút có gói chờ gửi cho X. Dưới mỗi nút có 2 dòng. Dòng 1 là trạng thái MAC kèm **đồng hồ đếm ngược**: `DIFS còn 30 µs, rồi 15 khe`, `BACKOFF còn 12 khe`, `FREEZE, giữ 17 khe`, `NAV còn 650 µs`, `WAIT CTS, hết giờ sau 180 µs` (hết giờ CTS/ACK = SIFS + 1 khe + 192 µs PLCP = 222 µs sau cuối khung), `SIFS` (giữa các khung của chính trao đổi, kể cả bên nhận trước khi trả CTS/ACK), `TX RTS/CTS/DATA/ACK`, `RX`, `BUSY`, `ERROR`. Đồng hồ WAIT là hạn để **bắt đầu thu** phản hồi; đã bắt đầu thu thì hiện `(đang thu)` và chờ thu xong. Khi hết giờ thật, nút hiện `CTS TIMEOUT` / `ACK TIMEOUT` (thêm `(ACK thu hỏng)` hoặc `(thu khung khác)` nếu nguyên nhân là vậy) kèm đồng hồ NAV/DIFS/backoff của lần phát lại, dòng dưới, ví dụ `CTS TIMEOUT` rồi `BACKOFF còn 40 khe`; `cw=63` hiện khi CW đã tăng. Dòng 2: `muốn phát → X` hoặc `không có gói`. Tia màu: **RTS cam, CTS tím, DATA xanh dương, ACK xanh lá**; tia tới nút đích dày và có mũi tên, gói thu hỏng thành nét đứt đỏ. NAV (cam đậm) ưu tiên hơn FREEZE khi backoff đang đóng băng mà NAV còn hiệu lực.

- A và B gần như không bao giờ phát cùng lúc (luân phiên).
- Tia đỏ nét đứt ở C chỉ xuất hiện trên RTS, không trên DATA.
- Dòng `muốn phát → C (n gói)` dưới D tăng dần: D bị bỏ đói.
- Nhãn cw trên các nút tăng dần.
- Khoảng lặng dài sau CTS TIMEOUT: INET giữ NAV theo Duration của chính RTS vừa phát (~728 µs, xem README).

## 7. Cách chạy
Nhấp đúp trong thư mục `chay_kich_ban\`: `S12_Saturation.cmd` (lượt 33; dòng lệnh: `./run.sh Qtenv Scenario12_Saturation -r 33`), rồi bấm **Run** trong Qtenv. Lệnh cơ bản: `./run.sh Qtenv Scenario12_Saturation`; thêm `-r 33` cho S12, `-r 0`/`-r 1` cho lượt a/b của S10 và S11.

## 8. Câu hỏi
1. Vì sao A và B ít khi va chạm với nhau còn D thì va chạm với họ?
2. Vì sao D vẫn bị bỏ đói dù đã có RTS/CTS?
