# Scenario02_BusyChannel — Hoãn phát (Defer) khi kênh đang bận

## 1. Tên kịch bản

- **Tên cấu hình trong `simulations/omnetpp.ini`:** `Scenario02_BusyChannel`
- **Tên tiếng Việt:** Kênh bận — C hoãn phát trong lúc A đang truyền DATA, sau đó chờ DIFS và backoff
- **Mạng dùng chung:** `CSMA4Nodes` (`simulations/CSMA4Nodes.ned`, 4 nút `AdhocHost`: A, B, C, D)

## 2. Mục đích

- Minh họa cơ chế **Lắng nghe trước khi nói (Listen-Before-Talk / Carrier Sense)** trong CSMA/CA: khi một trạm phát sinh gói mới đúng lúc kênh đang bị trạm khác chiếm dụng, trạm đó không phát ngay mà phải chuyển sang trạng thái hoãn (`DEFER`).
- Phân biệt rõ thời điểm **rút số khe backoff** với thời điểm **bắt đầu đếm lùi**: C rút số khe khi khởi tạo tranh chấp, nhưng giữ nguyên toàn bộ số khe đó suốt thời gian kênh bận (DATA + SIFS + ACK của A).
- Cho thấy sau khi toàn bộ giao dịch DATA–SIFS–ACK của A hoàn tất, C phải chờ đủ `DIFS (50 µs)` rồi mới đếm lùi hết số khe backoff đã rút để giành kênh an toàn, tránh va chạm.

## 3. Sơ đồ topology

Bốn nút nằm trên đường thẳng $y = 250\text{ m}$, $z = 0\text{ m}$; nút D được dời ra `x = 1300 m`:

```text
  x = 100 m          x = 400 m          x = 700 m                   x = 1300 m
    [ A ] -----------> [ B ] <----------- [ C ]                       [ D ]
  (Phát t=1 ms)       (Nhận)        (Phát t=2 ms;                  (Thụ động;
                                     nghe thấy A -> DEFER)          cách A 1200 m)

  |<---- 300 m ---->|<---- 300 m ---->|<--------- 600 m --------->|
  |<------------ 600 m -------------->|
  |<--------------------------- 1200 m -------------------------->|

  Quan hệ vô tuyến chính (20 mW, free-space 2,412 GHz):
  - A <-> C = 600 m  (< vùng giải mã ~790 m và < vùng cảm nhận ~1115 m)
    => C cảm nhận và giải mã được sóng mang/khung của A.
  - A <-> B = B <-> C = 300 m => Cả A và C đều truyền tốt tới B.
```

## 4. Vị trí và vai trò của 4 nút

Tọa độ lấy từ `[Config Scenario02_BusyChannel]` trong `simulations/omnetpp.ini`:

| Nút | Tọa độ `(x, y, z)` (m) | Ứng dụng cấu hình | Vai trò trong kịch bản |
|---|---|---|---|
| **A** | `(100, 250, 0)` | `UdpSink` (`app[0]`) + `UdpBasicApp` (`app[1]`, đích `B:5000`, `startTime = 1 ms`, `stopTime = 3 ms`) | Nút phát thứ nhất; giành kênh trước và chiếm kênh khi C sinh gói. |
| **B** | `(400, 250, 0)` | `UdpSink` (`app[0]`, cổng 5000) | Nút nhận đích chung cho cả A và C; gửi ACK sau mỗi gói DATA hợp lệ. |
| **C** | `(700, 250, 0)` | `UdpSink` (`app[0]`) + `UdpBasicApp` (`app[1]`, đích `B:5000`, `startTime = 2 ms`, `stopTime = 3 ms`) | Nút phát thứ hai; sinh gói lúc `t = 2 ms` đúng khi A đang phát DATA, phải `DEFER` cho tới sau ACK của A. |
| **D** | `(1300, 250, 0)` | `UdpSink` (`app[0]`, cổng 5000) | Nút thụ động, không phát; cách A 1200 m (ngoài cả vùng cảm nhận ~1115 m của A) và cách C 600 m (trong vùng giải mã của C). |

## 5. Tham số cấu hình

Trích từ `[General]` và `[Config Scenario02_BusyChannel]` trong `simulations/omnetpp.ini`:

| Nhóm | Tham số | Giá trị | Ghi chú |
|---|---|---|---|
| Mô phỏng | `sim-time-limit` | `30 ms` | Đủ để cả hai gói truyền xong |
| Mô phỏng | `seed-set` | `6` | Cố định để A rút 9 khe, C rút 20 khe |
| Mô phỏng | `**.cmdenv-log-level` | `detail` | Ghi rõ dòng `Starting contention` và `Scheduling contention end` |
| Lớp vật lý | Radio / PathLoss / Propagation | `Ieee80211ScalarRadio`, `FreeSpacePathLoss`, `ConstantSpeedPropagation` | 2,412 GHz, `power = 20 mW`, `snirThreshold = 4 dB` |
| Lớp vật lý | `sensitivity` / `energyDetection` | `-85 dBm` (~790 m) / `-88 dBm` (~1115 m) | Không cắt ngưỡng nhiễu trong tính SNIR |
| Lớp MAC | Chuẩn & tốc độ | IEEE 802.11b DSSS; DATA `2 Mbps`, ACK `1 Mbps` | `slot = 20 µs`, `SIFS = 10 µs`, `DIFS = 50 µs`, `EIFS = 364 µs` |
| Lớp MAC | `cwMin` / `cwMax` | `31` / `1023` | `rtsThreshold = 3000 B`, `fragmentationThreshold = 2346 B` |
| Lớp MAC | `backoffOptimization` | `false` | Luôn chờ đủ DIFS + backoff |
| Ứng dụng | Luồng A → B | `startTime = 1 ms`, `stopTime = 3 ms`, `sendInterval = 1 s`, `500 B` | Sinh đúng 1 gói; `stopTime` không hủy gói đã vào MAC |
| Ứng dụng | Luồng C → B | `startTime = 2 ms`, `stopTime = 3 ms`, `sendInterval = 1 s`, `500 B` | Sinh đúng 1 gói khi A đang phát DATA |

## 6. Trình tự hoạt động của giao thức

<!-- fig:theory -->
![Giản đồ lý thuyết S02](img/S02_theory.png)

*Giản đồ lý thuyết (vẽ mới bằng TikZ, `analysis/theory_figs.py`): trình tự theo kết quả mô phỏng, trục thời gian không theo tỉ lệ.*
<!-- /fig -->


```text
Thời gian (ms)   A (100 m)                       B (400 m)                    C (700 m)
--------------   ---------                       ---------                    ---------
1,000000         Sinh gói; contention:
                 cw=31, rút 9 khe
                 (DIFS 50 + 9*20 = 230 us)
1,230000         Bắt đầu phát DATA (2,448 ms)    Bắt đầu thu DATA của A       Nghe thấy kênh bận (DATA của A)
2,000000         (đang phát DATA)                (đang thu DATA)              Sinh gói; contention: cw=31,
                                                                              rút 20 khe -> vào DEFER ngay
                                                                              (chưa đếm lùi khe nào)
3,678000         Kết thúc phát DATA, WAIT ACK
3,679001                                         Nhận xong DATA A thành công  Nghe xong DATA A (đặt NAV)
                                                 Chờ SIFS = 10 us
3,689001                                         Bắt đầu phát ACK (304 us)    Kênh tiếp tục bận (NAV / ACK)
3,994001         (đã xong giao dịch)             (xong ACK cho A)             Kênh rỗi hoàn toàn -> lập lịch
                                                                              lần chờ cuối: DIFS 50 us +
                                                                              20*20 us = 450 us
4,444001                                         Bắt đầu thu DATA của C       Bắt đầu phát DATA (2,448 ms)
6,893002                                         Nhận xong DATA C thành công  Kết thúc phát DATA, WAIT ACK
6,903002                                         Bắt đầu phát ACK (304 us)    Đợi và nhận ACK -> IDLE
```

## 7. Hướng dẫn chạy mô phỏng

- **Trong cửa sổ OMNeT++ (`mingwenv`) tại `CSMA_CA_Education`:**
  ```sh
  ./run.sh Qtenv Scenario02_BusyChannel
  ```
  (Hoặc chạy `./run.sh` rồi chọn `Scenario02_BusyChannel`; chạy dòng lệnh bằng `./run.sh Cmdenv Scenario02_BusyChannel`.)
- **Từ Git Bash:**
  ```sh
  ../tools/opp.sh /d/MMT/CSMA_CA_Education 'sh run.sh Qtenv Scenario02_BusyChannel'
  ```
- **Xem Sequence Chart:** Mở `results/Scenario02_BusyChannel/*.elog` trong OMNeT++ IDE để theo dõi chính xác quá trình chuyển trạng thái `IDLE → DEFER → IFS_AND_BACKOFF` của C.

## 8. Các sự kiện cần quan sát trong Qtenv

