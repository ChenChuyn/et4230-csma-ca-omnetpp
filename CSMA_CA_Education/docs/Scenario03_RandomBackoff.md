# Scenario03_RandomBackoff — Backoff ngẫu nhiên, đóng băng và tiếp tục đếm lùi

## 1. Tên kịch bản

- **Tên cấu hình trong `simulations/omnetpp.ini`:** `Scenario03_RandomBackoff` (`extends = Scenario02_BusyChannel`)
- **Tên tiếng Việt:** Backoff ngẫu nhiên — A thắng tranh chấp, C đóng băng bộ đếm (freeze) và đếm tiếp số khe còn lại
- **Mạng dùng chung:** `CSMA4Nodes` (`simulations/CSMA4Nodes.ned`, 4 nút `AdhocHost`: A, B, C, D)

## 2. Mục đích

- Minh họa cơ chế **tránh va chạm bằng backoff ngẫu nhiên (Random Backoff)** khi hai trạm cùng có gói cần gửi tại đúng một thời điểm (`t = 1 ms`) trên kênh đang rỗi.
- Chứng minh hành vi **đóng băng bộ đếm backoff (Backoff Freeze)** của trạm thua tranh chấp: khi A đếm về 0 trước và bắt đầu phát, C dừng bộ đếm ngay lập tức, **bảo lưu số khe còn lại** thay vì rút lại số ngẫu nhiên mới.
- Minh họa cơ chế công bằng xác suất của DCF: ở lần tranh chấp kế tiếp sau khi giao dịch của A kết thúc, C chỉ cần chờ `DIFS` cộng **đúng số khe còn lại** nên có lợi thế giành kênh cao hơn so với các trạm mới bắt đầu.

## 3. Sơ đồ topology

Topology giống hệt `Scenario02_BusyChannel`, bốn nút thẳng hàng trên trục $y = 250\text{ m}$, $z = 0\text{ m}$:

```text
  x = 100 m          x = 400 m          x = 700 m                   x = 1300 m
    [ A ] -----------> [ B ] <----------- [ C ]                       [ D ]
  t=1 ms: rút 3 khe   (Nhận)        t=1 ms: rút 20 khe             (Thụ động;
  -> thắng, phát                    -> đếm 3 khe, đóng băng        cách A 1200 m)
     lúc 1,110 ms                      còn 17 khe -> phát sau ACK

  |<---- 300 m ---->|<---- 300 m ---->|<--------- 600 m --------->|
  |<------------ 600 m -------------->|
  |<--------------------------- 1200 m -------------------------->|

  A <-> C = 600 m: nằm trong cả vùng giải mã (~790 m) lẫn vùng cảm nhận (~1115 m).
  Trễ lan truyền A <-> C ≈ 2,001 us (600 m / 299 792 458 m/s).
```

## 4. Vị trí và vai trò của 4 nút

Kế thừa tọa độ từ `Scenario02_BusyChannel` trong `simulations/omnetpp.ini`:

| Nút | Tọa độ `(x, y, z)` (m) | Ứng dụng cấu hình | Vai trò trong kịch bản |
|---|---|---|---|
| **A** | `(100, 250, 0)` | `UdpSink` (`app[0]`) + `UdpBasicApp` (`app[1]`, đích `B:5000`, `startTime = 1 ms`, `stopTime = 3 ms`) | Nút phát 1; rút `3` khe, thắng tranh chấp và phát DATA trước lúc `1,110 ms`. |
| **B** | `(400, 250, 0)` | `UdpSink` (`app[0]`, cổng 5000) | Nút nhận chung cho A và C; nhận lần lượt cả 2 gói và gửi 2 ACK. |
| **C** | `(700, 250, 0)` | `UdpSink` (`app[0]`) + `UdpBasicApp` (`app[1]`, đích `B:5000`, `startTime = 1 ms`, `stopTime = 3 ms`) | Nút phát 2; sinh gói cùng lúc `1 ms` với A, rút `20` khe, đếm được 3 khe rồi đóng băng ở `17` khe còn lại. |
| **D** | `(1300, 250, 0)` | `UdpSink` (`app[0]`, cổng 5000) | Nút thụ động, không sinh lưu lượng. |

