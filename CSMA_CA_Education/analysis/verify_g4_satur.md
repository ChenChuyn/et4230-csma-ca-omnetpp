# Kiểm chứng g4_satur — Scenario12_Saturation

Kết quả: **ĐẠT**, đã chạy đủ 36/36 lượt (3 số nút phát × 4 mức tải × 3 seed),
mỗi lượt kết thúc ở t=5s. Đã chạy lại run 33 để lấy log chi tiết và kiểm tra tái lập.
OMNeT++ 6.5.0, INET 4.7.0; kiểm chứng ngày 06/12/2026.

## Cấu hình và phạm vi

Chỉ tạo `simulations/g4_satur.ini`, `analysis/plot_saturation.py`, báo cáo này và
kết quả trong `results/`. Giữ nguyên mạng chung và `simulations/omnetpp.ini`.

Mạng có đúng 4 nút: A=(500,100), B=(500,250), C=(350,250), D=(650,250) m.
Khoảng cách lớn nhất là C–D=300m, mọi nút nghe nhau với cấu hình radio chung;
ba nguồn đều cách B 150m. B chỉ có UdpSink app[0], cổng 5000. Khi senders=1 chỉ A
phát; senders=2 có A,C; senders=3 có A,C,D. Cú pháp `numApps` có điều kiện đã được
OMNeT++ 6.5 thực thi trên cả 36 lượt; nút không hoạt động không có app[1].

Payload UDP 500B, đích B; thời điểm bắt đầu A/C/D tương ứng 1/2/3ms. Khoảng gửi
exponential có kỳ vọng low=40ms, medium=10ms, high=5ms, saturated=0.5ms, tương ứng
tải danh định **mỗi nguồn** 0.1/0.4/0.8/8 Mbit/s. Tải tổng bằng tải mỗi nguồn nhân N.
`sim-time-limit=5s`, `warmup-period=0.5s`, cửa sổ thống kê T=4.5s, `repeat=3`,
`seed-set=${repetition}` (0,1,2). Giữ 802.11b DATA=2Mbps, ACK/điều khiển=1Mbps,
20mW, FreeSpacePathLoss, sensitivity=-85dBm, energyDetection=-88dBm,
SNIR threshold=4dB, cwMin=31, cwMax=1023, backoffOptimization=false, RTS tắt.

Tắt eventlog và vector recording, giữ scalar. OMNeT++ vẫn tạo file `.vec`/`.vci`
chứa khai báo/metadata: đã quét 36 `.vec`, **0 mẫu vector**, và **0 `.elog`**.

## Cách đo và nguồn INET

- Throughput tổng = 8 × `B.app[0].packetReceived:sum(packetBytes)` / 4.5s.
  Đây là goodput payload UDP, không gồm header hay các lần truyền lại.
- Throughput từng nút được đo **ngay tại UdpSink của B**. Đặt packetName là
  `SourceA`, `SourceC`, `SourceD`; INET `demuxApp` bỏ hậu tố sequence `-<số>`.
  Recorder `count(demuxApp)` và `sum(packetBytes(demuxApp))` cho số nhận/byte nhận
  theo nguồn. Tổng ba nguồn phải bằng scalar tổng của B ở từng lượt; script
  dừng với lỗi nếu không khớp. Không phân bổ lượng nhận theo tỷ lệ lượng gửi.
- PDR = tổng `packetReceived:count` của B / tổng `app[1].packetSent:count` của
  các nguồn hoạt động. Cả hai được lọc warmup theo thời điểm phát signal.
  Đây là tỷ số đếm trong cửa sổ [0.5,5)s, không theo cohort gói sinh trong cửa sổ:
  gói sinh trước 0.5s có thể đến sau 0.5s, gói sinh trước 5s có thể còn trong hàng
  đợi khi mô phỏng dừng. Vì vậy PDR có thể hơi vượt 1; giữ nguyên số đo, không cắt
  về 100%. Mất gói ứng dụng ở tải cao còn bao gồm tràn hàng đợi và gói chưa tới B.
- Delay = mean của `B.app[0].endToEndDelay:stats`, nguồn `dataAge(packetReceived)`;
  `UdpBasicApp` gắn CreationTimeTag vào payload khi tạo gói. Chỉ đo gói đã nhận,
  bao gồm thời gian chờ hàng đợi và MAC. Số mẫu delay phải bằng số gói B nhận.
- Retries = tổng `wlan[0].mac.dcf.packetSentToPeerWithRetry:count` của các nguồn.
  Đây là **số lần phát khung có retry bit**, không phải số gói ứng dụng khác nhau.
  CSV còn ghi riêng queue-overflow drops và retry-limit drops; không gọi chúng
  là collision.
