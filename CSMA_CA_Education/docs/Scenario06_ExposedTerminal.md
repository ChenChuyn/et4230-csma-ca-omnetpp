# Kịch bản 06 – Nút lộ

## 1. Mục đích
Thấy hành vi *nghe thấy bận thì hoãn* làm một nút phải chờ dù đích của nó ở chỗ khác: **nút lộ**.

## 2. Topo và luồng gửi
Topo chung: A, B, C nghe nhau (A–B 300 m, A–C = B–C ≈ 522 m); C, D nghe nhau (700 m); D cách A, B ≈ 1210 m nên **không nghe A, B**.

- B gửi A từ 1 ms; C muốn gửi D từ 1,5 ms (khi B đang phát RTS). Mỗi nút gửi 5 gói, cách nhau 1 ms.
- C nghe B (522 m). D ở ngoài vùng của B.

## 3. Cơ chế CSMA/CA
- C cảm nhận được RTS của B → kênh bận → C hoãn, rồi NAV theo RTS và CTS (C cũng nghe A).
- Đích của C là D, mà D ở ngoài tầm cảm nhận của B: theo quy tắc *nghe bận thì hoãn*, C vẫn phải chờ dù B không gửi cho D. Đó là hành vi **nút lộ**.
- Nút lộ kinh điển (A – B – C – D thẳng hàng) cần hai điều để phát song song thành công: nhiễu của C tại A nhỏ, và C thu được CTS/ACK của D trong lúc B đang phát.
- Topo 4 nút cố định này **không thỏa** cả hai: tại A, tín hiệu B chỉ mạnh hơn nhiễu C ≈ 4,8 dB (C có thể làm hỏng RTS/DATA mà A đang nhận); tại C, CTS/ACK của D (−84 dBm) yếu hơn nhiễu của B (−81,4 dBm) → SINR ≈ −2,5 dB, C không thu được.
- Vì vậy ở đây C hoãn là **cần thiết**; kịch bản chỉ minh họa *cơ chế* gây ra nút lộ (hoãn theo cảm nhận sóng mang và NAV), không chứng minh cơ hội phát song song bị bỏ lỡ.

## 4. Giản đồ lý thuyết
![Giản đồ S06](img/S06_theory.png)

*C chờ B xong trọn RTS → CTS → DATA → ACK rồi mới tới lượt mình gửi D. Trục thời gian là sơ đồ, không theo tỉ lệ.*

**Giản đồ nguồn–đích (cột dọc):** mỗi nút một cột, thời gian chạy từ trên xuống. Mỗi khung là một dải xiên từ bên phát sang bên nhận (màu như tia trong Qtenv), độ xiên tượng trưng trễ lan truyền; DIFS, SIFS, backoff, NAV là ô nhỏ bám bên cột; dải đỏ có dấu × là khung bị thu hỏng.

![Giản đồ cột dọc S06](img/S06_ladder.png)

## 5. Mô phỏng chạy lần lượt
Thời điểm lấy từ log mô phỏng thật (`results/timelines/`).
1. 1,350 ms: B phát RTS cho A (tia tới A và C).
2. 1,500 ms: gói của C đến (C: `muốn phát → D`), kênh bận → C **BUSY** (bị lộ).
3. 1,624 ms: C thu xong RTS → NAV; 1,633 ms A gửi CTS (C nghe được).
4. 1,948 ms: B phát DATA; 2,271 ms A gửi ACK.
5. 2,576 ms: B nhận ACK, bắt đầu DIFS + 3 khe cho gói thứ 2 (gói này đến từ 2,000 ms); C thu xong ACK lúc 2,577 ms, chờ DIFS và rút 0 khe.
6. 2,627 ms: C phát RTS cho D; 2,628 ms B nghe C → FREEZE.
7. 2,911 ms: D trả CTS (chỉ C nghe); 3,227 ms C phát DATA; 3,552 ms D gửi ACK.
8. 3,965 ms: B mới được phát RTS cho gói thứ 2.

## 6. Quan sát trong Qtenv
Thanh trắng trên cùng: thời gian mô phỏng, ĐANG PHÁT / ĐANG CHỜ… (dấu chấm nhảy theo từng khe 20 µs: mô phỏng vẫn đang chạy, cứ đợi), rồi trạng thái **cả 4 nút** lúc đó, kèm `[muốn phát→X]` nếu nút có gói chờ gửi cho X. Dưới mỗi nút có 2 dòng. Dòng 1 là trạng thái MAC kèm **đồng hồ đếm ngược**: `DIFS còn 30 µs, rồi 15 khe`, `BACKOFF còn 12 khe`, `FREEZE, giữ 17 khe`, `NAV còn 650 µs`, `WAIT CTS, hết giờ sau 180 µs` (hết giờ CTS/ACK = SIFS + 1 khe + 192 µs PLCP = 222 µs sau cuối khung), `SIFS` (giữa các khung của chính trao đổi, kể cả bên nhận trước khi trả CTS/ACK), `TX RTS/CTS/DATA/ACK`, `RX`, `BUSY`, `ERROR`. Đồng hồ WAIT là hạn để **bắt đầu thu** phản hồi; đã bắt đầu thu thì hiện `(đang thu)` và chờ thu xong. Khi hết giờ thật, nút hiện `CTS TIMEOUT` / `ACK TIMEOUT` (thêm `(ACK thu hỏng)` hoặc `(thu khung khác)` nếu nguyên nhân là vậy) kèm đồng hồ NAV/DIFS/backoff của lần phát lại, dòng dưới, ví dụ `CTS TIMEOUT` rồi `BACKOFF còn 40 khe`; `cw=63` hiện khi CW đã tăng. Dòng 2: `muốn phát → X` hoặc `không có gói`. Tia màu: **RTS cam, CTS tím, DATA xanh dương, ACK xanh lá**; tia tới nút đích dày và có mũi tên, gói thu hỏng thành nét đứt đỏ. NAV (cam đậm) ưu tiên hơn FREEZE khi backoff đang đóng băng mà NAV còn hiệu lực.

- C hiện BUSY rồi NAV dù tia của B không tới D.
- Tia CTS và ACK của D chỉ tới C (D không nghe A, B).
- Hàng đợi của B và C dồn lên vài gói vì hai bên phải luân phiên.

## 7. Cách chạy
Nhấp đúp trong thư mục `chay_kich_ban\`: `S06_ExposedTerminal.cmd`, rồi bấm **Run** trong Qtenv. Lệnh cơ bản: `./run.sh Qtenv Scenario06_ExposedTerminal`; thêm `-r 33` cho S12, `-r 0`/`-r 1` cho lượt a/b của S10 và S11.

## 8. Câu hỏi
1. Nút lộ khác nút ẩn ở điểm nào?
2. RTS/CTS có giúp C phát song song với B không? Vì sao?
