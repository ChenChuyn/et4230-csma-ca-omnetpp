# Scenario10_NearFar — Hiệu ứng gần–xa (Near–Far Effect) và giới hạn Capture

## 1. Tên kịch bản

- **Tên cấu hình trong `simulations/omnetpp.ini`:** `Scenario10_NearFar` (gồm hai lượt quét `${nearFarOffset=0.1us,2.4us}`)
- **Tên tiếng Việt:** Hiệu ứng gần–xa — chênh lệch công suất thu lớn tại B giúp tín hiệu gần giải mã thành công khi đến trước, kèm đối chứng khi tín hiệu yếu đến trước
- **Mạng dùng chung:** `CSMA4Nodes` (`simulations/CSMA4Nodes.ned`, 4 nút `AdhocHost`: A, B, C, D)

## 2. Mục đích

- Minh họa **hiệu ứng gần–xa (Near–Far Effect)** trong truyền thông vô tuyến: nút C ở rất gần nút nhận B (`50 m`) tạo công suất thu mạnh hơn nút A ở xa (`700 m`) tới **`22,92 dB`** (gần 196 lần về công suất tuyến tính).
- Cho thấy khi hai khung DATA chồng lấn tại B mà **tín hiệu mạnh C đến trước (`nearFarOffset = 0,1 µs`)**, B vẫn đạt `SINR ≈ +22,91 dB >> 4 dB` và giải mã thành công 100% lần phát đầu của C trong khi A bị bỏ qua và phải truyền lại.
- Thực hiện **đối chứng (`nearFarOffset = 2,4 µs`)** để kiểm chứng hành vi thực tế của máy thu INET 4.7.0 khi **tín hiệu yếu A đến trước**: B khóa vào A, bị nhiễu mạnh từ C đánh hỏng (`SINR ≈ -22,92 dB`), đồng thời bỏ qua C — chứng minh rõ INET **không hỗ trợ bắt lại tín hiệu mạnh đến sau (no late capture)**.

## 3. Sơ đồ topology

Bốn nút thẳng hàng trên trục $y = 250\text{ m}$, với A xa B (`700 m`), C rất gần B (`50 m`), và $d(A,C) = 750\text{ m}$ (nhỏ hơn cả vùng giải mã `~790 m` lẫn vùng cảm nhận `~1115 m` nên A và C vẫn nghe thấy nhau):

```text
  x = 100 m                                              x = 800 m   x = 850 m      x = 1000 m
    [ A ] ================== DATA yếu (700 m) ==========>  [ B ]  <== [ C ]            [ D ]
  (Xa: 20 gói,                                            (Nhận)    (Gần: 20 gói,   (Thụ động,
   t0 = 1 ms)                                                        50 m,           không phát)
                                                                     t0 = 1 ms + offset)
  |<---------------------- 700 m ----------------------->|<- 50 m ->|<--- 150 m --->|
  |<-------------------------- 750 m ------------------------------>|

  Phân tích công suất thực tế tại B (20 mW, free-space 2,412 GHz):
  - A -> B (700 m): Pr(A) =   3,99302 pW = -83,98699 dBm  (> -85 dBm, yếu nhưng giải mã được)
  - C -> B ( 50 m): Pr(C) = 782,631   pW = -61,06443 dBm  (rất mạnh)
  - Chênh lệch công suất tại B: 22,92256 dB!
  - Trễ lan truyền A <-> C (750 m): tau(A,C) = 2,501731 us.
    Cả hai offset (0,1 us và 2,4 us) đều < 2,501731 us => C phát trước khi cảm nhận được A.
```

## 4. Vị trí và vai trò của 4 nút

Tọa độ lấy từ `[Config Scenario10_NearFar]` trong `simulations/omnetpp.ini`:

| Nút | Tọa độ `(x, y, z)` (m) | Ứng dụng cấu hình | Vai trò trong kịch bản |
|---|---|---|---|
| **A** | `(100, 250, 0)` | `UdpSink` (`app[0]`) + `UdpBasicApp` (`app[1]`, đích `B:5000`, `packetName = "NearFar-A"`, `startTime = 1 ms`, `sendInterval = 20 ms`, `stopTime = 382 ms`) | **Nút ở xa** (`700 m` tới B); gửi 20 gói UDP 500 B; công suất tới B yếu (`-83,99 dBm`), luôn thất bại ở lần phát đầu tiên trong cả hai lượt offset. |
| **B** | `(800, 250, 0)` | `UdpSink` (`app[0]`, cổng 5000) | Nút nhận đích chung; ghi thêm vector `minSnir` để đo trực tiếp SINR của khung đang được đồng bộ. |
| **C** | `(850, 250, 0)` | `UdpSink` (`app[0]`) + `UdpBasicApp` (`app[1]`, đích `B:5000`, `packetName = "NearFar-C"`, `startTime = 1 ms + ${nearFarOffset}`, `sendInterval = 20 ms`, `stopTime = 382 ms`) | **Nút ở gần** (`50 m` tới B); gửi 20 gói UDP 500 B; công suất tới B rất mạnh (`-61,06 dBm`); thắng ngay lần đầu ở `0,1 µs` nhưng bị bỏ qua cùng A ở `2,4 µs`. |
| **D** | `(1000, 250, 0)` | `UdpSink` (`app[0]`, cổng 5000) | Nút thụ động, không phát. |

## 5. Tham số cấu hình

Trích từ `[General]` và `[Config Scenario10_NearFar]` trong `simulations/omnetpp.ini`:

| Nhóm | Tham số | Giá trị | Ghi chú |
|---|---|---|---|
| Mô phỏng | `sim-time-limit` | `420 ms` | Đủ thời gian để toàn bộ 20 cặp gói (chu kỳ 20 ms) truyền lại xong |
| Mô phỏng | `seed-set` | `0` | Giống nhau giữa hai lượt offset |
| Mô phỏng | `**.cmdenv-log-level` | `debug` | Ghi chi tiết thời điểm bắt đầu/kết thúc thu và công suất |
| Biến quét | `*.C.app[1].startTime` | `1 ms + ${nearFarOffset=0.1us,2.4us}` | `0,1 µs`: C đến B trước (tránh lỗi trùng tuyệt đối `0 µs`); `2,4 µs`: A đến B trước (đối chứng) |
| Lớp vật lý | Radio / PathLoss / Propagation | `Ieee80211ScalarRadio`, `FreeSpacePathLoss`, `ConstantSpeedPropagation` | 2,412 GHz, `20 mW`, `sensitivity = -85 dBm`, `energyDetection = -88 dBm`, `snirThreshold = 4 dB` (`2,511886` tuyến tính) |
| Thống kê PHY | `*.B.wlan[0].radio.minSnir.result-recording-modes` | `histogram,vector` | Ghi trực tiếp SINR tuyến tính theo thời gian của khung B đang thu |
| Lớp MAC | Chuẩn, tốc độ, CW, RTS | 802.11b (`2 Mbps` DATA, `1 Mbps` ACK), `cwMin = 31`, `cwMax = 1023`, `rtsThreshold = 3000 B` | Tắt RTS/CTS; giữ nguyên ngưỡng cảm nhận của A và C |
| Lớp MAC | `backoffOptimization` | **`true`** | Cho phép A và C cùng phát ở đầu mỗi chu kỳ `20 ms` (sau khi kênh đã rỗi lâu hơn DIFS) |
| Ứng dụng | Luồng A → B và C → B | `500 B`, `sendInterval = 20 ms`, `stopTime = 382 ms` | Mỗi nguồn sinh đúng **`20` gói** (tổng `40` gói UDP) |

## 6. Trình tự hoạt động của giao thức

<!-- fig:theory -->
![Giản đồ lý thuyết S10](img/S10_theory.png)

*Giản đồ lý thuyết (vẽ mới bằng TikZ, `analysis/theory_figs.py`): trình tự theo kết quả mô phỏng, trục thời gian không theo tỉ lệ.*
<!-- /fig -->