- Chỉ báo collision: `B.wlan[0].mac.packetDropIncorrectlyReceived:count` (tín hiệu
  lỗi từ mac.rx lan lên mac), chia cho `packetReceivedFromLower:count` của cùng MAC.
  Đơn vị là tỷ lệ khung PHY chuyển lên MAC bị nhận sai; CSV có thêm số khung/s.
  Chỉ báo này **không phải xác suất va chạm chính xác của mọi lần phát**: có thể
  gồm lỗi theo NistErrorModel, và không đếm các tín hiệu radio không thử giải mã
  hoặc bỏ qua khi đang thu khung khác. Không cộng ACK timeout, mọi drop, hoặc
  mọi lần retry vào số collision. Log minh họa hai tín hiệu chồng nhau tại B,
  một khung nhận sai và một khung bị bỏ qua; không đếm chúng thành hai khung lỗi.
- Jain = (Σ x_i)² / (N × Σ x_i²), x_i là throughput nhận thật tại B theo nguồn,
  chỉ tính các nguồn hoạt động. Tính trên từng lượt, sau đó lấy trung bình 3 lượt.

Nguồn đã đối chiếu trực tiếp: `applications/udpapp/UdpSink.ned`,
`UdpBasicApp.ned/.cc`, `common/ResultFilters.h/.cc` (DemuxAppFilter),
`linklayer/ieee80211/mac/coordinationfunction/Dcf.ned`, `Ieee80211Mac.ned`,
`Rx.cc`, `queue/PendingQueue.ned`, `physicallayer/wireless/common/radio/packetlevel/Radio.cc`
và `common/medium/RadioMedium.ned/.cc` trong `D:/MMT/deps/inet-4.7.0/src/inet/`.

## Giới hạn và điều chỉnh INET đã kiểm chứng

INET 4.7 mặc định `sameTransmissionStartTimeCheck="error"`. Run 15 (N=2,
medium, seed=0) dừng tái lập ở t=0.711304815963s vì hai khung bắt đầu cùng lúc,
khi các DCF contender cùng hết backoff. Đây là một trường hợp hợp lệ của DCF
cần khảo sát. Đặt **chỉ** `*.radioMedium.sameTransmissionStartTimeCheck="ignore"`
trong config riêng. Đối chiếu mã nguồn xác nhận tham số chỉ điều khiển bộ kiểm
tra trùng thời điểm, không tắt cộng nhiễu, SNIR hay mô hình lỗi. Run 15 giới hạn
1s sau sửa đã hoàn thành; sau đó chạy lại toàn bộ 36 lượt thành công. Log trước/sau:
`results/g4_diagnostic_before.log`, `results/g4_diagnostic_after.log`.

Cảnh báo unused-entry của config chung là do các giá trị bị override; cảnh báo
`C/D.app[1]` ở lượt ít nguồn là do các app đó không được tạo. Không có lỗi thực thi
trong 36 log cuối. Không sửa C++, không thêm nút hay tạo va chạm giả.

Mức ~1.7 Mbit/s trong gợi ý không phải capacity áp đặt cho mô hình này. Log đo
DATA=2.448ms, ACK=304us; thêm SIFS≈10us, DIFS=50us và backoff trung bình 310us
cho một nút bão hòa: 4000bit / 3.122ms ≈ **1.281 Mbit/s**, sát số đo 1.2794.
Tăng từ 1 lên 2 nguồn làm throughput tăng nhẹ 1.57%, rồi giảm 1.03% khi lên
3 nguồn; đây là vùng gần bão hòa, không phải giảm đơn điệu tuyệt đối. Chia sẻ
kênh có thể giảm khoảng rỗi trong khi va chạm làm giảm phần lợi đó.

Đây là thống kê cửa sổ hữu hạn 5s, warmup 0.5s; chưa khẳng định ổn định dài hạn.
PendingQueue mặc định hữu hạn 100 gói làm tràn hàng đợi khi offered load vượt
capacity. PDR thấp ở saturated không thể diễn giải thành tỷ lệ va chạm.

## Lệnh đã chạy

Từ Git Bash tại `D:/MMT`, đã kiểm tra `opp_run -h`, `opp_runall -h` và
`opp_scavetool export -h`: bản này dùng `opp_runall -j8`; `opp_run` không có `-j`.

```bash
tools/opp.sh /d/MMT/CSMA_CA_Education/simulations \
  'opp_run -u Cmdenv -f omnetpp.ini -f g4_satur.ini -c Scenario12_Saturation -q runs > ../results/g4_run_matrix.log 2>&1'

tools/opp.sh /d/MMT/CSMA_CA_Education/simulations \
  'opp_runall -j8 -b1 opp_run -u Cmdenv -f omnetpp.ini -f g4_satur.ini -c Scenario12_Saturation > ../results/g4_batch.log 2>&1'

# plot_saturation.py thực hiện lệnh export dưới đây qua tools/opp.sh:
# opp_scavetool export -F CSV-R -o ../results/g4_saturation_export.csv ../results/Scenario12_Saturation/*.sca
python CSMA_CA_Education/analysis/plot_saturation.py

# Đường đọc CSV có sẵn cũng đã chạy và đạt:
python CSMA_CA_Education/analysis/plot_saturation.py \
  --csv CSMA_CA_Education/results/g4_saturation_export.csv
```

