# Scenario06_ExposedTerminal — Hiện tượng nút bị lộ (Exposed Terminal)

## 1. Tên kịch bản

- **Tên cấu hình trong `simulations/omnetpp.ini`:** `Scenario06_ExposedTerminal` (gồm hai lượt quét `${cs=on,off}`)
- **Tên tiếng Việt:** Nút bị lộ — C hoãn phát không cần thiết khi nghe thấy B đang gửi cho A, làm lãng phí khả năng tái sử dụng không gian
- **Mạng dùng chung:** `CSMA4Nodes` (`simulations/CSMA4Nodes.ned`, 4 nút `AdhocHost`: A, B, C, D)

## 2. Mục đích

- Minh họa **bài toán nút bị lộ (Exposed Terminal Problem)** — mặt trái của cơ chế cảm nhận sóng mang vật lý trong CSMA/CA: khi B đang truyền DATA cho A, nút C nằm trong vùng cảm nhận sóng mang của B (`800 m < ~1115 m`) nên tưởng kênh bận và phải **hoãn phát một cách không cần thiết**, dù nút đích của C là D ở phía ngược lại.
- Chứng minh bằng **thí nghiệm đối chứng (`cs=off`)** rằng về mặt vật lý (tỷ số tín hiệu trên nhiễu SINR), hai luồng `B → A` và `C → D` **hoàn toàn có thể phát đồng thời** mà cả A lẫn D đều giải mã thành công `100%` số gói.
- Định lượng sự sụt giảm thông lượng (goodput) và kéo dài thời gian hoàn tất do hiện tượng nút bị lộ gây ra.

## 3. Sơ đồ topology

Bốn nút thẳng hàng trên trục $y = 250\text{ m}$, $z = 0\text{ m}$ tạo thành hai cặp phát–nhận hướng ra hai phía ngược nhau (`B → A` và `C → D`):

```text
  x = 100 m      x = 300 m                         x = 1100 m     x = 1300 m
    [ A ] <------- [ B ]                             [ C ] -------> [ D ]
  (Nhận từ B)    (Phát 5 gói)                     (Nút bị lộ;     (Nhận từ C)
                                                   Phát 5 gói)

  |<--- 200 m --->|<------------ 800 m ------------>|<--- 200 m --->|
  |<-------------------- 1000 m ------------------->|
                  |<-------------------- 1000 m ------------------->|

  Phân tích công suất thực tế (20 mW, free-space 2,412 GHz):
  - B -> A và C -> D (200 m):  Pr = 48,9144 pW  (tín hiệu mong muốn rất mạnh)
  - B <-> C          (800 m):  Pr =  3,05715 pW = -85,147 dBm
      * Lớn hơn energyDetection (-88 dBm) => với cs=on, C cảm nhận kênh BẬN và phải hoãn!
      * Nhỏ hơn sensitivity (-85 dBm)     => C không giải mã được khung/NAV của B.
  - B -> D và C -> A (1000 m): Pr =  1,95658 pW (nhiễu từ nguồn đối diện rất yếu)
  - SINR tại A và D khi B và C phát đồng thời:
      10 * log10(48,9144 / (1,95658 + 0,01)) ≈ 13,957 dB  >>  4 dB (ngưỡng giải mã)
```

## 4. Vị trí và vai trò của 4 nút

Tọa độ lấy từ `[Config Scenario06_ExposedTerminal]` trong `simulations/omnetpp.ini`:

