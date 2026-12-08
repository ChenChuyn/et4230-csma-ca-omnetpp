# Kịch bản 05 – Nút ẩn

## 1. Mục đích
Thấy giới hạn của cảm nhận sóng mang: hai nút **không nghe nhau** cùng gửi cho một nút ở giữa → va chạm tại nút giữa.

## 2. Topo và luồng gửi
Topo chung: A, B, C nghe nhau (A–B 300 m, A–C = B–C ≈ 522 m); C, D nghe nhau (700 m); D cách A, B ≈ 1210 m nên **không nghe A, B**.

- A gửi C từ 1 ms; D gửi C từ 1,4 ms (khi A đang phát). Mỗi nút gửi 3 gói, cách nhau 3 ms.
- A và D đều nghe C nhưng **không nghe nhau** (1210 m).

## 3. Cơ chế CSMA/CA
- Cảm nhận sóng mang chỉ biết kênh *quanh mình*.
- D không nghe A → D thấy kênh rỗi dù A đang phát cho C.
- Hai DATA chồng lấn tại C → C thu hỏng, không ACK.
- Cả hai nhân đôi CW, rút backoff mới và phát lại; DATA càng dài thì càng dễ chồng lấn tiếp.
- Cách khắc phục: RTS/CTS (xem S07).

## 4. Giản đồ lý thuyết
![Giản đồ S05](img/S05_theory.png)

*D thấy kênh rỗi vì không nghe A; DATA của A và D chồng lấn tại C. Trục thời gian là sơ đồ, không theo tỉ lệ.*

**Giản đồ nguồn–đích (cột dọc):** mỗi nút một cột, thời gian chạy từ trên xuống. Mỗi khung là một dải xiên từ bên phát sang bên nhận (màu như tia trong Qtenv), độ xiên tượng trưng trễ lan truyền; DIFS, SIFS, backoff, NAV là ô nhỏ bám bên cột; dải đỏ có dấu × là khung bị thu hỏng.

![Giản đồ cột dọc S05](img/S05_ladder.png)

## 5. Mô phỏng chạy lần lượt
Thời điểm lấy từ log mô phỏng thật (`results/timelines/`).
1. 1,350 ms: A phát DATA cho C (tia tới B và C).
2. 1,400 ms: gói của D đến; D **không nghe A**, thấy kênh rỗi, rút 0 khe nên phát DATA ngay sau DIFS, lúc 1,450 ms.
3. 1,664 ms: C thu **hỏng** DATA của A (ERROR, tia đỏ). B vẫn nghe được DATA của A (chỉ nghe ké).
4. 1,884 ms: A hết giờ ACK → RETRY cw=63; 1,984 ms D cũng RETRY cw=63.
5. 2,186 ms: D phát lại trước; 2,500 ms C nhận, 2,510 ms C gửi ACK; 2,512 ms A nghe ACK nên FREEZE (ACK có Duration = 0, không đặt NAV).
6. 3,566 ms: A phát lại; 3,880 ms C nhận, 3,890 ms gửi ACK. Các gói sau lệch thời điểm nên không va chạm.

## 6. Quan sát trong Qtenv
Thanh trắng trên cùng: thời gian mô phỏng và ĐANG PHÁT / ĐANG CHỜ… (dấu chấm nhảy theo từng khe 20 µs: mô phỏng vẫn đang chạy, cứ đợi). Tia màu: **RTS cam, CTS tím, DATA xanh dương, ACK xanh lá**; tia tới nút đích dày và có mũi tên, gói thu hỏng thành nét đứt đỏ. Nhãn trên nút: BACKOFF, FREEZE, BUSY, NAV, TX, RX, WAIT ACK/CTS, ERROR, RETRY. NAV (cam đậm) ưu tiên hơn FREEZE khi backoff đang đóng băng mà NAV còn hiệu lực. FREEZE chỉ hiện khi backoff đóng băng vì đang nghe khung mà chưa có NAV, hoặc NAV đã hết.

- Tia của A không bao giờ tới D và ngược lại.
- Tia đỏ nét đứt ở C khi hai DATA chồng lấn.
- A và D cùng hiện RETRY cw=63 sau va chạm.

## 7. Cách chạy
Nhấp đúp trong thư mục `chay_kich_ban\`: `S05_HiddenTerminal.cmd`, rồi bấm **Run** trong Qtenv. Lệnh cơ bản: `./run.sh Qtenv Scenario05_HiddenTerminal`; thêm `-r 33` cho S12, `-r 0`/`-r 1` cho lượt a/b của S10 và S11.

## 8. Câu hỏi
1. Vì sao D không hoãn khi A đang phát?
2. Tăng CW có giải quyết triệt để nút ẩn không?
3. B không phải đích nhưng thu được DATA của A, vì sao?
