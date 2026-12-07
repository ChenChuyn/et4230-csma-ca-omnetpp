# Scenario04_Collision — Va chạm đồng thời, nhân đôi CW và truyền lại

## 1. Tên kịch bản

- **Tên cấu hình trong `simulations/omnetpp.ini`:** `Scenario04_Collision` (`extends = Scenario03_RandomBackoff`)
- **Tên tiếng Việt:** Va chạm — A và C cùng rút số khe backoff bằng nhau, DATA va chạm tại B, hết thời gian chờ ACK, nhân đôi CW và truyền lại thành công
- **Mạng dùng chung:** `CSMA4Nodes` (`simulations/CSMA4Nodes.ned`, 4 nút `AdhocHost`: A, B, C, D)

## 2. Mục đích

- Chứng minh rằng ngay cả khi hai trạm nghe thấy nhau đầy đủ (không phải nút ẩn), **va chạm vẫn có thể xảy ra** trong CSMA/CA nếu hai trạm cùng rút một số khe backoff giống hệt nhau và cùng đếm về 0.
- Minh họa toàn bộ chu trình **phát hiện va chạm gián tiếp và phục hồi** của IEEE 802.11 DCF: máy thu B hủy khung lỗi và không gửi ACK → hai máy phát hết thời gian chờ ACK (`ACK timeout`) → kích hoạt thuật toán **Binary Exponential Backoff (BEB)** tăng `CW` từ `31` lên `63` → rút số khe mới trong cửa sổ lớn hơn để tách nhau ra và truyền lại thành công.
- Xác nhận cơ chế đặt lại cửa sổ tranh chấp (**CW reset**): sau khi nhận được ACK hợp lệ, mỗi trạm đưa `CW` trở về `CWmin = 31`.

## 3. Sơ đồ topology

Topology kế thừa từ `Scenario03_RandomBackoff` trên trục $y = 250\text{ m}$, $z = 0\text{ m}$:

```text
  x = 100 m          x = 400 m          x = 700 m                   x = 1300 m
    [ A ] ===DATA===>  [ B ]  <===DATA=== [ C ]                       [ D ]
  t=1 ms: 13 khe      (VA CHẠM!)       t=1 ms: 13 khe              (Thụ động;
  phát t=1,310 ms    không gửi ACK     phát t=1,310 ms             cách A 1200 m)

  |<---- 300 m ---->|<---- 300 m ---->|<--------- 600 m --------->|
  |<------------ 600 m -------------->|

  Tại B: d(A, B) = d(C, B) = 300 m => Hai tín hiệu DATA tới cùng lúc với công suất
  bằng nhau => SNIR dưới ngưỡng giải mã (4 dB) => Không giải mã được khung nào.
```

## 4. Vị trí và vai trò của 4 nút

Kế thừa tọa độ từ `Scenario02_BusyChannel` / `Scenario03_RandomBackoff` trong `simulations/omnetpp.ini`:

| Nút | Tọa độ `(x, y, z)` (m) | Ứng dụng cấu hình | Vai trò trong kịch bản |
|---|---|---|---|
| **A** | `(100, 250, 0)` | `UdpSink` (`app[0]`) + `UdpBasicApp` (`app[1]`, đích `B:5000`, `startTime = 1 ms`, `stopTime = 3 ms`) | Nút phát 1; rút `13` khe cùng lúc với C → va chạm tại B → tăng `CW = 63`, rút `52` khe, truyền lại sau C. |
| **B** | `(400, 250, 0)` | `UdpSink` (`app[0]`, cổng 5000) | Nút nhận chung nằm chính giữa A và C (cách mỗi bên 300 m); bị va chạm ở lượt đầu, sau đó nhận đủ 2 gói truyền lại và gửi 2 ACK. |
| **C** | `(700, 250, 0)` | `UdpSink` (`app[0]`) + `UdpBasicApp` (`app[1]`, đích `B:5000`, `startTime = 1 ms`, `stopTime = 3 ms`) | Nút phát 2; rút `13` khe cùng lúc với A → va chạm tại B → tăng `CW = 63`, rút `12` khe, truyền lại trước A. |
| **D** | `(1300, 250, 0)` | `UdpSink` (`app[0]`, cổng 5000) | Nút thụ động, không phát. |

## 5. Tham số cấu hình

