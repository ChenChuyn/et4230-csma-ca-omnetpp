# Scenario07_RTS_CTS — Cơ chế RTS/CTS khắc phục nút ẩn

## 1. Tên kịch bản

- **Tên cấu hình trong `simulations/omnetpp.ini`:** `Scenario07_RTS_CTS` (kế thừa trực tiếp `Scenario05_HiddenTerminal`)
- **Tên tiếng Việt:** Cơ chế bắt tay RTS/CTS — cảm nhận sóng mang ảo (NAV) từ khung CTS giải quyết phần lớn va chạm nút ẩn
- **Mạng dùng chung:** `CSMA4Nodes` (`simulations/CSMA4Nodes.ned`, 4 nút `AdhocHost`: A, B, C, D)

## 2. Mục đích

- Minh họa cơ chế **bắt tay bốn bước RTS – CTS – DATA – ACK** và **cảm nhận sóng mang ảo (Virtual Carrier Sense / NAV)** của IEEE 802.11 DCF khi đặt vào chính xác topology nút ẩn, lưu lượng và hạt giống RNG của `Scenario05_HiddenTerminal`.
- Cho thấy dù nút C không cảm nhận được sóng vật lý của nút A (`d(A,C) = 1200 m > ~1115 m`), C vẫn nằm trong vùng giải mã của nút nhận B (`d(B,C) = 600 m < ~790 m`) nên **nghe và giải mã được khung CTS do B phát ra**, từ đó đặt **NAV** và im lặng trong suốt thời gian A truyền khung DATA dài và nhận ACK.
- Đánh giá khách quan cả **hiệu quả** (tăng mạnh tỷ lệ giao gói, triệt tiêu va chạm DATA) lẫn **giới hạn thực tế** của RTS/CTS (vẫn có thể xảy ra va chạm giữa các khung RTS ngắn và tồn tại chi phí phụ trội của khung điều khiển).

## 3. Sơ đồ topology

Topology giữ nguyên hoàn toàn như `Scenario05_HiddenTerminal` ($d(A,B) = d(B,C) = 600\text{ m}$, $d(A,C) = 1200\text{ m}$, D đặt tại `5000 m`), nhưng thêm bước trao đổi RTS/CTS qua nút trung tâm B:

```text
  x = 100 m                    x = 700 m                    x = 1300 m               x = 5000 m
    [ A ] -----1. RTS--------->  [ B ]                       [ C ]                    [ D ]
    [ A ] <----2. CTS----------  [ B ] -------2. CTS-------> [ C ] (Giải mã CTS,    (Thụ động,
                                                                    đặt NAV 2,772ms)  rất xa)
    [ A ] =====3. DATA========>  [ B ]                       [ C ] (IM LẶNG theo NAV)
    [ A ] <----4. ACK----------  [ B ] -------4. ACK-------> [ C ] (Hết NAV -> phát RTS)

  |<--------- 600 m ---------->|<--------- 600 m ---------->|
  |<----------------------- 1200 m ------------------------>|

  Đánh giá công suất thực tế (20 mW, free-space 2,412 GHz):
  - A <-> B và B <-> C = 600 m  => Pr = 5,43494 pW = -82,648 dBm > -85 dBm (vùng giải mã ~790 m)
      * C không nghe thấy RTS/DATA của A, nhưng GIẢI MÃ ĐƯỢC khung CTS của B!
  - A <-> C            = 1200 m => Pr = 1,35873 pW = -88,669 dBm < -88 dBm (vùng cảm nhận ~1115 m)
      * Cảm nhận sóng mang vật lý giữa A và C vẫn bất lực; bảo vệ kênh dựa vào NAV từ CTS.
```

## 4. Vị trí và vai trò của 4 nút

Tọa độ kế thừa từ `Scenario05_HiddenTerminal` trong `simulations/omnetpp.ini`:

| Nút | Tọa độ `(x, y, z)` (m) | Ứng dụng cấu hình | Vai trò trong kịch bản |
|---|---|---|---|
| **A** | `(100, 250, 0)` | `UdpSink` (`app[0]`) + `UdpBasicApp` (`app[1]`, đích `B:5000`, `startTime = 1 ms`, `sendInterval = 3 ms`, `stopTime = 7,1 ms`) | Nút phát 1; sinh 3 gói UDP 500 B (tại `1,0`, `4,0`, `7,0 ms`); trước mỗi DATA đều gửi `RTS` tới B để xin cấp kênh. |
| **B** | `(700, 250, 0)` | `UdpSink` (`app[0]`, cổng 5000) | Nút nhận đích chung ở giữa; phản hồi `CTS` (vô tình thông báo cho nút ẩn kia đặt NAV), nhận DATA và gửi `ACK`. |
| **C** | `(1300, 250, 0)` | `UdpSink` (`app[0]`) + `UdpBasicApp` (`app[1]`, đích `B:5000`, `startTime = 1,8 ms`, `sendInterval = 3 ms`, `stopTime = 7,9 ms`) | Nút phát 2 (nút ẩn đối với A); sinh 3 gói UDP 500 B (tại `1,8`, `4,8`, `7,8 ms`); giải mã `CTS` của B để đặt NAV và nhường kênh cho A (và ngược lại khi C giành được CTS). |
| **D** | `(5000, 250, 0)` | `UdpSink` (`app[0]`, cổng 5000) | Nút thụ động đặt ngoài mọi vùng ảnh hưởng, không phát. |

## 5. Tham số cấu hình

Trích từ `[General]`, `[Config Scenario05_HiddenTerminal]` và `[Config Scenario07_RTS_CTS]` trong `simulations/omnetpp.ini`:

| Nhóm | Tham số | Giá trị | Ghi chú |
|---|---|---|---|
| Mô phỏng | `sim-time-limit` | `50 ms` | Cùng cửa sổ quan sát với `Scenario05` |
| Mô phỏng | `seed-set` | `0` | Cùng hạt giống RNG để so sánh 1-1 với `Scenario05` |
| Mô phỏng | `**.cmdenv-log-level` | `detail` | Ghi chi tiết RTS, CTS, NAV, DATA, ACK và CTS timeout |
| Lớp vật lý | Radio / PathLoss / Propagation | `Ieee80211ScalarRadio`, `FreeSpacePathLoss`, `ConstantSpeedPropagation` | 2,412 GHz, `20 mW`, nhiễu nền `-110 dBm`, `snirThreshold = 4 dB` |
| Lớp vật lý | `sensitivity` / `energyDetection` | `-85 dBm` (~790 m) / `-88 dBm` (~1115 m) | Giữ nguyên; `d(A,C) = 1200 m` vẫn là nút ẩn |
| Lớp MAC | Chuẩn & tốc độ | IEEE 802.11b DSSS; DATA `2 Mbps`, CTS/ACK `1 Mbps` | `slot = 20 µs`, `SIFS = 10 µs`, `DIFS = 50 µs`; RTS thực đo `207 µs` (xem Mục 10) |
| Lớp MAC | `cwMin` / `cwMax` | `31` / `1023` | `backoffOptimization = false` |
| Lớp MAC | **`rtsThreshold`** | **`0 B`** | **Thay đổi cơ chế duy nhất so với `Scenario05`**: bật RTS/CTS cho mọi khung DATA |
| Ứng dụng | Luồng A → B | `startTime = 1 ms`, `sendInterval = 3 ms`, `stopTime = 7,1 ms`, `500 B` | Sinh `3` gói |
| Ứng dụng | Luồng C → B | `startTime = 1,8 ms`, `sendInterval = 3 ms`, `stopTime = 7,9 ms`, `500 B` | Sinh `3` gói |

## 6. Trình tự hoạt động của giao thức

