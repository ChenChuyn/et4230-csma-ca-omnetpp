# Scenario08_RTSCollision — Va chạm khung RTS

## 1. Tên kịch bản

- **Tên cấu hình trong `simulations/omnetpp.ini`:** `Scenario08_RTSCollision`
- **Tên tiếng Việt:** Va chạm khung RTS — hai trạm cùng phát RTS đồng thời, hết thời gian chờ CTS, tăng CW và truyền lại thành công
- **Mạng dùng chung:** `CSMA4Nodes` (`simulations/CSMA4Nodes.ned`, 4 nút `AdhocHost`: A, B, C, D)

## 2. Mục đích

- Minh họa rõ ràng rằng **bật RTS/CTS không loại bỏ hoàn toàn va chạm**: hai trạm vẫn có thể phát khung **RTS chồng lấn nhau tại nút nhận B**, khiến B không giải mã được RTS nào và không phát CTS.
- Quan sát trực tiếp cơ chế phục hồi sau va chạm RTS: **CTS timeout** (`startRxTimeout` → `RTS frame transmission failed`), tăng cửa sổ tranh chấp (`CW: 31 → 63`) và bộ đếm `SRC` (`Short Retry Count`), rút backoff ngẫu nhiên mới khác nhau (`3` khe vs `59` khe) và hoàn tất cả hai phiên truyền DATA thành công.
- So sánh định lượng **thời gian chiếm sóng của một va chạm RTS (`207 µs`)** với **chiều dài một khung DATA cùng payload 500 B (`2448 µs`)**, đồng thời chỉ ra giới hạn thực tế trong hành vi đặt NAV của INET 4.7.0 sau khi phát RTS.

## 3. Sơ đồ topology

A, B, C nằm thẳng hàng với $d(A,B) = d(B,C) = 300\text{ m}$ và $d(A,C) = 600\text{ m}$ (A và C **nghe thấy nhau**, không phải nút ẩn); D đặt tại `5000 m`:

```text
  x = 100 m            x = 400 m            x = 700 m                         x = 5000 m
    [ A ] ---RTS----->   [ B ]   <-----RTS--- [ C ]                             [ D ]
  (Phát 1 gói          (VA CHẠM             (Phát 1 gói                      (Thụ động,
   t = 1 ms)            2 RTS!)              t = 1 ms)                        rất xa)

  |<----- 300 m ------>|<----- 300 m ------>|
  |<---------------- 600 m ---------------->|

  Đánh giá công suất thực tế (20 mW, free-space 2,412 GHz):
  - A <-> B và C <-> B = 300 m => Pr = 21,7398 pW (rất mạnh, cùng mức tại B -> SNIR ~ 0 dB khi trùng)
  - A <-> C            = 600 m => Pr =  5,43494 pW = -82,648 dBm (> -85 dBm và > -88 dBm)
      * A và C NGHE ĐƯỢC NHAU; va chạm lần đầu xảy ra do cả hai cùng bắt đầu phát tại t = 1 ms
        trước khi sóng từ nút kia kịp lan truyền tới (backoffOptimization = true).
```

## 4. Vị trí và vai trò của 4 nút

Tọa độ lấy từ `[Config Scenario08_RTSCollision]` trong `simulations/omnetpp.ini`:

| Nút | Tọa độ `(x, y, z)` (m) | Ứng dụng cấu hình | Vai trò trong kịch bản |
|---|---|---|---|
| **A** | `(100, 250, 0)` | `UdpSink` (`app[0]`) + `UdpBasicApp` (`app[1]`, đích `B:5000`, `startTime = 1 ms`, `stopTime = 1,1 ms`) | Nút phát 1; sinh 1 gói UDP 500 B tại `t = 1 ms`, phát RTS đồng thời với C, sau CTS timeout rút `3` khe nên truyền lại trước. |
| **B** | `(400, 250, 0)` | `UdpSink` (`app[0]`, cổng 5000) | Nút nhận đích chung; chịu va chạm 2 RTS bằng công suất tại `t ≈ 1,001 ms` (không phát CTS), sau đó lần lượt hoàn tất RTS/CTS/DATA/ACK cho A rồi C. |
| **C** | `(700, 250, 0)` | `UdpSink` (`app[0]`) + `UdpBasicApp` (`app[1]`, đích `B:5000`, `startTime = 1 ms`, `stopTime = 1,1 ms`) | Nút phát 2; sinh 1 gói UDP 500 B tại `t = 1 ms`, phát RTS đồng thời với A, sau CTS timeout rút `59` khe nên truyền sau A. |
| **D** | `(5000, 250, 0)` | `UdpSink` (`app[0]`, cổng 5000) | Nút thụ động đặt ngoài vùng ảnh hưởng, không phát. |

