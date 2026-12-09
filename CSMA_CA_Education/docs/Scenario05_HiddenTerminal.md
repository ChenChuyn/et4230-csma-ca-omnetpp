# Kịch bản 05 – Nút ẩn

## 1. Mục đích
Thấy giới hạn của cảm nhận sóng mang: hai nút **không nghe nhau** cùng gửi cho nút ở giữa → RTS của chúng chồng lấn tại nút giữa.

## 2. Topo và luồng gửi
Topo chung: A, B, C nghe nhau (A–B 300 m, A–C = B–C ≈ 522 m); C, D nghe nhau (700 m); D cách A, B ≈ 1210 m nên **không nghe A, B**.

- A gửi C từ 1 ms; D gửi C từ 1,4 ms (khi RTS của A đang tới C). Mỗi nút gửi 3 gói, cách nhau 3 ms.
- A và D đều nghe C nhưng **không nghe nhau** (1210 m).

## 3. Cơ chế CSMA/CA
- Cảm nhận sóng mang chỉ biết kênh *quanh mình*.
- D không nghe A → D thấy kênh rỗi dù A đang phát RTS cho C.
- Hai RTS chồng lấn tại C → C thu hỏng, không trả CTS. Cả hai nhân đôi CW và phát lại.
- RTS/CTS không cứu được lúc này (C chưa kịp phát CTS), nhưng va chạm chỉ phá RTS ngắn.
- Khi C đã trả CTS cho một bên, bên kia nghe CTS và đặt NAV (xem S07).

## 4. Giản đồ lý thuyết
![Giản đồ S05](img/S05_theory.png)

*D thấy kênh rỗi vì không nghe A; RTS của A và D chồng lấn tại C. Trục thời gian là sơ đồ, không theo tỉ lệ.*

**Giản đồ nguồn–đích (cột dọc):** mỗi nút một cột, thời gian chạy từ trên xuống. Mỗi khung là một dải xiên từ bên phát sang bên nhận (màu như tia trong Qtenv), độ xiên tượng trưng trễ lan truyền; DIFS, SIFS, backoff, NAV là ô nhỏ bám bên cột; dải đỏ có dấu × là khung bị thu hỏng.

![Giản đồ cột dọc S05](img/S05_ladder.png)

## 5. Mô phỏng chạy lần lượt
Thời điểm lấy từ log mô phỏng thật (`results/timelines/`).
1. 1,350 ms: A phát RTS cho C (tia tới B và C).
2. 1,400 ms: gói của D đến; D **không nghe A**, thấy kênh rỗi, rút 0 khe, phát RTS sau DIFS lúc 1,450 ms.
3. 1,624 ms: C thu **hỏng** RTS của A (ERROR, tia đỏ), không trả CTS.
4. 1,844 ms: A **CTS TIMEOUT** (222 µs sau cuối RTS), cw = 63; 1,944 ms D cũng CTS TIMEOUT, cw = 63.
5. 2,782 ms: D phát lại RTS trước; 3,066 ms C trả CTS → A nghe CTS nên đóng băng backoff rồi NAV.
6. 3,383 ms: D phát DATA; 3,697 ms C nhận; 3,707 ms C gửi ACK.
7. 4,000 ms: gói thứ 2 của A đến (nhãn `muốn phát → C (2 gói)` cập nhật lúc 4,006 ms); 4,803 ms A và 4,830 ms D lại phát RTS → lại hỏng tại C.
8. A, D phải thử nhiều lần; hàng đợi của A dồn lại (tới 3 gói) trước khi A gửi được gói đầu.

## 6. Quan sát trong Qtenv
Thanh trắng trên cùng: thời gian mô phỏng, ĐANG PHÁT / ĐANG CHỜ… (dấu chấm nhảy theo từng khe 20 µs: mô phỏng vẫn đang chạy, cứ đợi), rồi trạng thái **cả 4 nút** lúc đó, kèm `[muốn phát→X]` nếu nút có gói chờ gửi cho X. Dưới mỗi nút có 2 dòng. Dòng 1 là trạng thái MAC kèm **đồng hồ đếm ngược**: `DIFS còn 30 µs, rồi 15 khe`, `BACKOFF còn 12 khe`, `FREEZE, giữ 17 khe`, `NAV còn 650 µs`, `WAIT CTS, hết giờ sau 180 µs` (hết giờ CTS/ACK = SIFS + 1 khe + 192 µs PLCP = 222 µs sau cuối khung), `SIFS` (giữa các khung của chính trao đổi, kể cả bên nhận trước khi trả CTS/ACK), `TX RTS/CTS/DATA/ACK`, `RX`, `BUSY`, `ERROR`. Đồng hồ WAIT là hạn để **bắt đầu thu** phản hồi; đã bắt đầu thu thì hiện `(đang thu)` và chờ thu xong. Khi hết giờ thật, nút hiện `CTS TIMEOUT` / `ACK TIMEOUT` (thêm `(ACK thu hỏng)` hoặc `(thu khung khác)` nếu nguyên nhân là vậy) kèm đồng hồ NAV/DIFS/backoff của lần phát lại, dòng dưới, ví dụ `CTS TIMEOUT` rồi `BACKOFF còn 40 khe`; `cw=63` hiện khi CW đã tăng. Dòng 2: `muốn phát → X` hoặc `không có gói`. Tia màu: **RTS cam, CTS tím, DATA xanh dương, ACK xanh lá**; tia tới nút đích dày và có mũi tên, gói thu hỏng thành nét đứt đỏ. NAV (cam đậm) ưu tiên hơn FREEZE khi backoff đang đóng băng mà NAV còn hiệu lực.

- Tia của A không bao giờ tới D và ngược lại.
- Tia đỏ nét đứt ở C khi hai RTS chồng lấn.
- Khoảng lặng dài sau CTS TIMEOUT: INET giữ NAV theo Duration của chính RTS vừa phát (~728 µs, xem README).
- Khi C phát CTS cho D, A (nghe C) chuyển sang NAV.
- Dòng `muốn phát → C (n gói)` dưới A tăng dần khi A liên tục thua.

## 7. Cách chạy
Nhấp đúp trong thư mục `chay_kich_ban\`: `S05_HiddenTerminal.cmd`, rồi bấm **Run** trong Qtenv. Lệnh cơ bản: `./run.sh Qtenv Scenario05_HiddenTerminal`; thêm `-r 33` cho S12, `-r 0`/`-r 1` cho lượt a/b của S10 và S11.

## 8. Câu hỏi
1. Vì sao D không hoãn khi A đang phát RTS?
2. Tăng CW có giải quyết triệt để nút ẩn không?
3. So với S07, vì sao ở đây CTS không bảo vệ được RTS đầu tiên?
