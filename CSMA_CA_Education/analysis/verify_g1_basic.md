# Kiểm chứng g1_basic

Đã chạy thực tế bằng OMNeT++ 6.5.0 + INET 4.7.0, cả ba cấu hình đến 30 ms.
Chỉ sửa `simulations/g1_basic.ini`, báo cáo này và các tệp trong `results/`.

Chung cả ba: A=(100,250,0), B=(400,250,0), C=(700,250,0), D=(1300,250,0) m.
A/C gửi mỗi nút đúng một UDP payload 500 B tới B:5000; B/D chỉ có UdpSink,
không sinh gói. StopTime=3 ms, sendInterval=1 s; stopTime không hủy gói đã nằm
trong MAC. Radio kế thừa [General]: 802.11b, DATA 2 Mbps, ACK 1 Mbps, scalar,
free-space, 20 mW, sensitivity -85 dBm, energyDetection -88 dBm, SNIR 4 dB.
CWmin=31, CWmax=1023, backoffOptimization=false, không RTS/CTS, không phân mảnh.
Đo được slot=20 us, DIFS=50 us, SIFS=10 us, DATA=2.448 ms, ACK=304 us.

Đã quét seed-set 0..30 bằng Cmdenv với hai nguồn cùng sinh ở 1 ms; bảng đầy đủ:
`results/g1_seed_sweep.csv`, log gốc: `results/g1_sweep_seed-<seed>.log`.
Seed 6 cho 3/20 khe; seed 30 cho 13/13 khe. Lệnh quét ban đầu định quét 0..63,
nhưng dừng tại seed 30 do kiểm tra sameTransmissionStartTimeCheck mặc định;
30 lần trước đó chạy hết 2 ms, seed 30 đã quan sát đủ hai lần rút đầu tiên.
Seed 30 sau đó được chạy lại đầy đủ với cấu hình cho phép bắt đầu đồng thời.

Lệnh đã chạy từ Git Bash tại D:/MMT (script chạy cả ba cấu hình):

```bash
bash CSMA_CA_Education/results/g1_run.sh
```

Nội dung lệnh trong script (ba seed được cố định trong g1_basic.ini):

```bash
tools/opp.sh /d/MMT/CSMA_CA_Education/simulations 'set -o pipefail; for config in Scenario02_BusyChannel Scenario03_RandomBackoff Scenario04_Collision; do opp_run -u Cmdenv -f omnetpp.ini -f g1_basic.ini -c $config --cmdenv-express-mode=false 2>&1 | sed "s/\x1b\[[0-9;]*m//g" > ../results/${config}.log || exit; done'
```

Lệnh quét đã chạy trong cùng môi trường `tools/opp.sh`:

```bash
for seed in {0..63}; do opp_run -u Cmdenv -f omnetpp.ini -f g1_basic.ini -c Scenario03_RandomBackoff --seed-set=$seed --sim-time-limit=2ms --record-eventlog=false --**.vector-recording=false --result-dir=../results/g1_sweep --output-scalar-file=../results/g1_sweep/seed-${seed}.sca --cmdenv-express-mode=false > ../results/g1_sweep_seed-${seed}.log 2>&1 || exit; done
```

Kiểm tra tự động: `python CSMA_CA_Education/results/g1_verify.py`.
Script đọc log, .sca, .vec và .elog thật; kết quả máy đọc được nằm trong
`results/g1_verification.json`. Tệp .elog/.sca/.vec/.vci của mỗi cấu hình nằm tại
`results/<Config>/`; log Cmdenv tại `results/<Config>.log`.
Các trích đoạn dưới giữ nguyên thời điểm, đường dẫn module và thông điệp;
chỉ rút ngắn phần dump gói dài bằng `...`. Đơn vị t là giây.

## Scenario02_BusyChannel

Seed=6; A.startTime=1 ms, C.startTime=2 ms. **ĐẠT**.
A phát từ 1.230 đến 3.678 ms; C sinh gói lúc DATA đang phát và vào DEFER lúc
2 ms (stateChanged vector: IDLE=0, DEFER=1, IFS_AND_BACKOFF=2).
Sau DATA, SIFS và ACK của A, C bắt đầu lần chờ cuối ở 3.994001385 ms,
chờ DIFS+20 khe=450 us, phát lúc 4.444001385 ms. B nhận đủ hai gói, không có
reception thất bại tại B và không có Data/Mgmt transmission failed ở A/C.