| Nút | Tọa độ `(x, y, z)` (m) | Ứng dụng cấu hình | Vai trò trong kịch bản |
|---|---|---|---|
| **A** | `(100, 250, 0)` | `UdpSink` (`app[0]`, cổng 5000) | Nút nhận của luồng `B → A` (cách B 200 m, cách C 1000 m). |
| **B** | `(300, 250, 0)` | `UdpSink` (`app[0]`) + `UdpBasicApp` (`app[1]`, đích `A:5000`, `startTime = 1 ms`, `sendInterval = 1 ms`, `stopTime = 5,1 ms`) | Nút phát 1; sinh 5 gói UDP 500 B gửi về phía A; `energyDetection` luôn giữ nguyên `-88 dBm`. |
| **C** | `(1100, 250, 0)` | `UdpSink` (`app[0]`) + `UdpBasicApp` (`app[1]`, đích `D:5000`, `startTime = 1,8 ms`, `sendInterval = 1 ms`, `stopTime = 5,9 ms`) | **Nút bị lộ (Exposed Terminal)**; sinh 5 gói UDP 500 B gửi về phía D; `energyDetection` đổi giữa `-88 dBm` (`cs=on`) và `-60 dBm` (`cs=off`, đối chứng). |
| **D** | `(1300, 250, 0)` | `UdpSink` (`app[0]`, cổng 5000) | Nút nhận của luồng `C → D` (cách C 200 m, cách B 1000 m). |

## 5. Tham số cấu hình

Trích từ `[General]` và `[Config Scenario06_ExposedTerminal]` trong `simulations/omnetpp.ini`:

| Nhóm | Tham số | Giá trị | Ghi chú |
|---|---|---|---|
| Mô phỏng | `sim-time-limit` | `50 ms` | Đủ để giao xong toàn bộ 10 gói ở cả hai lượt |
| Mô phỏng | `seed-set` | `0` | Giống nhau giữa `cs=on` và `cs=off` |
| Mô phỏng | `**.cmdenv-log-level` | `detail` | Ghi chi tiết thời điểm phát/nhận và công suất |
| Biến quét | `*.C.wlan[0].radio.receiver.energyDetection` | `${cs=on,off}` → `on`: `-88 dBm`; `off`: `-60 dBm` | **Chỉ đổi ED của C**; `sensitivity = -85 dBm`, `ED(B) = -88 dBm` và mô hình nhiễu giữ nguyên. `cs=off` chỉ là đối chứng |
| Lớp vật lý | Radio / PathLoss / Propagation | `Ieee80211ScalarRadio`, `FreeSpacePathLoss`, `ConstantSpeedPropagation` | 2,412 GHz, `20 mW`, nhiễu nền `-110 dBm` (`0,01 pW`), `snirThreshold = 4 dB` |
| Lớp MAC | Chuẩn & tốc độ | IEEE 802.11b DSSS; DATA `2 Mbps`, ACK `1 Mbps` | `slot = 20 µs`, `SIFS = 10 µs`, `DIFS = 50 µs` |
| Lớp MAC | `cwMin` / `cwMax` / `rtsThreshold` | `31` / `1023` / `3000 B` | Tắt RTS/CTS; `backoffOptimization = false` |
| Ứng dụng | Luồng B → A | `startTime = 1 ms`, `sendInterval = 1 ms`, `stopTime = 5,1 ms`, `500 B` | Sinh `5` gói (tại `1, 2, 3, 4, 5 ms`) |
| Ứng dụng | Luồng C → D | `startTime = 1,8 ms`, `sendInterval = 1 ms`, `stopTime = 5,9 ms`, `500 B` | Sinh `5` gói (tại `1,8; 2,8; 3,8; 4,8; 5,8 ms`) |

## 6. Trình tự hoạt động của giao thức

<!-- fig:theory -->
![Giản đồ lý thuyết S06](img/S06_theory.png)

*Giản đồ lý thuyết (vẽ mới bằng TikZ, `analysis/theory_figs.py`): trình tự theo kết quả mô phỏng, trục thời gian không theo tỉ lệ.*
<!-- /fig -->


So sánh lượt chuẩn (`cs=on`) và lượt đối chứng (`cs=off`) ở cặp gói đầu tiên:

```text
--- Lượt cs=on (DCF chuẩn: ED của C = -88 dBm) ---
Thời gian (ms)   A (100 m)              B (300 m)                 C (1100 m)                    D (1300 m)
--------------   ---------              ---------                 ----------                    ----------
1,350            Thu DATA 0 của B       Phát DATA 0 (2,448 ms)
1,353                                                             Nhận 3,057 pW (-85,147 dBm)
                                                                  > -88 dBm -> Radio IDLE->BUSY
1,800                                                             Sinh gói 0 (cw=31, slots=0)
                                                                  -> BỊ HOÃN (DEFER) do thấy B!
3,798            Nhận xong DATA 0       Xong DATA 0 -> chờ ACK
                 -> SIFS -> gửi ACK
4,166                                                             Sau khi B xong mới phát DATA 0 Thu DATA 0 của C
... -> B và C phát LUÂN PHIÊN (0 cặp chồng lấn), gói thứ 10 tới đích lúc 30,640 ms.

--- Lượt cs=off (ĐỐI CHỨNG: chỉ nâng ED của C = -60 dBm; giữ nguyên sensitivity & nhiễu) ---
Thời gian (ms)   A (100 m)              B (300 m)                 C (1100 m)                    D (1300 m)
--------------   ---------              ---------                 ----------                    ----------
1,350            Thu DATA 0 của B       Phát DATA 0 (2,448 ms)    (-85,147 dBm < -60 dBm -> RỖI)
1,850            (vẫn thu tốt, SINR     (đang phát DATA 0)        PHÁT ĐỒNG THỜI DATA 0         Thu DATA 0 của C
                  ≈ 13,957 dB > 4 dB)                             (chồng lấn trực tiếp với B)   (SINR ≈ 13,957 dB)
3,799            Nhận thành công DATA 0                           (đang phát DATA 0)
4,299                                                             Xong DATA 0 -> chờ ACK        Nhận thành công DATA 0
... -> 4 cặp DATA chồng lấn thành công (0 lỗi), gói thứ 10 tới đích lúc 19,968 ms!
```

## 7. Hướng dẫn chạy mô phỏng

- **Trong cửa sổ OMNeT++ (`mingwenv`) tại `CSMA_CA_Education`:**
  - Chạy Qtenv chọn lượt `cs=on` (run 0 — hành vi DCF chuẩn) hoặc `cs=off` (run 1 — đối chứng):
    ```sh
    ./run.sh Qtenv Scenario06_ExposedTerminal -r 0
    ./run.sh Qtenv Scenario06_ExposedTerminal -r 1
    ```
  - Hoặc chạy `./run.sh` rồi chọn `Scenario06_ExposedTerminal` và run `cs=on` / `cs=off` trong hộp thoại.
  - Chạy nhanh cả hai lượt bằng Cmdenv:
    ```sh
    ./run.sh Cmdenv Scenario06_ExposedTerminal
    ```
- **Từ Git Bash:**
  ```sh
  ../tools/opp.sh /d/MMT/CSMA_CA_Education 'sh run.sh Qtenv Scenario06_ExposedTerminal -r 0'
  ../tools/opp.sh /d/MMT/CSMA_CA_Education 'sh run.sh Qtenv Scenario06_ExposedTerminal -r 1'
  ```
- **Xem Sequence Chart:** Mở `results/Scenario06_ExposedTerminal/*.elog` trong OMNeT++ IDE để so sánh trục thời gian phát tuần tự (`cs=on`) với phát song song (`cs=off`).

## 8. Các sự kiện cần quan sát trong Qtenv

- **Vùng vô tuyến (điểm cần đặc biệt chú ý):**
  - Vòng tròn xanh hiển thị quanh B là **vùng giải mã** ($\approx 790\text{ m}$, `-85 dBm`): do $d(B,C) = 800\text{ m} > 790\text{ m}$, vòng tròn xanh của B dừng ngay sát bên trái C (không bao trùm C), cho thấy C **không giải mã được** khung của B.
  - **Vùng cảm nhận sóng mang** ($\approx 1115\text{ m}$, `-88 dBm`) **không được vẽ** trong Qtenv (`displayInterferenceRanges = false` vì vùng nhiễu INET ~14 km đã tắt). Sinh viên cần lưu ý rằng khoảng cách `800 m < 1115 m` nên trong lượt `cs=on`, C vẫn nằm sâu trong vùng cảm nhận của B dù ở ngoài vòng tròn xanh!
