# Scenario12_Saturation — Bão hòa mạng, Thông lượng, Độ trễ, PDR và Độ công bằng

## 1. Tên kịch bản

- **Tên cấu hình trong `simulations/omnetpp.ini`:** `Scenario12_Saturation` (ma trận thực nghiệm 36 lượt: `${senders=1,2,3}` × `${load="low","medium","high","saturated"}` × `repeat = 3`)
- **Tên tiếng Việt:** Khảo sát bão hòa mạng — đánh giá thông lượng (goodput), độ trễ, PDR, chỉ báo va chạm và độ công bằng Jain theo số nút phát và tải cung cấp
- **Mạng dùng chung:** `CSMA4Nodes` (`simulations/CSMA4Nodes.ned`, 4 nút `AdhocHost`: A, B, C, D)

## 2. Mục đích

- Đánh giá định lượng hiệu năng của IEEE 802.11b DCF khi tăng dần **tải cung cấp (offered load)** từ tải nhẹ (`0,1 Mbit/s`/nguồn) đến bão hòa (`8,0 Mbit/s`/nguồn) và tăng **số trạm phát cạnh tranh ($N = 1, 2, 3$)** cùng truyền về nút đích chung B trong một miền xung đột hoàn toàn nghe thấy nhau (không có nút ẩn).
- Quan sát và giải thích bốn đặc trưng kinh điển của CSMA/CA dưới tải cao:
  1. **Trần thông lượng bão hòa (Throughput saturation plateau)** thấp hơn nhiều tốc độ bit danh định `2 Mbit/s` do phụ trội PHY/MAC (`DIFS`, backoff, header, `SIFS`, `ACK`).
  2. **Độ trễ đầu–cuối tăng vọt và PDR giảm mạnh** khi vượt quá năng lực kênh (do tích tụ và tràn hàng đợi `PendingQueue` 100 gói).
  3. **Chỉ báo va chạm và số lần truyền lại tăng theo số nút phát $N$** (cạnh tranh khe backoff).
  4. **Độ công bằng Jain (Jain's Fairness Index)** duy trì rất gần `1,0` khi các nút đối xứng về khoảng cách và cấu hình DCF.
- Tổng hợp hệ thống **6 biểu đồ** của toàn bộ bộ thí nghiệm (`saturation_01..05` từ `Scenario12_Saturation` và `hidden_rts.pdf` so sánh `Scenario05` vs `Scenario07`).

## 3. Sơ đồ topology

Khác với các kịch bản đặt thẳng hàng trước đó, 4 nút được bố trí dạng hình chữ T đối xứng quanh nút nhận trung tâm B sao cho **cả 3 nguồn A, C, D cách đều B đúng `150 m`** và khoảng cách lớn nhất $d(C,D) = 300\text{ m}$ (nhỏ hơn nhiều vùng giải mã `~790 m` và vùng cảm nhận `~1115 m` → mọi nút nghe nhau hoàn toàn):

```text
                       (500, 100) m
                           [ A ]  (Luôn phát: N >= 1)
                             |
                           150 m
                             |
                             v
  (350, 250) m         (500, 250) m         (650, 250) m
     [ C ] --- 150 m --->  [ B ]  <--- 150 m --- [ D ]
  (Phát khi N >= 2)     (Đích nhận          (Phát khi N = 3)
                         UdpSink)

  Khoảng cách giữa các nút:
  - A-B = C-B = D-B = 150 m      (tín hiệu đối xứng hoàn toàn tại B)
  - A-C = A-D       ≈ 212,13 m   (nghe nhau hoàn toàn)
  - C-D             = 300 m      (khoảng cách lớn nhất << 790 m vùng giải mã)
  => Không có nút ẩn, không có hiệu ứng gần-xa; chỉ cô lập cạnh tranh DCF và bão hòa tải.
```

## 4. Vị trí và vai trò của 4 nút

Tọa độ lấy từ `[Config Scenario12_Saturation]` trong `simulations/omnetpp.ini`:

| Nút | Tọa độ `(x, y, z)` (m) | Ứng dụng cấu hình | Vai trò trong kịch bản |
|---|---|---|---|
| **A** | `(500, 100, 0)` | `UdpSink` (`app[0]`) + `UdpBasicApp` (`app[1]`, `packetName = "SourceA"`, `startTime = 1 ms`) | Nguồn phát 1; luôn hoạt động ở cả `senders = 1, 2, 3`. |
| **B** | `(500, 250, 0)` | `UdpSink` (`app[0]`, cổng 5000; bật recorder `demuxApp` tách theo tên nguồn) | Nút nhận đích chung ở trung tâm; đo goodput tổng, goodput từng nguồn (`SourceA`, `SourceC`, `SourceD`), độ trễ và khung lỗi PHY→MAC. |
| **C** | `(350, 250, 0)` | `numApps = ${senders} >= 2 ? 2 : 1` (`packetName = "SourceC"`, `startTime = 2 ms`) | Nguồn phát 2; chỉ kích hoạt khi `senders = 2` hoặc `3` (nếu `senders = 1` không tạo `app[1]`). |
| **D** | `(650, 250, 0)` | `numApps = ${senders} >= 3 ? 2 : 1` (`packetName = "SourceD"`, `startTime = 3 ms`) | Nguồn phát 3; chỉ kích hoạt khi `senders = 3` (nếu `senders < 3` không tạo `app[1]`). |

## 5. Tham số cấu hình

Trích từ `[General]` và `[Config Scenario12_Saturation]` trong `simulations/omnetpp.ini`:

| Nhóm | Tham số | Giá trị | Ghi chú |
|---|---|---|---|
| Thời gian & Lặp | `sim-time-limit` / `warmup-period` | `5 s` / `0,5 s` | Cửa sổ thống kê hữu hạn $T = 4,5\text{ s}$ (`[0,5; 5) s`) |
| Thời gian & Lặp | `repeat` / `seed-set` | `3` / `${repetition}` (`0, 1, 2`) | Tổng cộng `3 × 4 × 3 = 36` lượt chạy |
| Ghi dữ liệu | `record-eventlog` / `vector` / `scalar` | `false` / `false` / `true` | Chạy batch nhanh (`cmdenv-express-mode = true`, `cmdenv-log-level = warn`); 0 `.elog` và 0 mẫu vector |
| Biến quét $N$ | `${senders=1,2,3}` | `1` (A), `2` (A, C), `3` (A, C, D) | Nút không hoạt động không có `app[1]` |
| Biến quét tải | `${load}` & `sendInterval` (`exponential`) | `low`: `40 ms` (`0,1 Mbit/s`); `medium`: `10 ms` (`0,4 Mbit/s`); `high`: `5 ms` (`0,8 Mbit/s`); `saturated`: `0,5 ms` (`8,0 Mbit/s`) | Tải danh định **mỗi nguồn** ($500 \times 8\text{ bit} / \text{interval}$); tải tổng = tải mỗi nguồn × $N$ |
| Lớp vật lý | Radio / PathLoss / Ngưỡng | `Ieee80211ScalarRadio`, `FreeSpacePathLoss`, `20 mW` | `sensitivity = -85 dBm`, `energyDetection = -88 dBm`, `snirThreshold = 4 dB` |
| Lớp vật lý | `sameTransmissionStartTimeCheck` | `"ignore"` | **Chỉ tắt kiểm tra trùng thời điểm bắt đầu của INET** để cho phép hai trạm DCF hợp lệ cùng hết backoff phát đồng thời; tính nhiễu, SNIR và mô hình lỗi giữ nguyên |
| Lớp MAC | Chuẩn, tốc độ, CW, RTS, hàng đợi | 802.11b (`2 Mbps` DATA, `1 Mbps` ACK), `cwMin = 31`, `cwMax = 1023`, `rtsThreshold = 3000 B`, `backoffOptimization = false` | Tắt RTS/CTS; `PendingQueue` mặc định hữu hạn `100` gói |
| Đo đạc tại B | `B.app[0].packetReceived` & `endToEndDelay` | `count`, `sum(packetBytes)`, `count(demuxApp)`, `sum(packetBytes(demuxApp))`, `stats` | Tách chính xác số gói/byte nhận thật tại `UdpSink` theo `SourceA/C/D`, không phân bổ xấp xỉ |

## 6. Trình tự hoạt động của giao thức

<!-- fig:theory -->
![Giản đồ lý thuyết S12](img/S12_theory.png)

*Giản đồ lý thuyết (vẽ mới bằng TikZ, `analysis/theory_figs.py`): trình tự theo kết quả mô phỏng, trục thời gian không theo tỉ lệ.*
<!-- /fig -->


Cơ chế diễn ra liên tục trong cửa sổ `[0,5; 5) s` (minh họa từ lượt log bằng chứng `run 33`: `N = 3`, `saturated`, `seed = 0` trong `analysis/verify_g4_satur.md`):

```text
1. Khi tải THẤP (low: 0,1 Mbit/s mỗi nguồn):
   - Gói sinh thưa (trung bình 40 ms >> ~3,1 ms mỗi chu kỳ truyền).
   - Hàng đợi gần như luôn rỗi -> hầu như không có hai trạm cùng tranh chấp khe backoff.
   - 0 retries, 0 khung lỗi tại B, độ trễ đầu-cuối chỉ ~3,0 - 3,3 ms, thông lượng tăng tuyến tính theo tải.

2. Khi tải CAO / BÃO HÒA (high / saturated) với N = 2 hoặc N = 3 (ví dụ run 33: N=3, saturated, seed=0):
   - Hàng đợi PendingQueue (100 gói) của A, C, D luôn đầy -> các gói mới sinh bị rớt do tràn hàng đợi!
   - Cả 3 nguồn liên tục chờ DIFS + rút backoff [0..CW] và đóng băng khi trạm khác phát.
   - Khi hai trạm rút trùng khe (ví dụ tại t = 0,500223 s: SourceA-46 và SourceD-50 cùng bắt đầu phát):
       * t = 0,502671 s: Tại B, SourceA-46 kết thúc "unsuccessfully", SourceD-50 bị "ignoring";
                         B.wlan[0].mac.rx ghi "Received an erroneous frame from PHY, dropping it."
       * A tăng CW: 31 -> 63 (SRC = 1), rút backoff mới và truyền lại.
       * t = 0,505524 s: B.app[0] nhận SourceC-60;
         t = 0,508437 s: B.app[0] nhận SourceD-50 (sau truyền lại);
         t = 0,511330 s: B.app[0] nhận SourceA-46 (sau truyền lại).
   - Nhờ cấu trúc đối xứng, sau 4,5 s cửa sổ đo của run 33: B nhận 1434 gói UDP (A=494, C=464, D=476)
     và 97 khung lỗi trên tổng 1531 khung PHY->MAC (6,3357%), Jain ≈ 0,998.
```

## 7. Hướng dẫn chạy mô phỏng

- **Chạy đầy đủ ma trận 36 lượt trong cửa sổ OMNeT++ (`mingwenv`) tại `CSMA_CA_Education/simulations`:**
  ```sh
  opp_runall -j8 -b1 opp_run -u Cmdenv -f omnetpp.ini -c Scenario12_Saturation
  ```
  (Hoặc chạy từ thư mục `CSMA_CA_Education`: `./run.sh Cmdenv Scenario12_Saturation`; lưu ý bản OMNeT++ này dùng `opp_runall -j8` để chạy song song nhiều lõi, `opp_run` đơn lẻ không có cờ `-j`.)
- **Xuất CSV và vẽ 5 biểu đồ bão hòa (từ thư mục `CSMA_CA_Education`):**
  ```sh
  python analysis/plot_saturation.py
  ```
  (Script tự gọi `opp_scavetool export -F CSV-R` để xuất scalar sang CSV, sinh 5 file pgfplots `.tex` và biên dịch thành 5 PDF trong `results/plots/`.)
- **Mở một lượt đơn trong Qtenv để quan sát trực quan (ví dụ run 33: `N = 3, saturated, seed = 0`):**
  - Trong `mingwenv`: `./run.sh Qtenv Scenario12_Saturation -r 33`
  - Từ Git Bash:
    ```sh
    ../tools/opp.sh /d/MMT/CSMA_CA_Education 'sh run.sh Qtenv Scenario12_Saturation -r 33'
    ```
- **Lưu ý Event Log:** `Scenario12_Saturation` đặt `record-eventlog = false` để 36 lượt `5 s` không tạo file `.elog` khổng lồ. Nếu cần xem Sequence Chart của một đoạn ngắn, chạy riêng 1 lượt với `--sim-time-limit=50ms --record-eventlog=true`.

## 8. Các sự kiện cần quan sát trong Qtenv

- **Vùng vô tuyến:**
  - *(Để gọn, mặc định không vẽ vòng tròn ở kịch bản này; muốn xem thì thêm `--*.visualizer.mediumVisualizer.displayCommunicationRanges=true` khi chạy.)* Vòng tròn xanh quanh cả 4 nút (`displayCommunicationRanges = true`, **vùng giải mã** $\approx 790\text{ m}$) phủ kín toàn bộ cụm chữ T A–B–C–D (`150–300 m << 790 m`).
  - **Vùng cảm nhận sóng mang** ($\approx 1115\text{ m}$, `-88 dBm`) **không được vẽ** trong Qtenv (`displayInterferenceRanges = false` vì vùng nhiễu INET ~14 km đã tắt).
- **Trạng thái và màu sắc trên các nút (`MacStateVisualizer`, nhãn ngắn, đối chiếu tên đầy đủ ở README mục 8):**
  - **Lượt tải thấp (ví dụ `-r 0`, `N = 1, low` hoặc `-r 24`, `N = 3, low`):** Các nút phần lớn ở trạng thái `IDLE` (xám — `gray`), thỉnh thoảng luân phiên chuyển `DIFS+BACKOFF` (vàng — `yellow`) → `TRANSMITTING` (xanh dương — `dodgerblue`) → `WAIT ACK` (tím — `mediumpurple`) rồi về `IDLE` với `cw=31`; hầu như không thấy màu đỏ tại B.
  - **Lượt bão hòa với 3 nguồn (`-r 33`, `N = 3, saturated` — nên dùng Step hoặc Run chậm trong vài chục ms đầu):**
    - A, C, D hầu như **không bao giờ về `IDLE`** mà liên tục chuyển qua lại giữa `DIFS+BACKOFF` (vàng), **`BACKOFF FREEZE`** (vàng đậm — `goldenrod`) khi nút khác đang phát, `TRANSMITTING` (xanh dương) và `WAIT ACK` (tím).
    - Thỉnh thoảng hai nguồn cùng hết backoff chuyển sang `TRANSMITTING` (xanh dương) cùng lúc → B nhấp nháy **`COLLISION/RX ERROR`** (đỏ — `red`), hai nguồn chuyển **`RETRANSMISSION`** (hồng đỏ — `lightcoral`) với giá trị `cw=` tăng lên (`63`, `127`...) rồi hạ về `31` sau khi truyền thành công.
    - Quan sát sự thay phiên khá đều đặn của mũi tên `dataLinkVisualizer` từ cả 3 hướng A, C, D hướng về B (thể hiện độ công bằng Jain gần `1,0`).

<!-- fig:run -->
### Ảnh mô phỏng và diễn biến

![S12_Saturation](img/S12_Saturation.jpg)

*N = 3, tải bão hòa: C đang phát (TX) cho B; A và D đóng băng backoff (FREEZE); mũi tên A → B là khung vừa nhận thành công.*

**Mô phỏng chạy lần lượt:**

1. A, C, D luôn có gói trong hàng đợi, liên tục **BACKOFF** → nút nào đếm về 0 trước thì **TX**.
2. Các nút còn lại hiện **FREEZE** khi nghe thấy kênh bận, đếm tiếp sau khi kênh rỗi + DIFS.
3. Khi hai nút rút trùng khe (ví dụ A và D lúc 0,500223 s) → cùng **TX**, B thu hỏng → hai nút **RETRY cw=63**.
4. Mỗi khung thành công hiện mũi tên nguồn → B; cw về 31.
5. Lặp lại trong 5 s; số liệu đo thông lượng, PDR, độ trễ, độ công bằng ở mục 9.
<!-- /fig -->

## 9. Kết quả dự kiến và kết quả kiểm thử thực tế

### Kết quả dự kiến

- Khi tải cung cấp tăng: thông lượng tổng ban đầu tăng tuyến tính theo tải, sau đó **bão hòa quanh ~1,28–1,30 Mbit/s** (thấp hơn 2 Mbit/s do phụ trội 802.11b); độ trễ tăng vọt hàng trăm ms và PDR giảm mạnh do tràn hàng đợi.
- Khi tăng $N$ từ `1` lên `3` ở tải bão hòa: chỉ báo va chạm (`B bad %`) và số lần truyền lại (`Retries`) tăng rõ rệt (từ `0%` lên `~3,1%` rồi `~5,5%`), trong khi tổng thông lượng gần như đi ngang và chia đều cho các nút (`Jain ≈ 1,0`).

### Kết quả kiểm thử thực tế (36/36 lượt chạy hoàn tất ở `t = 5 s`)

**Bảng số liệu đầy đủ từ `analysis/verify_g4_satur.md`** (trung bình cộng 3 seed `0, 1, 2`; cửa sổ thống kê `[0,5; 5) s`, $T = 4,5\text{ s}$; `Mbit/s` là goodput payload UDP nhận thật tại `B.app[0]`; `B bad %` là tỷ lệ khung lỗi `packetDropIncorrectlyReceived / packetReceivedFromLower` tại MAC của B):

| N | Load | Total Mbit/s | A Mbit/s | C Mbit/s | D Mbit/s | PDR % | Delay ms | Retries | B bad frames | B bad % | Jain |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | low | `0,0939` | `0,0939` | `0,0000` | `0,0000` | `99,694` | `2,992` | `0,0` | `0,0` | `0,000` | `1,0000` |
| 1 | medium | `0,4113` | `0,4113` | `0,0000` | `0,0000` | `99,930` | `3,493` | `0,0` | `0,0` | `0,000` | `1,0000` |
| 1 | high | `0,8036` | `0,8036` | `0,0000` | `0,0000` | `100,073` | `5,363` | `0,0` | `0,0` | `0,000` | `1,0000` |
| 1 | saturated | `1,2794` | `1,2794` | `0,0000` | `0,0000` | `15,875` | `317,806` | `0,0` | `0,0` | `0,000` | `1,0000` |
| 2 | low | `0,1994` | `0,0978` | `0,1016` | `0,0000` | `99,698` | `3,123` | `0,0` | `0,0` | `0,000` | `0,9994` |
| 2 | medium | `0,8124` | `0,4095` | `0,4030` | `0,0000` | `100,183` | `5,500` | `11,3` | `5,7` | `0,610` | `0,9995` |
| 2 | high | `1,2999` | `0,6439` | `0,6560` | `0,0000` | `81,415` | `432,628` | `92,7` | `46,7` | `3,093` | `0,9998` |
| 2 | saturated | `1,2996` | `0,6486` | `0,6510` | `0,0000` | `8,073` | `620,336` | `92,7` | `46,7` | `3,094` | `0,9998` |
| 3 | low | `0,3025` | `0,0990` | `0,1004` | `0,1031` | `99,900` | `3,330` | `0,0` | `0,0` | `0,000` | `0,9977` |
| 3 | medium | `1,1881` | `0,4136` | `0,3887` | `0,3858` | `100,031` | `23,600` | `78,0` | `38,7` | `2,756` | `0,9976` |
| 3 | high | `1,2800` | `0,4270` | `0,4326` | `0,4204` | `53,351` | `826,011` | `188,3` | `92,0` | `6,005` | `0,9993` |
| 3 | saturated | `1,2862` | `0,4444` | `0,4178` | `0,4240` | `5,335` | `917,476` | `172,7` | `85,0` | `5,549` | `0,9983` |

*(Chi tiết từng lượt chạy và độ lệch chuẩn mẫu nằm trong `results/g4_saturation_runs.csv` và `results/g4_saturation_summary.csv`.)*

### Hệ thống 6 biểu đồ tổng hợp của dự án

Các biểu đồ `1–5` được sinh từ dữ liệu 36 lượt của `Scenario12_Saturation` qua `analysis/plot_saturation.py` (error bar là $\pm 1$ độ lệch chuẩn mẫu của 3 seed, không phải khoảng tin cậy 95%; trục tải dùng thang logarithm theo Mbit/s mỗi nguồn); biểu đồ `6` so sánh nút ẩn tắt/bật RTS (`Scenario05` vs `Scenario07`) qua `analysis/hidden_rts.sh` và `analysis/plot_hidden_rts.py` (`2 s`, 3 seed):

1. **Biểu đồ 1 — `results/plots/saturation_01_throughput_senders.pdf`:** Thông lượng tổng và thông lượng từng nguồn (A, C, D) theo số nút phát $N = 1, 2, 3$ ở trạng thái bão hòa (`saturated`), minh họa đường plateau ~`1,28–1,30 Mbit/s` và sự chia sẻ công bằng (`Jain ≥ 0,9983`).
2. **Biểu đồ 2 — `results/plots/saturation_02_collision_senders.pdf`:** Chỉ báo va chạm (`B bad %`) theo số nút phát $N = 1, 2, 3$ ở trạng thái bão hòa (`0,000%` → `3,094%` → `5,549%`).
3. **Biểu đồ 3 — `results/plots/saturation_03_throughput_bps_load.pdf`:** Thông lượng tổng theo tải cung cấp mỗi nguồn (`0,1` → `8,0 Mbit/s`) cho 3 đường $N = 1, 2, 3$, thấy rõ vùng tăng tuyến tính và vùng bão hòa.
4. **Biểu đồ 4 — `results/plots/saturation_04_delay_s_load.pdf`:** Độ trễ đầu–cuối trung bình theo tải cung cấp mỗi nguồn cho $N = 1, 2, 3$, thể hiện độ trễ bùng nổ từ `~3 ms` lên `318 / 620 / 917 ms` khi tiến vào bão hòa.
5. **Biểu đồ 5 — `results/plots/saturation_05_pdr_load.pdf`:** Tỷ lệ giao gói thành công (`PDR`) theo tải cung cấp mỗi nguồn cho $N = 1, 2, 3$, tụt mạnh từ `~100%` xuống `15,875% / 8,073% / 5,335%` ở `saturated`.
6. **Biểu đồ 6 — `results/plots/hidden_rts.pdf`:** So sánh thông lượng tại B và PDR giữa tắt RTS (`Scenario05`) và bật RTS (`Scenario07`) trong topology nút ẩn ở 4 mức tổng tải `0,2 / 0,4 / 0,8 / 1,6 Mbit/s` (PDR tắt RTS: `0,987 / 0,954 / 0,682 / 0,417` vs bật RTS: `1,000 / 0,999 / 0,971 / 0,570`; thông lượng tại `1,6 Mbit/s`: `0,649` vs `0,929 Mbit/s`).

## 10. Giải thích hiện tượng

- **Tại sao thông lượng bão hòa chỉ đạt ~`1,28 Mbit/s` dù tốc độ DATA là `2 Mbit/s`?**
  Với 1 nút bão hòa (`N = 1`, `0` va chạm), mỗi gói `500 B` (`4000 bit`) payload tiêu tốn: `DATA (2,448 ms) + SIFS (0,010 ms) + ACK (0,304 ms) + DIFS (0,050 ms) + backoff trung bình 15,5 × 20 µs (0,310 ms) = 3,122 ms`. Goodput lý thuyết là $4000 / 3,122\text{ ms} \approx \mathbf{1,281\text{ Mbit/s}}$, khớp cực sát số đo thực tế **`1,2794 Mbit/s`**! Phần băng thông còn lại bị tiêu hao cho preamble PHY, header MAC/IP/UDP, khoảng chờ IFS, backoff và khung ACK ở `1 Mbit/s`.
- **Tại sao tăng $N$ từ `1` lên `2` làm throughput bão hòa nhích nhẹ (+1,57%) rồi mới giảm (-1,03%) ở $N = 3$?**
  Khi $N = 1$, một nguồn đơn lẻ phải tự chờ trung bình `15,5` khe backoff cho mỗi gói. Khi có $N = 2$ nguồn bão hòa cùng rút ngẫu nhiên trong `[0..31]`, kỳ vọng của $\min(X_1, X_2)$ giảm mạnh (khoảng `10` khe), giúp **rút ngắn thời gian kênh rỗi** nhiều hơn phần tổn thất do va chạm `3,094%`, đẩy thông lượng lên `1,2996 Mbit/s`. Khi lên $N = 3$, tỷ lệ khung lỗi tăng lên `5,549%` bắt đầu lấn át phần lợi giảm khe rỗi nên thông lượng hạ nhẹ xuống `1,2862 Mbit/s`.
- **Các giới hạn và lưu ý diễn giải số liệu trung thực (từ `analysis/verify_g4_satur.md`):**
  1. **PDR vượt nhẹ 100% (`100,073%`, `100,183%`, `100,031%`):** Do PDR là tỷ số số gói nhận / số gói sinh trong cửa sổ hữu hạn `[0,5; 5) s` (không theo cohort từng gói), gói sinh ngay trước `0,5 s` có thể tới B ngay sau `0,5 s`. Tài liệu giữ nguyên số đo thực, không cắt gọt về 100%.
  2. **Không đồng nhất PDR thấp ở `saturated` với tỷ lệ va chạm:** Ở `N = 1, saturated`, `Retries = 0` và `B bad % = 0,000%` (hoàn toàn không va chạm!), nhưng PDR vẫn chỉ còn `15,875%` và delay tăng lên `317,8 ms` đơn giản vì tốc độ sinh gói `8 Mbit/s` vượt xa năng lực kênh `1,28 Mbit/s`, làm **tràn hàng đợi `PendingQueue` (100 gói)**!
  3. **Ý nghĩa chỉ báo va chạm `B bad %`:** Tỷ lệ `packetDropIncorrectlyReceived / packetReceivedFromLower` là chỉ báo khung lỗi từ PHY chuyển lên MAC của B, không phải xác suất va chạm tuyệt đối của mọi lần phát (vì khi 2 khung chồng nhau, 1 khung bị `unsuccessfully` và 1 khung bị `ignoring` nên chỉ tính 1 khung lỗi, đồng thời có thể gồm lỗi từ `NistErrorModel`).
  4. **`sameTransmissionStartTimeCheck = "ignore"`:** Trong INET 4.7.0 mặc định `"error"`, run 15 (`N = 2, medium, seed = 0`) bị dừng ở `t = 0,711305 s` vì hai trạm DCF hợp lệ cùng hết backoff đúng một thời điểm. Đặt `"ignore"` chỉ tắt bộ kiểm tra trùng thời điểm để cho phép mô phỏng hiện tượng va chạm DCF thật; toàn bộ tính toán nhiễu, SNIR và mô hình lỗi giữ nguyên.
  5. **Phạm vi cửa sổ hữu hạn:** Thống kê đo trong cửa sổ `5 s` (`warmup = 0,5 s`), chưa khẳng định hành vi tiệm cận vô hạn.

## 11. Câu hỏi dành cho sinh viên

1. Dựa vào thời lượng các thành phần của 802.11b (`DATA = 2,448 ms`, `SIFS = 10 µs`, `ACK = 304 µs`, `DIFS = 50 µs`, backoff trung bình `310 µs`), hãy tự tính thông lượng payload tối đa cho `N = 1` và so sánh với giá trị đo `1,2794 Mbit/s` trong bảng.
2. Quan sát hàng `N = 1, saturated` trong bảng số liệu: `Retries = 0` và `B bad % = 0,000%`, nhưng `PDR = 15,875%` và `Delay = 317,806 ms`. Giải thích nguyên nhân gốc rễ của hiện tượng này và lý do không được kết luận "PDR thấp do va chạm".
3. Giải thích vì sao trong bảng số liệu và Biểu đồ 1, thông lượng bão hòa khi `N = 2` (`1,2996 Mbit/s`) lại nhích cao hơn một chút so với `N = 1` (`1,2794 Mbit/s`), rồi mới giảm xuống ở `N = 3` (`1,2862 Mbit/s`)? Dự đoán điều gì xảy ra nếu tiếp tục tăng lên `N = 10` hoặc `N = 20` trạm phát bão hòa.
4. Tại sao ở tải `medium` (`N = 2, 3`) và `high` (`N = 1`), giá trị PDR đo được hơi vượt `100%` (ví dụ `100,183%`)? Điều này phản ánh lỗi mô phỏng hay đặc tính thống kê của phép đo trong cửa sổ hữu hạn `[0,5; 5) s`?
5. Nhận xét chỉ số công bằng Jain ở tất cả các cấu hình trong bảng (`0,9976` đến `1,0000`). Nếu di chuyển nút A ra xa `700 m` và kéo nút C lại gần `50 m` (giống `Scenario10_NearFar`), chỉ số Jain ở trạng thái bão hòa có còn gần `1,0` không? Vì sao?
6. Dựa vào cả 6 biểu đồ (`saturation_01..05` và `hidden_rts.pdf`), hãy tóm tắt sự khác biệt về hiệu năng của CSMA/CA giữa mạng **nghe nhau hoàn toàn** (`Scenario12`) và mạng **có nút ẩn** (`Scenario05` / `Scenario07`).

---
*Tài liệu do Antigravity soạn từ kết quả mô phỏng đã chạy; Claude kiểm tra.*