```text
[DETAIL] t=0.001 CSMA4Nodes.A.wlan[0].mac.dcf.channelAccess.contention: Starting contention: cw = 31, slots = 9, slotTime = 0.00002, ifs = 0.00005, eifs = 0.000364
[INFO] t=0.00123 CSMA4Nodes.A.wlan[0].mac.dcf: Transmitting, frame = (inet::Packet)UdpBasicAppData-0 (564 B) (inet::SequenceChunk) length = 564 B.
[DETAIL] t=0.002 CSMA4Nodes.C.wlan[0].mac.dcf.channelAccess.contention: Starting contention: cw = 31, slots = 20, slotTime = 0.00002, ifs = 0.00005, eifs = 0.000364
[INFO] t=0.003679000692 CSMA4Nodes.B.wlan[0].radio: Reception ended: successfully for (inet::physicallayer::WirelessSignal)UdpBasicAppData-0 (2.448 ms 570 B) (inet::Packet)UdpBasicAppData-0 (570 B) (inet::SequenceChunk) length = 570 B WHOLE as Reception, transmissionId = 0,  ...
[INFO] t=0.003689000692 CSMA4Nodes.B.wlan[0].radio: Transmission started: (inet::physicallayer::WirelessSignal)WlanAck (304 us 20 B) (inet::Packet)WlanAck (20 B) (inet::SequenceChunk) length = 20 B WHOLE as Ieee80211Transmission, mode = { Ieee80211DsssMode }, channel = { Iee ...
[INFO] t=0.003994001385 CSMA4Nodes.C.wlan[0].mac.dcf.channelAccess.contention: Scheduling contention end: backoffslots = 20, slotTime = 0.00002, waitInterval = 0.00045.
[INFO] t=0.004444001385 CSMA4Nodes.C.wlan[0].mac.dcf: Transmitting, frame = (inet::Packet)UdpBasicAppData-0 (564 B) (inet::SequenceChunk) length = 564 B.
[INFO] t=0.006893002077 CSMA4Nodes.B.wlan[0].radio: Reception ended: successfully for (inet::physicallayer::WirelessSignal)UdpBasicAppData-0 (2.448 ms 570 B) (inet::Packet)UdpBasicAppData-0 (570 B) (inet::SequenceChunk) length = 570 B WHOLE as Reception, transmissionId = 2,  ...
[INFO] t=0.006903002077 CSMA4Nodes.B.wlan[0].radio: Transmission started: (inet::physicallayer::WirelessSignal)WlanAck (304 us 20 B) (inet::Packet)WlanAck (20 B) (inet::SequenceChunk) length = 20 B WHOLE as Ieee80211Transmission, mode = { Ieee80211DsssMode }, channel = { Iee ...
[INFO] t=0.03 CSMA4Nodes.B.app[0]: CSMA4Nodes.B.app[0]: received 2 packets
```

## Scenario03_RandomBackoff

Seed=6; A/C.startTime=1 ms. **ĐẠT**.
A rút 3 khe, C rút 20 khe; A phát lúc 1.110 ms. C chuyển IFS_AND_BACKOFF→DEFER
lúc 1.112001385 ms sau trễ lan truyền A–C; còn 17 khe theo log khi lập lịch lại.
Đã đếm 3/20 khe, không rút backoff mới. Sau ACK của A, lần chờ cuối bắt đầu
3.874001385 ms; DIFS+17 khe=390 us, C phát 4.264001385 ms. B nhận đủ hai gói,
không lỗi tiếp nhận tại B và không lần truyền thất bại.