- **Trạng thái và màu sắc trên các nút (`MacStateVisualizer`, nhãn ngắn, đối chiếu tên đầy đủ ở README mục 8):**
  - **Ở lượt `cs=on` (`-r 0`):**
    - Khi B chuyển sang `TRANSMITTING` (xanh dương — `dodgerblue`) lúc `t = 1,350 ms`, A chuyển sang `RECEIVING` (xanh lá — `limegreen`), còn C không giải mã nhưng cảm nhận năng lượng vượt `-88 dBm` nên chuyển sang **`CHANNEL BUSY/DEFER`** (cam — `orange`).
    - Lúc `t = 1,800 ms` C có gói nhưng vẫn bị kẹt ở màu cam (không chuyển sang xanh dương). B và C lần lượt thay phiên nhau hiện màu xanh dương; **không bao giờ** thấy cả B và C cùng màu xanh dương. Toàn bộ 10 gói chỉ xong ở khoảng `t ≈ 30,6 ms`.
  - **Ở lượt `cs=off` (`-r 1`, đối chứng):**
    - Lúc `t = 1,850 ms`, trong khi B vẫn đang `TRANSMITTING` (xanh dương) và A đang `RECEIVING` (xanh lá), C **cùng chuyển sang `TRANSMITTING` (xanh dương)** và D chuyển sang `RECEIVING` (xanh lá).
    - Tuy hai vòng sóng phủ chồng nhau trên màn hình, cả A lẫn D **không hiện màu đỏ `COLLISION/RX ERROR`** và mũi tên `dataLinkVisualizer` báo nhận gói thành công đều đặn ở cả hai đầu, kết thúc toàn bộ 10 gói sớm hơn hẳn ở khoảng `t ≈ 20,0 ms`.

<!-- fig:run -->
### Ảnh mô phỏng và diễn biến

![S06_Exposed_csOn](img/S06_Exposed_csOn.jpg)

*cs=on: B phát cho A; C (và D) nghe B nên BUSY — C bị lộ, phải hoãn dù phát cho D không gây hại.*

![S06_Exposed_csOff](img/S06_Exposed_csOff.jpg)

*cs=off (đối chứng): C bỏ qua B và phát cho D cùng lúc; A và D vẫn thu tốt.*

**Mô phỏng chạy lần lượt:**

1. cs=on, t = 1,35 ms: B **TX** → A **RX**; tín hiệu B tới C là −85,1 dBm, trên ngưỡng −88 dBm → C **BUSY**.
2. cs=on, t = 1,80 ms: gói của C đến nhưng C vẫn **BUSY**; chỉ phát (**TX** → D **RX**) sau khi B xong DATA + ACK.
3. cs=on: B và C phát luân phiên, gói thứ 10 tới đích lúc 30,6 ms.
4. cs=off, t = 1,85 ms: C **TX** ngay trong lúc B đang phát; A và D đều **RX** và có mũi tên B → A, C → D (SNIR ≈ 14 dB > 4 dB).
5. cs=off: hai luồng chạy song song, gói thứ 10 tới đích lúc 20,0 ms.
<!-- /fig -->

## 9. Kết quả dự kiến và kết quả kiểm thử thực tế

### Kết quả dự kiến

