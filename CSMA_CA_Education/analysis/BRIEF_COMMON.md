# Đề bài chung cho agent (CSMA/CA, 4 nút)

Project: `D:/MMT/CSMA_CA_Education`. OMNeT++ 6.5.0 (C:/omnetpp), INET 4.7.0 (sources: `D:/MMT/deps/inet-4.7.0/src/inet`, đã build).
- Mạng chung: `simulations/CSMA4Nodes.ned` (mạng `CSMA4Nodes`, đúng 4 AdhocHost A, B, C, D + visualizer, configurator, radioMedium). KHÔNG sửa file này, KHÔNG thêm nút.
- Cấu hình chung: `simulations/omnetpp.ini` phần `[General]` + `Scenario01_IdleChannel`. KHÔNG sửa file này. Đọc nó trước để biết mô hình radio (802.11b, 2 Mbit/s DATA, 1 Mbit/s điều khiển, scalar + free-space, 20 mW, sensitivity -85 dBm ≈ 790 m, energyDetection -88 dBm ≈ 1115 m, backoffOptimization=false, cwMin 31), ứng dụng (app[0] UdpSink cổng 5000 mọi nút; nút phát đặt numApps=2, app[1] UdpBasicApp, mặc định 1 gói 500 B rồi sendInterval=1s), vị trí mặc định A=100, B=400, C=700, D=1000 m (y=250).
- Mỗi kịch bản bạn làm là MỘT `[Config ScenarioXX_Name]` ghi vào FILE RIÊNG được giao (chỉ chứa các section [Config ...], không có [General]). Có thể dùng `extends`.
- Chạy (từ Git Bash, thư mục D:/MMT):
  `tools/opp.sh /d/MMT/CSMA_CA_Education/simulations "opp_run -u Cmdenv -f omnetpp.ini -f <file_của_bạn>.ini -c <Config> --cmdenv-express-mode=false 2>&1 | sed 's/\x1b\[[0-9;]*m//g' > /d/MMT/CSMA_CA_Education/results/<Config>.log"`
  rồi grep log. Dòng hữu ích: `Scheduling contention end: backoffslots = ...`, `Starting contention: cw = ..., slots = ...` (cần `**.cmdenv-log-level=detail` hoặc chạy thêm `--**.contention.cmdenv-log-level=detail`), `Transmitting, frame = ...`, `Reception started/ended: ... successfully/unsuccessfully`, `For the current frame exchange, we have CW = ... SRC = ...`, `ACK timeout`, `CTS timeout`, `NAV`, `Radio mode changed`. Kiểm tra thêm bằng `opp_scavetool` trên results/<Config>/*.sca/*.vec nếu cần.
  Kết quả ghi vào `results/<Config>/` (đã đặt trong [General]). Event log `.elog` được ghi tự động.
- Mã nguồn INET là nguồn sự thật: trước khi dùng một tham số, grep file .ned trong INET để chắc tên và đơn vị đúng.

## Nguyên tắc bắt buộc
- Chỉ 4 nút A, B, C, D; nút không cần thì không sinh lưu lượng. Không TCP, không định tuyến.
- Không hard-code kết quả, không làm giả va chạm hay animation. Va chạm phải phát sinh từ mô hình radio. Không viết C++ nếu chưa thật cần (nếu thật cần: dừng và báo lý do, đừng tự viết).
- Hiện tượng phải tái lập được: cố định seed (`seed-set`), thời điểm sinh gói (`startTime`), số gói (`stopTime` / `sendInterval`). Nếu cần chọn seed để có số khe backoff mong muốn thì quét seed bằng Cmdenv và ghi lại seed đã chọn.
- Không coi mọi ACK timeout / packet drop là collision.
- sim-time-limit ngắn (vài chục ms) để dễ xem trong Qtenv, trừ kịch bản thống kê.
- Chỉ báo "đạt" khi đã CHẠY và log xác nhận hiện tượng.

## Báo cáo cuối (in ra stdout, tiếng Việt, ngắn)
Với mỗi config: vị trí 4 nút, tham số chính, seed, lệnh đã chạy, trích 5–15 dòng log (có thời điểm t=) chứng minh hiện tượng, kết quả đạt/không đạt, giới hạn của INET đã gặp.
Ghi thêm cùng nội dung đó vào file `analysis/verify_<tên nhóm>.md`.