## 5. Tham số cấu hình

Kế thừa toàn bộ `Scenario02_BusyChannel`, chỉ thay đổi `*.C.app[1].startTime = 1ms`:

| Nhóm | Tham số | Giá trị | Ghi chú |
|---|---|---|---|
| Mô phỏng | `sim-time-limit` | `30 ms` | Kế thừa `Scenario02_BusyChannel` |
| Mô phỏng | `seed-set` | `6` | Đã quét seed `0..30`; seed 6 cho A = 3 khe, C = 20 khe |
| Mô phỏng | `**.cmdenv-log-level` | `detail` | Ghi chi tiết `Starting contention` và `Scheduling contention end` |
| Lớp vật lý | Radio / PathLoss / Propagation | `Ieee80211ScalarRadio`, `FreeSpacePathLoss`, `ConstantSpeedPropagation` | 2,412 GHz, `20 mW`, `snirThreshold = 4 dB` |
| Lớp vật lý | `sensitivity` / `energyDetection` | `-85 dBm` (~790 m) / `-88 dBm` (~1115 m) | Không ngưỡng cắt nhiễu |
| Lớp MAC | Chuẩn & định thời | IEEE 802.11b DSSS; DATA `2 Mbps`, ACK `1 Mbps` | `slot = 20 µs`, `SIFS = 10 µs`, `DIFS = 50 µs` |
| Lớp MAC | `cwMin` / `cwMax` / `rtsThreshold` | `31` / `1023` / `3000 B` | Tắt RTS/CTS; `backoffOptimization = false` |
| Ứng dụng | Luồng A → B và C → B | Cùng `startTime = 1 ms`, `stopTime = 3 ms`, `sendInterval = 1 s`, `500 B` | Mỗi nút sinh đúng 1 gói tại cùng thời điểm |

## 6. Trình tự hoạt động của giao thức

<!-- fig:theory -->
![Giản đồ lý thuyết S03](img/S03_theory.png)

*Giản đồ lý thuyết (vẽ mới bằng TikZ, `analysis/theory_figs.py`): trình tự theo kết quả mô phỏng, trục thời gian không theo tỉ lệ.*
<!-- /fig -->


```text
Thời gian (ms)   A (100 m)                       B (400 m)                    C (700 m)
--------------   ---------                       ---------                    ---------
1,000000         Sinh gói; cw=31, rút 3 khe      IDLE                         Sinh gói; cw=31, rút 20 khe
                 Chờ DIFS (50 us)                                             Chờ DIFS (50 us)
1,050000         Bắt đầu đếm lùi: 3 -> 2 -> 1 -> 0                            Bắt đầu đếm lùi: 20 -> 19 -> 18 -> 17
1,110000         Đếm về 0 -> phát DATA (2,448 ms)                             (đã đếm 3 khe, còn 17 khe)
1,112001         (đang phát DATA)                (đang thu DATA của A)        Sóng A tới sau ~2 us ->
                                                                              IFS_AND_BACKOFF -> DEFER
                                                                              (ĐÓNG BĂNG ở 17 khe còn lại)
3,559001         Kết thúc DATA, WAIT ACK         Nhận xong DATA A thành công  Nghe xong DATA A (đặt NAV)
3,569001                                         Phát ACK cho A (304 us)      Đang chờ hết ACK/NAV
3,874001         Hoàn tất giao dịch -> IDLE      Xong ACK cho A               Kênh rỗi -> tiếp tục tranh chấp:
                                                                              DIFS (50 us) + 17 khe (340 us)
                                                                              = 390 us (KHÔNG rút số mới)
4,264001         Nghe thấy DATA của C            Bắt đầu thu DATA của C       Đếm về 0 -> phát DATA (2,448 ms)
6,713002                                         Nhận xong DATA C thành công  Kết thúc DATA, WAIT ACK
6,723002                                         Phát ACK cho C (304 us)      Nhận ACK -> IDLE
```

