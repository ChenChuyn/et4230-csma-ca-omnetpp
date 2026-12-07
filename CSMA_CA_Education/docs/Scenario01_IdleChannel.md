# Scenario01_IdleChannel — Truyền khung khi kênh rỗi

## 1. Tên kịch bản

- **Tên cấu hình trong `simulations/omnetpp.ini`:** `Scenario01_IdleChannel`
- **Tên tiếng Việt:** Kênh rỗi — A gửi 1 gói tới B theo chu trình CSMA/CA cơ bản (DIFS, backoff, DATA, SIFS, ACK)
- **Mạng dùng chung:** `CSMA4Nodes` (`simulations/CSMA4Nodes.ned`, 4 nút `AdhocHost`: A, B, C, D)

## 2. Mục đích

- Minh họa đầy đủ một chu trình trao đổi khung đơn điểm (unicast) thành công trong IEEE 802.11b DCF khi kênh vô tuyến hoàn toàn rỗi, không có tranh chấp và không có va chạm.
- Giúp sinh viên quan sát trực tiếp vai trò và độ dài của các khoảng thời gian chuẩn: **DIFS (50 µs)**, **khe backoff (20 µs)**, **khung DATA (2,448 ms)**, **SIFS (10 µs)** và **khung ACK (304 µs)**.
- Minh họa cơ chế cảm nhận sóng mang ảo (**NAV — Network Allocation Vector**) tại nút nghe lén C nằm trong tầm giải mã của nút phát A.
- Làm kịch bản chuẩn (baseline) để đối chiếu với các kịch bản kênh bận, tranh chấp backoff, va chạm và lỗi đường truyền về sau.

## 3. Sơ đồ topology

Bốn nút nằm thẳng hàng trên trục ngang $y = 250\text{ m}$, $z = 0\text{ m}$, cách đều nhau 300 m:

```text
  x = 100 m          x = 400 m          x = 700 m          x = 1000 m
    [ A ] -----------> [ B ]              [ C ]              [ D ]
  (Phát DATA)       (Nhận DATA,       (Nghe lén DATA,    (Ngoài vùng giải mã A,
                     gửi ACK)          đặt NAV 314 us)    trong vùng cảm nhận A)

  |<---- 300 m ---->|<---- 300 m ---->|<---- 300 m ---->|
  |<------------ 600 m -------------->|
  |<--------------------- 900 m ----------------------->|

  Phạm vi từ A (20 mW, free-space 2,412 GHz):
  - Vùng giải mã (sensitivity -85 dBm):       ~790 m  (bao gồm B, C; không tới D)
  - Vùng cảm nhận sóng mang (ED -88 dBm):    ~1115 m  (bao gồm B, C, D)
```

## 4. Vị trí và vai trò của 4 nút

Tọa độ kế thừa từ phần `[General]` trong `simulations/omnetpp.ini`:

| Nút | Tọa độ `(x, y, z)` (m) | Ứng dụng cấu hình | Vai trò trong kịch bản |
|---|---|---|---|
| **A** | `(100, 250, 0)` | `UdpSink` (`app[0]`, cổng 5000) + `UdpBasicApp` (`app[1]`, đích `B:5000`) | Nút phát duy nhất; sinh 1 gói UDP 500 B tại `t = 1 ms` và truyền tới B. |
| **B** | `(400, 250, 0)` | `UdpSink` (`app[0]`, cổng 5000) | Nút nhận đích; cách A 300 m, giải mã DATA và trả ACK sau SIFS. |
| **C** | `(700, 250, 0)` | `UdpSink` (`app[0]`, cổng 5000) | Nút thụ động (không phát); cách A 600 m (< ~790 m), giải mã tiêu đề DATA của A và đặt NAV = 314 µs. |
| **D** | `(1000, 250, 0)` | `UdpSink` (`app[0]`, cổng 5000) | Nút thụ động (không phát); cách A 900 m (ngoài vùng giải mã ~790 m nhưng trong vùng cảm nhận ~1115 m của A) và cách B 600 m (trong vùng giải mã của B). |

## 5. Tham số cấu hình

Trích từ `[General]` và `[Config Scenario01_IdleChannel]` trong `simulations/omnetpp.ini`:

| Nhóm | Tham số | Giá trị | Ghi chú |
|---|---|---|---|
| Mô phỏng | `sim-time-limit` | `50 ms` | Thời gian kết thúc mô phỏng |
| Mô phỏng | `seed-set` | `0` | Hạt giống RNG cố định |
| Mô phỏng | `record-eventlog`, `**.vector-recording` | `true`, `true` | Ghi `.elog`, `.vec`, `.sca` vào `results/Scenario01_IdleChannel/` |
| Mô phỏng | `**.cmdenv-log-level` | `info` | Kế thừa từ `[General]` |
| Lớp vật lý | Mô hình radio / truyền sóng | `Ieee80211ScalarRadio`, `FreeSpacePathLoss`, `ConstantSpeedPropagation` | Tần số `2,412 GHz`, $c = 299\,792\,458\text{ m/s}$ |
| Lớp vật lý | `transmitter.power` | `20 mW` | Công suất phát chung |
| Lớp vật lý | `receiver.sensitivity` | `-85 dBm` | Vùng giải mã $\approx 790\text{ m}$ (với `snirThreshold = 4 dB`) |
| Lớp vật lý | `receiver.energyDetection` | `-88 dBm` | Vùng cảm nhận sóng mang $\approx 1115\text{ m}$ |
| Lớp vật lý | Mô hình nhiễu | Cộng mọi tín hiệu vào SNIR | Không có ngưỡng cắt nhiễu |
| Lớp MAC | Chuẩn và tốc độ | IEEE 802.11b DSSS; DATA `2 Mbps`, điều khiển/ACK `1 Mbps` | `slot = 20 µs`, `SIFS = 10 µs`, `DIFS = 50 µs` |
| Lớp MAC | `cwMin` / `cwMax` | `31` / `1023` | Cửa sổ tranh chấp DCF |
| Lớp MAC | `rtsThreshold` / `fragmentationThreshold` | `3000 B` / `2346 B` | Tắt RTS/CTS, không phân mảnh |
| Lớp MAC | `backoffOptimization` / `initialChannelBusy` | `false` / `false` | Luôn chờ đủ DIFS + backoff ngẫu nhiên |
| Ứng dụng | Luồng lưu lượng | `A → B` (`*.A.numApps = 2`), `messageLength = 500 B` | `startTime = 1 ms`, `sendInterval = 1 s`, `stopTime = -1 s` (sinh đúng 1 gói trong 50 ms) |
| Mạng IP | ARP & định tuyến | `GlobalArp`, `addStaticRoutes = false` | Không sinh lưu lượng ARP/định tuyến làm nhiễu quan sát |

## 6. Trình tự hoạt động của giao thức

<!-- fig:theory -->
![Giản đồ lý thuyết S01](img/S01_theory.png)

*Giản đồ lý thuyết (vẽ mới bằng TikZ, `analysis/theory_figs.py`): trình tự theo kết quả mô phỏng, trục thời gian không theo tỉ lệ.*
<!-- /fig -->


```text
Thời gian      A (100 m)                        B (400 m)                     C (700 m)
---------      ---------                        ---------                     ---------
t = 1,00 ms    Ứng dụng tạo gói UDP 500 B
               -> MAC bắt đầu tranh chấp
               (CW = 31, rút 15 khe)
               Chờ DIFS (50 us) + 15*20 us
               = 350 us (kênh rỗi hoàn toàn)
t = 1,35 ms    Bắt đầu phát DATA (570 B,        Bắt đầu thu DATA              Nghe thấy DATA của A
               dài 2,448 ms)
t ≈ 3,798 ms   Kết thúc phát DATA,
               chuyển sang WAIT ACK
t ≈ 3,799 ms                                    Nhận xong DATA thành công     Nhận xong DATA của A
                                                Chờ SIFS = 10 us              -> Đọc Duration, đặt NAV = 314 us
t ≈ 3,809 ms                                    Bắt đầu phát ACK (20 B,       Đang chờ hết NAV (314 us)
                                                dài 304 us)
t ≈ 4,113 ms   Nhận xong ACK thành công         Kết thúc phát ACK             Hết NAV (≈ SIFS + ACK)
               -> Trở về IDLE
```

*(Các mốc thời gian không ghi số chữ số thập phân đầy đủ trong nguồn kiểm chứng có thể tra chính xác từng nanô-giây trong file log/eventlog của phiên chạy.)*

## 7. Hướng dẫn chạy mô phỏng

- **Cách 1 — Trong cửa sổ OMNeT++ (`mingwenv`) tại thư mục gốc `CSMA_CA_Education`:**
  - Mở giao diện Qtenv và chọn `Scenario01_IdleChannel` trong hộp thoại:
    ```sh
    ./run.sh
    ```
  - Hoặc mở Qtenv chạy thẳng kịch bản:
    ```sh
    ./run.sh Qtenv Scenario01_IdleChannel
    ```
  - Chạy nhanh không giao diện (Cmdenv) để thu log và số liệu:
    ```sh
    ./run.sh Cmdenv Scenario01_IdleChannel
    ```
- **Cách 2 — Từ Git Bash (Windows):**
  ```sh
  ../tools/opp.sh /d/MMT/CSMA_CA_Education 'sh run.sh Qtenv Scenario01_IdleChannel'
  ```
