# Scenario05_HiddenTerminal — Hiện tượng nút ẩn (Hidden Terminal)

## 1. Tên kịch bản

- **Tên cấu hình trong `simulations/omnetpp.ini`:** `Scenario05_HiddenTerminal`
- **Tên tiếng Việt:** Nút ẩn — A và C không cảm nhận được nhau, khung DATA chồng lấn và va chạm liên tục tại B
- **Mạng dùng chung:** `CSMA4Nodes` (`simulations/CSMA4Nodes.ned`, 4 nút `AdhocHost`: A, B, C, D)

## 2. Mục đích

- Minh họa **bài toán nút ẩn (Hidden Terminal Problem)** — điểm yếu kinh điển của cảm nhận sóng mang vật lý (Physical Carrier Sense) trong mạng không dây: A và C đều truyền tốt tới nút nhận B ở giữa, nhưng khoảng cách giữa A và C vượt quá vùng cảm nhận sóng mang nên cả hai đều "mù" trước việc trạm kia đang phát.
- Cho thấy khác với `Scenario04_Collision` (chỉ va chạm khi rút trùng đúng một khe), ở hiện tượng nút ẩn **va chạm xảy ra ngay cả khi hai trạm bắt đầu phát lệch nhau hàng trăm micrô-giây** (cửa sổ dễ tổn thương kéo dài gần bằng hai lần chiều dài khung DATA).
- Định lượng mức suy giảm nghiêm trọng về tỷ lệ giao gói và số lần truyền lại DATA trong cửa sổ 50 ms khi tắt RTS/CTS, làm đối chứng trực tiếp cho cơ chế RTS/CTS ở `Scenario07_RTS_CTS`.

## 3. Sơ đồ topology

A, B, C nằm thẳng hàng với $d(A,B) = d(B,C) = 600\text{ m}$ và $d(A,C) = 1200\text{ m}$; nút D đặt rất xa (`5000 m`) để không tham gia:

```text
  x = 100 m                    x = 700 m                    x = 1300 m               x = 5000 m
    [ A ] =======DATA========>   [ B ]   <=======DATA======== [ C ]                    [ D ]
  (Phát 3 gói)               (VA CHẠM!)                    (Phát 3 gói)             (Thụ động,
                                                                                     rất xa)

  |<--------- 600 m ---------->|<--------- 600 m ---------->|
  |<----------------------- 1200 m ------------------------>|

  Đánh giá bằng mô hình Friis (20 mW, 2,412 GHz):
  - A <-> B và C <-> B = 600 m  => Pr = 5,43494 pW = -82,648 dBm > -85 dBm (vùng giải mã ~790 m)
  - A <-> C            = 1200 m => Pr = 1,35873 pW = -88,669 dBm < -88 dBm (vùng cảm nhận ~1115 m)
    => A và C KHÔNG cảm nhận được sóng mang của nhau (Hidden Terminals)!
```

## 4. Vị trí và vai trò của 4 nút

Tọa độ lấy từ `[Config Scenario05_HiddenTerminal]` trong `simulations/omnetpp.ini`:

| Nút | Tọa độ `(x, y, z)` (m) | Ứng dụng cấu hình | Vai trò trong kịch bản |
|---|---|---|---|
| **A** | `(100, 250, 0)` | `UdpSink` (`app[0]`) + `UdpBasicApp` (`app[1]`, đích `B:5000`, `startTime = 1 ms`, `sendInterval = 3 ms`, `stopTime = 7,1 ms`) | Nút phát 1; sinh 3 gói UDP 500 B (tại `1,0`, `4,0`, `7,0 ms`) gửi tới B; không nghe thấy C. |
| **B** | `(700, 250, 0)` | `UdpSink` (`app[0]`, cổng 5000) | Nút nhận đích chung ở giữa; nằm trong vùng giải mã của cả A và C nên chịu va chạm chồng lấn khi cả hai cùng phát. |
| **C** | `(1300, 250, 0)` | `UdpSink` (`app[0]`) + `UdpBasicApp` (`app[1]`, đích `B:5000`, `startTime = 1,8 ms`, `sendInterval = 3 ms`, `stopTime = 7,9 ms`) | Nút phát 2 (nút ẩn đối với A); sinh 3 gói UDP 500 B (tại `1,8`, `4,8`, `7,8 ms`) gửi tới B; không cảm nhận được A đang phát. |
| **D** | `(5000, 250, 0)` | `UdpSink` (`app[0]`, cổng 5000) | Nút thụ động đặt ngoài mọi vùng ảnh hưởng, không phát. |