## 7. Hướng dẫn chạy mô phỏng

- **Trong cửa sổ OMNeT++ (`mingwenv`) tại `CSMA_CA_Education`:**
  ```sh
  ./run.sh Qtenv Scenario03_RandomBackoff
  ```
  (Hoặc `./run.sh` rồi chọn `Scenario03_RandomBackoff`; chạy Cmdenv bằng `./run.sh Cmdenv Scenario03_RandomBackoff`.)
- **Từ Git Bash:**
  ```sh
  ../tools/opp.sh /d/MMT/CSMA_CA_Education 'sh run.sh Qtenv Scenario03_RandomBackoff'
  ```
- **Xem Sequence Chart:** Mở `results/Scenario03_RandomBackoff/*.elog` trong OMNeT++ IDE để đối chiếu thời điểm đóng băng `t = 1,112001385 ms` và thời điểm lập lịch lại với 17 khe ở `t = 3,874001385 ms`.

## 8. Các sự kiện cần quan sát trong Qtenv

- *(Để gọn, mặc định không vẽ vòng tròn ở kịch bản này; muốn xem thì thêm `--*.visualizer.mediumVisualizer.displayCommunicationRanges=true` khi chạy.)* **Vùng vô tuyến:** Vòng tròn xanh quanh nút phát thể hiện **vùng giải mã** ($\approx 790\text{ m}$, `-85 dBm`). **Vùng cảm nhận sóng mang** ($\approx 1115\text{ m}$, `-88 dBm`) **không vẽ** trong Qtenv (`displayInterferenceRanges = false` do vùng nhiễu ~14 km của INET đã được tắt).
- **Trạng thái và màu sắc trên các nút (`MacStateVisualizer`, nhãn ngắn, đối chiếu tên đầy đủ ở README mục 8):**
  - `t = 1,000 ms`: Cả A và C **đồng thời** chuyển sang màu vàng (`DIFS+BACKOFF`, `yellow`, `cw=31`).
  - `t = 1,110 ms`: A chuyển sang `TRANSMITTING` (xanh dương — `dodgerblue`).
  - `t = 1,112001385 ms`: Khi sóng của A lan truyền 600 m tới C, C chuyển từ màu vàng sang màu vàng đậm **`BACKOFF FREEZE`** (`goldenrod`, `cw=31`). (Lưu ý: theo quy tắc ưu tiên nhãn của `MacStateVisualizer`, khi nút đang đóng băng backoff đồng thời nghe khung, badge ưu tiên hiện `BACKOFF FREEZE` để sinh viên nhận diện ngay sự kiện đóng băng.)
  - `t ≈ 3,569 ms`: A chuyển `WAIT ACK` (tím — `mediumpurple`), B chuyển `TRANSMITTING` (xanh dương) phát ACK; C có thể hiện `NAV WAIT` (cam đậm — `darkorange`) trong lúc chờ hết ACK.
  - `t ≈ 3,874 ms`: C quay lại `DIFS+BACKOFF` (vàng — `yellow`, `cw=31`) để đếm nốt `17` khe (390 µs), rồi chuyển sang `TRANSMITTING` (xanh dương) lúc `t ≈ 4,264 ms`.
  - B nhận lần lượt hai khung mà không có nhãn đỏ `COLLISION/RX ERROR`.

<!-- fig:run -->
### Ảnh mô phỏng và diễn biến

![S03_RandomBackoff](img/S03_RandomBackoff.jpg)

*A rút ít khe hơn nên phát trước (TX); C đóng băng phần backoff còn lại (FREEZE).*

**Mô phỏng chạy lần lượt:**