```text
[DETAIL] t=0.001 CSMA4Nodes.A.wlan[0].mac.dcf.channelAccess.contention: Starting contention: cw = 31, slots = 3, slotTime = 0.00002, ifs = 0.00005, eifs = 0.000364
[DETAIL] t=0.001 CSMA4Nodes.C.wlan[0].mac.dcf.channelAccess.contention: Starting contention: cw = 31, slots = 20, slotTime = 0.00002, ifs = 0.00005, eifs = 0.000364
[INFO] t=0.00111 CSMA4Nodes.A.wlan[0].mac.dcf: Transmitting, frame = (inet::Packet)UdpBasicAppData-0 (564 B) (inet::SequenceChunk) length = 564 B.
[INFO] t=0.003559000692 CSMA4Nodes.B.wlan[0].radio: Reception ended: successfully for (inet::physicallayer::WirelessSignal)UdpBasicAppData-0 (2.448 ms 570 B) (inet::Packet)UdpBasicAppData-0 (570 B) (inet::SequenceChunk) length = 570 B WHOLE as Reception, transmissionId = 0,  ...
[INFO] t=0.003569000692 CSMA4Nodes.B.wlan[0].radio: Transmission started: (inet::physicallayer::WirelessSignal)WlanAck (304 us 20 B) (inet::Packet)WlanAck (20 B) (inet::SequenceChunk) length = 20 B WHOLE as Ieee80211Transmission, mode = { Ieee80211DsssMode }, channel = { Iee ...
[INFO] t=0.003874001385 CSMA4Nodes.C.wlan[0].mac.dcf.channelAccess.contention: Scheduling contention end: backoffslots = 17, slotTime = 0.00002, waitInterval = 0.00039.
[INFO] t=0.004264001385 CSMA4Nodes.C.wlan[0].mac.dcf: Transmitting, frame = (inet::Packet)UdpBasicAppData-0 (564 B) (inet::SequenceChunk) length = 564 B.
[INFO] t=0.006713002077 CSMA4Nodes.B.wlan[0].radio: Reception ended: successfully for (inet::physicallayer::WirelessSignal)UdpBasicAppData-0 (2.448 ms 570 B) (inet::Packet)UdpBasicAppData-0 (570 B) (inet::SequenceChunk) length = 570 B WHOLE as Reception, transmissionId = 2,  ...
[INFO] t=0.006723002077 CSMA4Nodes.B.wlan[0].radio: Transmission started: (inet::physicallayer::WirelessSignal)WlanAck (304 us 20 B) (inet::Packet)WlanAck (20 B) (inet::SequenceChunk) length = 20 B WHOLE as Ieee80211Transmission, mode = { Ieee80211DsssMode }, channel = { Iee ...
[INFO] t=0.03 CSMA4Nodes.B.app[0]: CSMA4Nodes.B.app[0]: received 2 packets
```

## Scenario04_Collision

Seed=30; A/C.startTime=1 ms. **ĐẠT**.
Cả hai rút 13 khe và phát cùng t=1.310 ms. Hai tín hiệu đến B cùng
1.311000692 ms và chồng lấn tới 3.759000692 ms; B báo unsuccessfully cho tín hiệu
đang thử giải mã, bỏ khung lỗi và không ACK. Cả A/C hết thời gian chờ ACK
ở 3.980 ms (event `startRxTimeout`, ngay sau đó là transmission failed).
CW tăng 31→63=min(2×31+1,1023); A rút lại 52 khe, C 12 khe. C truyền lại trước,
A giữ 40 khe còn lại; B nhận C ở 6.811000692 ms, A ở 10.425002077 ms.
Sau ACK thành công, .elog ghi `resetCw` tại C lúc 7.126001384 ms và A lúc
10.740002769 ms. `Dcaf::resetCw()` gán `cw=cwMin=31`, xác nhận CW trở về 31
mà không cần tạo thêm gói. .sca: mỗi nút A/C có một lần gửi có retry, mỗi nút
chỉ tạo một gói UDP, không chạm giới hạn retry; B nhận đúng hai gói.

