# g5_vis — MacStateVisualizer, đã build và kiểm chứng

Ngày kiểm chứng: 2026-12-06. OMNeT++ 6.5.0, INET 4.7.0, Windows clang64, release.

**ĐẠT.** Có đúng một simple module C++ `csmaedu::MacStateVisualizer`, chỉ quan sát signal và sửa display string trong `refreshDisplay()`. Không tạo timer/message, không rút RNG, không gọi hàm điều khiển MAC/radio, không sửa gói. Quyền viết C++ được chỉ định rõ trong nhiệm vụ `tasks/g5_vis.md`.

## Sản phẩm và tích hợp

- Mã nguồn: `src/MacStateVisualizer.cc`, khai báo NED: `src/MacStateVisualizer.ned`.
- Thư viện release: **`D:/MMT/CSMA_CA_Education/src/libcsmaedu.dll`**.
- Mạng kiểm thử kế thừa: `src/test/CSMA4NodesVis.ned`, tên đầy đủ `csmaedu.test.CSMA4NodesVis`. Giữ nguyên đúng bốn host A/B/C/D.
- Config chỉ chứa `[Config ...]`: `simulations/g5_vis.ini`.
- Tái chạy: `src/build.sh`, `src/test/run.sh`; kiểm chứng kết quả thật bằng `src/test/verify.py`.
- Log: `results/G5_Vis*.log`; `.elog`, `.sca`, `.vec` nằm trong thư mục kết quả tương ứng.
- Kết quả kiểm chứng máy: `results/g5_vis_verification.txt`.

**Không sửa** `simulations/CSMA4Nodes.ned` và `simulations/omnetpp.ini`. SHA256 trước/sau giống nhau:

```text
omnetpp.ini     5F91272C48AB555A29AEFF657940286F81D1DEAF4157E886539C67528806C1A9
CSMA4Nodes.ned  EE09F2006BAE029332BB354E752D912F704C6A41C6581409A46AAD6CC27DB11E
```

Claude tích hợp bằng cách **thay hai dòng hiện có** trong `[General]` của `simulations/omnetpp.ini` bằng:

```ini
ned-path = .;../src;../../deps/inet-4.7.0/src
load-libs = ../../deps/inet-4.7.0/src/INET ../src/csmaedu
```

Thêm import ở đầu `simulations/CSMA4Nodes.ned`:

```ned
import csmaedu.MacStateVisualizer;
```

Thêm đúng submodule này trong phần `submodules:`:

```ned
stateVis: MacStateVisualizer { @display("p=420,440"); }
```

Không đổi `network = CSMA4Nodes` cho mạng chung. Mạng kế thừa chỉ dùng để kiểm thử độc lập. Đã chạy thêm `results/g5_integration.ini`, là bản sao của INI chung có hai dòng tích hợp trên (đổi `.` thành `../simulations` vì file nằm trong `results`), và kết thúc thành công tại t=0.015s, event #99, **không dùng `-n`/`-l`**. Log: `results/G5_VisIntegration.log`.

## Lệnh đã chạy

Từ Git Bash tại `D:/MMT`:

```bash
tools/opp.sh /d/MMT/CSMA_CA_Education/src 'bash build.sh'
tools/opp.sh /d/MMT/CSMA_CA_Education/simulations 'bash ../src/test/run.sh'
```

Lệnh kiểm chứng từ PowerShell tại `D:/MMT/CSMA_CA_Education`:

```powershell
python src/test/verify.py
```

`build.sh` chạy `opp_makemake --make-so -o csmaedu` với include/library INET rồi `make MODE=release CXX=clang++ -j2`. Dùng clang++ trực tiếp vì ccache mặc định cần ghi ngoài workspace. `tools/opp.sh` có thể in cảnh báo HOME của tài khoản sandbox; mô phỏng vẫn chạy thành công.

Lệnh Cmdenv thật trong `run.sh`, với từng tên config ở bảng dưới:

```bash
opp_run -u Cmdenv -f omnetpp.ini -f g5_vis.ini -c <Config> \
  -n '.;../src;../../deps/inet-4.7.0/src' \
  -l ../../deps/inet-4.7.0/src/INET -l ../src/csmaedu \
  --cmdenv-express-mode=false
```

Script bỏ mã ANSI và lưu toàn bộ stdout/stderr vào `results/<Config>.log`, kiểm tra exit code qua `pipefail`. Tải INET trước csmaedu để Windows tìm được DLL phụ thuộc. `ned-path` và `load-libs` chỉ hợp lệ trong `[General]`; do đó không đặt chúng trong các section config. Có thể chạy riêng một config bằng `bash ../src/test/run.sh <Config>`.

## Cấu hình và kết quả

Mọi nút có y=250m, z=0m. Chung: 802.11b DCF, DATA 2Mbps/control 1Mbps, công suất 20mW, scalar/free-space, sensitivity -85dBm, energy detection -88dBm, SNIR 4dB, CW 31..1023, `backoffOptimization=false`, GlobalArp; mỗi nguồn gửi đúng một UDP payload 500B, interval 1s. B/D không sinh lưu lượng; C cũng không sinh trong RetryLimit. Seed cố định **0**, không quét seed, không làm giả va chạm.

| Config | x(A,B,C,D), m | Thời điểm nguồn và thay đổi chính | Limit | Kết quả |
|---|---|---|---|---|
| G5_VisContention | 100,400,700,1000 | A→B và C→B cùng 1ms; RTS threshold 3000B | 15ms | Đạt: freeze/resume, DATA/ACK; B nhận 2 gói |
| G5_VisControl | 100,400,700,1000 | Như Contention; `stateVis.enabled=false` | 15ms | Đạt: không có STATE; kết quả giao thức giống hệt |
| G5_VisRtsCts | 100,400,700,1000 | Như Contention; RTS threshold 0B | 15ms | Đạt: WAIT CTS rồi WAIT ACK; B nhận 2 gói |
| G5_VisHiddenCollision | 100,800,1500,2200 | A/C cùng 1ms; A–C=1400m, A–B=C–B=700m | 30ms | Đạt: DATA chồng lấn, RX error tại B, CW tăng/truyền lại |
| G5_VisRetryLimit | 100,3000,700,1000 | Chỉ A→B tại 1ms; shortRetryLimit=2 | 15ms | Đạt: không có RX error; retry limit rồi IDLE, B nhận 0 gói |
| G5_VisDefer | 100,400,700,1000 | A→B tại 1ms, C→B tại 2ms khi kênh đang bận | 15ms | Đạt: C defer/NAV rồi phát; B nhận 2 gói |
| G5_VisFakeGui | 100,400,700,1000 | Như Contention; `cmdenv-fake-gui=true` | 15ms | Đạt: refreshDisplay thực sự cập nhật chữ/màu cả bốn host |

## Signal và cách suy luận

Đăng ký ở `getSimulation()->getSystemModule()->subscribe(...)`. Mỗi nguồn signal được đi ngược cây module tới host trực tiếp dưới network; chỉ nhận A/B/C/D. `stateChanged` được lọc đúng kiểu `Contention`, radio được lọc theo `IRadio`, NAV theo `Rx`, frame phát theo `Ieee80211Mac`.