## 5. Tham số cấu hình

Trích từ `[General]` và `[Config Scenario05_HiddenTerminal]` trong `simulations/omnetpp.ini`:

| Nhóm | Tham số | Giá trị | Ghi chú |
|---|---|---|---|
| Mô phỏng | `sim-time-limit` | `50 ms` | Cửa sổ quan sát 6 gói ứng dụng |
| Mô phỏng | `seed-set` | `0` | Hạt giống RNG cố định |
| Mô phỏng | `**.cmdenv-log-level` | `detail` | Ghi công suất thu, chồng lấn, timeout, CW |
| Lớp vật lý | Radio / PathLoss / Propagation | `Ieee80211ScalarRadio`, `FreeSpacePathLoss`, `ConstantSpeedPropagation` | 2,412 GHz, `20 mW`, nhiễu nền `-110 dBm`, `snirThreshold = 4 dB` |
| Lớp vật lý | `sensitivity` / `energyDetection` | `-85 dBm` (~790 m) / `-88 dBm` (~1115 m) | `d(A,C) = 1200 m > 1115 m` → ngoài vùng cảm nhận |
| Lớp MAC | Chuẩn & tốc độ | IEEE 802.11b DSSS; DATA `2 Mbps`, ACK `1 Mbps` | `slot = 20 µs`, `SIFS = 10 µs`, `DIFS = 50 µs` |
| Lớp MAC | `cwMin` / `cwMax` | `31` / `1023` | `backoffOptimization = false` |
| Lớp MAC | `rtsThreshold` | `3000 B` | **Tắt RTS/CTS** (khung DATA nhỏ hơn 3000 B) |
| Ứng dụng | Luồng A → B | `startTime = 1 ms`, `sendInterval = 3 ms`, `stopTime = 7,1 ms`, `500 B` | Sinh `3` gói |
| Ứng dụng | Luồng C → B | `startTime = 1,8 ms`, `sendInterval = 3 ms`, `stopTime = 7,9 ms`, `500 B` | Sinh `3` gói (lệch pha `0,8 ms` so với A) |

## 6. Trình tự hoạt động của giao thức

<!-- fig:theory -->
![Giản đồ lý thuyết S05](img/S05_theory.png)

*Giản đồ lý thuyết (vẽ mới bằng TikZ, `analysis/theory_figs.py`): trình tự theo kết quả mô phỏng, trục thời gian không theo tỉ lệ.*
<!-- /fig -->


Diễn biến của cặp gói đầu tiên (rồi lặp lại va chạm/truyền lại trong suốt cửa sổ 50 ms):

```text
Thời gian (ms)   A (100 m)                       B (700 m)                      C (1300 m)
--------------   ---------                       ---------                      ----------
1,000            Sinh gói 0 -> DIFS + backoff
1,350            Bắt đầu phát DATA (2,448 ms)    Bắt đầu thu DATA của A         (chưa có gói)
1,354            (đang phát DATA)                (đang thu DATA của A)          Sóng A tới với Pr = 1,35873 pW
                                                                                (-88,669 dBm < -88 dBm)
                                                                                -> KHÔNG cảm nhận bận!
1,800            (đang phát DATA)                (đang thu DATA của A)          Sinh gói 0 -> thấy kênh RỖI!
1,850            (đang phát DATA)                DATA của C bắt đầu chồng lấn   Bắt đầu phát DATA (2,448 ms)
                                                 với DATA của A (giao 1948 us)
3,798            Kết thúc DATA -> WAIT ACK
3,800                                            Reception ended: unsuccessfully (đang phát DATA)
                                                 (công suất A = C = 5,435 pW)
                                                 -> Bỏ khung, KHÔNG gửi ACK
4,020            ACK timeout (startRxTimeout)
                 -> transmission failed
                 CW: 31 -> 63, rút 59 khe
4,298                                            (hết chồng lấn)                Kết thúc DATA -> WAIT ACK
4,520                                                                           ACK timeout -> transmission failed
4,722                                                                           Truyền lại DATA -> tiếp tục dễ
                                                                                chồng lấn với các gói khác của A
...
29,688                                           B.app[0] mới nhận được gói đầu
                                                 tiên (từ A) sau nhiều lần retry
```