1. t = 1 ms: A và C cùng **BACKOFF** (A rút 3 khe, C rút 20 khe).
2. t = 1,11 ms: A đếm về 0 trước → **TX**; B **RX**.
3. Khoảng 2 µs sau, sóng của A tới C → C chuyển **FREEZE** (còn 17 khe, không rút số mới).
4. Sau DATA của A (mũi tên A → B) và ACK của B, C hiện **NAV** rồi **BACKOFF** lại: DIFS + 17 khe = 390 µs.
5. t ≈ 4,26 ms: C **TX**, B **RX**; kết thúc bằng mũi tên C → B.
<!-- /fig -->

## 9. Kết quả dự kiến và kết quả kiểm thử thực tế

### Kết quả dự kiến

- Hai nút cùng bắt đầu tranh chấp lúc `t = 1 ms` nhưng rút số khe backoff khác nhau nên **không va chạm**.
- Nút rút ít khe hơn (A) phát trước; nút rút nhiều khe hơn (C) đóng băng bộ đếm khi sóng A tới và tiếp tục đếm số khe còn lại sau khi ACK của A kết thúc.
- B nhận thành công 2/2 gói, `CW` không đổi (giữ `31`).

### Kết quả kiểm thử thực tế

Xác nhận từ `analysis/verify_g1_basic.md` và chạy kiểm chứng độc lập (`seed-set = 6`):

| Sự kiện / Chỉ số | Giá trị đo thực tế |
|---|---|
| Tranh chấp lúc `t = 1,000 ms` | A: `cw = 31`, `slots = 3`; C: `cw = 31`, `slots = 20` |
| A bắt đầu phát DATA (`2,448 ms`) | `t = 1,110 ms` (`1,000 + 0,050 + 3 × 0,020 ms`) |
| Thời điểm C đóng băng (`IFS_AND_BACKOFF → DEFER`) | `t = 1,112001385 ms` (sau trễ lan truyền A–C 600 m) |
| Số khe C đã đếm / số khe đóng băng còn lại | Đã đếm `3/20` khe; còn lại **`17` khe** |
| B nhận xong DATA A / bắt đầu phát ACK (`304 µs`) | `3,559000692 ms` / `3,569000692 ms` |
| C lập lịch tiếp tục tranh chấp sau ACK A | `t = 3,874001385 ms`, `backoffslots = 17`, `waitInterval = 390 µs` (`50 + 17 × 20 µs`) |
| C bắt đầu phát DATA (`2,448 ms`) | `t = 4,264001385 ms` |
| B nhận xong DATA C / bắt đầu phát ACK | `6,713002077 ms` / `6,723002077 ms` |
| Tổng số gói nhận tại `B.app[0]` lúc `t = 30 ms` | `2/2` gói; `0` lỗi tiếp nhận; `0` lần truyền thất bại |

Trích đoạn log thực tế (từ `analysis/verify_g1_basic.md`):

```text
[DETAIL] t=0.001 CSMA4Nodes.A.wlan[0].mac.dcf.channelAccess.contention: Starting contention: cw = 31, slots = 3, slotTime = 0.00002, ifs = 0.00005, eifs = 0.000364
[DETAIL] t=0.001 CSMA4Nodes.C.wlan[0].mac.dcf.channelAccess.contention: Starting contention: cw = 31, slots = 20, slotTime = 0.00002, ifs = 0.00005, eifs = 0.000364
[INFO]   t=0.00111 CSMA4Nodes.A.wlan[0].mac.dcf: Transmitting, frame = (inet::Packet)UdpBasicAppData-0 (564 B) ...
[INFO]   t=0.003559000692 CSMA4Nodes.B.wlan[0].radio: Reception ended: successfully ...
[INFO]   t=0.003569000692 CSMA4Nodes.B.wlan[0].radio: Transmission started: (WirelessSignal)WlanAck (304 us 20 B) ...
[INFO]   t=0.003874001385 CSMA4Nodes.C.wlan[0].mac.dcf.channelAccess.contention: Scheduling contention end: backoffslots = 17, slotTime = 0.00002, waitInterval = 0.00039.
[INFO]   t=0.004264001385 CSMA4Nodes.C.wlan[0].mac.dcf: Transmitting, frame = (inet::Packet)UdpBasicAppData-0 (564 B) ...
[INFO]   t=0.03 CSMA4Nodes.B.app[0]: CSMA4Nodes.B.app[0]: received 2 packets
```