Lượt log chi tiết chạy lại đúng run 33, N=3, saturated, seed=0, đủ 5s, kết quả
riêng ở `results/g4_evidence/`. Lệnh bên trong `tools/opp.sh`:

```bash
opp_run -u Cmdenv -f omnetpp.ini -f g4_satur.ini -c Scenario12_Saturation -r 33 \
  --result-dir=../results/g4_evidence --cmdenv-express-mode=false \
  --cmdenv-event-banners=false '--cmdenv-log-prefix=t=%t %M | ' \
  '--*.B.wlan[0].radio.cmdenv-log-level=info' \
  '--*.B.wlan[0].mac.rx.cmdenv-log-level=info' \
  '--*.B.app[0].cmdenv-log-level=info' \
  '--**.contention.cmdenv-log-level=detail' \
  '--*.A.wlan[0].mac.dcf.cmdenv-log-level=detail'
```

Stdout/stderr được lưu ở `results/g4_evidence.log`, đã bỏ mã màu ANSI.
29 trường số của lượt này khớp chính xác run 33 trong bộ 36 lượt.
Sau warmup, 97 dòng `Received an erroneous frame` khớp scalar 97; 1.434 dòng nhận
UDP khớp scalar tổng; A=494, C=464, D=476 khớp từng demux scalar. B nhận
1.531 khung từ PHY, nên tỷ lệ lỗi riêng lượt seed=0 là 97/1531=6.3357%.

## Log chứng minh hiện tượng

Các dòng sau thuộc cửa sổ sau warmup; dấu `...` rút gọn metadata của dòng radio,
không thay thời điểm hay nội dung chính. Bản đầy đủ: `results/g4_evidence_excerpt.log`.

```text
t=0.500092113488 CSMA4Nodes.C.wlan[0].mac.dcf.channelAccess.contention | Starting contention: cw = 31, slots = 6, slotTime = 0.00002, ifs = 0.00005, eifs = 0.000364
t=0.502670613834 CSMA4Nodes.B.wlan[0].radio | Reception ended: unsuccessfully for (inet::physicallayer::WirelessSignal)SourceA-46 ... startTime = 0.500222613834, endTime = 0.502670613834 ...
t=0.502670613834 CSMA4Nodes.B.wlan[0].radio | Reception ended: ignoring (inet::physicallayer::WirelessSignal)SourceD-50 ... startTime = 0.500222613834, endTime = 0.502670613834 ...
t=0.502670613834 CSMA4Nodes.B.wlan[0].mac.rx | Received an erroneous frame from PHY, dropping it.
t=0.505523614526 CSMA4Nodes.B.app[0] | Received packet: (inet::Packet)SourceC-60 (500 B) ... 10.0.0.3:1025 --> 10.0.0.2:5000 ...
t=0.508436615218 CSMA4Nodes.B.app[0] | Received packet: (inet::Packet)SourceD-50 (500 B) ... 10.0.0.4:1025 --> 10.0.0.2:5000 ...
t=0.511329115564 CSMA4Nodes.A.wlan[0].mac.dcf | For the current frame exchange, we have CW = 63 SRC = 1 LRC = 0 SSRC = 1 and SLRC = 0
t=0.51132961591 CSMA4Nodes.B.app[0] | Received packet: (inet::Packet)SourceA-46 (500 B) ... 10.0.0.1:1025 --> 10.0.0.2:5000 ...
<!> Simulation time limit reached -- at t=5s, event #216968
```

## Bảng số liệu

Trung bình cộng ba lượt; Mbit/s là payload nhận tại B. B lỗi % là chỉ báo collision
định nghĩa ở trên. Độ lệch chuẩn mẫu và toàn bộ counter theo từng lượt có trong
`results/g4_saturation_summary.csv` và `results/g4_saturation_runs.csv`.

