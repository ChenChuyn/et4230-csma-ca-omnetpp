# Scenario11_PropagationDelay — Ảnh hưởng của trễ lan truyền (Propagation Delay)

## 1. Tên kịch bản

- **Tên cấu hình trong `simulations/omnetpp.ini`:** `Scenario11_PropagationDelay` (gồm hai lượt quét `${delta=1us,10us}`)
- **Tên tiếng Việt:** Trễ lan truyền sóng — so sánh độ lệch thời điểm phát $\delta < \tau$ (va chạm) và $\delta > \tau$ (cảm nhận kịp và hoãn phát) với tốc độ ánh sáng thực
- **Mạng dùng chung:** `CSMA4Nodes` (`simulations/CSMA4Nodes.ned`, 4 nút `AdhocHost`: A, B, C, D)

## 2. Mục đích

- Minh họa **cửa sổ dễ tổn thương do trễ lan truyền sóng vô tuyến ($\tau = d / c$)** trong CSMA/CA: ngay cả khi hai nút **nằm trong vùng cảm nhận sóng mang của nhau** (không phải nút ẩn), va chạm vẫn xảy ra nếu nút C bắt đầu phát trong khoảng thời gian sóng của nút A đang trên đường lan truyền tới C ($\delta < \tau$).
- Kiểm chứng trực tiếp với **tốc độ ánh sáng thực** ($c = 299\,792\,458\text{ m/s}$, không phóng đại trễ giả tạo) ở khoảng cách $d(A,C) = 1000\text{ m}$ ($\tau(A,C) \approx 3,34\text{ }\mu\text{s}$):
  - Lượt **`delta = 1 µs < τ`**: C thấy kênh vẫn rỗi và phát → va chạm thật tại B (`minSnir ≈ -0,006 dB`).
  - Lượt đối chứng **`delta = 10 µs > τ`**: sóng A đã tới C trước khi C sinh gói → C cảm nhận kênh bận và hoãn phát, cả hai nguồn truyền thành công ngay lần đầu (`0` va chạm).

## 3. Sơ đồ topology

A, B, C nằm thẳng hàng với $d(A,B) = d(C,B) = 500\text{ m}$ và $d(A,C) = 1000\text{ m}$; D đặt tại `(1000, 60) m`, lệch lên trên cho dễ nhìn (thụ động, không ảnh hưởng A–B–C):

```text
  x = 100 m                x = 600 m            x = 1000 m   x = 1100 m
    [ A ] ==== DATA ====>    [ B ]                 [ D ]     <==== DATA ==== [ C ]
  (Phát 1 gói               (Nhận)               (Thụ động)                 (Phát 1 gói
   t = 1 ms)                                                                 t = 1 ms + delta)

  |<------- 500 m -------->|<------------------ 500 m -------------------->|
  |<------------------------------ 1000 m -------------------------------->|

  Tính toán vật lý với c = 299 792 458 m/s (ConstantSpeedPropagation):
  - tau(A,B) = tau(C,B) = 500 / c  = 1,667820476 us
  - tau(A,C)            = 1000 / c = 3,335640952 us  (≈ 3,34 us)
  - Công suất A tại C (1000 m): Pr = 1,95658 pW ≈ -87,0850 dBm
      * Lớn hơn energyDetection (-88 dBm) => C CẢM NHẬN ĐƯỢC sóng mang của A (KHÔNG phải nút ẩn!)
      * Nhỏ hơn sensitivity (-85 dBm)     => C không giải mã DATA của A, chỉ dựa vào cảm nhận năng lượng.
```

## 4. Vị trí và vai trò của 4 nút

Tọa độ lấy từ `[Config Scenario11_PropagationDelay]` trong `simulations/omnetpp.ini`:

| Nút | Tọa độ `(x, y, z)` (m) | Ứng dụng cấu hình | Vai trò trong kịch bản |
|---|---|---|---|
| **A** | `(100, 250, 0)` | `UdpSink` (`app[0]`) + `UdpBasicApp` (`app[1]`, đích `B:5000`, `packetName = "Propagation-A"`, `startTime = 1 ms`, `stopTime = 2 ms`) | Nút phát 1; sinh 1 gói UDP 500 B và phát ngay tại `t = 1 ms` (`backoffOptimization = true`). |
| **B** | `(600, 250, 0)` | `UdpSink` (`app[0]`, cổng 5000) | Nút nhận đích chung ở chính giữa A và C (`500 m` mỗi bên); ghi vector `minSnir` để chứng minh va chạm (`delta = 1 µs`) so với thu sạch (`delta = 10 µs`). |
| **C** | `(1100, 250, 0)` | `UdpSink` (`app[0]`) + `UdpBasicApp` (`app[1]`, đích `B:5000`, `packetName = "Propagation-C"`, `startTime = 1 ms + ${delta}`, `stopTime = 2 ms`) | Nút phát 2; cảm nhận được A (`-87,09 dBm > -88 dBm`), phát lệch `1 µs` (chưa kịp nghe A → va chạm) hoặc `10 µs` (đã nghe A → hoãn phát). |
| **D** | `(1000, 60, 0)` | `UdpSink` (`app[0]`, cổng 5000) | Nút thụ động, không phát. |