- Với `cs=on` (DCF chuẩn): C cảm nhận sóng của B ở khoảng cách 800 m nên phải hoãn phát; B và C truyền luân phiên hoàn toàn, không chồng lấn nhưng thời gian hoàn tất bị kéo dài.
- Với `cs=off` (đối chứng): C được phép phát song song khi B đang truyền cho A; nhờ khoảng cách tới đích ngắn (200 m) và tới nguồn nhiễu xa (1000 m), SINR tại A và D vượt xa 4 dB nên cả hai đầu vẫn nhận đủ `10/10` gói mà không có lỗi, rút ngắn mạnh thời gian hoàn tất.

### Kết quả kiểm thử thực tế

Số liệu từ `analysis/verify_g2_classic.md` và xác nhận chạy lại (`seed-set = 0`, 5 gói `B → A` và 5 gói `C → D`, cửa sổ `50 ms`):

| Chỉ số | `cs=on` (DCF chuẩn, `ED(C) = -88 dBm`) | `cs=off` (Đối chứng, `ED(C) = -60 dBm`) |
|---|---:|---:|
| Số gói nhận thành công tại A / tại D | `5/5` / `5/5` (`10/10`) | `5/5` / `5/5` (`10/10`) |
| Số cặp DATA B/C phát chồng lấn | **`0`** (phát luân phiên) | **`4`** (phát đồng thời) |
| Số DATA thất bại / số lần truyền lại | `0` / `0` | `0` / `0` |
| Thời điểm C bắt đầu phát gói đầu tiên | `4,166002769 ms` | `1,850000000 ms` |
| Thời điểm gói ứng dụng cuối tới đích | **`30,640024 ms`** (≈ `30,6 ms`) | **`19,968007 ms`** (≈ `20,0 ms`) |
| Thời gian từ lúc sinh gói đầu (`1 ms`) tới giao đủ 10 gói | `29,640024 ms` | `18,968007 ms` (**sớm hơn 36,01%**) |
| Goodput hữu hạn ($10 \times 500 \times 8$ bit / thời gian trên) | **`1,349527 Mbit/s`** | **`2,108814 Mbit/s`** |

Trích đoạn log thực tế (từ `analysis/verify_g2_classic.md`):

```text
# Lượt cs=on:
t=0.001350000000 B.wlan[0].radio Transmission started: UdpBasicAppData-0 (2.448 ms 570 B) [0.00135, 0.003798]
t=0.001352668513 C.wlan[0].radio Reception started: not attempting ... power = 3.05715 pW
t=0.001352668513 C.wlan[0].radio Changing radio reception state from IDLE to BUSY.
t=0.001800000000 C.wlan[0].mac   Starting contention: cw = 31, slots = 0, ...
t=0.004166002769 C.wlan[0].radio Transmission started: UdpBasicAppData-0 (2.448 ms 570 B) [0.004166, 0.006614]

# Lượt cs=off (đối chứng):
t=0.001350000000 B.wlan[0].radio Transmission started: UdpBasicAppData-0 (2.448 ms 570 B) [0.00135, 0.003798]
t=0.001850000000 C.wlan[0].radio Transmission started: UdpBasicAppData-0 (2.448 ms 570 B) [0.00185, 0.004298]
t=0.003798667128 A.wlan[0].radio Reception ended: successfully ... power = 48.9144 pW
t=0.004298667128 D.wlan[0].radio Reception ended: successfully ... power = 48.9144 pW
```

## 10. Giải thích hiện tượng