<!-- fig:theory -->
![Giản đồ lý thuyết S07](img/S07_theory.png)

*Giản đồ lý thuyết (vẽ mới bằng TikZ, `analysis/theory_figs.py`): trình tự theo kết quả mô phỏng, trục thời gian không theo tỉ lệ.*
<!-- /fig -->


Trình tự thực đo từ log `analysis/verify_g2_classic.md` (gồm phiên giao dịch đầu tiên của A được CTS bảo vệ, phiên tiếp theo của C, và lần va chạm RTS duy nhất lúc ~8,37 ms):

```text
Thời gian (ms)   A (100 m)                        B (700 m)                      C (1300 m)
--------------   ---------                        ---------                      ----------
1,000            Sinh gói 0 -> DIFS + backoff
1,350            Phát RTS (207 us, 26 B)          Thu RTS của A                  (không nghe thấy A)
                 [1,350; 1,557]
1,569            (chờ CTS sau SIFS)               Phát CTS (304 us, 20 B)        Bắt đầu thu CTS của B
                                                  [1,569; 1,873]
1,800            (đang thu CTS)                   (đang phát CTS)                Sinh gói 0 (đang nghe CTS)
1,875            Nhận xong CTS                    (hết CTS, chờ DATA)            Thu xong CTS (5,435 pW)
                                                                                 -> ĐẶT NAV = 2,772 ms!
1,885            Phát DATA 0 (2,448 ms, 570 B)    Thu DATA 0 của A               (IM LẶNG theo NAV)
                 [1,885; 4,333]
4,335            (chờ ACK sau SIFS)               B.app[0] nhận gói 0 của A      (đang chờ NAV)
4,345            (thu ACK)                        Phát ACK (304 us, 20 B)        (đang chờ NAV)
                                                  [4,345; 4,649]
4,647            Nhận xong ACK                    (xong phiên của A)             NAV HẾT (kênh rỗi theo NAV)
4,701                                             Thu RTS của C                  Phát RTS đầu [4,701; 4,908]
...
8,372            Phát RTS [8,372; 8,579]          (RTS của A và C                (chưa nghe thấy RTS của A)
8,432            (đang phát RTS)                   CHỒNG LẤN -> VA CHẠM!)        Phát RTS [8,432; 8,639]
8,801            CTS timeout -> RTS failed        (không phát CTS)               (đang chờ CTS)
8,861            (tăng CW, backoff lại)                                          CTS timeout -> RTS failed
... -> Sau truyền lại RTS, cả 6/6 gói (3 của A, 3 của C) đều đến B thành công trước 50 ms!
```

## 7. Hướng dẫn chạy mô phỏng

- **Trong cửa sổ OMNeT++ (`mingwenv`) tại `CSMA_CA_Education`:**
  ```sh
  ./run.sh Qtenv Scenario07_RTS_CTS
  ```
  (Hoặc `./run.sh` rồi chọn `Scenario07_RTS_CTS`; chạy Cmdenv bằng `./run.sh Cmdenv Scenario07_RTS_CTS`.)
- **Từ Git Bash:**
  ```sh
  ../tools/opp.sh /d/MMT/CSMA_CA_Education 'sh run.sh Qtenv Scenario07_RTS_CTS'
  ```
- **Xem Sequence Chart:** Mở `results/Scenario07_RTS_CTS/*.elog` trong OMNeT++ IDE để quan sát tuần tự 4 bước `RTS → CTS → DATA → ACK`, điểm đặt NAV ở C và cặp RTS chồng lấn tại `t ≈ 8,37–8,43 ms`.
- **Chạy thêm khảo sát đa tải Biểu đồ 6 (so sánh S05 và S07 trong 2 s, 3 seed):**
  - Chạy `analysis/hidden_rts.sh` trong môi trường OMNeT++ (tại thư mục `simulations`), sau đó chạy `python analysis/plot_hidden_rts.py` tại thư mục gốc project để tạo `results/plots/hidden_rts.pdf`.

