# Kịch bản 11 – Trễ lan truyền

## 1. Mục đích
Thấy vì sao CSMA/CA vẫn có va chạm dù mọi nút nghe nhau: sóng cần thời gian **τ** để tới nút khác.

## 2. Topo và luồng gửi
Topo chung: A, B, C nghe nhau (A–B 300 m, A–C = B–C ≈ 522 m); C, D nghe nhau (700 m); D cách A, B ≈ 1210 m nên **không nghe A, B**.

- A và C cùng gửi B. A phát lúc 1 ms; gói của C đến sau A một khoảng δ.
- Trễ lan truyền A–C: τ ≈ 1,74 µs (522 m). Bật `backoffOptimization` để nút phát ngay khi kênh rỗi.

## 3. Cơ chế CSMA/CA
- C chỉ biết A đang phát khi sóng của A **đã tới** C.
- δ < τ: C thấy kênh rỗi và phát → va chạm tại B.
- δ > τ: C đã nghe A → hoãn → không va chạm.
- Đó là lý do khe thời gian (20 µs) phải lớn hơn trễ lan truyền tối đa.

## 4. Giản đồ lý thuyết
![Giản đồ S11](img/S11_theory.png)

*(a) δ = 1 µs < τ → hai DATA chồng lấn tại B. (b) δ = 10 µs > τ → C hoãn tới khi A xong. Trục thời gian là sơ đồ, không theo tỉ lệ.*

**Giản đồ nguồn–đích (cột dọc):** mỗi nút một cột, thời gian chạy từ trên xuống. Mỗi khung là một dải xiên từ bên phát sang bên nhận (màu như tia trong Qtenv), độ xiên tượng trưng trễ lan truyền; DIFS, SIFS, backoff, NAV là ô nhỏ bám bên cột; dải đỏ có dấu × là khung bị thu hỏng.

![Giản đồ cột dọc S11](img/S11_ladder.png)

## 5. Mô phỏng chạy lần lượt
Thời điểm lấy từ log mô phỏng thật (`results/timelines/`).
1. **Lượt a (δ = 1 µs):** 1,000 ms A phát; 1,001 ms C phát (sóng A chưa tới C).
2. 1,313 ms: B thu **hỏng** DATA của A.
3. 1,315 ms: D thu hỏng DATA của C.
4. 1,534 ms: A hết giờ ACK → RETRY cw=63.
5. 1,535 ms: C hết giờ ACK → RETRY cw=63.
6. 1,736 ms: A phát lại; 1,738 ms C đóng băng backoff (FREEZE).
7. 2,049 ms: B nhận DATA của A; 2,050 ms C thu xong DATA và chuyển sang NAV; 3,135 ms C phát lại.
8. **Lượt b (δ = 10 µs):** 1,000 ms A phát; 1,010 ms gói của C đến, kênh đã bận → C **BUSY**.
9. 1,313 ms: B nhận A; 1,323 ms B gửi ACK.
10. 1,629 ms: C thu xong ACK, chờ DIFS và rút 0 khe.
11. 1,679 ms: C phát DATA ngay sau DIFS; 1,992 ms B nhận C, 2,002 ms gửi ACK.

## 6. Quan sát trong Qtenv
Thanh trắng trên cùng: thời gian mô phỏng và ĐANG PHÁT / ĐANG CHỜ… (dấu chấm nhảy theo từng khe 20 µs: mô phỏng vẫn đang chạy, cứ đợi). Tia màu: **RTS cam, CTS tím, DATA xanh dương, ACK xanh lá**; tia tới nút đích dày và có mũi tên, gói thu hỏng thành nét đứt đỏ. Nhãn trên nút: BACKOFF, FREEZE, BUSY, NAV, TX, RX, WAIT ACK/CTS, ERROR, RETRY. NAV (cam đậm) ưu tiên hơn FREEZE khi backoff đang đóng băng mà NAV còn hiệu lực. FREEZE chỉ hiện khi backoff đóng băng vì đang nghe khung mà chưa có NAV, hoặc NAV đã hết.

- Lượt a: tia của C xuất phát khi tia của A còn chưa chạm C.
- Lượt b: C đổi sang BUSY ngay khi gói đến.

## 7. Cách chạy
Nhấp đúp trong thư mục `chay_kich_ban\`: `S11a_PropagationDelay_1us.cmd` (δ = 1 µs), `S11b_PropagationDelay_10us.cmd` (δ = 10 µs), rồi bấm **Run** trong Qtenv. Lệnh cơ bản: `./run.sh Qtenv Scenario11_PropagationDelay`; thêm `-r 33` cho S12, `-r 0`/`-r 1` cho lượt a/b của S10 và S11.

## 8. Câu hỏi
1. Nếu khoảng cách A–C tăng gấp đôi thì τ bằng bao nhiêu?
2. Vì sao khe backoff phải dài hơn τ?