- **Xem Sequence Chart:** Mở file `results/Scenario01_IdleChannel/*.elog` trong OMNeT++ IDE để quan sát dòng thời gian thông điệp và các bản ghi `[STATE]`.

## 8. Các sự kiện cần quan sát trong Qtenv

- **Vòng tròn phạm vi vô tuyến:**
  - *(Để gọn, mặc định không vẽ vòng tròn ở kịch bản này; muốn xem thì thêm `--*.visualizer.mediumVisualizer.displayCommunicationRanges=true` khi chạy.)* Vòng tròn màu xanh hiển thị quanh nút đang phát là **vùng giải mã** (`displayCommunicationRanges = true`, bán kính $\approx 790\text{ m}$ ứng với `sensitivity = -85 dBm`): khi A phát, vòng tròn này phủ tới B (300 m) và C (600 m), không phủ tới D (900 m).
  - **Lưu ý quan trọng:** **Vùng cảm nhận sóng mang** ($\approx 1115\text{ m}$, ứng với `energyDetection = -88 dBm`) **không được vẽ** trong Qtenv (tham số `displayInterferenceRanges = false`, vì vùng nhiễu của INET tính tới mức nhiễu nền $\approx 14\text{ km}$ quá lớn nên đã tắt). Sinh viên cần đối chiếu khoảng cách thực tế với hai ngưỡng 790 m và 1115 m.
- **Trạng thái và màu sắc trên các nút (`MacStateVisualizer`):**
  - Module `stateVis` chỉ quan sát thụ động signal MAC/PHY, hiển thị nhãn ngắn (đối chiếu tên đầy đủ ở README mục 8) và tô màu biểu tượng laptop (độ đậm 70%):
    - Lúc `t = 1,00 ms`: A chuyển từ `IDLE` (xám — `gray`) sang `DIFS+BACKOFF` (vàng — `yellow`, `cw=31`). Lưu ý signal công khai của INET gộp DIFS và backoff thành một nhãn `DIFS+BACKOFF`.
    - Lúc `t = 1,35 ms`: A chuyển sang `TRANSMITTING` (xanh dương — `dodgerblue`); B và C chuyển sang `RECEIVING` (xanh lá — `limegreen`), thấy sóng lan truyền từ A.
    - Khi A phát xong DATA: A chuyển sang `WAIT ACK` (tím — `mediumpurple`).
    - Sau khi giải mã xong DATA của A (`t ≈ 3,799 ms`): C chuyển sang `NAV WAIT` (cam đậm — `darkorange`) với thời lượng 314 µs; sau SIFS (10 µs), B chuyển sang `TRANSMITTING` (xanh dương) phát ACK và A chuyển sang `RECEIVING` (xanh lá).
    - Khi ACK kết thúc: A, B, C cùng trở về `IDLE` (xám), `cw=31`; xuất hiện mũi tên liên kết tầng liên kết dữ liệu (`dataLinkVisualizer`) cho gói `UdpBasicAppData*` từ A tới B.
- **Mẹo quan sát:** Bấm *Step* hoặc giảm tốc độ mô phỏng trong Qtenv tại khoảng `t = 1,0 ms` đến `t = 4,2 ms` để kịp thấy giai đoạn `DIFS+BACKOFF` (350 µs) và `WAIT ACK` / `NAV WAIT` (314 µs).

<!-- fig:run -->
### Ảnh mô phỏng và diễn biến

![S01_IdleChannel](img/S01_IdleChannel.jpg)

*t = 2 ms: A đang phát DATA (TX), B và C thu (RX), D ở xa hơn vùng giải mã nên chỉ thấy kênh bận (BUSY).*

**Mô phỏng chạy lần lượt:**

1. t = 1 ms: A có gói, nhãn **BACKOFF** (DIFS 50 µs + 15 khe × 20 µs).
2. t = 1,35 ms: A chuyển **TX**, sóng xanh lan từ A; B, C hiện **RX**, D hiện **BUSY**.
3. t ≈ 3,80 ms: DATA kết thúc, mũi tên A → B xuất hiện (B nhận thành công); C đọc trường Duration và hiện **NAV**.
4. Sau SIFS 10 µs: B chuyển **TX** để gửi ACK, A hiện **RX**.
5. t ≈ 4,11 ms: ACK xong, mọi nút về trạng thái rỗi (không nhãn).
<!-- /fig -->

## 9. Kết quả dự kiến và kết quả kiểm thử thực tế

### Kết quả dự kiến

- A phải chờ `DIFS + k × SlotTime` với $k \in [0, 31]$, tức trong khoảng `[50 µs, 670 µs]`, trước khi phát khung DATA.
- Gói UDP 500 B được truyền thành công ngay ở lần phát đầu tiên tới `B.app[0]` mà không cần truyền lại; `CW` giữ nguyên `31`.
- Nút C (cách A 600 m, nằm trong vùng giải mã ~790 m) giải mã tiêu đề khung DATA của A và đặt `NAV = SIFS + T_ACK = 10 + 304 = 314 µs`.