## 8. Các sự kiện cần quan sát trong Qtenv

- **Vùng vô tuyến:**
  - Vòng tròn xanh quanh B (`displayCommunicationRanges = true`, **vùng giải mã** $\approx 790\text{ m}$) bao trùm **cả A lẫn C** (`600 m < 790 m`), trong khi vòng tròn xanh của A không tới C và ngược lại.
  - **Lưu ý:** **Vùng cảm nhận sóng mang** ($\approx 1115\text{ m}$, `-88 dBm`) **không được vẽ** trong Qtenv (`displayInterferenceRanges = false` vì vùng nhiễu INET ~14 km đã tắt). Khoảng cách `A–C = 1200 m > 1115 m` xác nhận A và C vẫn không thể cảm nhận sóng mang vật lý của nhau.
- **Trạng thái và màu sắc trên các nút (`MacStateVisualizer`, nhãn ngắn, đối chiếu tên đầy đủ ở README mục 8):**
  - `t = 1,350 ms`: A chuyển `TRANSMITTING` (xanh dương — `dodgerblue`) rất ngắn (`207 µs`) để gửi `RTS`, sau đó chuyển sang **`WAIT CTS`** (tím — `mediumpurple`). Trong lúc này C vẫn `IDLE` (xám — `gray`).
  - `t = 1,569 ms`: B phát `CTS` (`TRANSMITTING`, xanh dương); sóng từ B lan sang **cả hai phía** tới A và C (`RECEIVING`, xanh lá — `limegreen`).
  - `t = 1,875 ms`: Ngay sau khi nhận xong CTS của B, C chuyển sang **`NAV WAIT`** (cam đậm — `darkorange`) và giữ trạng thái im lặng trong suốt `2,772 ms`, dù gói của C đã được sinh lúc `1,800 ms`!
  - `t = 1,885 ms`: A phát khung `DATA` dài (`2,448 ms`, xanh dương) tới B (`RECEIVING`, xanh lá), không còn bị C chen ngang; sau đó A chuyển `WAIT ACK` (tím), B gửi `ACK`, và C chỉ bắt đầu gửi RTS ở `t ≈ 4,701 ms`.
  - `t ≈ 8,37–8,43 ms`: Quan sát ngắn khoảnh khắc cả A và C đều ở `TRANSMITTING` (xanh dương) với khung RTS ngắn, B hiện `COLLISION/RX ERROR` (đỏ — `red`), sau đó A và C chuyển `RETRANSMISSION` (hồng đỏ — `lightcoral`) với `cw` tăng lên rồi nhanh chóng phục hồi.
  - Mũi tên `dataLinkVisualizer` xuất hiện đều đặn cho cả 6 gói (3 từ A và 3 từ C) về B.

<!-- fig:run -->
### Ảnh mô phỏng và diễn biến

![S07_RTS_CTS](img/S07_RTS_CTS.jpg)

*A phát DATA (TX) sau khi trao đổi RTS/CTS; C đã nghe CTS của B nên NAV và im lặng.*

**Mô phỏng chạy lần lượt:**

1. t = 1,35 ms: A **TX** khung RTS, B **RX**; C ở ngoài tầm A nên không biết.
2. t = 1,57 ms: B **TX** khung CTS; lần này C nghe được (**RX**).
3. t ≈ 1,88 ms: C đọc Duration của CTS → **NAV** 2,77 ms; A **TX** DATA (ảnh trên).
4. t ≈ 4,33 ms: mũi tên A → B, B gửi ACK; NAV của C hết lúc 4,65 ms.
5. C bắt đầu phiên RTS/CTS của mình; sau đó có 1 lần RTS va chạm (8,4 ms) nhưng cả 6/6 gói đều đến B.
<!-- /fig -->