## 5. Tham số cấu hình

Trích từ `[General]` và `[Config Scenario08_RTSCollision]` trong `simulations/omnetpp.ini`:

| Nhóm | Tham số | Giá trị | Ghi chú |
|---|---|---|---|
| Mô phỏng | `sim-time-limit` | `30 ms` | Đủ để cả hai nguồn truyền lại và hoàn tất giao gói |
| Mô phỏng | `seed-set` | `0` | Hạt giống cố định (không cần quét seed) |
| Mô phỏng | `**.cmdenv-log-level` | `detail` | Ghi chi tiết contention, va chạm RTS, CTS timeout, CW/SRC |
| Lớp vật lý | Radio / PathLoss / Propagation | `Ieee80211ScalarRadio`, `FreeSpacePathLoss`, `ConstantSpeedPropagation` | 2,412 GHz, `20 mW`, `sensitivity = -85 dBm`, `energyDetection = -88 dBm`, `snirThreshold = 4 dB` |
| Lớp vật lý | `sameTransmissionStartTimeCheck` | `"ignore"` | **Chỉ tắt kiểm tra báo lỗi phát trùng thời điểm của INET**; tính toán nhiễu, SNIR và giải mã giữ nguyên |
| Lớp MAC | Chuẩn & tốc độ | IEEE 802.11b DSSS; DATA `2 Mbps`, CTS/ACK `1 Mbps` | `slot = 20 µs`, `SIFS = 10 µs`, `DIFS = 50 µs`; RTS thực đo `207 µs` |
| Lớp MAC | `rtsThreshold` | **`0 B`** | Bật RTS/CTS cho mọi khung DATA |
| Lớp MAC | `backoffOptimization` | **`true`** | Kênh đã rỗi dài hơn DIFS nên cả A và C được cấp kênh ngay tại `t = 1 ms` (`waitInterval = 0`) |
| Lớp MAC | `cwMin` / `cwMax` | `31` / `1023` | CW tăng lên `63` sau CTS timeout |
| Ứng dụng | Luồng A → B và C → B | `startTime = 1 ms`, `stopTime = 1,1 ms`, `messageLength = 500 B` | Mỗi nút sinh đúng `1` gói UDP |

## 6. Trình tự hoạt động của giao thức

<!-- fig:theory -->
![Giản đồ lý thuyết S08](img/S08_theory.png)

*Giản đồ lý thuyết (vẽ mới bằng TikZ, `analysis/theory_figs.py`): trình tự theo kết quả mô phỏng, trục thời gian không theo tỉ lệ.*
<!-- /fig -->


Trình tự sự kiện thực đo từ `analysis/verify_g2_classic.md`:

```text
Thời gian (ms)   A (100 m)                        B (400 m)                      C (700 m)
--------------   ---------                        ---------                      ----------
1,000000         Sinh gói 0 (backoffslots=21,                                    Sinh gói 0 (backoffslots=0,
                 nhưng waitInterval=0 do kênh                                    waitInterval=0 do kênh
                 rỗi lâu -> phát NGAY)                                           rỗi lâu -> phát NGAY)
                 Phát RTS [1,000; 1,207] (207 us)                                Phát RTS [1,000; 1,207] (207 us)
1,001001                                          Hai RTS cùng tới với công suất
                                                  bằng nhau (21,7398 pW)
1,207000         Xong RTS -> WAIT CTS                                            Xong RTS -> WAIT CTS
                 (INET tự đặt NAV 3,086 ms)                                      (INET tự đặt NAV 3,086 ms)
1,208001                                          1 RTS unsuccessfully, 1 RTS
                                                  ignoring -> KHÔNG phát CTS
1,429000         CTS timeout (429 us sau đầu RTS)                                CTS timeout (429 us sau đầu RTS)
                 -> RTS frame transmission failed                                -> RTS frame transmission failed
                 CW: 31 -> 63, SRC: 0 -> 1                                       CW: 31 -> 63, SRC: 0 -> 1
                 Rút backoff mới: 3 khe                                          Rút backoff mới: 59 khe
4,293000         Hết NAV tự đặt (sau 3,086 ms)                                   Hết NAV tự đặt (sau 3,086 ms)
4,403000         Phát lại RTS [4,403; 4,610]      Thu RTS thành công             Nghe RTS của A -> hoãn
4,621001                                          Phát CTS [4,621; 4,925]        Nghe CTS -> đặt NAV
...              Phát DATA -> nhận ACK
7,385002                                          B.app[0] nhận gói của A (500 B)
8,870003         (rỗi)                            Thu RTS của C                  Phát lại RTS [8,870; 9,077]
...                                               Phát CTS -> thu DATA -> ACK    Phát DATA -> nhận ACK
11,852005                                         B.app[0] nhận gói của C (500 B)
```

## 7. Hướng dẫn chạy mô phỏng

- **Trong cửa sổ OMNeT++ (`mingwenv`) tại `CSMA_CA_Education`:**
  ```sh
  ./run.sh Qtenv Scenario08_RTSCollision
  ```
  (Hoặc `./run.sh` rồi chọn `Scenario08_RTSCollision`; chạy Cmdenv bằng `./run.sh Cmdenv Scenario08_RTSCollision`.)
- **Từ Git Bash:**
  ```sh
  ../tools/opp.sh /d/MMT/CSMA_CA_Education 'sh run.sh Qtenv Scenario08_RTSCollision'
  ```
- **Xem Sequence Chart:** Mở `results/Scenario08_RTSCollision/*.elog` trong OMNeT++ IDE để nhìn rõ hai xung RTS chồng khít nhau trong khoảng `[1,000; 1,207] ms`, sự kiện CTS timeout ở `1,429 ms`, khoảng chờ NAV của chính nguồn phát tới `4,293 ms`, và hai chuỗi `RTS → CTS → DATA → ACK` nối tiếp nhau.

## 8. Các sự kiện cần quan sát trong Qtenv

- **Vùng vô tuyến:**
  - *(Để gọn, mặc định không vẽ vòng tròn ở kịch bản này; muốn xem thì thêm `--*.visualizer.mediumVisualizer.displayCommunicationRanges=true` khi chạy.)* Vòng tròn xanh quanh A, B, C (`displayCommunicationRanges = true`, **vùng giải mã** $\approx 790\text{ m}$) phủ lẫn nhau: vòng xanh của A bao trùm cả B (`300 m`) lẫn C (`600 m`), cho thấy đây không phải topology nút ẩn.
  - **Vùng cảm nhận sóng mang** ($\approx 1115\text{ m}$, `-88 dBm`) **không được vẽ** trong Qtenv (`displayInterferenceRanges = false` vì vùng nhiễu INET ~14 km đã tắt).
- **Trạng thái và màu sắc trên các nút (`MacStateVisualizer`, nhãn ngắn, đối chiếu tên đầy đủ ở README mục 8):**
  - `t = 1,000 ms`: Cả A và C **đồng loạt** chuyển sang `TRANSMITTING` (xanh dương — `dodgerblue`) trong khoảng rất ngắn `207 µs`, hai vòng sóng gặp nhau ngay tại B.
  - `t = 1,207–1,208 ms`: Cả A và C chuyển sang **`WAIT CTS`** (tím — `mediumpurple`); ngay sau đó B nhấp nháy màu đỏ **`COLLISION/RX ERROR`** (`red`), không có sóng CTS nào được B phát ra.
  - `t = 1,429 ms`: Cả A và C hết thời gian chờ CTS, chuyển sang **`RETRANSMISSION`** (hồng đỏ — `lightcoral`) và nhãn trên cả hai nút đổi thành **`cw=63`**; sau đó quan sát trạng thái **`NAV WAIT`** (cam đậm — `darkorange`) kéo dài tới `t = 4,293 ms` (do hành vi tự đặt NAV của INET — xem Mục 10).
  - `t = 4,403 ms`: A thắng tranh chấp (`3` khe < `59` khe), phát lại RTS (`TRANSMITTING`, xanh dương), C chuyển `RECEIVING` / `NAV WAIT` để nhường đường; B phát CTS, nhận DATA của A (`t ≈ 7,385 ms`, mũi tên `dataLinkVisualizer`).
  - `t = 8,870 ms`: Đến lượt C phát lại RTS, B phát CTS và nhận gói của C tại `t ≈ 11,852 ms`.