## 7. Hướng dẫn chạy mô phỏng

- **Trong cửa sổ OMNeT++ (`mingwenv`) tại `CSMA_CA_Education`:**
  ```sh
  ./run.sh Qtenv Scenario05_HiddenTerminal
  ```
  (Hoặc `./run.sh` rồi chọn `Scenario05_HiddenTerminal`; chạy Cmdenv bằng `./run.sh Cmdenv Scenario05_HiddenTerminal`.)
- **Từ Git Bash:**
  ```sh
  ../tools/opp.sh /d/MMT/CSMA_CA_Education 'sh run.sh Qtenv Scenario05_HiddenTerminal'
  ```
- **Xem Sequence Chart:** Mở `results/Scenario05_HiddenTerminal/*.elog` trong OMNeT++ IDE để quan sát các khoảng phát DATA chồng lấn giữa A và C và chuỗi sự kiện `startRxTimeout`.

## 8. Các sự kiện cần quan sát trong Qtenv

- **Vùng vô tuyến (rất trực quan ở kịch bản này):**
  - Vòng tròn xanh quanh A (`displayCommunicationRanges = true`, **vùng giải mã** $\approx 790\text{ m}$) phủ qua B (600 m) nhưng dừng xa trước C (1200 m); tương tự vòng tròn xanh quanh C phủ qua B nhưng không tới A.
  - **Lưu ý:** **Vùng cảm nhận sóng mang** ($\approx 1115\text{ m}$, `-88 dBm`) **không được vẽ** trong Qtenv (`displayInterferenceRanges = false` vì vùng nhiễu INET ~14 km đã tắt). Khoảng cách A–C = `1200 m > 1115 m` nên trên thực tế ngay cả vùng cảm nhận của A cũng không chạm tới C.
- **Trạng thái và màu sắc trên các nút (`MacStateVisualizer`, nhãn ngắn, đối chiếu tên đầy đủ ở README mục 8):**
  - `t = 1,350 ms`: A chuyển sang `TRANSMITTING` (xanh dương — `dodgerblue`), sóng lan truyền tới B (`RECEIVING`, xanh lá — `limegreen`). Dù sóng chạm tới C lúc `t ≈ 1,354 ms`, C vẫn giữ màu xám `IDLE` (không chuyển sang `CHANNEL BUSY/DEFER` hay `RECEIVING`).
  - `t = 1,850 ms`: Trong khi A vẫn đang `TRANSMITTING` (xanh dương), C cũng chuyển sang `TRANSMITTING` (xanh dương) — thấy rõ hai vòng sóng đồng thời đè lên nhau ngay tại B.
  - `t ≈ 3,800 ms`: B nhấp nháy màu đỏ **`COLLISION/RX ERROR`** (`red`).
  - `t = 4,020 ms` (ở A) và `t = 4,520 ms` (ở C): Sau `WAIT ACK` (tím — `mediumpurple`), cả hai chuyển `RETRANSMISSION` (hồng đỏ — `lightcoral`) và giá trị `cw=` trên nhãn tăng lên (`cw=63`, rồi tăng tiếp khi tiếp tục va chạm — xem log).
  - Trong suốt 50 ms, phần lớn thời gian là các chu kỳ va chạm và truyền lại; phải rất muộn (`t ≈ 29,69 ms`) mới thấy mũi tên `dataLinkVisualizer` báo gói đầu tiên tới được B.

<!-- fig:run -->
### Ảnh mô phỏng và diễn biến

![S05_HiddenTerminal](img/S05_HiddenTerminal.jpg)

*A và C cùng phát (TX) vì không nghe nhau; B nằm giữa nhận chồng hai tín hiệu. Vòng tròn xanh là vùng giải mã của từng nút.*

**Mô phỏng chạy lần lượt:**