| Signal | Kiểu giá trị thật trong INET 4.7 | Nguồn đã kiểm tra |
|---|---|---|
| stateChanged | long, enum IDLE/DEFER/IFS_AND_BACKOFF; phát trước và sau FSM | Contention.cc:90,146 |
| backoffStarted / backoffStopped | simtime_t, deadline tuyệt đối / 0 | Contention.cc:168,191,200 |
| backoffPeriodGenerated (bổ sung) | long, số khe ban đầu | Contention.cc:83 |
| navChanged | simtime_t, **thời lượng còn lại**, có thể phát 0 trước giá trị mới | Rx.cc:86,199,203,206 |
| contentionWindowChanged | long, CW mới | NonQosRecoveryProcedure.ned:30 và .cc:37,218,227 |
| frameSequenceStarted / frameSequenceFinished | cObject*, FrameSequenceContext | Dcf.cc:76,189 |
| transmissionStateChanged / receptionStateChanged / receivedSignalPartChanged | long, các enum IRadio/IRadioSignal | Radio.cc:577,590,600; IRadio.h |
| packetDropped | Packet* và **details=PacketDropDetails*** | Rx.cc:108–110; common/Simsignals_m.h |
| retryLimitReached | Packet* | NonQosRecoveryProcedure.cc:147 |
| packetSentToLower (bổ sung) | cObject*; lọc Packet*, bỏ qua lệnh radio | MacProtocolBase.cc:68–71 |
| packetReceivedFromPeer (bổ sung) | Packet*, frame đã được DCF chấp nhận | Dcf.cc:204,301 |

Đọc header trước PHY để biết RTS hay DATA unicast. Chỉ chuyển sang WAIT khi phát thật sự kết thúc; nhận ACK/CTS hợp lệ hoặc kết thúc frame sequence sẽ xóa WAIT. Không giữ con trỏ packet. `navEnd=now+interval`. Freeze chỉ được xác nhận khi backoff bị hủy trước deadline, số khe sinh ban đầu >0 và FSM chuyển DEFER; hủy để chuyển EIFS không bị kết luận là freeze. CW tăng hoặc bit retry báo RETRANSMISSION; retry limit xóa badge truyền lại và ghi `[RETRY LIMIT]`.

## Bảng màu và giới hạn

| Nhãn | Màu icon (70%) |
|---|---|
| IDLE | gray |
| CHANNEL BUSY/DEFER | orange |
| DIFS+BACKOFF | yellow |
| BACKOFF FREEZE | goldenrod |
| TRANSMITTING | dodgerblue |
| RECEIVING | limegreen |
| WAIT ACK / WAIT CTS | mediumpurple |
| NAV WAIT | darkorange |
| COLLISION/RX ERROR | red |
| RETRANSMISSION | lightcoral |

Mỗi lần đổi nhãn có `EV_INFO [STATE] <node> <label> cw=<cw> t=<time>s`, có cả trong `.elog`. `refreshDisplay()` giữ tên icon cũ, đổi `i` và `t=<NHÃN> cw=<cw>` cùng một lần để màu/chữ nhất quán; không phát thông báo display nếu không đổi.

- Signal công khai gộp IFS và backoff, không cho biết ranh giới riêng của DIFS/BACKOFF; dùng DIFS+BACKOFF như nhiệm vụ cho phép. Khi INET chuyển EIFS sau lỗi, nhãn gộp vẫn là DIFS+BACKOFF, không khẳng định đó là DIFS thuần.
- Chỉ có một badge: ưu tiên TX → RX error → freeze → RX → WAIT → NAV → retry → contention → busy → idle. Sender bị freeze có thể đồng thời đang nghe frame; badge ưu tiên freeze. Các signal lồng nhau có thể tạo nhiều chuyển tiếp cùng thời điểm; Qtenv hiển thị trạng thái sau event.
- RX error giữ tối đa 100µs theo thời gian mô phỏng, được đánh giá lại ở signal tiếp theo hoặc lần refresh; không tạo timer riêng. Vì vậy log có thể ghi nhãn thoát lỗi muộn hơn 100µs nếu không có signal của host trong khoảng đó.
- Lỗi chỉ lấy từ `PacketDropDetails::reason == INCORRECTLY_RECEIVED`. Không coi ACK/CTS timeout là collision. Nhãn COLLISION/RX ERROR chỉ khẳng định lỗi nhận, không tự phân biệt nguyên nhân. Trong HiddenCollision, lỗi được đối chiếu với hai DATA phát chồng lấn tại B. Lỗi preamble/header mà INET không phát packetDropped sẽ không được suy đoán thành va chạm.
- Không mở Qtenv theo yêu cầu. Fake GUI gọi `refreshDisplay()` thật và kiểm tra bản ghi `MDC` trong eventlog, nên đã kiểm chứng đường cập nhật display; chưa đánh giá bố cục bằng mắt trong Qtenv.