<!-- fig:run -->
### Ảnh mô phỏng và diễn biến

![S08_RTSCollision](img/S08_RTSCollision.jpg)

*t ≈ 1 ms: A và C cùng phát RTS (TX), B nhận chồng hai RTS.*

**Mô phỏng chạy lần lượt:**

1. t = 1 ms: A và C cùng **TX** khung RTS dài 207 µs (ảnh trên).
2. B thu hỏng, không gửi CTS → **không có mũi tên**.
3. t = 1,429 ms: hết giờ chờ CTS → A và C hiện **RETRY cw=63** (chỉ mất 0,43 ms thay vì cả khung DATA).
4. A rút 3 khe, C rút 59 khe: A gửi lại RTS lúc 4,40 ms, B trả CTS, C nghe RTS/CTS → **NAV**.
5. A gửi DATA, mũi tên A → B (7,39 ms); sau đó C gửi RTS/CTS/DATA, mũi tên C → B (11,85 ms).
<!-- /fig -->

## 9. Kết quả dự kiến và kết quả kiểm thử thực tế

### Kết quả dự kiến

- A và C cùng phát RTS tại `t = 1 ms` gây va chạm thật tại B; không có khung CTS nào được gửi cho cặp đầu tiên.
- Cả A và C cùng bị CTS timeout, tăng CW từ `31` lên `63`, rút số khe backoff mới khác nhau để phá vỡ sự trùng lặp.
- Sau khi phát lại RTS thành công, cả hai khung DATA đều tới B nguyên vẹn (`2/2` gói).

### Kết quả kiểm thử thực tế

Số liệu từ `analysis/verify_g2_classic.md` và xác nhận chạy lại (`seed-set = 0`, `sim-time-limit = 30 ms`):

| Đại lượng | Giá trị thực đo | Ghi chú |
|---|---|---|
| Số khe rút ban đầu (A / C) | `21` / `0` (nhưng `waitInterval = 0`) | Do `backoffOptimization = true` sau khoảng rỗi dài, không giả là rút trùng khe |
| Thời gian cặp RTS va chạm tại B | `[1,001000692; 1,208000692] ms` | Công suất mỗi tín hiệu = `21,7398 pW`; 1 `unsuccessfully`, 1 `ignoring` |
| Thời điểm CTS timeout (A và C) | `1,429000 ms` | `429 µs` kể từ đầu phát RTS |
| Trạng thái MAC sau CTS timeout | `CW = 63`, `SRC = 1`, `SSRC = 1`, `LRC = 0`, `SLRC = 0` | Backoff mới: A rút **`3` khe**, C rút **`59` khe** |
| Thời điểm A / C phát lại RTS | `4,403000 ms` / `8,870003 ms` | Sau khi NAV tự đặt hết ở `4,293 ms` |
| Thời điểm `B.app[0]` nhận gói của A / C | `7,385002 ms` / `11,852005 ms` | Tổng **`2/2` gói** nhận thành công |
| Thời gian chiếm sóng của va chạm RTS | **`207 µs`** | Bằng chiều dài thực đo 1 RTS (`192 µs PHY + 15 µs`) |
| So sánh với chiều dài 1 khung DATA (500 B) | **`2448 µs`** | DATA dài gấp **`11,83` lần** RTS |

## 10. Giải thích hiện tượng