## 9. Kết quả dự kiến và kết quả kiểm thử thực tế

### Kết quả dự kiến

- Khung CTS từ B giúp nút ẩn (C hoặc A) đặt NAV kịp thời trước khi khung DATA bắt đầu, nhờ đó triệt tiêu va chạm DATA và truyền lại DATA.
- B nhận đủ toàn bộ `6/6` gói trong cửa sổ 50 ms (so với chỉ `3/6` ở `Scenario05_HiddenTerminal`).
- Vẫn có thể xảy ra va chạm giữa hai khung RTS vì bản thân RTS không được bảo vệ bởi cảm nhận vật lý giữa hai nút ẩn; tuy nhiên tổn thất nhỏ hơn nhiều so với va chạm DATA.

### Kết quả kiểm thử thực tế

Số liệu từ `analysis/verify_g2_classic.md` và xác nhận chạy lại (`seed-set = 0`, cửa sổ `50 ms`, 6 gói ứng dụng — 3 từ A và 3 từ C):

| Chỉ số (cửa sổ 50 ms, 6 gói ứng dụng) | `Scenario05_HiddenTerminal` (tắt RTS) | `Scenario07_RTS_CTS` (bật RTS) |
|---|---:|---:|
| Số gói B nhận được (từ A / từ C) | `3/6` (3 / 0) | **`6/6` (3 / 3)** |
| Số lần DATA bắt đầu phát | `16` | **`6`** |
| Số lần truyền lại DATA đã bắt đầu | `12` | **`0`** |
| Số lần DATA thất bại / ACK timeout | `12` | **`0`** |
| Số lần RTS bắt đầu phát | `0` | **`8`** |
| Số lần truyền lại RTS / CTS timeout | `0` / `0` | **`2` / `2`** (`1` va chạm RTS) |
| Số gói chưa giao tại `50 ms` | `3` | **`0`** |
| Số gói bị hủy do vượt giới hạn retry | `0` | `0` |

*Ghi chú:* Bảng trên là một lần chạy có kiểm soát cùng seed `0` (không phải thống kê nhiều seed). Trong `Scenario07_RTS_CTS`, 6 phiên giao dịch thành công cần `8` lần phát RTS gồm `2` lần truyền lại sau 1 lần va chạm RTS lúc `8,372 / 8,432 ms`.

**Kết quả thống kê đa tải (Biểu đồ 6 — `results/plots/hidden_rts.pdf`, script `analysis/hidden_rts.sh` + `analysis/plot_hidden_rts.py`, chạy `2 s`, trung bình `3` seed):**

| Tổng tải cung cấp A + C (Mbit/s) | PDR khi tắt RTS (`S05`) | PDR khi bật RTS (`S07`) | Thông lượng tại B ở `1,6 Mbit/s` |
|---:|---:|---:|---|
| `0,2` | `0,987` | **`1,000`** | — |
| `0,4` | `0,954` | **`0,999`** | — |
| `0,8` | `0,682` | **`0,971`** | — |
| `1,6` | `0,417` | **`0,570`** | Tắt RTS: `0,649 Mbit/s` vs Bật RTS: **`0,929 Mbit/s`** |

## 10. Giải thích hiện tượng

