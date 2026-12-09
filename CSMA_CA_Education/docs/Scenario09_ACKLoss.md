# Kịch bản 09 – Mất ACK và lọc bản trùng

## 1. Mục đích
Thấy cơ chế tin cậy của 802.11: không nhận ACK thì làm lại cả trao đổi; bên nhận dùng số thứ tự để **lọc bản trùng**.

## 2. Topo và luồng gửi
Topo chung: A, B, C nghe nhau (A–B 300 m, A–C = B–C ≈ 522 m); C, D nghe nhau (700 m); D cách A, B ≈ 1210 m nên **không nghe A, B**.

- A gửi 1 gói cho B lúc 1 ms.
- Riêng bộ thu của A bị làm kém đi (lỗi có kiểm soát): CTS và ACK từ B có thể hỏng ở A; seed được chọn để CTS tới tốt, chỉ ACK đầu hỏng.

## 3. Cơ chế CSMA/CA
- Mỗi khung DATA có **số thứ tự** (SeqNo).
- Bên gửi không nhận được ACK → hết giờ → CW nhân đôi → làm lại RTS → CTS → DATA với **cùng SeqNo**, bật cờ **Retry**.
- Bên nhận đã có gói đó → nhận bản trùng, **bỏ đi**, nhưng vẫn gửi ACK.
- Ứng dụng ở B chỉ nhận gói một lần.

## 4. Giản đồ lý thuyết
![Giản đồ S09](img/S09_theory.png)

*DATA tới B thành công nhưng ACK hỏng ở A; A làm lại trao đổi, B loại bản trùng. Trục thời gian là sơ đồ, không theo tỉ lệ.*

**Giản đồ nguồn–đích (cột dọc):** mỗi nút một cột, thời gian chạy từ trên xuống. Mỗi khung là một dải xiên từ bên phát sang bên nhận (màu như tia trong Qtenv), độ xiên tượng trưng trễ lan truyền; DIFS, SIFS, backoff, NAV là ô nhỏ bám bên cột; dải đỏ có dấu × là khung bị thu hỏng.

![Giản đồ cột dọc S09](img/S09_ladder.png)

## 5. Mô phỏng chạy lần lượt
Thời điểm lấy từ log mô phỏng thật (`results/timelines/`).
1. 1,530 ms: A phát RTS; 1,813 ms B gửi CTS.
2. 2,128 ms: A phát DATA (Retry = 0).
3. 2,441 ms: B thu thành công, giao gói lên ứng dụng; 2,451 ms B gửi ACK.
4. 2,756 ms: A thu được mào đầu PHY của ACK nhưng phần dữ liệu **hỏng** (ERROR) → **ACK TIMEOUT (ACK thu hỏng)**, sau đó chờ DIFS (chuẩn 802.11 dùng EIFS = 364 µs sau khung thu hỏng; INET 4.7 không dùng EIFS ở đây, xem README), cw = 63, A rút 28 khe mới; A vẫn `muốn phát → B`.
5. 3,366 ms: A phát lại RTS; 3,649 ms B gửi CTS.
6. 3,964 ms: A phát lại DATA, cùng SeqNo, cờ Retry = 1.
7. 4,277 ms: B nhận bản trùng → **bỏ đi** (log: Dropping duplicate packet); 4,287 ms B vẫn gửi ACK.
8. 4,592 ms: A nhận ACK → kết thúc, A về `không có gói`.

## 6. Quan sát trong Qtenv
Thanh trắng trên cùng: thời gian mô phỏng, ĐANG PHÁT / ĐANG CHỜ… (dấu chấm nhảy theo từng khe 20 µs: mô phỏng vẫn đang chạy, cứ đợi), rồi trạng thái **cả 4 nút** lúc đó, kèm `[muốn phát→X]` nếu nút có gói chờ gửi cho X. Dưới mỗi nút có 2 dòng. Dòng 1 là trạng thái MAC kèm **đồng hồ đếm ngược**: `DIFS còn 30 µs, rồi 15 khe`, `BACKOFF còn 12 khe`, `FREEZE, giữ 17 khe`, `NAV còn 650 µs`, `WAIT CTS, hết giờ sau 180 µs` (hết giờ CTS/ACK = SIFS + 1 khe + 192 µs PLCP = 222 µs sau cuối khung), `SIFS` (giữa các khung của chính trao đổi, kể cả bên nhận trước khi trả CTS/ACK), `TX RTS/CTS/DATA/ACK`, `RX`, `BUSY`, `ERROR`. Đồng hồ WAIT là hạn để **bắt đầu thu** phản hồi; đã bắt đầu thu thì hiện `(đang thu)` và chờ thu xong. Khi hết giờ thật, nút hiện `CTS TIMEOUT` / `ACK TIMEOUT` (thêm `(ACK thu hỏng)` hoặc `(thu khung khác)` nếu nguyên nhân là vậy) kèm đồng hồ NAV/DIFS/backoff của lần phát lại, dòng dưới, ví dụ `CTS TIMEOUT` rồi `BACKOFF còn 40 khe`; `cw=63` hiện khi CW đã tăng. Dòng 2: `muốn phát → X` hoặc `không có gói`. Tia màu: **RTS cam, CTS tím, DATA xanh dương, ACK xanh lá**; tia tới nút đích dày và có mũi tên, gói thu hỏng thành nét đứt đỏ. NAV (cam đậm) ưu tiên hơn FREEZE khi backoff đang đóng băng mà NAV còn hiệu lực.

- Tia ACK của B tới A chuyển thành đỏ nét đứt (A thu hỏng), A hiện ACK TIMEOUT rồi đồng hồ DIFS/BACKOFF.
- B nhận hai lần DATA nhưng ứng dụng ở B chỉ đếm 1 gói.

## 7. Cách chạy
Nhấp đúp trong thư mục `chay_kich_ban\`: `S09_ACKLoss.cmd`, rồi bấm **Run** trong Qtenv. Lệnh cơ bản: `./run.sh Qtenv Scenario09_ACKLoss`; thêm `-r 33` cho S12, `-r 0`/`-r 1` cho lượt a/b của S10 và S11.

## 8. Câu hỏi
1. Nếu B không lọc bản trùng thì ứng dụng sẽ gặp vấn đề gì?
2. Vì sao B vẫn phải gửi ACK cho bản trùng?