So sánh cặp gói đầu tiên (`NearFar-A-0` và `NearFar-C-0`) ở hai lượt quét từ `analysis/verify_g3_reliab.md`:

```text
--- Lượt 1: nearFarOffset = 0,1 us (C mạnh đến B TRƯỚC) ---
Thời gian (ms)   A (100 m, xa 700 m)           B (800 m)                            C (850 m, gần 50 m)
--------------   -------------------           ---------                            -------------------
1,000000         Phát NearFar-A-0              (rỗi)                                (chưa có gói)
1,000100         (đang phát)                   (rỗi)                                Phát NearFar-C-0 (chưa nghe A)
1,000267         (đang phát)                   Reception started: attempting C-0    (đang phát)
                                               (power = 782,631 pW -> B KHÓA VÀO C)
1,002335         (đang phát)                   Reception started: not attempting A-0 (đang phát)
                                               (power = 3,99302 pW -> chỉ là nhiễu)
3,448267         (chờ ACK)                     Reception ended: SUCCESSFULLY C-0!   Kết thúc DATA -> nhận ACK
                                               (minSnir = 195,51 = +22,91 dB >> 4 dB)
3,450335         (sẽ ACK timeout -> retry)     Reception ended: IGNORING A-0        (xong gói 0 ngay lần đầu!)
... -> Sau khi C hoàn tất, A truyền lại thành công trước chu kỳ 20 ms tiếp theo.

--- Lượt 2: nearFarOffset = 2,4 us (ĐỐI CHỨNG: A yếu đến B TRƯỚC) ---
Thời gian (ms)   A (100 m, xa 700 m)           B (800 m)                            C (850 m, gần 50 m)
--------------   -------------------           ---------                            -------------------
1,000000         Phát NearFar-A-0              (rỗi)                                (chưa có gói)
1,002335         (đang phát)                   Reception started: attempting A-0    (chưa có gói)
                                               (power = 3,99302 pW -> B KHÓA VÀO A)
1,002400         (đang phát)                   (đang thu A-0)                       Phát NearFar-C-0 (2,4 < 2,502 us)
1,002567         (đang phát)                   Reception started: not attempting C-0 (đang phát)
                                               (782,631 pW cộng vào NHIỄU cho A-0!)
3,450335         (ACK timeout -> retry)        Reception ended: UNSUCCESSFULLY A-0  (đang kết thúc)
                                               (minSnir = 0,00510 = -22,92 dB << 4 dB)
3,450567                                       Reception ended: IGNORING C-0!       (ACK timeout -> cũng phải retry!)
                                               (INET KHÔNG bắt lại tín hiệu mạnh C!)
```

## 7. Hướng dẫn chạy mô phỏng

- **Trong cửa sổ OMNeT++ (`mingwenv`) tại `CSMA_CA_Education`:**
  - Chạy Qtenv từng lượt (`-r 0` là `0,1 µs`, `-r 1` là `2,4 µs`):
    ```sh
    ./run.sh Qtenv Scenario10_NearFar -r 0
    ./run.sh Qtenv Scenario10_NearFar -r 1
    ```
  - Hoặc chạy `./run.sh` rồi chọn `Scenario10_NearFar` và chọn `nearFarOffset=0.1us` hoặc `2.4us` trong hộp thoại.
  - Chạy cả hai lượt bằng Cmdenv:
    ```sh
    ./run.sh Cmdenv Scenario10_NearFar
    ```
- **Từ Git Bash:**
  ```sh
  ../tools/opp.sh /d/MMT/CSMA_CA_Education 'sh run.sh Qtenv Scenario10_NearFar -r 0'
  ../tools/opp.sh /d/MMT/CSMA_CA_Education 'sh run.sh Qtenv Scenario10_NearFar -r 1'
  ```