Kế thừa `Scenario03_RandomBackoff`, thay `seed-set = 30` và thêm `sameTransmissionStartTimeCheck = "ignore"`:

| Nhóm | Tham số | Giá trị | Ghi chú |
|---|---|---|---|
| Mô phỏng | `sim-time-limit` | `30 ms` | Đủ để va chạm và truyền lại hoàn tất |
| Mô phỏng | `seed-set` | `30` | Tìm qua quét seed `0..30`: cả A và C cùng rút `13` khe |
| Mô phỏng | `**.cmdenv-log-level` | `detail` | Ghi chi tiết contention, lỗi thu và timeout |
| Kênh vô tuyến | `*.radioMedium.sameTransmissionStartTimeCheck` | `"ignore"` | Chỉ tắt kiểm tra trùng mốc phát của INET để cho phép va chạm đồng thời có chủ ý; tính nhiễu và giải mã SNIR giữ nguyên |
| Lớp vật lý | Radio / PathLoss / Propagation | `Ieee80211ScalarRadio`, `FreeSpacePathLoss`, `ConstantSpeedPropagation` | 2,412 GHz, `20 mW`, `sensitivity = -85 dBm` (~790 m), `energyDetection = -88 dBm` (~1115 m), `snirThreshold = 4 dB` |
| Lớp MAC | Chuẩn & tốc độ | IEEE 802.11b DSSS; DATA `2 Mbps`, ACK `1 Mbps` | `slot = 20 µs`, `SIFS = 10 µs`, `DIFS = 50 µs`, `EIFS = 364 µs` |
| Lớp MAC | `cwMin` / `cwMax` / `rtsThreshold` | `31` / `1023` / `3000 B` | `backoffOptimization = false`, tắt RTS/CTS |
| Ứng dụng | Luồng A → B và C → B | `startTime = 1 ms`, `stopTime = 3 ms`, `sendInterval = 1 s`, `500 B` | Mỗi nút sinh đúng 1 gói UDP |

## 6. Trình tự hoạt động của giao thức

<!-- fig:theory -->
![Giản đồ lý thuyết S04](img/S04_theory.png)

*Giản đồ lý thuyết (vẽ mới bằng TikZ, `analysis/theory_figs.py`): trình tự theo kết quả mô phỏng, trục thời gian không theo tỉ lệ.*
<!-- /fig -->


```text
Thời gian (ms)   A (100 m)                       B (400 m)                      C (700 m)
--------------   ---------                       ---------                      ---------
1,000000         Sinh gói; cw=31, rút 13 khe     IDLE                           Sinh gói; cw=31, rút 13 khe
                 Chờ DIFS 50 + 13*20 = 310 us                                   Chờ DIFS 50 + 13*20 = 310 us
1,310000         CÙNG PHÁT DATA (2,448 ms)                                      CÙNG PHÁT DATA (2,448 ms)
1,311001                                         Hai DATA cùng đến B -> CHỒNG LẤN HOÀN TOÀN
3,759001         Hết DATA -> WAIT ACK            Thu hỏng (unsuccessfully /     Hết DATA -> WAIT ACK
                                                 ignoring), bỏ khung, KHÔNG ACK
3,980000         ACK timeout (startRxTimeout)                                   ACK timeout (startRxTimeout)
                 -> transmission failed                                         -> transmission failed
                 CW: 31 -> 63, rút 52 khe                                       CW: 31 -> 63, rút 12 khe
(sau 12 khe)     Đếm 12 khe -> ĐÓNG BĂNG         Thu DATA truyền lại của C      Thắng tranh chấp -> phát lại DATA
                 còn 40 khe còn lại
6,811001                                         Nhận xong DATA C thành công    Hết DATA -> WAIT ACK
                                                 -> SIFS -> gửi ACK cho C
7,126001         Hết ACK/NAV -> đếm tiếp 40 khe                                 Nhận ACK -> resetCw (CW: 63 -> 31)
(sau 40 khe)     Phát lại DATA tới B             Thu DATA truyền lại của A
10,425002                                        Nhận xong DATA A thành công
                                                 -> SIFS -> gửi ACK cho A
10,740003        Nhận ACK -> resetCw (CW: 63->31)                               IDLE (cw=31)
```

## 7. Hướng dẫn chạy mô phỏng