| N | Load | Total Mbit/s | A Mbit/s | C Mbit/s | D Mbit/s | PDR % | Delay ms | Retries | B bad frames | B bad % | Jain |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | low | 0.0939 | 0.0939 | 0.0000 | 0.0000 | 99.694 | 2.992 | 0.0 | 0.0 | 0.000 | 1.0000 |
| 1 | medium | 0.4113 | 0.4113 | 0.0000 | 0.0000 | 99.930 | 3.493 | 0.0 | 0.0 | 0.000 | 1.0000 |
| 1 | high | 0.8036 | 0.8036 | 0.0000 | 0.0000 | 100.073 | 5.363 | 0.0 | 0.0 | 0.000 | 1.0000 |
| 1 | saturated | 1.2794 | 1.2794 | 0.0000 | 0.0000 | 15.875 | 317.806 | 0.0 | 0.0 | 0.000 | 1.0000 |
| 2 | low | 0.1994 | 0.0978 | 0.1016 | 0.0000 | 99.698 | 3.123 | 0.0 | 0.0 | 0.000 | 0.9994 |
| 2 | medium | 0.8124 | 0.4095 | 0.4030 | 0.0000 | 100.183 | 5.500 | 11.3 | 5.7 | 0.610 | 0.9995 |
| 2 | high | 1.2999 | 0.6439 | 0.6560 | 0.0000 | 81.415 | 432.628 | 92.7 | 46.7 | 3.093 | 0.9998 |
| 2 | saturated | 1.2996 | 0.6486 | 0.6510 | 0.0000 | 8.073 | 620.336 | 92.7 | 46.7 | 3.094 | 0.9998 |
| 3 | low | 0.3025 | 0.0990 | 0.1004 | 0.1031 | 99.900 | 3.330 | 0.0 | 0.0 | 0.000 | 0.9977 |
| 3 | medium | 1.1881 | 0.4136 | 0.3887 | 0.3858 | 100.031 | 23.600 | 78.0 | 38.7 | 2.756 | 0.9976 |
| 3 | high | 1.2800 | 0.4270 | 0.4326 | 0.4204 | 53.351 | 826.011 | 188.3 | 92.0 | 6.005 | 0.9993 |
| 3 | saturated | 1.2862 | 0.4444 | 0.4178 | 0.4240 | 5.335 | 917.476 | 172.7 | 85.0 | 5.549 | 0.9983 |

## Kiểm tra và biểu đồ

`results/g4_saturation_validation.json`: 8/8 kiểm tra đạt, gồm ma trận đủ 36 lượt,
seed/repetition, số đo hữu hạn, PDR thấp gần 1, throughput bão hòa <2 Mbit/s,
plateau, chỉ báo collision tăng theo N và miền giá trị Jain. PDR thấp theo từng
lượt nằm trong [0.990826,1.004329]; trung bình theo N=1/2/3 là
99.694% / 99.698% / 99.900%. Jain tại saturated tương ứng
1.0000 / 0.9998 / 0.9983.

`results/g4_integrity.json`: 10/10 kiểm tra log/artifact đạt: 36 lượt kết thúc
đúng 5s; không có mẫu vector/eventlog; cùng seed tái lập; log khớp scalar lỗi,
scalar nhận tổng và ba scalar nguồn; đủ 5 PDF biên dịch thành công.

Lệnh `python -c "import matplotlib"` trả `ModuleNotFoundError`, vì vậy xuất đủ
CSV và 5 file pgfplots `.tex` theo yêu cầu. TinyTeX có sẵn nên đã biên dịch thêm
5 PDF, mỗi file một trang, đều exit code 0:

1. [Throughput theo số nguồn, saturated](../results/plots/saturation_01_throughput_senders.pdf), gồm tổng và từng nguồn.
2. [Chỉ báo collision theo số nguồn, saturated](../results/plots/saturation_02_collision_senders.pdf).
3. [Throughput theo tải](../results/plots/saturation_03_throughput_bps_load.pdf).
4. [Delay theo tải](../results/plots/saturation_04_delay_s_load.pdf).
5. [PDR theo tải](../results/plots/saturation_05_pdr_load.pdf).

Error bar là ±1 độ lệch chuẩn mẫu của 3 seed, không phải khoảng tin cậy 95%.
Trục tải dùng thang logarithm, giá trị là Mbit/s danh định mỗi nguồn. Hình 3–5
có một đường cho mỗi N. File `.tex` cùng tên có thể biên dịch lại bằng
`pdflatex -interaction=nonstopmode -halt-on-error -output-directory <thư_mục_plots> <file.tex>`.

Script có `--results`, `--csv`, `--export-csv`, `--config`, `--receiver`,
`--sender-nodes`, `--source-prefix`, `--senders-var`, `--load-var`, `--load-order`,
`--offered-mbps`, `--saturated-label`, `--expected-senders`, `--expected-repetitions`,
`--output-dir`, `--data-dir`, `--prefix`, `--scavetool`, `--opp-wrapper`;
đọc dữ liệu, module và mức tải qua tham số để dùng lại cho chiến dịch sau.
Biểu đồ hidden RTS on/off thứ 6 để làm sau theo đề bài, chưa sinh dữ liệu cho nó.