## 5. Tham số cấu hình

Trích từ `[General]` và `[Config Scenario11_PropagationDelay]` trong `simulations/omnetpp.ini`:

| Nhóm | Tham số | Giá trị | Ghi chú |
|---|---|---|---|
| Mô phỏng | `sim-time-limit` | `30 ms` | Đủ để cả hai lượt (kể cả truyền lại ở `delta = 1 µs`) hoàn tất |
| Mô phỏng | `seed-set` | `0` | Cố định giữa hai lượt `delta` |
| Mô phỏng | `**.cmdenv-log-level` | `detail` | Ghi chi tiết thời điểm phát, lan truyền, contention và kết quả thu |
| Biến quét | `*.C.app[1].startTime` | `1 ms + ${delta=1us,10us}` | `1 µs < τ ≈ 3,34 µs` (va chạm); `10 µs > τ ≈ 3,34 µs` (hoãn phát) |
| Lớp vật lý | `propagation` / tốc độ lan truyền | `ConstantSpeedPropagation`, **`299 792 458 m/s`** | Giữ nguyên tốc độ ánh sáng thực (không phóng đại trễ, không cần bù ACK timeout) |
| Lớp vật lý | Radio / PathLoss / Ngưỡng | `Ieee80211ScalarRadio`, `FreeSpacePathLoss`, `20 mW` | `sensitivity = -85 dBm`, `energyDetection = -88 dBm`, `snirThreshold = 4 dB` |
| Thống kê PHY | `*.B.wlan[0].radio.minSnir.result-recording-modes` | `histogram,vector` | Đo trực tiếp SINR khung A tại B trong cả hai lượt |
| Lớp MAC | Chuẩn, tốc độ, CW, RTS | 802.11b (`2 Mbps` DATA, `1 Mbps` ACK), `cwMin = 31`, `cwMax = 1023`, `rtsThreshold = 3000 B` | Tắt RTS/CTS |
| Lớp MAC | `backoffOptimization` | **`true`** | Cho phép phát ngay nếu kênh còn rỗi sau thời gian dài hơn DIFS, cô lập thuần túy cửa sổ trễ $\tau$ |
| Ứng dụng | Luồng A → B và C → B | `500 B`, `stopTime = 2 ms` | Mỗi nút sinh đúng `1` gói UDP (`Propagation-A-0`, `Propagation-C-0`) |

## 6. Trình tự hoạt động của giao thức

<!-- fig:theory -->
![Giản đồ lý thuyết S11](img/S11_theory.png)

*Giản đồ lý thuyết (vẽ mới bằng TikZ, `analysis/theory_figs.py`): trình tự theo kết quả mô phỏng, trục thời gian không theo tỉ lệ.*
<!-- /fig -->


So sánh hai lượt chạy thực đo từ `analysis/verify_g3_reliab.md`:

```text
--- Lượt 1: delta = 1 us (< tau(A,C) = 3,336 us) => VA CHẠM ---
Thời gian (ms)   A (100 m)                 B (600 m)                            C (1100 m)
--------------   ---------                 ---------                            ----------
1,000000         Phát Propagation-A-0      (chưa tới)                           (sóng A còn đang bay!)
1,001000         (đang phát)               (chưa tới)                           Sinh gói -> thấy kênh RỖI
                                                                                -> PHÁT Propagation-C-0!
1,001668         (đang phát)               Reception started: attempting A-0    (đang phát)
1,002668         (đang phát)               Reception started: not attempting C-0 (đang phát)
                                           (hai DATA chồng lấn nhau!)
1,003336         (đang phát)               (đang va chạm)                       Sóng A mới tới C (1,957 pW)
                                                                                -> đã quá muộn (ignoring)!
3,449668         (sẽ ACK timeout -> retry) Reception ended: UNSUCCESSFULLY A-0
                                           (minSnir = 0,9987 ≈ -0,0056 dB < 4 dB)
3,450668                                   Reception ended: IGNORING C-0        (sẽ ACK timeout -> retry)
... -> Sau backoff và truyền lại, B nhận đủ 2 gói (1 từ A, 1 từ C).

--- Lượt 2: delta = 10 us (> tau(A,C) = 3,336 us) => CẢM NHẬN KỊP & HOÃN PHÁT ---
Thời gian (ms)   A (100 m)                 B (600 m)                            C (1100 m)
--------------   ---------                 ---------                            ----------
1,000000         Phát Propagation-A-0      (chưa tới)                           (chưa có gói)
1,001668         (đang phát)               Reception started: attempting A-0    (chưa có gói)
1,003336         (đang phát)               (đang thu A-0)                       Sóng A tới C (1,957 pW > -88 dBm)
                                                                                -> Kênh tại C chuyển BẬN!
1,010000         (đang phát)               (đang thu A-0)                       Sinh gói (cw=31, slots=0)
                                                                                -> thấy kênh BẬN, HOÃN PHÁT!
3,449668         (chờ ACK -> nhận ACK)     Reception ended: SUCCESSFULLY A-0!   (tiếp tục chờ hết kênh bận)
                                           (minSnir = 782,63 ≈ +28,94 dB >> 4 dB)
3,815336         (rỗi)                     (rỗi)                                Hết ACK của A + DIFS -> PHÁT C-0
3,817003         (rỗi)                     Reception started: attempting C-0    (đang phát)
                                           -> nhận thành công! (Mỗi nguồn phát đúng 1 lần, 0 va chạm)
```

## 7. Hướng dẫn chạy mô phỏng

- **Trong cửa sổ OMNeT++ (`mingwenv`) tại `CSMA_CA_Education`:**
  - Chạy Qtenv từng lượt (`-r 0` là `delta = 1 µs`, `-r 1` là `delta = 10 µs`):
    ```sh
    ./run.sh Qtenv Scenario11_PropagationDelay -r 0
    ./run.sh Qtenv Scenario11_PropagationDelay -r 1
    ```
  - Hoặc chạy `./run.sh` rồi chọn `Scenario11_PropagationDelay` và chọn `delta=1us` hoặc `10us` trong hộp thoại.
  - Chạy nhanh cả hai lượt bằng Cmdenv:
    ```sh
    ./run.sh Cmdenv Scenario11_PropagationDelay
    ```
- **Từ Git Bash:**
  ```sh
  ../tools/opp.sh /d/MMT/CSMA_CA_Education 'sh run.sh Qtenv Scenario11_PropagationDelay -r 0'
  ../tools/opp.sh /d/MMT/CSMA_CA_Education 'sh run.sh Qtenv Scenario11_PropagationDelay -r 1'
  ```
- **Xem Sequence Chart:** Mở `results/Scenario11_PropagationDelay/*.elog` trong OMNeT++ IDE (phóng to vùng thời gian `1,000–1,012 ms`) để thấy trực quan mũi tên sóng A chạm C tại `1,003336 ms` — nằm *sau* thời điểm phát của C (`1,001 ms`) ở lượt 1 nhưng *trước* thời điểm sinh gói của C (`1,010 ms`) ở lượt 2.

## 8. Các sự kiện cần quan sát trong Qtenv

- **Vùng vô tuyến (rất đáng chú ý):**
  - *(Để gọn, mặc định không vẽ vòng tròn ở kịch bản này; muốn xem thì thêm `--*.visualizer.mediumVisualizer.displayCommunicationRanges=true` khi chạy.)* Vòng tròn xanh quanh A (`displayCommunicationRanges = true`, **vùng giải mã** $\approx 790\text{ m}$) phủ qua B (`500 m`) nhưng **không chạm tới C (`1000 m`)**.
  - **Vùng cảm nhận sóng mang** ($\approx 1115\text{ m}$, `-88 dBm`) **không được vẽ** trong Qtenv (`displayInterferenceRanges = false` vì vùng nhiễu INET ~14 km đã tắt). Sinh viên cần lưu ý khoảng cách `A–C = 1000 m < 1115 m` nên C **vẫn cảm nhận được năng lượng sóng của A** dù nằm ngoài vòng tròn xanh!
