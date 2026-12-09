# Kịch bản 11 – Trễ lan truyền

## 1. Mục đích
Thấy vì sao CSMA/CA vẫn có va chạm dù mọi nút nghe nhau: sóng cần thời gian **τ** để tới nút khác.

## 2. Topo và luồng gửi
Topo chung: A, B, C nghe nhau (A–B 300 m, A–C = B–C ≈ 522 m); C, D nghe nhau (700 m); D cách A, B ≈ 1210 m nên **không nghe A, B**.

- A và C cùng gửi B. A phát RTS lúc 1 ms; gói của C đến sau A một khoảng δ.
- Trễ lan truyền A–C: τ ≈ 1,74 µs (522 m). Bật `backoffOptimization` để nút phát ngay khi kênh rỗi.

## 3. Cơ chế CSMA/CA
- C chỉ biết A đang phát khi sóng của A **đã tới** C.
- δ < τ: C thấy kênh rỗi và phát RTS → va chạm RTS tại B.
- δ > τ: C đã nghe A → hoãn → không va chạm.
- Đó là lý do khe thời gian (20 µs) phải lớn hơn trễ lan truyền tối đa.

## 4. Giản đồ lý thuyết
![Giản đồ S11](img/S11_theory.png)

*(a) δ = 1 µs < τ → hai RTS chồng lấn tại B. (b) δ = 10 µs > τ → C hoãn tới khi A xong. Trục thời gian là sơ đồ, không theo tỉ lệ.*

**Giản đồ nguồn–đích (cột dọc):** mỗi nút một cột, thời gian chạy từ trên xuống. Mỗi khung là một dải xiên từ bên phát sang bên nhận (màu như tia trong Qtenv), độ xiên tượng trưng trễ lan truyền; DIFS, SIFS, backoff, NAV là ô nhỏ bám bên cột; dải đỏ có dấu × là khung bị thu hỏng.

![Giản đồ cột dọc S11](img/S11_ladder.png)

## 5. Mô phỏng chạy lần lượt
Thời điểm lấy từ log mô phỏng thật (`results/timelines/`).
1. **Lượt a (δ = 1 µs):** 1,000 ms A phát RTS; 1,001 ms C phát RTS (sóng A chưa tới C).
2. 1,273 ms: B thu **hỏng** RTS của A; 1,275 ms D thu hỏng RTS của C.
3. 1,494 ms: A **CTS TIMEOUT**, cw = 63; 1,495 ms C cũng CTS TIMEOUT, cw = 63.
4. 2,332 ms: A phát lại RTS; 2,334 ms C đóng băng backoff (FREEZE) rồi NAV.
5. 2,615 ms: B gửi CTS; 2,930 ms A phát DATA; 3,253 ms B gửi ACK; 4,329 ms C phát lại RTS.
6. **Lượt b (δ = 10 µs):** 1,000 ms A phát RTS; 1,010 ms gói của C đến, kênh đã bận → C **BUSY**.
7. 1,283 ms: B gửi CTS; 1,598 ms A phát DATA; 1,921 ms B gửi ACK.
8. 2,227 ms: C thu xong ACK, chờ DIFS và rút 0 khe.
9. 2,277 ms: C phát RTS; 2,560 ms B gửi CTS; 2,876 ms C phát DATA; 3,200 ms B gửi ACK.

## 6. Quan sát trong Qtenv
Thanh trắng trên cùng: thời gian mô phỏng, ĐANG PHÁT / ĐANG CHỜ… (dấu chấm nhảy theo từng khe 20 µs: mô phỏng vẫn đang chạy, cứ đợi), rồi trạng thái **cả 4 nút** lúc đó, kèm `[muốn phát→X]` nếu nút có gói chờ gửi cho X. Dưới mỗi nút có 2 dòng. Dòng 1 là trạng thái MAC kèm **đồng hồ đếm ngược**: `DIFS còn 30 µs, rồi 15 khe`, `BACKOFF còn 12 khe`, `FREEZE, giữ 17 khe`, `NAV còn 650 µs`, `WAIT CTS, hết giờ sau 180 µs` (hết giờ CTS/ACK = SIFS + 1 khe + 192 µs PLCP = 222 µs sau cuối khung), `SIFS` (giữa các khung của chính trao đổi, kể cả bên nhận trước khi trả CTS/ACK), `TX RTS/CTS/DATA/ACK`, `RX`, `BUSY`, `ERROR`. Đồng hồ WAIT là hạn để **bắt đầu thu** phản hồi; đã bắt đầu thu thì hiện `(đang thu)` và chờ thu xong. Khi hết giờ thật, nút hiện `CTS TIMEOUT` / `ACK TIMEOUT` (thêm `(ACK thu hỏng)` hoặc `(thu khung khác)` nếu nguyên nhân là vậy) kèm đồng hồ NAV/DIFS/backoff của lần phát lại, dòng dưới, ví dụ `CTS TIMEOUT` rồi `BACKOFF còn 40 khe`; `cw=63` hiện khi CW đã tăng. Dòng 2: `muốn phát → X` hoặc `không có gói`. Tia màu: **RTS cam, CTS tím, DATA xanh dương, ACK xanh lá**; tia tới nút đích dày và có mũi tên, gói thu hỏng thành nét đứt đỏ. NAV (cam đậm) ưu tiên hơn FREEZE khi backoff đang đóng băng mà NAV còn hiệu lực.

- Lượt a: tia của C xuất phát khi tia của A còn chưa chạm C.
- Khoảng lặng dài sau CTS TIMEOUT: INET giữ NAV theo Duration của chính RTS vừa phát (~728 µs, xem README).
- Lượt b: C đổi sang BUSY ngay khi gói đến.

## 7. Cách chạy
Nhấp đúp trong thư mục `chay_kich_ban\`: `S11a_PropagationDelay_1us.cmd` (δ = 1 µs), `S11b_PropagationDelay_10us.cmd` (δ = 10 µs), rồi bấm **Run** trong Qtenv. Lệnh cơ bản: `./run.sh Qtenv Scenario11_PropagationDelay`; thêm `-r 33` cho S12, `-r 0`/`-r 1` cho lượt a/b của S10 và S11.

## 8. Câu hỏi
1. Nếu khoảng cách A–C tăng gấp đôi thì τ bằng bao nhiêu?
2. Vì sao khe backoff phải dài hơn τ?