## Kiểm chứng tính thụ động

So sánh Contention và Control, bỏ metadata run/config, giữ nguyên thứ tự dữ liệu:

- 933 bản ghi scalar/statistic/field/bin trùng khớp.
- 702 khai báo/sample vector trùng khớp cả event number, thời gian, giá trị.
- 99 event header trong `.elog` trùng khớp cả event number/time/module/cause/message ID.
- FakeGui cũng trùng toàn bộ scalar/vector và event number/time/module/cause. Chỉ bỏ message ID khi đối chiếu FakeGui vì visualizer INET tạo bản sao gói khi GUI bật, làm dịch số ID; số và thứ tự sự kiện vẫn giống.
- FakeGui xác nhận đúng icon `device/laptop`, màu, phần trăm 70 và nhãn/CW trên cả A/B/C/D; không có màu/chữ lệch nhau trong các bản ghi display đã cập nhật.
- Cả bảy config kết thúc đúng sim-time-limit, không có lỗi/cảnh báo mô phỏng. Mã kiểm chứng cũng xác nhận retry-limit trở lại IDLE và trường hợp mất ACK do B ngoài tầm không bị gắn RX error.

## Trích log chứng minh (mỗi config 5–15 dòng)

Dòng STATE giữ nguyên thời điểm do module ghi. Với Control, tiền tố `t=` được lấy từ event header ngay trước dòng log INET; không phải nhãn do bộ quan sát phát. Mỗi config đã chạy bằng lệnh Cmdenv nêu trên với đúng `-c` tương ứng. Dấu `...` chỉ phần đuôi dòng log dài được lược bỏ.

### G5_VisContention — ĐẠT

```text
[STATE] A DIFS+BACKOFF cw=31 t=0.001s
[STATE] C DIFS+BACKOFF cw=31 t=0.001s
[STATE] C TRANSMITTING cw=31 t=0.00105s
[STATE] A BACKOFF FREEZE cw=31 t=0.001052001385s
[STATE] C WAIT ACK cw=31 t=0.003498s
[STATE] B TRANSMITTING cw=31 t=0.003509000692s
[STATE] A TRANSMITTING cw=31 t=0.004284001385s
[STATE] A WAIT ACK cw=31 t=0.006732001385s
```

### G5_VisControl — ĐẠT

```text
t=0.001s [DETAIL]	Starting contention: cw = 31, slots = 21, slotTime = 0.00002, ifs = 0.00005, eifs = 0.000364
t=0.001s [DETAIL]	Starting contention: cw = 31, slots = 0, slotTime = 0.00002, ifs = 0.00005, eifs = 0.000364
t=0.00105s [INFO]	Transmitting, frame = (inet::Packet)UdpBasicAppData-0 (564 B) (inet::SequenceChunk) length = 564 B.
t=0.003499000692s [INFO]	Reception ended: successfully for (inet::physicallayer::WirelessSignal)UdpBasicAppData-0 (2.448 ms 570 B) (inet::Packet)UdpBasicAppData-0 (570 B) (inet::SequenceChunk) length = 570 B WHOLE ...
t=0.003499000692s [INFO]	Reception ended: successfully for (inet::physicallayer::WirelessSignal)UdpBasicAppData-0 (2.448 ms 570 B) (inet::Packet)UdpBasicAppData-0 (570 B) (inet::SequenceChunk) length = 570 B WHOLE ...
t=0.004284001385s [INFO]	Transmitting, frame = (inet::Packet)UdpBasicAppData-0 (564 B) (inet::SequenceChunk) length = 564 B.
```

### G5_VisRtsCts — ĐẠT