- **Trạng thái và màu sắc trên các nút (`MacStateVisualizer`, nhãn ngắn, đối chiếu tên đầy đủ ở README mục 8):**
  - **Ở lượt `delta = 1 µs` (`-r 0`):**
    - Tại `t = 1,000 ms`, A chuyển `TRANSMITTING` (xanh dương — `dodgerblue`); vòng sóng từ A bắt đầu giãn ra về phía B và C.
    - Khi rìa sóng A mới đi được `~300 m` (chưa tới B và còn cách C rất xa), tại `t = 1,001 ms` C đã chuyển sang **`TRANSMITTING` (xanh dương)** — hai vòng sóng tiến vào nhau và gặp nhau ngay tại B!
    - Lúc `t ≈ 3,450 ms`, B nhấp nháy màu đỏ **`COLLISION/RX ERROR`** (`red`), sau đó A và C chuyển `RETRANSMISSION` (hồng đỏ — `lightcoral`, `cw=63`) rồi truyền lại thành công.
  - **Ở lượt `delta = 10 µs` (`-r 1`):**
    - Tại `t = 1,003336 ms`, ngay khi rìa sóng từ A chạm tới C, C chuyển sang **`CHANNEL BUSY/DEFER`** (cam — `orange`).
    - Tại `t = 1,010 ms` C sinh gói nhưng vẫn bị giữ ở trạng thái chờ kênh bận, không chuyển xanh dương.
    - Sau khi A truyền xong và B gửi ACK (mũi tên `dataLinkVisualizer` từ A → B), tới `t = 3,815 ms` C mới chuyển sang `TRANSMITTING` (xanh dương) và gửi thành công gói của mình tới B mà **không hề xuất hiện màu đỏ hay `RETRANSMISSION`**.

<!-- fig:run -->
### Ảnh mô phỏng và diễn biến

![S11_PropagationDelay](img/S11_PropagationDelay.jpg)

*Lượt δ = 1 µs, t = 2 ms: C phát khi sóng của A chưa tới nên cả hai cùng TX, B nhận chồng.*

**Mô phỏng chạy lần lượt:**

1. t = 1 ms: A **TX**, sóng xanh bắt đầu lan; cần τ ≈ 3,34 µs để tới C (cách 1000 m).
2. Lượt δ = 1 µs: gói của C đến lúc 1,001 ms, sóng A chưa tới → C thấy kênh rỗi → **TX** (ảnh trên).
3. Lượt δ = 1 µs: B thu hỏng (SNIR ≈ 0 dB), không có mũi tên; A, C **RETRY** rồi phát lại thành công.
4. Lượt δ = 10 µs: sóng A đã tới C lúc 1,0033 ms → khi có gói lúc 1,010 ms, C hiện **BUSY** và hoãn.
5. Lượt δ = 10 µs: mũi tên A → B, ACK; sau DIFS C **TX**, mũi tên C → B. Không va chạm.
<!-- /fig -->

## 9. Kết quả dự kiến và kết quả kiểm thử thực tế

### Kết quả dự kiến

- Với `delta = 1 µs < τ(A,C) ≈ 3,34 µs`: C phát trước khi sóng của A tới C, hai khung DATA cùng công suất chồng lấn và phá hỏng nhau tại B (`SNIR ≈ 0 dB < 4 dB`); sau khi hết ACK timeout và truyền lại, B nhận đủ `2` gói.
- Với `delta = 10 µs > τ(A,C) ≈ 3,34 µs`: sóng của A tới C trước khi C có gói, C cảm nhận kênh bận và hoãn phát tới sau khi phiên của A kết thúc; cả hai khung đều giải mã thành công ngay lần phát đầu (`0` va chạm, B nhận đủ `2` gói).

### Kết quả kiểm thử thực tế

Số liệu từ `analysis/verify_g3_reliab.md` và xác nhận chạy lại (`seed-set = 0`, `sim-time-limit = 30 ms`):

| Chỉ số | `delta = 1 µs` (`< τ ≈ 3,34 µs`) | `delta = 10 µs` (`> τ ≈ 3,34 µs`) |
|---|---:|---:|
| Trễ lan truyền A → C ($\tau = 1000 / 299\,792\,458$) | `3,335641 µs` | `3,335641 µs` |
| Công suất tín hiệu A khi tới C | `1,95658 pW` (`-87,085 dBm > -88 dBm`) | `1,95658 pW` (`-87,085 dBm > -88 dBm`) |
| Thời điểm C bắt đầu phát `Propagation-C-0` | **`1,001000 ms`** (trước khi A tới C) | **`3,815336 ms`** (hoãn sau khi A và ACK xong) |
| Kết quả thu `Propagation-A-0` lần đầu tại B | **`unsuccessfully`** (tại `3,449668 ms`) | **`successfully`** (tại `3,449668 ms`) |
| `minSnir` của `Propagation-A-0` tại B | **`0,998723889`** (**`≈ -0,00555 dB`** `< 4 dB`) | **`782,6310208`** (**`≈ +28,93557 dB`** `>> 4 dB`) |
| Trạng thái thu `Propagation-C-0` lần đầu tại B | `not attempting` / `ignoring` | `attempting` → `successfully` |
| Số lần phát DATA mỗi nguồn | Có truyền lại sau timeout | Đúng **`1` lần / nguồn** (`0` va chạm) |
| `B.app[0].packetReceived:count` cuối cùng | `2` (nhờ retry) | `2` (ngay lần đầu) |