- **Trong cửa sổ OMNeT++ (`mingwenv`) tại `CSMA_CA_Education`:**
  ```sh
  ./run.sh Qtenv Scenario04_Collision
  ```
  (Hoặc `./run.sh` rồi chọn `Scenario04_Collision`; chạy Cmdenv bằng `./run.sh Cmdenv Scenario04_Collision`.)
- **Từ Git Bash:**
  ```sh
  ../tools/opp.sh /d/MMT/CSMA_CA_Education 'sh run.sh Qtenv Scenario04_Collision'
  ```
- **Xem Sequence Chart:** Mở `results/Scenario04_Collision/*.elog` trong OMNeT++ IDE để xem hai sóng chồng lấn tại B và các lời gọi `resetCw` tại C (`7,126001384 ms`) và A (`10,740002769 ms`).

## 8. Các sự kiện cần quan sát trong Qtenv

- *(Để gọn, mặc định không vẽ vòng tròn ở kịch bản này; muốn xem thì thêm `--*.visualizer.mediumVisualizer.displayCommunicationRanges=true` khi chạy.)* **Vùng vô tuyến:** Vòng tròn xanh thể hiện **vùng giải mã** ($\approx 790\text{ m}$, `-85 dBm`). **Vùng cảm nhận sóng mang** ($\approx 1115\text{ m}$, `-88 dBm`) **không được vẽ** trong Qtenv (`displayInterferenceRanges = false` do vùng nhiễu INET ~14 km quá lớn).
- **Trạng thái và màu sắc trên các nút (`MacStateVisualizer`, nhãn ngắn, đối chiếu tên đầy đủ ở README mục 8):**
  - `t = 1,000 ms`: A và C cùng chuyển `DIFS+BACKOFF` (vàng — `yellow`, `cw=31`).
  - `t = 1,310 ms`: Cả A và C **cùng lúc** chuyển `TRANSMITTING` (xanh dương — `dodgerblue`); thấy hai vòng sóng lan truyền đồng thời từ hai phía vào B.
  - `t = 3,759 ms`: Tại B xuất hiện màu đỏ **`COLLISION/RX ERROR`** (`red`), và B không chuyển sang phát ACK. (Lưu ý: nhãn đỏ giữ tối đa 100 µs và chỉ khẳng định lỗi nhận `INCORRECTLY_RECEIVED`; cần đối chiếu hai vòng sóng chồng lấn để kết luận va chạm.)
  - `t = 3,758 → 3,980 ms`: Cả A và C ở trạng thái `WAIT ACK` (tím — `mediumpurple`) nhưng không nhận được ACK.
  - `t = 3,980 ms`: Sau `ACK timeout`, cả A và C cập nhật chữ trên nút thành **`cw=63`** và xuất hiện trạng thái truyền lại **`RETRANSMISSION`** (hồng đỏ — `lightcoral`) / `DIFS+BACKOFF` (vàng).
  - Lượt truyền lại: C (`12` khe) chuyển `TRANSMITTING` (xanh dương) trước, A (`52` khe) đóng băng `BACKOFF FREEZE` (vàng đậm — `goldenrod`, `cw=63`) ở `40` khe còn lại.
  - Sau khi C nhận ACK (`t ≈ 7,126 ms`), chữ trên C trở lại **`cw=31`** (`IDLE`, xám); tương tự sau khi A nhận ACK (`t ≈ 10,740 ms`), chữ trên A trở lại **`cw=31`**.

<!-- fig:run -->
### Ảnh mô phỏng và diễn biến

![S04_Collision_retry](img/S04_Collision_retry.jpg)

*Sau va chạm, A và C đều hết giờ chờ ACK: nhãn RETRY cw=63 (cửa sổ tranh chấp đã nhân đôi).*

**Mô phỏng chạy lần lượt:**

1. t = 1 ms: A và C cùng **BACKOFF** 13 khe (seed 30).
2. t = 1,31 ms: cả hai **TX** cùng lúc, hai vòng sóng xanh và đỏ chồng nhau tại B; B hiện **RX** nhưng thu hỏng nên **không có mũi tên**.
3. t ≈ 3,98 ms: hết giờ ACK → A và C hiện **RETRY cw=63** (ảnh trên).
4. C rút 12 khe, A rút 52 khe: C **TX** trước, A **FREEZE**; mũi tên C → B, ACK, cw của C về 31.
5. A đếm tiếp 40 khe còn lại → **TX**; mũi tên A → B, cw của A về 31.
<!-- /fig -->