- **Xem Sequence Chart & vector SNIR:** Mở `results/Scenario10_NearFar/*.elog` và file `.vec` (vector `B.wlan[0].radio.minSnir:vector`) trong OMNeT++ IDE để đối chiếu giá trị SINR giữa hai lượt.

## 8. Các sự kiện cần quan sát trong Qtenv

- **Vùng vô tuyến:**
  - *(Để gọn, mặc định không vẽ vòng tròn ở kịch bản này; muốn xem thì thêm `--*.visualizer.mediumVisualizer.displayCommunicationRanges=true` khi chạy.)* Vòng tròn xanh quanh A, B, C (`displayCommunicationRanges = true`, **vùng giải mã** $\approx 790\text{ m}$): thấy rõ B và C nằm rất sát nhau (`50 m`), còn A ở gần rìa vòng xanh của B (`700 m < 790 m`) và vẫn nằm trong vòng xanh của C (`750 m < 790 m`).
  - **Vùng cảm nhận sóng mang** ($\approx 1115\text{ m}$, `-88 dBm`) **không được vẽ** trong Qtenv (`displayInterferenceRanges = false` vì vùng nhiễu INET ~14 km đã tắt).
- **Trạng thái và màu sắc trên các nút (`MacStateVisualizer`, nhãn ngắn, đối chiếu tên đầy đủ ở README mục 8):**
  - **Ở lượt `0,1 µs` (`-r 0`):**
    - Tại mỗi chu kỳ `20 ms` (`1 ms`, `21 ms`, `41 ms`...), cả A và C đều chuyển `TRANSMITTING` (xanh dương — `dodgerblue`) gần như đồng thời.
    - B chuyển `RECEIVING` (xanh lá — `limegreen`) và **không hiện màu đỏ `COLLISION/RX ERROR`** khi kết thúc khung của C; mũi tên `dataLinkVisualizer` hiện ngay từ **C → B**, C nhận ACK và về `IDLE` (xám — `gray`) với `cw=31`.
    - Ngược lại, A chuyển `WAIT ACK` (tím — `mediumpurple`), hết timeout, chuyển **`RETRANSMISSION`** (hồng đỏ — `lightcoral`) với **`cw=63`**, rồi mới truyền lại thành công cho B.
  - **Ở lượt `2,4 µs` (`-r 1`, đối chứng):**
    - Cả A và C cũng phát gần như cùng lúc, nhưng lúc `t ≈ 3,450 ms` B nhấp nháy màu đỏ **`COLLISION/RX ERROR`** (`red`).
    - **Cả A lẫn C** đều phải chuyển `RETRANSMISSION` (hồng đỏ) với **`cw=63`**, sau đó mới lần lượt truyền lại thành công.

<!-- fig:run -->
### Ảnh mô phỏng và diễn biến

![S10_NearFar](img/S10_NearFar.jpg)

*Lượt offset = 2,4 µs, t = 2,5 ms: A (xa) và C (gần B) cùng phát; B đã khóa vào tín hiệu yếu của A tới trước.*

**Mô phỏng chạy lần lượt:**

1. Lượt 0,1 µs: C (cách B 50 m) bắt đầu gần như cùng lúc với A, tín hiệu C tới B trước → B **RX** khóa vào C.
2. Lượt 0,1 µs: C thành công (SNIR +22,9 dB), mũi tên C → B; A hết giờ ACK → **RETRY** rồi phát lại thành công.
3. Lượt 2,4 µs: tín hiệu yếu của A tới B trước → B khóa vào A; C phát sau 2,4 µs (ảnh trên).
4. Lượt 2,4 µs: tín hiệu C mạnh cộng vào nhiễu → A hỏng (SNIR −22,9 dB); C bị bỏ qua vì INET không bắt lại tín hiệu mạnh tới sau.
5. Lượt 2,4 µs: cả A và C đều **RETRY**, không có mũi tên ở lượt đầu.
<!-- /fig -->

## 9. Kết quả dự kiến và kết quả kiểm thử thực tế

### Kết quả dự kiến

