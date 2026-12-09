# Kịch bản 02 – Kênh bận

## 1. Mục đích
Thấy quy tắc *nghe trước khi nói*: nút có gói khi kênh đang bận phải hoãn, chờ kênh rỗi rồi mới DIFS + backoff.

## 2. Topo và luồng gửi
Topo chung: A, B, C nghe nhau (A–B 300 m, A–C = B–C ≈ 522 m); C, D nghe nhau (700 m); D cách A, B ≈ 1210 m nên **không nghe A, B**.

- A gửi B lúc 1 ms; C gửi B lúc 1,4 ms (khi A đang phát RTS).
- A, B, C nghe nhau. D chỉ nghe C.

## 3. Cơ chế CSMA/CA
- Cảm nhận sóng mang (CCA): năng lượng trên kênh vượt ngưỡng → kênh **bận**.
- Có gói mà kênh bận → **hoãn** (defer), không phát.
- Nghe được RTS/CTS/DATA của người khác → đặt **NAV** tới hết ACK (cảm nhận sóng mang ảo).
- Kênh rỗi trở lại (hết ACK) → chờ DIFS rồi mới đếm backoff.

## 4. Giản đồ lý thuyết
![Giản đồ S02](img/S02_theory.png)

*Gói của C đến giữa lúc A đang phát RTS; C hoãn, theo NAV tới hết ACK của B, rồi chờ DIFS + 20 khe backoff. Trục thời gian là sơ đồ, không theo tỉ lệ.*

**Giản đồ nguồn–đích (cột dọc):** mỗi nút một cột, thời gian chạy từ trên xuống. Mỗi khung là một dải xiên từ bên phát sang bên nhận (màu như tia trong Qtenv), độ xiên tượng trưng trễ lan truyền; DIFS, SIFS, backoff, NAV là ô nhỏ bám bên cột; dải đỏ có dấu × là khung bị thu hỏng.

![Giản đồ cột dọc S02](img/S02_ladder.png)

## 5. Mô phỏng chạy lần lượt
Thời điểm lấy từ log mô phỏng thật (`results/timelines/`).
1. 1,230 ms: A (backoff 9 khe) phát RTS cho B.
2. 1,400 ms: gói của C đến (C: `muốn phát → B`), kênh bận → C **BUSY** (hoãn).
3. 1,504 ms: C thu xong RTS của A → **NAV** tới hết trao đổi của A.
4. 1,513 ms: B gửi CTS; 1,828 ms A phát DATA; 2,151 ms B gửi ACK; 2,456 ms A nhận ACK.
5. 2,457 ms: kênh rỗi, C bắt đầu DIFS + backoff (20 khe).
6. 2,907 ms: C phát RTS cho B (tia tới A, B và cả D).
7. 3,190 ms: B gửi CTS; 3,506 ms C phát DATA; 3,830 ms B gửi ACK; 4,136 ms C nhận ACK.

## 6. Quan sát trong Qtenv
Thanh trắng trên cùng: thời gian mô phỏng, ĐANG PHÁT / ĐANG CHỜ… (dấu chấm nhảy theo từng khe 20 µs: mô phỏng vẫn đang chạy, cứ đợi), rồi trạng thái **cả 4 nút** lúc đó, kèm `[muốn phát→X]` nếu nút có gói chờ gửi cho X. Dưới mỗi nút có 2 dòng. Dòng 1 là trạng thái MAC kèm **đồng hồ đếm ngược**: `DIFS còn 30 µs, rồi 15 khe`, `BACKOFF còn 12 khe`, `FREEZE, giữ 17 khe`, `NAV còn 650 µs`, `WAIT CTS, hết giờ sau 180 µs` (hết giờ CTS/ACK = SIFS + 1 khe + 192 µs PLCP = 222 µs sau cuối khung), `SIFS` (giữa các khung của chính trao đổi, kể cả bên nhận trước khi trả CTS/ACK), `TX RTS/CTS/DATA/ACK`, `RX`, `BUSY`, `ERROR`. Đồng hồ WAIT là hạn để **bắt đầu thu** phản hồi; đã bắt đầu thu thì hiện `(đang thu)` và chờ thu xong. Khi hết giờ thật, nút hiện `CTS TIMEOUT` / `ACK TIMEOUT` (thêm `(ACK thu hỏng)` hoặc `(thu khung khác)` nếu nguyên nhân là vậy) kèm đồng hồ NAV/DIFS/backoff của lần phát lại, dòng dưới, ví dụ `CTS TIMEOUT` rồi `BACKOFF còn 40 khe`; `cw=63` hiện khi CW đã tăng. Dòng 2: `muốn phát → X` hoặc `không có gói`. Tia màu: **RTS cam, CTS tím, DATA xanh dương, ACK xanh lá**; tia tới nút đích dày và có mũi tên, gói thu hỏng thành nét đứt đỏ. NAV (cam đậm) ưu tiên hơn FREEZE khi backoff đang đóng băng mà NAV còn hiệu lực.

- C hiện BUSY trong lúc tia RTS của A còn đang chạy, rồi NAV.
- RTS của C có tia tới D, còn RTS của A thì không; D đặt NAV theo RTS của C.

## 7. Cách chạy
Nhấp đúp trong thư mục `chay_kich_ban\`: `S02_BusyChannel.cmd`, rồi bấm **Run** trong Qtenv. Lệnh cơ bản: `./run.sh Qtenv Scenario02_BusyChannel`; thêm `-r 33` cho S12, `-r 0`/`-r 1` cho lượt a/b của S10 và S11.

## 8. Câu hỏi
1. Vì sao C không phát ngay khi gói đến lúc 1,4 ms?
2. D có biết A đang phát không? Vì sao?
3. Sau khi kênh rỗi, tại sao C vẫn phải chờ backoff chứ không phát ngay?