## 9. Kết quả dự kiến và kết quả kiểm thử thực tế

### Kết quả dự kiến

- A và C cùng rút một số khe bằng nhau nên đồng thời phát DATA, gây va chạm hoàn toàn tại B.
- B không giải mã được khung và không gửi ACK; cả A và C đều gặp ACK timeout.
- `CW` tăng từ `31` lên `63`, hai trạm rút lại số khe khác nhau, truyền lại thành công và sau đó đặt lại `CW = 31`.

### Kết quả kiểm thử thực tế

Theo `analysis/verify_g1_basic.md` và xác nhận chạy lại (`seed-set = 30`, chạy đến `30 ms`):

| Sự kiện / Chỉ số | Giá trị đo thực tế |
|---|---|
| Tranh chấp lần đầu (`t = 1,000 ms`) | A và C cùng `cw = 31`, cùng rút **`13` khe** |
| Thời điểm A và C cùng bắt đầu phát DATA (`2,448 ms`) | `t = 1,310 ms` |
| Thời gian hai tín hiệu chồng lấn tại B | `1,311000692 ms` → `3,759000692 ms` |
| Kết quả thu tại B ở lượt đầu | Va chạm làm hỏng 2 khung (trong log PHY INET tại `3,759000692 ms`, B báo `unsuccessfully` cho tín hiệu đang giải mã và `ignoring` cho tín hiệu đồng thời còn lại; không gửi ACK) |
| Thời điểm ACK timeout (`startRxTimeout` + `transmission failed`) | Cả A và C cùng lúc `t = 3,980 ms` |
| Cửa sổ tranh chấp mới và số khe truyền lại (`t = 3,980 ms`) | `CW: 31 → 63`; A rút `52` khe, C rút `12` khe |
| Trình tự truyền lại | C phát trước; A đóng băng còn `40` khe rồi phát sau |
| Thời điểm B nhận thành công DATA truyền lại | C: `6,811000692 ms`; A: `10,425002077 ms` |
| Thời điểm đặt lại `CW → 31` (`resetCw` trong `.elog`) | C: `7,126001384 ms`; A: `10,740002769 ms` |
| Tổng kết tại `t = 30 ms` | `B.app[0]` nhận `2/2` gói; mỗi trạm A/C có `1` lần gửi có retry; `0` gói vượt giới hạn retry |

Trích đoạn log và `.elog` thực tế (từ `analysis/verify_g1_basic.md`):

```text
[DETAIL] t=0.001 CSMA4Nodes.A.wlan[0].mac.dcf.channelAccess.contention: Starting contention: cw = 31, slots = 13, ...
[DETAIL] t=0.001 CSMA4Nodes.C.wlan[0].mac.dcf.channelAccess.contention: Starting contention: cw = 31, slots = 13, ...
[INFO]   t=0.00131 CSMA4Nodes.A.wlan[0].mac.dcf: Transmitting, frame = (inet::Packet)UdpBasicAppData-0 (564 B) ...
[INFO]   t=0.00131 CSMA4Nodes.C.wlan[0].mac.dcf: Transmitting, frame = (inet::Packet)UdpBasicAppData-0 (564 B) ...
[INFO]   t=0.003759000692 CSMA4Nodes.B.wlan[0].radio: Reception ended: unsuccessfully ...
[INFO]   t=0.00398 CSMA4Nodes.A.wlan[0].mac.dcf: Data/Mgmt frame transmission failed
[INFO]   t=0.00398 CSMA4Nodes.C.wlan[0].mac.dcf: Data/Mgmt frame transmission failed
[DETAIL] t=0.00398 CSMA4Nodes.A.wlan[0].mac.dcf.channelAccess.contention: Starting contention: cw = 63, slots = 52, ...
[DETAIL] t=0.00398 CSMA4Nodes.C.wlan[0].mac.dcf.channelAccess.contention: Starting contention: cw = 63, slots = 12, ...
[INFO]   t=0.006811000692 CSMA4Nodes.B.wlan[0].radio: Reception ended: successfully ...
[INFO]   t=0.010425002077 CSMA4Nodes.B.wlan[0].radio: Reception ended: successfully ...
[INFO]   t=0.03 CSMA4Nodes.B.app[0]: CSMA4Nodes.B.app[0]: received 2 packets
t=0.007126001384 [elog] CMB sm 206 tm 210 m resetCw
t=0.010740002769 [elog] CMB sm 71 tm 75 m resetCw
```