1. t = 1,35 ms: A **TX**, B **RX**. Tín hiệu A tới C chỉ −88,7 dBm, dưới ngưỡng cảm nhận −88 dBm → C không thấy gì.
2. t = 1,80 ms: gói của C đến, C thấy kênh rỗi → **TX** lúc 1,85 ms (ảnh trên: sóng đỏ chồng sóng xanh tại B).
3. t ≈ 3,80 ms: B thu hỏng, **không có mũi tên**, không gửi ACK.
4. A rồi C lần lượt hết giờ ACK → **RETRY**, cw tăng; vòng va chạm/phát lại lặp lại nhiều lần.
5. Trong 50 ms, B chỉ nhận 3/6 gói (7 lần thu hỏng) — so sánh với S07.
<!-- /fig -->

## 9. Kết quả dự kiến và kết quả kiểm thử thực tế

### Kết quả dự kiến

- A và C không cảm nhận được nhau nên phát DATA chồng lấn nhau tại B dù thời điểm phát lệch nhau (`1,350 ms` và `1,850 ms`).
- Tín hiệu của A và C có công suất bằng nhau tại B nên phá hỏng nhau, gây hàng loạt ACK timeout, tăng CW và truyền lại DATA liên tiếp.
- Hiệu năng giao gói trong cửa sổ 50 ms giảm mạnh so với khi bật RTS/CTS (`Scenario07_RTS_CTS`).

### Kết quả kiểm thử thực tế

Số liệu từ `analysis/verify_g2_classic.md` và xác nhận chạy lại (`seed-set = 0`, cửa sổ `50 ms`, tổng 6 gói ứng dụng — 3 từ A và 3 từ C), đối chiếu cùng `Scenario07_RTS_CTS` (cùng mọi tham số, chỉ đặt `rtsThreshold = 0 B`):

| Chỉ số (cửa sổ 50 ms, 6 gói ứng dụng) | `Scenario05_HiddenTerminal` (tắt RTS) | `Scenario07_RTS_CTS` (bật RTS) |
|---|---:|---:|
| Số gói B nhận được (từ A / từ C) | **`3/6`** (3 / 0) | **`6/6`** (3 / 3) |
| Số lần DATA bắt đầu phát | `16` | `6` |
| Số lần truyền lại DATA đã bắt đầu | `12` | `0` |
| Số lần DATA thất bại / ACK timeout | `12` | `0` |
| Kết quả thu tại B (`unsuccessfully` / `ignoring` / `successfully`) | **`7`** / `5` / `3` | xem log S07 |
| Số lần RTS phát / truyền lại RTS (CTS timeout) | `0` / `0` | `8` / `2` (`1` va chạm RTS) |
| Số gói chưa giao khi hết 50 ms | `3` (đều của C; đang còn 1 lần phát dở) | `0` |
| Số gói bị hủy do vượt giới hạn retry | `0` | `0` |

*Lưu ý trung thực:* Trong `Scenario05_HiddenTerminal` ở cửa sổ 50 ms, 3 gói của C **chưa được giao khi hết thời gian mô phỏng** chứ không bị hủy do retry limit (`0` drop), vì vậy không gọi 3 gói này là "mất vĩnh viễn". Tại B, `5` bản ghi `ignoring` là các tín hiệu đến khi máy thu đang bận khóa tín hiệu khác nên không cộng gộp với `7` lần `unsuccessfully`.

**Mở rộng thống kê đa tải (Biểu đồ 6 — `results/plots/hidden_rts.pdf`, chạy 2 s, trung bình 3 seed):**

| Tổng tải cung cấp (Mbit/s) | PDR khi tắt RTS | PDR khi bật RTS | Ghi chú thông lượng ở 1,6 Mbit/s |
|---:|---:|---:|---|
| `0,2` | `0,987` | `1,000` | — |
| `0,4` | `0,954` | `0,999` | — |
| `0,8` | `0,682` | `0,971` | — |
| `1,6` | `0,417` | `0,570` | Tắt RTS: **`0,649 Mbit/s`** vs Bật RTS: **`0,929 Mbit/s`** |

## 10. Giải thích hiện tượng