- *(Để gọn, mặc định không vẽ vòng tròn ở kịch bản này; muốn xem thì thêm `--*.visualizer.mediumVisualizer.displayCommunicationRanges=true` khi chạy.)* **Phạm vi vô tuyến:** Vòng tròn xanh hiển thị là **vùng giải mã** ($\approx 790\text{ m}$, `-85 dBm`), bao phủ từ A sang cả B (300 m) và C (600 m). **Vùng cảm nhận sóng mang** ($\approx 1115\text{ m}$, `-88 dBm`) **không vẽ** trong Qtenv (`displayInterferenceRanges = false` vì vùng nhiễu INET ~14 km quá lớn).
- **Trạng thái và màu sắc trên nút (`MacStateVisualizer`, nhãn ngắn, đối chiếu tên đầy đủ ở README mục 8):**
  - `t = 1,00 ms`: A chuyển sang `DIFS+BACKOFF` (vàng — `yellow`, `cw=31`).
  - `t = 1,23 ms`: A chuyển sang `TRANSMITTING` (xanh dương — `dodgerblue`); B và C chuyển sang `RECEIVING` (xanh lá — `limegreen`).
  - `t = 2,00 ms`: C có gói mới trong khi vẫn đang nghe DATA của A. C vào trạng thái hoãn (không phát sóng, không có mũi tên truyền từ C). Dù radio của C vẫn đang nghe DATA của A, nhãn C chuyển sang `CHANNEL BUSY/DEFER` (trên nút: `BUSY`, màu cam); sau khi giao dịch của A xong, C qua `NAV WAIT` rồi `DIFS+BACKOFF` (vàng).
  - `t ≈ 3,689 ms`: B chuyển sang `TRANSMITTING` (xanh dương) gửi ACK; A nhận ACK và về `IDLE` (xám — `gray`).
  - `t ≈ 3,994 ms`: Sau ACK, C bắt đầu đếm `DIFS+BACKOFF` (vàng, 450 µs) rồi `t ≈ 4,444 ms` chuyển sang `TRANSMITTING` (xanh dương) phát DATA tới B, tiếp đó `WAIT ACK` (tím — `mediumpurple`) và nhận ACK từ B.
  - Không xuất hiện nhãn đỏ `COLLISION/RX ERROR` tại B.

<!-- fig:run -->
### Ảnh mô phỏng và diễn biến

![S02_BusyChannel](img/S02_BusyChannel.jpg)

*A đang phát (TX), B thu (RX); gói của C đã đến nhưng kênh bận nên C hiện BUSY.*

**Mô phỏng chạy lần lượt:**

1. t = 1 ms: A **BACKOFF** 9 khe rồi **TX** lúc 1,23 ms; B **RX**, C **RX**.
2. t = 2 ms: gói của C đến giữa lúc A đang phát → C hiện **BUSY** (hoãn, chưa đếm khe nào).
3. t ≈ 3,68 ms: A xong DATA, mũi tên A → B; C hiện **NAV** trong lúc B gửi ACK.
4. t ≈ 3,99 ms: kênh rỗi, C **BACKOFF** (DIFS + 20 khe = 450 µs).
5. t ≈ 4,44 ms: C **TX**, sóng đỏ lan từ C; B **RX**; kết thúc bằng mũi tên C → B và ACK.
<!-- /fig -->

## 9. Kết quả dự kiến và kết quả kiểm thử thực tế

### Kết quả dự kiến

- C không phát khi sinh gói tại `t = 2 ms` vì cảm nhận được DATA của A đang chiếm kênh.
- C chỉ bắt đầu đếm `DIFS + backoff` sau khi giao dịch DATA–SIFS–ACK của A kết thúc hoàn toàn.
- B nhận đủ 2 gói (1 từ A, 1 từ C), không có va chạm và không có truyền lại.

### Kết quả kiểm thử thực tế

Theo báo cáo kiểm chứng `analysis/verify_g1_basic.md` (`seed-set = 6`, chạy đến `30 ms`):

| Sự kiện / Chỉ số | Giá trị đo thực tế |
|---|---|
| A bắt đầu tranh chấp (`t = 1,000 ms`) | `cw = 31`, rút `9` khe (`DIFS + 9 × 20 µs = 230 µs`) |
| Khoảng A phát DATA (`564 B` MAC / `570 B` PHY, `2,448 ms`) | `1,230 ms` → `3,678 ms` |
| C bắt đầu tranh chấp (`t = 2,000 ms`) | `cw = 31`, rút `20` khe; vào `DEFER` ngay lập tức |
| B nhận xong DATA A / bắt đầu phát ACK (`304 µs`) | `3,679000692 ms` / `3,689000692 ms` |
| C lập lịch lần chờ cuối sau ACK của A | `t = 3,994001385 ms`, còn nguyên `20` khe, `waitInterval = 450 µs` |
| C bắt đầu phát DATA (`2,448 ms`) | `4,444001385 ms` |
| B nhận xong DATA C / bắt đầu phát ACK | `6,893002077 ms` / `6,903002077 ms` |
| Tổng số gói nhận tại `B.app[0]` lúc `t = 30 ms` | `2/2` gói |
| Số lần thu hỏng tại B / truyền thất bại tại A, C | `0` / `0` |