## 10. Giải thích hiện tượng

- **Không phát hiện va chạm trực tiếp trên sóng (không có CD như Ethernet):** Khi A đang phát, máy thu vô tuyến của A không thể đồng thời nghe được tín hiệu của C (bán song công). Do đó A và C đều phát trọn `2,448 ms` rồi chuyển sang chờ ACK. Chỉ tới khi hết thời gian chờ ACK (`t = 3,980 ms`), hai trạm mới kết luận khung bị lỗi và thực hiện truyền lại.
- **Quy tắc Binary Exponential Backoff (BEB):** Mỗi lần truyền thất bại, cửa sổ tranh chấp cập nhật theo công thức $CW_{\text{mới}} = \min(2 \times CW + 1,\, CW_{\max})$. Từ `CWmin = 31`, sau lần va chạm đầu tiên `CW` tăng lên `2 × 31 + 1 = 63`, làm giảm một nửa xác suất hai trạm lại rút trùng khe ở lần thử tiếp theo (từ 1/32 xuống còn 1/64). Khi nhận ACK thành công, `Dcaf::resetCw()` đặt `CW` trở lại `31`.
- **Giới hạn mô phỏng cần hiểu đúng:**
  - `*.radioMedium.sameTransmissionStartTimeCheck = "ignore"`: mặc định INET đặt `"error"` để ngăn hai phát trùng thời điểm tuyệt đối. Đặt `"ignore"` **chỉ để cho phép thí nghiệm va chạm đồng thời có chủ ý** khi hai trạm cùng rút 13 khe; toàn bộ phép tính suy hao, công suất nhiễu và giải mã theo SNIR vẫn hoàn toàn vật lý.
  - Khi hai khung đến B ở đúng một mốc thời gian, máy thu INET khóa giải mã một tín hiệu (ghi `unsuccessfully`) và bỏ qua tín hiệu còn lại (`ignoring`); không vì thế mà cho rằng chỉ một khung bị ảnh hưởng.
  - Bản build release của INET loại bỏ `EV_DEBUG`/`EV_TRACE`, nên log văn bản không in dòng `"CW is reset"`; việc đặt lại CW được xác nhận trực tiếp từ cuộc gọi hàm `resetCw` trong file `.elog` và trên nhãn `cw=31` của `MacStateVisualizer`.

## 11. Câu hỏi dành cho sinh viên

1. Tính tổng thời gian kênh bị lãng phí do va chạm đồng thời ở lần phát đầu (từ lúc bắt đầu phát DATA `t = 1,310 ms` đến khi cả hai trạm phát hiện ACK timeout lúc `t = 3,980 ms`). So sánh với Ethernet (CSMA/CD) vốn dừng phát ngay khi phát hiện va chạm.
2. Tại sao trong `Scenario04_Collision`, dù A và C nằm trong tầm nghe của nhau (600 m < ~790 m), cảm nhận sóng mang vẫn không ngăn được va chạm?
3. Công thức tăng CW là $CW_{k+1} = \min(2 \cdot CW_k + 1,\, 1023)$. Nếu một trạm bị va chạm liên tiếp 5 lần bắt đầu từ `CWmin = 31`, giá trị CW sau mỗi lần thất bại sẽ là bao nhiêu?
4. Ở lần truyền lại lúc `t = 3,980 ms`, C rút 12 khe và A rút 52 khe. Giải thích vì sao sau khi C truyền xong, A chỉ còn phải đếm `40` khe chứ không phải `52` khe.
5. Nếu không tắt `sameTransmissionStartTimeCheck`, chuyện gì xảy ra khi chạy `Scenario04_Collision` với `seed-set = 30`? Việc đặt `"ignore"` có làm sai lệch kết quả vật lý SNIR tại B hay không?

---
*Tài liệu do Antigravity soạn từ kết quả mô phỏng đã chạy; Claude kiểm tra.*