- **Kiểm chứng vật lý bằng phương trình Friis:** Với công suất phát $P_t = 20\text{ mW}$, tần số $f = 2{,}412\text{ GHz}$ và suy hao không gian tự do $P_r = 0{,}02 \times \left(\frac{299\,792\,458}{4\pi \times 2{,}412\times 10^9 \times d}\right)^2$:
  - Ở $d = 600\text{ m}$ (A–B, C–B): $P_r = 5{,}43494\text{ pW} = -82{,}648\text{ dBm} > -85\text{ dBm}$ → giải mã tốt khi không bị nhiễu.
  - Ở $d = 1200\text{ m}$ (A–C): $P_r = 1{,}35873\text{ pW} = -88{,}669\text{ dBm} < -88\text{ dBm}$ → thấp hơn ngưỡng cảm nhận sóng mang `energyDetection = -88 dBm`, khiến C không bao giờ chuyển kênh sang trạng thái bận khi A đang phát (và ngược lại).
- **Cửa sổ tổn thương kéo dài và hiệu ứng dây chuyền:** Với cặp DATA đầu lệch nhau `500 µs` (`[1,350; 3,798] ms` và `[1,850; 4,298] ms`), hai khung chồng lấn tới `1948 µs` và chiếm sóng liên tục `2948 µs`. Vì mỗi khung DATA dài tới `2,448 ms`, bất kỳ lúc nào một trạm phát mà trạm kia bắt đầu phát trong suốt khoảng thời gian đó thì cả hai khung đều hỏng tại B (do công suất đến B bằng nhau, SNIR xấp xỉ 0 dB < 4 dB). Các gói mới liên tục sinh ra theo chu kỳ 3 ms cộng với các lần truyền lại kéo dài khiến cả 3 gói của C vẫn chưa kịp giao xong sau 50 ms.
- **Tại sao RTS/CTS khắc phục được phần lớn vấn đề?** Ở `Scenario07_RTS_CTS`, trước khi gửi DATA dài `2,448 ms`, A gửi khung `RTS` ngắn (`207 µs`) tới B; B đáp lại bằng khung `CTS` (`304 µs`). Vì C cách B chỉ `600 m` nên C **nghe và giải mã được CTS của B**, đặt `NAV = 2,772 ms` và im lặng trong suốt thời gian A truyền DATA + B gửi ACK. (Tuy nhiên RTS/CTS không triệt tiêu 100% va chạm vì hai khung RTS vẫn có thể va chạm với nhau — xem `Scenario07_RTS_CTS` và `Scenario08_RTSCollision`.)

## 11. Câu hỏi dành cho sinh viên

1. Dựa vào phương trình suy hao không gian tự do Friis đã cho, hãy giải thích vì sao chỉ cần đặt A–B = B–C = `600 m` là thỏa mãn đồng thời hai điều kiện của bài toán nút ẩn: A và C đều liên lạc được với B, nhưng A và C không cảm nhận được nhau.
2. So sánh nguyên nhân va chạm trong `Scenario04_Collision` và `Scenario05_HiddenTerminal`: tại sao ở `Scenario05_HiddenTerminal` va chạm xảy ra nhiều gấp nhiều lần (12 lần DATA thất bại trong 50 ms) dù A và C khởi phát lệch nhau `0,8 ms`?
3. Trong cửa sổ 50 ms của `Scenario05_HiddenTerminal`, B chỉ nhận được 3/6 gói (3 gói của C chưa tới). Có thể kết luận 3 gói của C đã bị "mất vĩnh viễn" do vượt giới hạn retry không? Dựa vào chỉ số nào trong bảng kiểm thử để trả lời?
4. Nhìn vào bảng thống kê Biểu đồ 6 (`hidden_rts.pdf`), hãy nhận xét xu hướng chênh lệch PDR giữa bật và tắt RTS/CTS khi tổng tải tăng từ `0,2 Mbit/s` lên `1,6 Mbit/s`. Tại sao ở tải rất thấp (`0,2 Mbit/s`) sự khác biệt gần như không đáng kể?
5. Nếu giảm `energyDetection` của tất cả các nút từ `-88 dBm` xuống `-90 dBm` (vùng cảm nhận rộng hơn 1200 m) mà giữ nguyên vị trí A, B, C, hiện tượng nút ẩn ở kịch bản này còn xảy ra không? Nêu nhược điểm tiềm ẩn nếu mở rộng vùng cảm nhận sóng mang quá lớn (liên hệ sang `Scenario06_ExposedTerminal`).

---
*Tài liệu do Antigravity soạn từ kết quả mô phỏng đã chạy; Claude kiểm tra.*
