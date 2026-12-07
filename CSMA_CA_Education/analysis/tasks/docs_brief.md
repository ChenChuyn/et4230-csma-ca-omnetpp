# Nhiệm vụ viết tài liệu (Antigravity)

Project OMNeT++ 6.5.0 + INET 4.7.0 tại thư mục hiện tại (CSMA_CA_Education). Viết tài liệu TIẾNG VIỆT có dấu, Markdown.

## Nguồn sự thật (chỉ dùng các file này, không bịa số)
- `simulations/omnetpp.ini` (12 config Scenario01..12, phần [General] mô tả mô hình radio/MAC), `simulations/CSMA4Nodes.ned`.
- Báo cáo kiểm chứng đã chạy thật: `analysis/verify_g1_basic.md` (S02–04), `analysis/verify_g2_classic.md` (S05–08), `analysis/verify_g3_reliab.md` (S09–11), `analysis/verify_g4_satur.md` (S12), `analysis/verify_g5_vis.md` (module tô màu trạng thái `MacStateVisualizer`).
- Số liệu Claude đã tự chạy lại và xác nhận (dùng làm "kết quả kiểm thử thực tế"):
  - S01: A rút 15 khe; DIFS 50 µs + 15×20 µs = 350 µs; DATA 570 B dài 2,448 ms bắt đầu t=1,35 ms; B nhận thành công t≈3,799 ms; ACK 20 B dài 304 µs sau SIFS 10 µs; NAV ở C đặt 314 µs.
  - S03 (seed 6): A rút 3 khe, phát t=1,11 ms; C rút 20 khe, đóng băng còn 17; sau ACK của A kết thúc (t≈3,874 ms) C chờ DIFS + 17 khe = 390 µs, phát t=4,264 ms.
  - S04 (seed 30): A và C cùng 13 khe, 2 lần thu hỏng tại B, CW 31→63, sau đó cả 2 gói đến B, CW về 31.
  - S05: B nhận 3/6 gói trong 50 ms, 7 lần thu hỏng; S07 (cùng mọi thứ, bật RTS/CTS): 6/6, vẫn có 1 va chạm RTS.
  - S06: cs=on: 10/10 gói, B và C phát luân phiên, gói cuối tới A lúc 30,6 ms; cs=off (đối chứng, chỉ C có energyDetection −60 dBm): phát đồng thời, A và D vẫn nhận 10/10, xong lúc 20,0 ms.
  - S08: A và C cùng phát RTS t=1 ms, va chạm tại B, cả hai hết thời gian chờ CTS (t=1,429 ms), CW tăng, truyền lại thành công.
  - S09: B nhận DATA, ACK bị mất ở A (lỗi có kiểm soát chỉ trên máy thu của A, xem verify_g3), A truyền lại cùng sequence number với Retry=1, B "Dropping duplicate packet", UdpSink của B nhận đúng 1 gói.
  - S10: offset 0,1 µs (C đến B trước): C thành công, A thất bại rồi truyền lại; offset 2,4 µs (A yếu đến trước): B khóa vào A, A hỏng do nhiễu C, C bị bỏ qua — INET không "bắt lại" tín hiệu mạnh đến sau.
  - S11: δ=1 µs < τ≈3,34 µs: va chạm tại B; δ=10 µs > τ: C cảm nhận A và hoãn, cả hai thành công.
  - Biểu đồ 6 (`results/plots/hidden_rts.pdf`, script `analysis/hidden_rts.sh` + `analysis/plot_hidden_rts.py`, 2 s, 3 seed): tải tổng 0,2/0,4/0,8/1,6 Mbit/s → PDR RTS tắt 0,987/0,954/0,682/0,417; RTS bật 1,000/0,999/0,971/0,570; thông lượng 1,6 Mbit/s: 0,649 (tắt) vs 0,929 Mbit/s (bật).
  - Biểu đồ 1–5: `results/plots/saturation_0*.pdf` từ `analysis/plot_saturation.py`, số liệu trong verify_g4_satur.md.
- Mô hình chung: 802.11b DSSS, DATA 2 Mbit/s, khung điều khiển 1 Mbit/s, slot 20 µs, SIFS 10 µs, DIFS 50 µs, CWmin 31, CWmax 1023; 20 mW, free-space 2,412 GHz; vùng giải mã ≈790 m (sensitivity −85 dBm), vùng cảm nhận sóng mang ≈1115 m (energyDetection −88 dBm), nhiễu không có ngưỡng cắt (mọi tín hiệu cộng vào SNIR). backoffOptimization=false (luôn DIFS+backoff) trừ S08, S10, S11. Qtenv: vòng tròn xanh = vùng giải mã; vùng cảm nhận KHÔNG vẽ (INET chỉ vẽ vùng nhiễu ~14 km nên đã tắt) — nói rõ trong tài liệu và cho số khoảng cách.
- Chạy: `./run.sh` (Qtenv, chọn config trong hộp thoại) hoặc `./run.sh Qtenv Scenario05_HiddenTerminal` trong cửa sổ OMNeT++ mingwenv; từ Git Bash: `../tools/opp.sh /d/MMT/CSMA_CA_Education 'sh run.sh Qtenv Scenario05_HiddenTerminal'`. Event log `results/<Config>/*.elog` mở trong OMNeT++ IDE → Sequence Chart. Module tô màu: xám IDLE, vàng BACKOFF, cam chờ kênh/NAV, xanh dương phát, xanh lá nhận, đỏ va chạm/lỗi; chữ trên nút ghi trạng thái và cw (xem verify_g5_vis.md để lấy bảng đúng).

## Quy tắc
- KHÔNG chép hình ảnh từ bất kỳ báo cáo/bài báo nào. Sơ đồ topology vẽ bằng khối mã ASCII. Không chèn ảnh ngoài.
- Không bịa kết quả; chỉ dùng số liệu ở trên và trong các file nguồn. Nếu một chi tiết không có trong nguồn, viết "xem log" thay vì đoán.
- Nói đúng giới hạn: S06 cs=off chỉ là đối chứng; S09 dùng lỗi có kiểm soát; S10 không có capture muộn; S04/S08/S12 tắt sameTransmissionStartTimeCheck chỉ để cho phép hai trạm phát cùng thời điểm, việc giải mã vẫn theo SNIR.
- Mỗi file Scenario gồm đúng 11 mục: 1 Tên kịch bản, 2 Mục đích, 3 Sơ đồ topology, 4 Vị trí và vai trò của 4 nút (bảng, lấy toạ độ từ omnetpp.ini), 5 Tham số cấu hình (bảng, kể cả seed), 6 Trình tự hoạt động của giao thức, 7 Hướng dẫn chạy mô phỏng, 8 Các sự kiện cần quan sát trong Qtenv, 9 Kết quả dự kiến và kết quả kiểm thử thực tế, 10 Giải thích hiện tượng, 11 Câu hỏi dành cho sinh viên (4–6 câu).
- Ghi ở cuối mỗi file: "Tài liệu do Antigravity soạn từ kết quả mô phỏng đã chạy; Claude kiểm tra."