### Kết quả kiểm thử thực tế

Số liệu đã chạy và xác nhận trên OMNeT++ 6.5.0 + INET 4.7.0 (`seed-set = 0`):

| Chỉ tiêu | Giá trị đo thực tế |
|---|---|
| Số khe backoff A rút (`CW = 31`) | `15` khe |
| Tổng thời gian chờ trước phát (`DIFS + 15 × 20 µs`) | `50 + 300 = 350 µs` |
| Thời điểm A bắt đầu phát DATA | `t = 1,35 ms` |
| Kích thước và độ dài khung PHY DATA | `570 B`, dài `2,448 ms` |
| Thời điểm B nhận thành công DATA | `t ≈ 3,799 ms` |
| Khoảng chờ SIFS và khung ACK từ B | `SIFS = 10 µs`; ACK `20 B`, dài `304 µs` |
| Giá trị NAV đặt tại C | `314 µs` |
| Số lần va chạm / truyền lại | `0` (chi tiết thời điểm kết thúc ACK: xem log) |

## 10. Giải thích hiện tượng

- **Vì sao kênh đã rỗi hơn 1 ms nhưng A vẫn chạy backoff 15 khe?** Trong chuẩn IEEE 802.11, một trạm có thể phát ngay nếu kênh đã rỗi liên tục ít nhất bằng DIFS trước khi có gói đến. Tuy nhiên, cấu hình chung đặt `backoffOptimization = false` để mọi lần truy nhập kênh đều thực hiện đầy đủ chu trình **DIFS + backoff ngẫu nhiên** như cách trình bày trong giáo trình, giúp sinh viên quan sát rõ giai đoạn đếm lùi ngay cả ở kịch bản đơn giản nhất.
- **Cách tính độ dài khung DATA (2,448 ms) và ACK (304 µs):** Gói ứng dụng 500 B sau khi thêm tiêu đề UDP, IPv4, LLC/MAC và phần mào đầu lớp vật lý DSSS tạo thành khung PHY 570 B phát ở tốc độ 2 Mbit/s, mất đúng `2,448 ms`. Khung ACK ở lớp PHY có kích thước 20 B và được phát ở tốc độ khung điều khiển `1 Mbit/s` (theo `responseAckFrameBitrate = 1Mbps`), cộng phần mào đầu PHY chuẩn dài `304 µs`.
- **Ý nghĩa của SIFS và NAV:** B chỉ chờ `SIFS = 10 µs` (nhỏ hơn nhiều so với `DIFS = 50 µs`) trước khi gửi ACK để đảm bảo không trạm nào khác có thể chen ngang giành kênh. Đồng thời, trường `Duration` trong khung DATA của A báo cho các nút nghe thấy (như C) đặt `NAV = 314 µs = SIFS (10 µs) + ACK (304 µs)`, giúp C biết chính xác khi nào toàn bộ cặp DATA–ACK kết thúc dù không xét đến nút B.

## 11. Câu hỏi dành cho sinh viên

1. Dựa vào kết quả thực tế (`DIFS = 50 µs`, `15` khe backoff, `DATA = 2,448 ms`, `SIFS = 10 µs`, `ACK = 304 µs`), hãy tính tỷ lệ thời gian truyền dữ liệu ứng dụng hữu ích (500 B ở 2 Mbit/s) so với tổng thời gian chiếm kênh của một giao dịch. Nhận xét về chi phí điều khiển (overhead) của IEEE 802.11b DCF.
2. Nếu đổi `backoffOptimization = true` trong `Scenario01_IdleChannel`, thời điểm A bắt đầu phát khung DATA sẽ thay đổi thành bao nhiêu? Giải thích lý do.
3. Tại sao giá trị NAV đặt tại nút C lại bằng đúng `314 µs` mà không bao gồm thời gian phát khung DATA của A?
4. Nút D đặt ở `x = 1000 m` (cách A 900 m). D có giải mã được khung DATA của A để đặt NAV không? D có cảm nhận được kênh bận khi A đang phát không? Giải thích dựa trên hai ngưỡng `-85 dBm` (~790 m) và `-88 dBm` (~1115 m).
5. Vì sao khung ACK phải phát ở tốc độ cơ bản `1 Mbit/s` thay vì tốc độ dữ liệu `2 Mbit/s`, và điều gì sẽ xảy ra nếu `SIFS` lớn hơn `DIFS`?

---
*Tài liệu do Antigravity soạn từ kết quả mô phỏng đã chạy; Claude kiểm tra.*