- **Cảm nhận tại máy phát thay vì tại máy thu:** Bản chất của nút bị lộ bắt nguồn từ việc CSMA/CA thực hiện cảm nhận sóng mang tại **nút phát (C)** chứ không biết tình trạng nhiễu tại **nút nhận (A và D)**. Tại C, tín hiệu từ B có công suất `3,05715 pW` (`-85,147 dBm > -88 dBm`) làm C coi kênh bận, mặc dù nhiễu của C gây ra tại A (cách 1000 m) và của B gây ra tại D (cách 1000 m) chỉ là `1,95658 pW`, nhỏ hơn tín hiệu mong muốn (`48,9144 pW`) tới 25 lần (`SINR ≈ 13,957 dB >> 4 dB`).
- **Tác hại của nút bị lộ khác với nút ẩn:** Nút ẩn (`Scenario05`) gây **va chạm và mất/truyền lại khung**; ngược lại, nút bị lộ (`Scenario06`, `cs=on`) **không gây va chạm** (`0` lỗi, `10/10` gói tới đích) nhưng **lãng phí băng thông không gian** — thời gian giao 10 gói bị kéo dài từ `18,97 ms` lên `29,64 ms` và goodput giảm từ `2,11 Mbit/s` xuống `1,35 Mbit/s`.
- **Giới hạn thí nghiệm cần hiểu rõ:**
  - **`cs=off` chỉ là thí nghiệm đối chứng (counterfactual):** Việc nâng `energyDetection` của riêng C lên `-60 dBm` **không phải hành vi DCF chuẩn** của IEEE 802.11 và không phải giải pháp tổng quát (tắt cảm nhận sóng mang sẽ làm bùng phát va chạm ở các topology khác). Mục đích duy nhất là chứng minh bằng mô phỏng vật lý rằng truyền song song `B → A` và `C → D` thực sự đạt `SINR > 4 dB` và không làm hỏng khung.
  - Trong `cs=off`, `energyDetection` của B vẫn giữ nguyên `-88 dBm` nên ở các gói sau B vẫn có thể hoãn khi C đang phát; đó là lý do chỉ có `4` cặp DATA chồng lấn chứ không khẳng định mọi gói đều chồng lấn tuyệt đối.
  - Goodput được tính trên khoảng thời gian thực từ `1 ms` đến lúc giao xong gói thứ 10 (`29,64 ms` và `18,97 ms`); nếu chia cố định cho `sim-time-limit = 50 ms`, cả hai lượt đều nhận đủ 10 gói nên sẽ cho cùng một con số `0,8 Mbit/s`, che khuất sự chênh lệch tốc độ truyền thực tế.

## 11. Câu hỏi dành cho sinh viên

1. So sánh hậu quả của **nút ẩn (`Scenario05`)** và **nút bị lộ (`Scenario06`, `cs=on`)** về hai khía cạnh: số lần va chạm/truyền lại và hiệu suất sử dụng kênh (thông lượng / thời gian hoàn tất).
2. Dựa trên các mức công suất đo được (`48,9144 pW` ở 200 m, `1,95658 pW` ở 1000 m, nhiễu nền `0,01 pW`), hãy tự kiểm tra lại phép tính SINR tại A khi B và C phát đồng thời và so sánh với ngưỡng giải mã `snirThreshold = 4 dB`.
3. Tại sao trong `Scenario06_ExposedTerminal` (`cs=on`), C không giải mã được khung DATA của B (và không đặt NAV từ khung B), nhưng vẫn bị buộc phải hoãn phát từ `t = 1,800 ms` đến `t = 4,166 ms`?
4. Trong thí nghiệm đối chứng `cs=off`, tại sao chỉ có `4` cặp DATA chồng lấn giữa B và C (mỗi bên có 5 gói), và tại sao ta không thể áp dụng cách nâng `energyDetection = -60 dBm` làm cấu hình mặc định trong mạng Wi-Fi thực tế?
5. Nếu bật RTS/CTS (`rtsThreshold = 0 B`) trong topology nút bị lộ này (khoảng cách B–C = `800 m`), cơ chế RTS/CTS chuẩn của IEEE 802.11 có giải quyết được bài toán nút bị lộ không? Giải thích.
6. Vì sao khi đánh giá hiệu năng giữa `cs=on` và `cs=off`, báo cáo tính goodput dựa trên thời điểm giao đủ 10 gói (`29,64 ms` và `18,97 ms`) thay vì chia cho toàn bộ `sim-time-limit = 50 ms`?

---
*Tài liệu do Antigravity soạn từ kết quả mô phỏng đã chạy; Claude kiểm tra.*