```text
[STATE] C TRANSMITTING cw=31 t=0.00105s
[STATE] C WAIT CTS cw=31 t=0.001257s
[STATE] B TRANSMITTING cw=31 t=0.001268000692s
[STATE] C NAV WAIT cw=31 t=0.001573001384s
[STATE] C TRANSMITTING cw=31 t=0.001583001384s
[STATE] C WAIT ACK cw=31 t=0.004031001384s
[STATE] B TRANSMITTING cw=31 t=0.004042002076s
[STATE] C IDLE cw=31 t=0.004347002768s
```

### G5_VisHiddenCollision — ĐẠT

```text
[STATE] C TRANSMITTING cw=31 t=0.00105s
[STATE] A TRANSMITTING cw=31 t=0.00147s
[STATE] B COLLISION/RX ERROR cw=31 t=0.003500334949s
[STATE] C RETRANSMISSION cw=63 t=0.003812s
[STATE] A RETRANSMISSION cw=63 t=0.004232s
[STATE] A TRANSMITTING cw=63 t=0.004342s
[STATE] C TRANSMITTING cw=63 t=0.005042s
[STATE] B COLLISION/RX ERROR cw=31 t=0.006792334949s
```

### G5_VisRetryLimit — ĐẠT

```text
[STATE] A TRANSMITTING cw=31 t=0.00135s
[STATE] A WAIT ACK cw=31 t=0.003798s
[STATE] A RETRANSMISSION cw=63 t=0.004112s
[STATE] A TRANSMITTING cw=63 t=0.005222s
[STATE] A WAIT ACK cw=63 t=0.00767s
[RETRY LIMIT] A t=0.007892s
[STATE] A IDLE cw=31 t=0.007984s
```

### G5_VisDefer — ĐẠT

```text
[STATE] A TRANSMITTING cw=31 t=0.00135s
[STATE] C RECEIVING cw=31 t=0.001352001385s
[STATE] C DIFS+BACKOFF cw=31 t=0.003800001385s
[STATE] C NAV WAIT cw=31 t=0.003800001385s
[STATE] C CHANNEL BUSY/DEFER cw=31 t=0.004114001385s
[STATE] C TRANSMITTING cw=31 t=0.004164001385s
[STATE] C WAIT ACK cw=31 t=0.006612001385s
[STATE] C IDLE cw=31 t=0.006928002769s
```

### G5_VisFakeGui — ĐẠT

```text
[STATE] A DIFS+BACKOFF cw=31 t=0.001s
[STATE] C TRANSMITTING cw=31 t=0.00105s
[STATE] B RECEIVING cw=31 t=0.001051000692s
[STATE] D RECEIVING cw=31 t=0.001051000692s
[STATE] A BACKOFF FREEZE cw=31 t=0.001052001385s
[STATE] C WAIT ACK cw=31 t=0.003498s
```

Bản ghi display thật từ `.elog` (id 5=A, 6=B, 7=C, 8=D):

```text
MDC id 7 d "t=TRANSMITTING cw\\=31;a=0.000000;p=700.000000,250.000000;i=device/laptop,dodgerblue,70;bgb=1256,1125"
MDC id 5 d "t=BACKOFF FREEZE cw\\=31;a=0.000000;p=100.000000,250.000000;i=device/laptop,goldenrod,70;bgb=1256,1125"
MDC id 7 d "t=WAIT ACK cw\\=31;a=0.000000;p=700.000000,250.000000;i=device/laptop,mediumpurple,70;bgb=1256,1125"
```

### Kết quả bộ kiểm chứng

```text
PASS identical sca: 933 records, sha256=ed19aa5320414b347fbdf60a6f0b007db27ef4de1599707f9e2d4fcb47478648
PASS identical vec: 702 records, sha256=e3873844703394450da6383283c03a398ded18ddefa65814ffce7625fa500cde
PASS identical elog: 99 records, sha256=3c933cd3bfc528aadb9e2c152cd3a9737944044047d5c628dc2fb327bc61d646
PASS display strings: 4 hosts; BACKOFF FREEZE, CHANNEL BUSY/DEFER, DIFS+BACKOFF, IDLE, NAV WAIT, RECEIVING, TRANSMITTING, WAIT ACK
PASS all 7 configurations, signal traces, delivery, and passivity
```