Trích đoạn log thực tế (từ `analysis/verify_g1_basic.md`):

```text
[DETAIL] t=0.001 CSMA4Nodes.A.wlan[0].mac.dcf.channelAccess.contention: Starting contention: cw = 31, slots = 9, slotTime = 0.00002, ifs = 0.00005, eifs = 0.000364
[INFO]   t=0.00123 CSMA4Nodes.A.wlan[0].mac.dcf: Transmitting, frame = (inet::Packet)UdpBasicAppData-0 (564 B) ...
[DETAIL] t=0.002 CSMA4Nodes.C.wlan[0].mac.dcf.channelAccess.contention: Starting contention: cw = 31, slots = 20, slotTime = 0.00002, ifs = 0.00005, eifs = 0.000364
[INFO]   t=0.003679000692 CSMA4Nodes.B.wlan[0].radio: Reception ended: successfully ...
[INFO]   t=0.003689000692 CSMA4Nodes.B.wlan[0].radio: Transmission started: (WirelessSignal)WlanAck (304 us 20 B) ...
[INFO]   t=0.003994001385 CSMA4Nodes.C.wlan[0].mac.dcf.channelAccess.contention: Scheduling contention end: backoffslots = 20, slotTime = 0.00002, waitInterval = 0.00045.
[INFO]   t=0.004444001385 CSMA4Nodes.C.wlan[0].mac.dcf: Transmitting, frame = (inet::Packet)UdpBasicAppData-0 (564 B) ...
[INFO]   t=0.03 CSMA4Nodes.B.app[0]: CSMA4Nodes.B.app[0]: received 2 packets
```

## 10. Giải thích hiện tượng

- **Bảo toàn số khe backoff khi kênh bận:** Dù C sinh gói lúc `t = 2,000 ms` và rút sẵn `20` khe backoff, do kênh vô tuyến đang bận (C đang nghe sóng DATA của A ở khoảng cách 600 m), máy trạng thái tranh chấp (`Contention`) của C ở trạng thái `DEFER` nên bộ đếm không giảm khe nào. Khi lần chờ cuối bắt đầu ở `t = 3,994001385 ms`, C vẫn còn nguyên `20` khe (`waitInterval = 50 µs + 20 × 20 µs = 450 µs`).
- **Vai trò của cả cảm nhận vật lý lẫn NAV trong khe SIFS:** Giữa lúc DATA của A kết thúc (`≈ 3,679 ms`) và lúc B phát ACK (`≈ 3,689 ms`) có khe trống `SIFS = 10 µs`. Trong INET, bộ tranh chấp có thể tạm lập lịch chờ ngắn trong khe SIFS rồi hủy ngay khi NAV/ACK giữ kênh bận; số khe 20 vẫn được giữ nguyên và C tuyệt đối không thể phát trong khe SIFS vì `DIFS (50 µs) > SIFS (10 µs)` đồng thời NAV cũng bảo vệ khoảng thời gian ACK.
- **Lưu ý về `stopTime = 3 ms`:** Dù `stopTime` của ứng dụng phát trên C là `3 ms` và C tận `4,444 ms` mới phát được lên kênh, gói của C vẫn gửi thành công vì `stopTime` chỉ dừng việc tạo gói mới ở tầng ứng dụng (`UdpBasicApp`), không xóa gói đã chuyển xuống hàng đợi tầng MAC.

## 11. Câu hỏi dành cho sinh viên

1. Hãy tính độ trễ truy nhập kênh của gói tin tại C (từ lúc sinh ở tầng ứng dụng `t = 2,000 ms` đến lúc bắt đầu phát lên không trung `t = 4,444001385 ms`) và phân tách thành hai phần: thời gian hoãn do kênh bận và thời gian chờ DIFS + backoff.
2. Tại sao sau khi DATA của A kết thúc ở `t ≈ 3,679 ms`, C không bắt đầu phát vào `t = 3,689 ms` dù kênh vật lý trống trong khe SIFS 10 µs?
3. Nếu không có cơ chế cảm nhận sóng mang tại C (C phát ngay ở `t = 2,000 ms` sau DIFS), điều gì sẽ xảy ra tại B?
4. Trong kịch bản này C rút 20 khe khi vào `DEFER` ở `t = 2 ms`. Số khe này có bị rút lại thành giá trị mới sau khi ACK của A kết thúc hay không? Hãy chỉ ra bằng chứng trong log kiểm thử.
5. Nút D nằm ở `x = 1300 m`. Khi A phát DATA, D có cảm nhận được kênh bận không? Khi C phát DATA, D có giải mã được khung của C không?

---
*Tài liệu do Antigravity soạn từ kết quả mô phỏng đã chạy; Claude kiểm tra.*