## 10. Giải thích hiện tượng

- **Cửa sổ dễ tổn thương vật lý của CSMA/CA ($\tau$):** Ngay cả trong một mạng không có nút ẩn, cảm nhận sóng mang vật lý không thể tức thời vì sóng điện từ lan truyền với tốc độ hữu hạn $c = 299\,792\,458\text{ m/s}$. Ở khoảng cách $d(A,C) = 1000\text{ m}$, phải mất $\tau(A,C) = 3,335641\text{ }\mu\text{s}$ năng lượng phát từ A mới tới được anten của C. Trong suốt khoảng thời gian $[t_A,\, t_A + \tau)$, C cảm nhận kênh hoàn toàn rỗi và có quyền phát nếu hàng đợi có gói. Đó chính là lý do chuẩn IEEE 802.11 phải chọn kích thước khe thời gian `aSlotTime = 20 µs` (802.11b) đủ lớn để chứa được trễ lan truyền tối đa, thời gian chuyển mạch thu–phát và thời gian cảm nhận CCA.
- **Phân biệt rõ với bài toán nút ẩn (`Scenario05_HiddenTerminal`):** Trong `Scenario05` ($d = 1200\text{ m}$), công suất A tại C là `-88,67 dBm < -88 dBm` nên dù đợi bao lâu C cũng **không bao giờ** cảm nhận được A. Ngược lại, trong `Scenario11` ($d = 1000\text{ m}$), công suất A tại C là `-87,09 dBm > -88 dBm` nên chỉ cần độ lệch vượt quá $\tau$ (`delta = 10 µs`), C cảm nhận được ngay và hoãn phát chuẩn xác.
- **Lưu ý trung thực về mô hình INET 4.7.0:**
  - Giữ tốc độ lan truyền thực `299 792 458 m/s` nên không làm sai lệch cân đối giữa $\tau$ và thời gian chờ `ACK timeout` của IEEE 802.11b.
  - Ở lượt va chạm `delta = 1 µs`, vì máy thu INET khóa vào tín hiệu đến trước (`Propagation-A-0` tới B lúc `1,001668 ms`, sớm hơn `Propagation-C-0` lúc `1,002668 ms`), chỉ khung A có quyết định giải mã `unsuccessfully` và mẫu `minSnir = 0,9987`; khung C được ghi `not attempting` / `ignoring` (không giả vờ cả hai đều có hai phép giải mã thất bại độc lập).

## 11. Câu hỏi dành cho sinh viên

1. Tính thời gian lan truyền $\tau(A,C)$ với $d(A,C) = 1000\text{ m}$ và $c = 299\,792\,458\text{ m/s}$. Nếu chọn `delta = 3 µs` hoặc `delta = 4 µs` trong kịch bản này, lượt nào sẽ gây va chạm và lượt nào sẽ hoãn phát?
2. Giải thích tại sao `Scenario11_PropagationDelay` ($d(A,C) = 1000\text{ m}$) **không phải** là bài toán nút ẩn dù trên màn hình Qtenv vòng tròn xanh của A không phủ tới C.
3. Trong lượt `delta = 1 µs`, hãy giải thích vì sao `minSnir` của khung A tại B xấp xỉ `0,9987` (`-0,00555 dB`), còn trong lượt `delta = 10 µs` lại đạt `782,63` (`+28,94 dB`). (Gợi ý: so sánh công suất tín hiệu A tại B với công suất nhiễu từ C và nhiễu nền `-110 dBm = 0,01 pW`.)
4. Tại sao `Scenario11_PropagationDelay` phải bật `backoffOptimization = true`? Nếu để `backoffOptimization = false` (mặc định của `[General]`), việc chứng minh trực tiếp ngưỡng $\delta < \tau$ và $\delta > \tau$ sẽ bị ảnh hưởng ra sao?
5. Liên hệ thực tế: tại sao trong các liên kết Wi-Fi tầm rất xa (vài km đến hàng chục km), giá trị mặc định `aSlotTime = 20 µs` và `ACK timeout` của 802.11b cần được điều chỉnh tăng lên?

---
*Tài liệu do Antigravity soạn từ kết quả mô phỏng đã chạy; Claude kiểm tra.*