- Ở `offset = 0,1 µs`: sóng của C (cách 50 m) đến B trước sóng của A (cách 700 m); nhờ chênh lệch công suất `+22,92 dB`, B giải mã thành công ngay lần phát đầu của C (`100%`), còn A bị bỏ qua và phải truyền lại (`0%` lần đầu).
- Ở `offset = 2,4 µs`: sóng yếu của A đến B trước chỉ ~`0,23 µs`; vì INET không có late capture, B bị kẹt vào tín hiệu yếu A (thất bại do nhiễu mạnh của C) và bỏ qua luôn C, khiến cả hai đều `0%` ở lần phát đầu.
- Nhờ chu kỳ `20 ms` đủ rộng và cơ chế truyền lại MAC, tổng số gói UDP đến B cuối mô phỏng vẫn đạt `40/40` ở cả hai lượt — do đó phải đánh giá bằng **tỷ lệ thành công lần phát đầu** và **vector `minSnir`**, không chỉ nhìn tỷ lệ giao gói UDP cuối cùng.

### Kết quả kiểm thử thực tế

Số liệu từ `analysis/verify_g3_reliab.md` và xác nhận chạy lại (`seed-set = 0`, `sim-time-limit = 420 ms`, 20 gói/nguồn):

**1. Công suất thu và SINR đo từ vector `B.wlan[0].radio.minSnir:vector` ở lần chồng lấn đầu:**

| Lượt (`nearFarOffset`) | Khung B đang đồng bộ | Thời điểm kết thúc (s) | `minSnir` tuyến tính | `minSnir` (dB) | Kết quả tại B |
|---|---|---:|---:|---:|---|
| `0,1 µs` | `NearFar-C-0` (mạnh đến trước, `782,631 pW`) | `0,003448266782` | **`195,5103691`** | **`+22,91170 dB`** | **Thành công** (`>> 4 dB`); `A-0` bị `ignoring` |
| `2,4 µs` | `NearFar-A-0` (yếu đến trước, `3,99302 pW`) | `0,003450334949` | **`0,005101976`** | **`-22,92262 dB`** | **Thất bại** (`<< 4 dB`); `C-0` đến sau bị `ignoring` |

*(Ngưỡng giải mã `4 dB` tương ứng `2,511886` tuyến tính. Khung bị `ignoring` không sinh mẫu vector giải mã riêng nên không báo SINR của khung A như thể là SINR của khung C.)*

**2. Thống kê toàn bộ 20 gói mỗi nguồn (tổng 40 gói UDP, đối chiếu `.sca` và log `B.app[0]`):**

| Lượt (`nearFarOffset`) | Nút | UDP nhận / gửi | Thành công ngay lần phát đầu | DATA B giải mã / tổng số lần phát DATA |
|---|---|---:|---:|---:|
| `0,1 µs` | **A** (xa, `700 m`) | `20/20` (`100%`) | **`0/20` (`0%`)** | `20/40` (`50%`) |
| `0,1 µs` | **C** (gần, `50 m`) | `20/20` (`100%`) | **`20/20` (`100%`)** | **`20/20` (`100%`)** |
| `2,4 µs` | **A** (xa, `700 m`) | `20/20` (`100%`) | **`0/20` (`0%`)** | `20/40` (`50%`) |
| `2,4 µs` | **C** (gần, `50 m`) | `20/20` (`100%`) | **`0/20` (`0%`)** | `20/40` (`50%`) |

## 10. Giải thích hiện tượng