- **Bảo vệ khung DATA bằng cảm nhận sóng mang ảo (NAV):** Vì B nằm ở giữa (`600 m` tới cả A và C), trường `Duration` trong khung `CTS` mà B phát ra được nút ẩn còn lại giải mã trực tiếp. Tại `t = 1,875002770 ms`, C đặt `NAV = 2,772 ms` — vừa đủ che phủ `SIFS (10 µs) + DATA (2448 µs) + SIFS (10 µs) + ACK (304 µs) = 2772 µs` (tới `t = 4,647 ms`). Nhờ vậy, dù C sinh gói tại `1,800 ms`, C không phát đè lên DATA của A như trong `Scenario05`, làm giảm số lần DATA thất bại từ `12` xuống còn **`0`**.
- **Tại sao vẫn có va chạm RTS?** Hai khung RTS ở `t = 8,372 ms` (A) và `t = 8,432 ms` (C) cách nhau `60 µs`. Vì A và C không cảm nhận được nhau ở `1200 m`, C vẫn phát RTS khi A đang phát RTS (trước khi B kịp gửi CTS). Tuy nhiên, cửa sổ dễ tổn thương lúc này đã thu nhỏ từ chiều dài khung DATA (`2,448 ms`) xuống chỉ còn chiều dài khung RTS (`207 µs`), nên xác suất va chạm giảm mạnh và nhanh chóng phục hồi sau 1 lần backoff.
- **Đặc điểm kỹ thuật của INET 4.7.0 cần biết khi đọc log:**
  - Trong INET 4.7.0, hàm `RateSelection.cc::computeControlFrameMode()` trả về `fastestMandatoryMode` (HR-DSSS 11 Mbit/s) thay vì `controlFrameMode = 1 Mbit/s` đã khai báo; vì vậy khung `RTS` (`26 B` gồm header PHY) thực đo dài **`207 µs`** (`192 µs` PHY + `15 µs` MAC) thay vì `352 µs` nếu truyền ở `1 Mbit/s`. Riêng `CTS` và `ACK` đi theo nhánh khung phản hồi (`responseCtsFrameBitrate` / `responseAckFrameBitrate = 1 Mbit/s`) nên đúng **`304 µs`**.
  - Theo `analysis/verify_g2_classic.md`, ở Biểu đồ 6 (`results/plots/hidden_rts.pdf`), khi tải tổng đạt `0,8 Mbit/s` và `1,6 Mbit/s`, lợi thế của RTS/CTS thể hiện rất rõ rệt (`PDR` tăng từ `0,682` lên `0,971` ở `0,8 Mbit/s`; thông lượng ở `1,6 Mbit/s` tăng từ `0,649` lên `0,929 Mbit/s`). Ở tải rất thấp (`0,2 Mbit/s`), xác suất chồng lấn vốn thấp nên hiệu quả chênh lệch không lớn, trong khi mỗi gói phải chịu thêm thời gian bắt tay RTS + SIFS + CTS + SIFS.

## 11. Câu hỏi dành cho sinh viên

1. Trong `Scenario07_RTS_CTS`, A và C vẫn cách nhau `1200 m` và không cảm nhận được sóng vật lý của nhau. Hãy giải thích cụ thể C lấy thông tin từ khung nào để biết mình phải im lặng trong đúng `2,772 ms`?
2. Hãy kiểm tra phép cộng giá trị `NAV = 2,772 ms` mà C đặt tại `t = 1,875002770 ms` từ độ dài các thành phần `SIFS`, `DATA` và `ACK` trong kịch bản này.
3. Tại sao khi đã bật RTS/CTS (`rtsThreshold = 0 B`), vẫn xảy ra 1 lần va chạm ở `t = 8,372 / 8,432 ms`? So sánh hậu quả của va chạm này với các lần va chạm DATA trong `Scenario05_HiddenTerminal`.
4. Dựa vào kết quả Biểu đồ 6 (`results/plots/hidden_rts.pdf`), hãy giải thích vì sao chuẩn IEEE 802.11 dùng tham số ngưỡng `rtsThreshold` thay vì luôn bật RTS/CTS cho mọi gói nhỏ ở mọi mức tải.
5. Nếu kích thước payload UDP giảm từ `500 B` xuống `50 B` (khung DATA ngắn đi nhiều), hiệu quả tương đối của RTS/CTS trong bài toán nút ẩn sẽ thay đổi theo chiều hướng nào? Giải thích.

---
*Tài liệu do Antigravity soạn từ kết quả mô phỏng đã chạy; Claude kiểm tra.*