## 10. Giải thích hiện tượng

- **Vì sao C đóng băng ở đúng 17 khe thay vì 16 hoặc 20 khe?** Cả A và C cùng xong DIFS lúc `t = 1,050 ms`. A phát lúc `t = 1,110 ms` (sau đúng 3 khe 20 µs). Tín hiệu A mất khoảng `2,001 µs` để đi qua 600 m tới C, đến C lúc `t = 1,112001385 ms`, tức chỉ quá mốc khe thứ 3 đúng `2 µs` (chưa hết khe thứ 4). Do đó hàm `Contention::computeRemainingBackoffSlots()` của INET tính C mới tiêu thụ trọn `3` khe và bảo lưu `20 − 3 = 17` khe.
- **Cách đọc số khe còn lại trong log INET:** INET không in riêng một dòng "remaining slots = 17" tại thời điểm đóng băng; thay vào đó, giá trị `17` xuất hiện khi C lập lịch tranh chấp lại ở dòng `Scheduling contention end: backoffslots = 17, ...`, còn thời điểm đóng băng chính xác được xác minh bằng vector `stateChanged` (`IFS_AND_BACKOFF → DEFER`) và nhãn `BACKOFF FREEZE` của `MacStateVisualizer`.
- **Ý nghĩa của việc không rút lại backoff mới:** Nếu mỗi lần thua tranh chấp C phải rút lại từ `[0, 31]`, một trạm kém may mắn có thể bị trì hoãn rất lâu (đói kênh). Nhờ đóng băng và tiếp tục đếm lùi, số khe còn lại của C giảm dần qua mỗi chu kỳ bận, đảm bảo công bằng dài hạn giữa các trạm.

## 11. Câu hỏi dành cho sinh viên

1. So sánh trực tiếp hành vi của nút C ở `Scenario02_BusyChannel` và `Scenario03_RandomBackoff`: trong kịch bản nào C bị đóng băng backoff giữa chừng (`BACKOFF FREEZE`), và trong kịch bản nào C vào thẳng `DEFER`?
2. Tại sao sau khi kênh rỗi lại lúc `t = 3,874001385 ms`, C không đếm tiếp ngay 17 khe (`340 µs`) mà phải chờ thêm `DIFS = 50 µs` thành `390 µs`?
3. Giả sử tại `t = 3,874 ms` có thêm một nút thứ ba (nằm trong tầm nghe của C) vừa mới có gói tin và rút ngẫu nhiên trong `[0, 31]`. Nút nào có xác suất thắng tranh chấp cao hơn so với C (đang còn 17 khe)? Nêu ý nghĩa của cơ chế đóng băng đối với tính công bằng.
4. Trong `Scenario03_RandomBackoff`, với `CWmin = 31` (tức 32 giá trị khe từ 0 đến 31), xác suất để A và C rút **cùng một số khe** ngay ở lần đầu tiên là bao nhiêu? Khi điều đó xảy ra thì chuyện gì sẽ tiếp diễn (liên hệ sang `Scenario04_Collision`)?
5. Điều gì sẽ xảy ra nếu A rút 3 khe còn C rút 4 khe, nhưng khoảng cách A–C bị kéo dài sao cho trễ lan truyền lớn hơn `20 µs` (một khe thời gian)?

---
*Tài liệu do Antigravity soạn từ kết quả mô phỏng đã chạy; Claude kiểm tra.*