- **Bản chất vật lý của hiệu ứng gần–xa:** Theo suy hao không gian tự do ($P_r \propto 1/d^2$), tỷ số khoảng cách $d(A,B)/d(C,B) = 700/50 = 14$ tạo ra tỷ số công suất $14^2 = 196 \approx 22,92\text{ dB}$ (`782,631 pW` so với `3,99302 pW`). Do đó, khi C đến trước (`offset = 0,1 µs`), tín hiệu A dù phát đồng thời chỉ đóng góp mức nhiễu cực nhỏ so với tín hiệu C, giữ `minSnir = +22,91 dB` (vượt xa ngưỡng `4 dB`) nên B vẫn giải mã trơn tru toàn bộ `20/20` lần phát đầu của C — gây ra bất công bằng tự nhiên khi trạm gần chiếm ưu thế tuyệt đối trong các cuộc chồng lấn, còn trạm xa liên tục phải backoff và truyền lại.
- **Giới hạn rất quan trọng của INET 4.7.0 (không có Capture muộn — No Late Capture):**
  - Nhiều bộ thu Wi-Fi hiện đại ngoài đời có thể chuyển khóa (re-lock / capture) sang tín hiệu mạnh hơn đến muộn hơn nếu tín hiệu mạnh đến trong phần preamble hoặc đủ mạnh.
  - Tuy nhiên, kiểm tra trực tiếp mã nguồn INET 4.7.0 xác nhận: `ReceiverBase.cc::computeIsReceptionAttempted()` (từ dòng 45) luôn giữ nguyên phiên thu đang diễn ra, còn `Radio.cc::captureReception()` (dòng 514) vẫn đang ở trạng thái TODO và ném ngoại lệ `Not yet implemented`.
  - Vì vậy, lượt `0,1 µs` là **giải mã tín hiệu mạnh đến trước khi có nhiễu yếu**, còn lượt đối chứng `2,4 µs` (khi sóng A đến B ở `1,002335 ms`, sớm hơn sóng C ở `1,002567 ms` đúng `0,232 µs`) chứng minh thực nghiệm rằng INET không bắt lại tín hiệu mạnh đến sau.
- **Tại sao dùng `0,1 µs` thay vì `0 µs`?** Trong `Scenario10_NearFar`, cấu hình giữ mặc định `sameTransmissionStartTimeCheck = "error"` của `RadioMedium.cc:491`, vốn từ chối hai lần phát trùng chính xác cùng thời điểm mô phỏng; độ lệch `0,1 µs` vẫn nhỏ hơn rất nhiều so với trễ lan truyền $\tau(A,C) = 2,501731\text{ }\mu\text{s}$ nên không làm thay đổi bản chất phát trước khi cảm nhận.

## 11. Câu hỏi dành cho sinh viên

1. Dựa vào công thức suy hao không gian tự do ($P_r \propto 1/d^2$), hãy tự tính tỷ số công suất (tuyến tính và dB) giữa tín hiệu C (`50 m`) và tín hiệu A (`700 m`) tại B, rồi đối chiếu với số liệu thực đo (`782,631 pW` và `3,99302 pW`).
2. Tại sao ở cả hai lượt (`0,1 µs` và `2,4 µs`), C đều bắt đầu phát khung DATA mà không hoãn dù khoảng cách $d(A,C) = 750\text{ m}$ nằm hoàn toàn bên trong vùng cảm nhận sóng mang (`~1115 m`) của A?
3. So sánh bảng thống kê giữa `offset = 0,1 µs` và `offset = 2,4 µs`. Tại sao cùng một cặp khoảng cách và cùng chênh lệch công suất `22,92 dB`, nhưng ở `2,4 µs` tỷ lệ thành công lần đầu của C tụt từ `100%` xuống `0%`?
4. Trong cả hai lượt chạy, `B.app[0]` đều nhận đủ `40/40` gói UDP (`100%`). Tại sao không thể dựa riêng vào tỷ lệ giao gói tầng UDP này để kết luận "không có va chạm" hay "A và C công bằng như nhau"?
5. Giả sử tải ứng dụng tăng lên rất cao (nhiều gói liên tiếp thay vì cách nhau `20 ms`), ở kịch bản `offset = 0,1 µs` hiện tượng gần–xa sẽ ảnh hưởng thế nào đến thông lượng và độ trễ của trạm ở xa A so với trạm ở gần C?

---
*Tài liệu do Antigravity soạn từ kết quả mô phỏng đã chạy; Claude kiểm tra.*