- **Cơ chế tạo va chạm RTS có chủ đích:** Vì kênh rỗi rất lâu trước `t = 1 ms` và `backoffOptimization = true`, ngay khi có gói đến lúc `t = 1 ms`, cả A lẫn C đều được phép phát RTS lập tức (`waitInterval = 0`) mà không chờ đếm ngược `21` hay `0` khe. Do sóng từ A cần `600 / 299 792 458 ≈ 2,00 µs` mới tới được C, cả hai đều bắt đầu phát cùng lúc. Khi tới B, hai khung RTS có công suất bằng nhau (`21,7398 pW`, `SNIR ≈ 0 dB < 4 dB`) nên phá hỏng nhau.
- **Lợi thế về thời gian chiếm sóng của va chạm RTS:** Một va chạm RTS đồng thời chỉ lãng phí **`207 µs`** trên kênh vô tuyến, nhỏ hơn **`11,83` lần** so với chiều dài một khung DATA (`2448 µs`) mang cùng `500 B` payload (và nhỏ hơn nữa so với hợp hai khung DATA lệch nhau `500 µs` trong `Scenario05`, dài `2948 µs` với phần giao `1948 µs`). Lưu ý không đồng nhất thời điểm CTS timeout (`429 µs` sau đầu RTS) với thời gian chiếm sóng (`207 µs`).
- **Ba giới hạn / chi tiết triển khai INET 4.7.0 cần ghi nhận trung thực:**
  1. **`sameTransmissionStartTimeCheck = "ignore"`:** Chỉ tắt cơ chế kiểm tra báo lỗi khi hai lần phát trùng chính xác thời điểm bắt đầu trong `RadioMedium` để cho phép thí nghiệm va chạm đồng thời; việc cộng nhiễu, tính SNIR và giải mã hoàn toàn giữ nguyên theo mô hình vật lý.
  2. **Độ dài RTS `207 µs`:** Do `RateSelection.cc::computeControlFrameMode()` chọn `fastestMandatoryMode` (HR-DSSS 11 Mbit/s) thay vì `1 Mbit/s`, nên RTS dài `192 µs + 15 µs = 207 µs` (thay vì `352 µs` ở `1 Mbit/s`).
  3. **Nguồn RTS vẫn giữ NAV sau CTS timeout:** Trong INET 4.7.0, `Tx.cc::radioTransmissionFinished()` đặt NAV theo trường `durationField` sau mọi lần phát; vì vậy A và C vẫn giữ NAV `3,086 ms` dù đã bị CTS timeout ở `1,429 ms`, đến tận `4,293 ms` mới hết NAV để A phát lại RTS lúc `4,403 ms`. Do đó, RTS ngắn làm giảm thời gian chiếm sóng va chạm, nhưng trong mô hình INET này không suy ra thời gian phục hồi chỉ còn `207 µs`.

## 11. Câu hỏi dành cho sinh viên

1. Trong `Scenario08_RTSCollision`, A và C cách nhau `600 m` (nghe thấy nhau hoàn toàn). Tại sao hai nút vẫn phát RTS đồng thời tại `t = 1 ms` dù số khe backoff rút ban đầu khác nhau (`A = 21`, `C = 0`)?
2. Tại sao sau khi xảy ra va chạm RTS ở `t = 1 ms`, bộ đếm `SRC` (`Short Retry Count`) tăng lên `1` trong khi `LRC` (`Long Retry Count`) vẫn bằng `0`? Phân biệt vai trò của `SRC` và `LRC` trong IEEE 802.11 DCF.
3. So sánh chi phí chiếm sóng kênh giữa va chạm RTS (`207 µs`) với một khung DATA 500 B (`2448 µs`). Tại sao trên thực tế không nên đồng nhất "thời gian chiếm sóng va chạm" với "thời gian phát hiện lỗi (CTS timeout = `429 µs`)" hay "thời điểm truyền lại (`4,403 ms`)"?
4. Trong `simulations/omnetpp.ini`, tham số `*.radioMedium.sameTransmissionStartTimeCheck = "ignore"` có làm tắt việc mô phỏng va chạm vật lý hay SNIR không? Giải thích tác dụng thực sự của nó.
5. Nếu đặt `backoffOptimization = false` trong `Scenario08_RTSCollision` (giữ `seed-set = 0`), hai khung RTS đầu tiên có còn va chạm nhau không? Vì sao?

---
*Tài liệu do Antigravity soạn từ kết quả mô phỏng đã chạy; Claude kiểm tra.*