```text
[DETAIL] t=0.001 CSMA4Nodes.A.wlan[0].mac.dcf.channelAccess.contention: Starting contention: cw = 31, slots = 13, slotTime = 0.00002, ifs = 0.00005, eifs = 0.000364
[DETAIL] t=0.001 CSMA4Nodes.C.wlan[0].mac.dcf.channelAccess.contention: Starting contention: cw = 31, slots = 13, slotTime = 0.00002, ifs = 0.00005, eifs = 0.000364
[INFO] t=0.00131 CSMA4Nodes.A.wlan[0].mac.dcf: Transmitting, frame = (inet::Packet)UdpBasicAppData-0 (564 B) (inet::SequenceChunk) length = 564 B.
[INFO] t=0.00131 CSMA4Nodes.C.wlan[0].mac.dcf: Transmitting, frame = (inet::Packet)UdpBasicAppData-0 (564 B) (inet::SequenceChunk) length = 564 B.
[INFO] t=0.003759000692 CSMA4Nodes.B.wlan[0].radio: Reception ended: unsuccessfully for (inet::physicallayer::WirelessSignal)UdpBasicAppData-0 (2.448 ms 570 B) (inet::Packet)UdpBasicAppData-0 (570 B) (inet::SequenceChunk) length = 570 B WHOLE as Reception, transmissionId = 0 ...
[INFO] t=0.00398 CSMA4Nodes.A.wlan[0].mac.dcf: Data/Mgmt frame transmission failed
[INFO] t=0.00398 CSMA4Nodes.C.wlan[0].mac.dcf: Data/Mgmt frame transmission failed
[DETAIL] t=0.00398 CSMA4Nodes.A.wlan[0].mac.dcf.channelAccess.contention: Starting contention: cw = 63, slots = 52, slotTime = 0.00002, ifs = 0.00005, eifs = 0.000364
[DETAIL] t=0.00398 CSMA4Nodes.C.wlan[0].mac.dcf.channelAccess.contention: Starting contention: cw = 63, slots = 12, slotTime = 0.00002, ifs = 0.00005, eifs = 0.000364
[INFO] t=0.006811000692 CSMA4Nodes.B.wlan[0].radio: Reception ended: successfully for (inet::physicallayer::WirelessSignal)UdpBasicAppData-0 (2.448 ms 570 B) (inet::Packet)UdpBasicAppData-0 (570 B) (inet::SequenceChunk) length = 570 B WHOLE as Reception, transmissionId = 2,  ...
[INFO] t=0.010425002077 CSMA4Nodes.B.wlan[0].radio: Reception ended: successfully for (inet::physicallayer::WirelessSignal)UdpBasicAppData-0 (2.448 ms 570 B) (inet::Packet)UdpBasicAppData-0 (570 B) (inet::SequenceChunk) length = 570 B WHOLE as Reception, transmissionId = 4,  ...
[INFO] t=0.03 CSMA4Nodes.B.app[0]: CSMA4Nodes.B.app[0]: received 2 packets
t=0.007126001384 [elog] CMB sm 206 tm 210 m resetCw
t=0.010740002769 [elog] CMB sm 71 tm 75 m resetCw
```

## Giới hạn INET và cách diễn giải

- `RadioMedium.ned` mặc định `sameTransmissionStartTimeCheck="error"`.
  Chỉ Scenario04 đặt `"ignore"` để cho phép va chạm chủ ý. Đây là bỏ kiểm tra
  thời điểm bắt đầu; không thay công suất, suy hao, nhiễu hay kết quả giải mã.
- B chỉ thử giải mã một tín hiệu khi hai DATA đến đồng thời: một bản ghi
  `unsuccessfully`, tín hiệu còn lại `ignoring`. Không đòi hai dòng lỗi, cũng
  không coi lỗi tại D là bằng chứng va chạm tại B.
- `Contention.cc::computeRemainingBackoffSlots()` không in trực tiếp
  "remaining slots"; số còn lại xuất hiện ở `Scheduling contention end` lần sau.
  Đã đối chiếu vector stateChanged để xác định chính xác thời điểm đóng băng.
- Trong khe SIFS, INET có thể lập lịch backoff ngắn rồi hủy ngay khi NAV/ACK
  làm kênh bận; số khe được giữ nguyên. Báo cáo dùng lần lập lịch cuối sau ACK.
  Trễ lan truyền khoảng 1 us B–A/C và 2 us A–C được giữ nguyên trong thời gian.
- Bản INET release bỏ EV_DEBUG/EV_TRACE (OMNeT++ `clog.h`, NDEBUG → mức tối đa
  DETAIL), nên tăng log-level không tạo dòng "CW is reset". Đã xác minh trực tiếp
  cuộc gọi `resetCw` trong .elog cùng mã `Dcaf.cc::resetCw()` và
  `NonQosRecoveryProcedure.cc::ackFrameReceived()`; không suy diễn reset chỉ từ nhận UDP.
- Timer `startRxTimeout` cũng có thể chạy khi ACK đang được nhận thành công;
  chỉ kết luận ACK timeout khi cùng event có aborted/transmission failed và retry.
- Cảnh báo unused-entry chỉ ra mặc định [General] bị ghi đè có chủ ý bởi
  numApps và stopTime cụ thể; không phải tham số không hợp lệ trong g1_basic.ini.

Nguồn đã đối chiếu trong INET: `Contention.ned/.cc/.h`, `Dcaf.ned/.cc`,
`UdpBasicApp.ned`, `StationaryMobility.ned`, `RadioMedium.ned/.cc`,
`NonQosRecoveryProcedure.cc`, `Dcf.cc`. Không sửa NED chung, omnetpp.ini hoặc C++.
