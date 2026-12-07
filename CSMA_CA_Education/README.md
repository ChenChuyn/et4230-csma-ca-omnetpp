# CSMA/CA Education — Bộ 12 kịch bản mô phỏng IEEE 802.11 DCF

Bộ mô phỏng giáo dục giao thức **CSMA/CA (IEEE 802.11b DCF)** xây dựng trên **OMNeT++ 6.5.0** và **INET 4.7.0**, sử dụng đúng một mạng 4 nút không dây cố định (`A`, `B`, `C`, `D`) dùng chung cho toàn bộ **12 kịch bản kinh điển**.

---

## 1. Mục tiêu

- Minh họa trực quan cơ chế truy nhập kênh **CSMA/CA** trong mạng không dây ad-hoc IEEE 802.11 DCF từ cơ bản đến nâng cao chỉ với 4 nút `A`, `B`, `C`, `D` (không dùng ARP động, không định tuyến).
- Quan sát trực tiếp từng pha giao thức (DIFS, random backoff, đóng băng/tiếp tục đếm lùi, DATA, SIFS, ACK, RTS/CTS, NAV, va chạm, nhân đôi `CW`, truyền lại, lọc trùng) thông qua:
  - Giao diện đồ họa **Qtenv** có tô màu trạng thái MAC theo thời gian thực (`MacStateVisualizer`).
  - **Sequence Chart** mở từ file event log (`.elog`) trong OMNeT++ IDE.
  - **Log chi tiết**, thống kê scalar/vector và **6 biểu đồ hiệu năng** tổng hợp.
- Cung cấp tài liệu giảng dạy – tự học tiếng Việt chuẩn hóa cho từng kịch bản kèm kết quả kiểm thử thực tế đã chạy và xác minh.

---

## 2. Yêu cầu môi trường

| Thành phần | Yêu cầu / Vị trí | Ghi chú |
|---|---|---|
| **OMNeT++** | **6.5.0** | Chạy qua cửa sổ OMNeT++ `mingwenv` hoặc từ Git Bash qua wrapper `../tools/opp.sh`. |
| **INET Framework** | **4.7.0** tại `../deps/inet-4.7.0` | Đường dẫn tương đối từ thư mục gốc project (`../../deps/inet-4.7.0` khi đứng trong `simulations/` hoặc `src/`). |
| **Thư viện cục bộ** | `src/libcsmaedu.dll` | Chứa module `csmaedu::MacStateVisualizer`, **đã build sẵn** bản release (Windows clang64). |
| **Python 3** *(tùy chọn)* | Thư viện chuẩn Python 3 | Dùng cho `analysis/plot_saturation.py` và `analysis/plot_hidden_rts.py` (`matplotlib` không bắt buộc; có thì xuất thêm `.png`). |
| **LaTeX + pgfplots** *(tùy chọn)* | `pdflatex` và `xelatex` (ví dụ TinyTeX) | Dùng để biên dịch các file `.tex` trong `results/plots/` sang `.pdf`. |

### Build lại thư viện `src/libcsmaedu.dll` (khi chỉnh sửa mã nguồn C++)

Thư viện `src/libcsmaedu.dll` đã có sẵn để chạy ngay. Nếu cần biên dịch lại, chạy `src/build.sh`:

- Trong cửa sổ **OMNeT++ (`mingwenv`)**:
  ```bash
  cd src
  bash build.sh
  ```
- Từ **Git Bash** (tại thư mục cha chứa `tools/` và `CSMA_CA_Education/`):
  ```bash
  tools/opp.sh /d/MMT/CSMA_CA_Education/src 'bash build.sh'
  ```

Script [`src/build.sh`](src/build.sh) tự động chạy `opp_makemake -f --make-so -o csmaedu` liên kết với `../../deps/inet-4.7.0` và biên dịch `make MODE=release CXX=clang++ -j2`.

---

## 3. Cấu trúc thư mục

```text
CSMA_CA_Education/
├── README.md                     # Tài liệu tổng quan (file này)
├── run.sh                        # Script chạy nhanh Qtenv / Cmdenv
├── simulations/
│   ├── CSMA4Nodes.ned            # Mạng dùng chung 4 nút A, B, C, D + MacStateVisualizer
│   └── omnetpp.ini               # [General] và 12 [Config Scenario01..12]
├── src/
│   ├── MacStateVisualizer.ned    # Khai báo simple module quan sát trạng thái MAC
│   ├── MacStateVisualizer.cc     # Mã nguồn C++ tô màu/nhãn trạng thái MAC
│   ├── libcsmaedu.dll            # Thư viện release đã build sẵn
│   ├── build.sh                  # Script build lại libcsmaedu.dll
│   └── test/                     # Bộ cấu hình & script kiểm chứng tính thụ động
├── docs/
│   └── Scenario01..12_*.md       # 12 tài liệu kịch bản (mỗi file 11 mục)
├── results/
│   ├── <Config>/                 # Kết quả chạy từng kịch bản (.sca, .vec, .vci, .elog, .pcap)
│   ├── hidden_cmp/               # Kết quả 24 lượt so sánh nút ẩn RTS tắt/bật
│   ├── plots/                    # 6 biểu đồ (.tex và .pdf)
│   └── g4_saturation_*.csv       # Bảng dữ liệu tổng hợp của Scenario 12
└── analysis/
    ├── verify_g1_basic.md        # Báo cáo kiểm chứng S02–S04
    ├── verify_g2_classic.md      # Báo cáo kiểm chứng S05–S08
    ├── verify_g3_reliab.md       # Báo cáo kiểm chứng S09–S11
    ├── verify_g4_satur.md        # Báo cáo kiểm chứng S12 & biểu đồ 1–5
    ├── verify_g5_vis.md          # Báo cáo kiểm chứng MacStateVisualizer
    ├── plot_saturation.py        # Script xuất CSV-R, kiểm tra & vẽ biểu đồ 1–5
    ├── hidden_rts.sh             # Script chạy 24 lượt so sánh RTS/CTS cho biểu đồ 6
    └── plot_hidden_rts.py        # Script vẽ biểu đồ 6 (hidden_rts.tex/.pdf)
```

---

## 4. Mô hình radio / MAC chung và 3 vùng khoảng cách

Toàn bộ 12 kịch bản kế thừa phần `[General]` trong [`simulations/omnetpp.ini`](simulations/omnetpp.ini) và mạng [`simulations/CSMA4Nodes.ned`](simulations/CSMA4Nodes.ned):

### Tham số lớp MAC & Ứng dụng (IEEE 802.11b DCF)

| Tham số | Giá trị chung | Ghi chú |
|---|---|---|
| Chế độ hoạt động | **IEEE 802.11b DCF** (`opMode = "b"`, DSSS) | Không dùng OFDM, mạng ad-hoc (`AdhocHost`). |
| Tốc độ dữ liệu (`DATA`) | **2 Mbit/s** | Khung UDP 500 B → 570 B tại PHY, dài **2,448 ms**. |
| Tốc độ khung điều khiển / phản hồi | **1 Mbit/s** (`CTS`, `ACK`) | `ACK` / `CTS` 20 B dài **304 µs**; `RTS` 26 B thực đo **207 µs** *(xem mục 9)*. |
| Khe thời gian & khoảng IFS | `slot = 20 µs`, `SIFS = 10 µs`, `DIFS = 50 µs` | `EIFS = 364 µs` sau khi thu khung lỗi. |
| Cửa sổ tranh chấp (`CW`) | `cwMin = 31`, `cwMax = 1023` | Tăng theo quy tắc `2×CW + 1` sau mỗi thất bại, đặt lại `31` khi thành công. |
| RTS/CTS & Phân mảnh | `rtsThreshold = 3000 B`, `fragmentationThreshold = 2346 B` | Mặc định tắt RTS/CTS; bật (`0 B`) ở S07, S08. |
| Tối ưu backoff | `backoffOptimization = false` | Luôn chờ `DIFS + backoff` ngẫu nhiên (theo giáo trình); chỉ bật `true` ở **S08, S10, S11**. |
| Mạng & Ứng dụng | `GlobalArp`, không định tuyến, UDP cổng `5000`, payload **500 B** | Mọi nút có `app[0] = UdpSink`; nút phát bật `numApps = 2` với `app[1] = UdpBasicApp`. |

### Tham số lớp Vật lý (PHY) và 3 vùng tách biệt

- **Mô hình radio:** `Ieee80211ScalarRadio` / `Ieee80211ScalarRadioMedium`, suy hao không gian tự do `FreeSpacePathLoss` ở **2,412 GHz**, tốc độ lan truyền thực `ConstantSpeedPropagation` (**299.792.458 m/s**), công suất phát **20 mW**, ngưỡng giải mã `snirThreshold = 4 dB`, nhiễu nền **−110 dBm**.
- Mô hình phân biệt rõ **3 vùng khoảng cách khác nhau** (không giả định chúng trùng nhau):

```text
  [Nút phát: 20 mW @ 2,412 GHz]
       |
       |---- ~790 m ----> Vùng giải mã (sensitivity = -85 dBm, SNIR >= 4 dB)
       |                  Giải mã được khung, đọc header/NAV. [Vẽ vòng tròn xanh trong Qtenv]
       |
       |--------- ~1115 m --------> Vùng cảm nhận sóng mang (energyDetection = -88 dBm)
       |                            CCA báo kênh bận (BUSY), nhưng không giải mã được khung/NAV.
       |                            [KHÔNG vẽ trong Qtenv — đối chiếu bằng tọa độ]
       |
       |------------------------- vô hạn --------------------------> Vùng nhiễu (Interference)
                                    Không có ngưỡng cắt: mọi tín hiệu đều cộng vào nhiễu khi tính SNIR.
                                    [Đã tắt vẽ trong Qtenv vì bán kính tới nhiễu nền của INET ~14 km]
```

> **Lưu ý hiển thị trong Qtenv:** Vòng tròn màu xanh quanh mỗi nút là **vùng giải mã (~790 m)** (`displayCommunicationRanges = true`). **Vùng cảm nhận sóng mang (~1115 m) không được vẽ**; tùy chọn `displayInterferenceRanges` được đặt `false` vì INET tính vùng nhiễu tới mức nhiễu nền (~14 km) sẽ che phủ toàn bộ bản đồ.

---

## 5. Bảng tổng hợp 12 kịch bản

| # | Config (`omnetpp.ini`) | Hiện tượng minh họa | Tài liệu | Kết quả kiểm thử thực tế (tóm tắt) |
|---:|---|---|---|---|
| 01 | `Scenario01_IdleChannel` | Truyền khung khi kênh rỗi (`DIFS`, backoff, `DATA`, `SIFS`, `ACK`, `NAV`) | [Scenario01_IdleChannel.md](docs/Scenario01_IdleChannel.md) | A rút 15 khe (`DIFS`+15 khe = 350 µs), phát DATA 570 B (2,448 ms) lúc `t=1,35 ms`; B nhận lúc `t≈3,799 ms`, trả ACK 304 µs sau SIFS 10 µs; C đặt NAV 314 µs. |
| 02 | `Scenario02_BusyChannel` | Hoãn phát (`DEFER`) khi kênh đang bận | [Scenario02_BusyChannel.md](docs/Scenario02_BusyChannel.md) | Seed 6: A rút 9 khe phát lúc `1,23 ms`; C sinh gói lúc `2 ms` vào DEFER, sau ACK của A chờ `DIFS`+20 khe (450 µs) phát lúc `4,444 ms`; B nhận 2/2 gói, không lỗi. |
| 03 | `Scenario03_RandomBackoff` | Backoff ngẫu nhiên, đóng băng và đếm tiếp phần còn lại | [Scenario03_RandomBackoff.md](docs/Scenario03_RandomBackoff.md) | Seed 6: A rút 3 khe phát `t=1,11 ms`; C rút 20 khe đóng băng còn 17 khe, sau ACK của A (`t≈3,874 ms`) chờ `DIFS`+17 khe (390 µs) phát `t=4,264 ms`; B nhận 2/2 gói. |
| 04 | `Scenario04_Collision` | Hai nút rút cùng khe → va chạm thật, nhân đôi `CW`, truyền lại | [Scenario04_Collision.md](docs/Scenario04_Collision.md) | Seed 30: A và C cùng rút 13 khe, phát lúc `1,31 ms`, va chạm tại B, hết chờ ACK (`3,98 ms`), `CW` 31→63 (rút 52/12 khe), truyền lại thành công 2/2 gói rồi `resetCw` về 31. |
| 05 | `Scenario05_HiddenTerminal` | Nút ẩn (`A–C = 1200 m > 1115 m`, cùng gửi về B) | [Scenario05_HiddenTerminal.md](docs/Scenario05_HiddenTerminal.md) | Trong 50 ms (6 gói UDP): A và C không cảm nhận nhau; B chỉ nhận 3/6 gói (A: 3, C: 0), có 7 lần thu hỏng (`unsuccessfully`) và 12 lần DATA thất bại/truyền lại. |
| 06 | `Scenario06_ExposedTerminal` | Nút bị lộ (`B→A`, `C→D`; `cs=on` vs đối chứng `cs=off`) | [Scenario06_ExposedTerminal.md](docs/Scenario06_ExposedTerminal.md) | `cs=on`: 10/10 gói phát luân phiên, xong lúc `30,6 ms` (1,35 Mbit/s); đối chứng `cs=off` (`ED` của C = −60 dBm): 4 cặp DATA chồng lấn vẫn nhận 10/10, xong lúc `20,0 ms` (2,11 Mbit/s). |
| 07 | `Scenario07_RTS_CTS` | Bật `RTS/CTS` (`rtsThreshold = 0B`) khắc phục nút ẩn | [Scenario07_RTS_CTS.md](docs/Scenario07_RTS_CTS.md) | Cùng topology/tải/seed với S05: C nghe CTS đặt NAV 2,772 ms, B nhận đủ 6/6 gói (0 DATA lỗi); vẫn xuất hiện 1 lần va chạm RTS (2 RTS retry) rồi phục hồi. |
| 08 | `Scenario08_RTSCollision` | Hai khung `RTS` phát đồng thời gây va chạm tại B | [Scenario08_RTSCollision.md](docs/Scenario08_RTSCollision.md) | A và C cùng phát RTS (207 µs) lúc `t=1 ms`, va chạm tại B, cả hai hết thời gian chờ CTS lúc `t=1,429 ms`, `CW` 31→63, truyền lại RTS/CTS/DATA thành công 2/2 gói. |
| 09 | `Scenario09_ACKLoss` | Mất `ACK` (lỗi có kiểm soát tại A), truyền lại & lọc trùng tại B | [Scenario09_ACKLoss.md](docs/Scenario09_ACKLoss.md) | Seed 10: B nhận DATA nhưng ACK đầu hỏng header ở A; A truyền lại cùng MAC seq=1 với `Retry=1`; B báo `Dropping duplicate packet` và trả ACK; UdpSink B nhận đúng 1 gói. |
| 10 | `Scenario10_NearFar` | Hiệu ứng gần–xa (`C–B = 50 m` mạnh hơn `A–B = 700 m` 22,92 dB) | [Scenario10_NearFar.md](docs/Scenario10_NearFar.md) | Offset `0,1 µs` (C đến trước, SINR +22,91 dB): C thắng 20/20 lần đầu, A thất bại rồi truyền lại; offset `2,4 µs` (A đến trước, SINR −22,92 dB): A hỏng do nhiễu C, C bị bỏ qua. |
| 11 | `Scenario11_PropagationDelay` | Trễ lan truyền hữu hạn `τ(A,C) ≈ 3,34 µs` (`1000 m`) | [Scenario11_PropagationDelay.md](docs/Scenario11_PropagationDelay.md) | `δ=1 µs < τ`: C phát trước khi sóng A tới gây va chạm tại B (SINR −0,006 dB) rồi truyền lại; `δ=10 µs > τ`: C cảm nhận sóng A, hoãn tới `3,815 ms`, cả hai thành công ngay. |
| 12 | `Scenario12_Saturation` | Bão hòa, thông lượng, trễ, PDR & công bằng (`N=1..3`, 4 tải × 3 seed) | [Scenario12_Saturation.md](docs/Scenario12_Saturation.md) | 36/36 lượt (5 s, warmup 0,5 s): bão hòa `1,28–1,30 Mbit/s`, lỗi thu tại B tăng `0%→3,09%→5,55%` (`N=1→3`), trễ tới `~917 ms`, PDR giảm còn `~5,34%`, Jain `≥ 0,9976`. |

---

## 6. Cách chạy Qtenv / Cmdenv và chọn config

Mọi kết quả (`.sca`, `.vec`, `.vci`, `.elog`) được tự động lưu vào `results/<Config>/`.

### Trong cửa sổ OMNeT++ (`mingwenv`) tại thư mục gốc `CSMA_CA_Education`

- **Mở Qtenv và chọn kịch bản trong hộp thoại:**
  ```bash
  ./run.sh
  ```
  Khi hộp thoại **Set Up Inifile Configuration** xuất hiện, chọn tên kịch bản ở mục **Config name** (ví dụ `Scenario05_HiddenTerminal`). Với các kịch bản có biến lặp (`Scenario06_ExposedTerminal` có `cs=on,off`; `Scenario10_NearFar` có `nearFarOffset=0.1us,2.4us`; `Scenario11_PropagationDelay` có `delta=1us,10us`; `Scenario12_Saturation` có 36 lượt), chọn lượt muốn xem ở mục **Run number** (`0`, `1`, ...).
- **Mở Qtenv trực tiếp vào một kịch bản:**
  ```bash
  ./run.sh Qtenv Scenario05_HiddenTerminal
  ```
- **Chạy bằng Cmdenv (dòng lệnh, không mở GUI):**
  ```bash
  ./run.sh Cmdenv Scenario05_HiddenTerminal
  ```
- **Chọn riêng một lượt (`-r`) với config có biến lặp** (ví dụ `cs=off` là lượt `1` của S06):
  ```bash
  ./run.sh Cmdenv Scenario06_ExposedTerminal -r 1
  ```

### Từ Git Bash trên Windows (thông qua wrapper `../tools/opp.sh`)

```bash
../tools/opp.sh /d/MMT/CSMA_CA_Education 'sh run.sh Qtenv Scenario05_HiddenTerminal'
../tools/opp.sh /d/MMT/CSMA_CA_Education 'sh run.sh Cmdenv Scenario01_IdleChannel'
```

*(Nếu đang đứng tại thư mục cha `D:/MMT`, đổi `../tools/opp.sh` thành `tools/opp.sh`.)*

---

## 7. Cách xem Sequence Chart từ `.elog`

Mặc định `[General]` đặt `record-eventlog = true` nên các kịch bản `Scenario01`–`Scenario11` đều sinh file event log tại `results/<Config>/*.elog` (riêng `Scenario12_Saturation` tắt eventlog để tránh tạo file lớn trên 36 lượt chạy 5 s).

1. Mở **OMNeT++ IDE** và mở file `results/<Config>/*.elog` (ví dụ `results/Scenario03_RandomBackoff/General-#0.elog` hoặc file `.elog` tương ứng tên config).
2. IDE sẽ mở giao diện **Sequence Chart** (biểu đồ chuỗi sự kiện/gói tin theo thời gian) cùng **Eventlog Table**.
3. Mẹo quan sát hiệu quả:
   - Chuyển chế độ trục thời gian giữa **Linear** (nhìn đúng tỷ lệ thời lượng `DATA` 2,448 ms, `ACK` 304 µs, `DIFS` 50 µs, `NAV`) và **Non-linear** (tách rõ các sự kiện sát nhau vài micro giây như trễ lan truyền ở S10, S11).
   - Dùng **Filter** để chỉ giữ các trục module quan tâm (`A`, `B`, `C`, `D` — các tầng `app`, `wlan[0].mac`, `wlan[0].radio`).
   - Có thể lọc/tìm trực tiếp các dòng `[STATE]` của `MacStateVisualizer` hoặc lời gọi phương thức như `resetCw` (trong S04) ngay trong Eventlog Table.

---

## 8. Bảng màu trạng thái nút (`MacStateVisualizer`)

Module `csmaedu::MacStateVisualizer` (submodule `stateVis` trong [`simulations/CSMA4Nodes.ned`](simulations/CSMA4Nodes.ned)) chỉ đăng ký quan sát signal của INET và cập nhật display string trong `refreshDisplay()` — **không tạo timer/message, không rút RNG, không can thiệp giao thức** (đã kiểm chứng khớp 100% 933 bản ghi scalar, 702 vector và 99 event `.elog` với bản tắt `stateVis.enabled = false`).

Khung nhìn được giữ tối giản: sóng lan truyền, màu nút, nhãn ngắn trên nút, tên khung đang phát (DATA/RTS/CTS/WlanAck) ở nút phát, mũi tên khi DATA tới đích. Gói thu hỏng hiện bằng nhãn `ERROR` màu đỏ. Nút rỗi không có chữ (chỉ màu xám); `cw=` chỉ hiện khi CW đã tăng khỏi 31. Vòng tròn vùng giải mã chỉ vẽ ở S05–S07. Log `[STATE] <nút> <tên đầy đủ> cw=<cw> t=<thời điểm>` vẫn ghi tên đầy đủ, và tài liệu từng kịch bản dùng tên đầy đủ.

| Nhãn trên nút | Tên đầy đủ (log, tài liệu) | Màu | Ý nghĩa |
|---|---|---|---|
| *(không chữ)* | `IDLE` | xám | Rỗi |
| `BUSY` | `CHANNEL BUSY/DEFER` | cam | Có gói chờ nhưng kênh bận, hoãn |
| `BACKOFF` | `DIFS+BACKOFF` | vàng | Chờ DIFS và đếm lùi backoff |
| `FREEZE` | `BACKOFF FREEZE` | vàng sẫm | Backoff đóng băng vì kênh bận |
| `TX` | `TRANSMITTING` | xanh dương | Đang phát (DATA/RTS/CTS/ACK) |
| `RX` | `RECEIVING` | xanh lá | Đang thu |
| `WAIT ACK` / `WAIT CTS` | như nhãn | tím | Đã phát DATA/RTS, chờ phản hồi |
| `NAV` | `NAV WAIT` | cam đậm | Hoãn theo NAV (trường Duration) |
| `ERROR` | `COLLISION/RX ERROR` | đỏ | Thu hỏng (va chạm hoặc lỗi) |
| `RETRY cw=63` | `RETRANSMISSION` | hồng | Chờ truyền lại, CW đã tăng |

Thứ tự ưu tiên khi nhiều trạng thái trùng nhau: `TX → ERROR → FREEZE → RETRY → WAIT → NAV → BUSY → RX → BACKOFF → IDLE`.

**Thiết lập Qtenv cho khung nhìn gọn** (ghi trong `.qtenvrc` ở thư mục người dùng, có bản sao lưu `.qtenvrc.bak-20261206`; đổi lại trong *Preferences*): tắt *Animate messages* (sóng của INET vẫn chuyển động), tắt tên gói/tên lớp trên animation, tắt mũi tên sendDirect và khung đỏ "next event".

---

## 9. Cách tái tạo 6 biểu đồ

Các biểu đồ được lưu tại `results/plots/` dưới dạng mã nguồn `pgfplots` (`.tex`) và bản biên dịch `.pdf`:

### Biểu đồ 1–5: Hiệu năng bão hòa & công bằng (`Scenario12_Saturation`)

1. `results/plots/saturation_01_throughput_senders.pdf` — Thông lượng bão hòa theo số nguồn phát (tổng và từng nút).
2. `results/plots/saturation_02_collision_senders.pdf` — Chỉ báo lỗi thu tại B khi bão hòa theo số nguồn phát.
3. `results/plots/saturation_03_throughput_bps_load.pdf` — Thông lượng theo tải mỗi nguồn (thang log).
4. `results/plots/saturation_04_delay_s_load.pdf` — Độ trễ đầu–cuối trung bình theo tải mỗi nguồn.
5. `results/plots/saturation_05_pdr_load.pdf` — Tỷ lệ giao gói (PDR) theo tải mỗi nguồn.

**Lệnh tái tạo:**

1. Chạy đủ 36 lượt `Scenario12_Saturation` (3 số nguồn × 4 mức tải × 3 seed, mỗi lượt 5 s, warmup 0,5 s):
   - Trong `mingwenv` tại `simulations/`:
     ```bash
     opp_runall -j8 -b1 opp_run -u Cmdenv -c Scenario12_Saturation
     ```
   - Hoặc từ Git Bash tại `D:/MMT`:
     ```bash
     tools/opp.sh /d/MMT/CSMA_CA_Education/simulations 'opp_runall -j8 -b1 opp_run -u Cmdenv -c Scenario12_Saturation'
     ```
2. Xuất CSV-R, kiểm chứng số liệu và sinh 5 file `.tex` (kèm `.png` nếu có `matplotlib`):
   ```bash
   python analysis/plot_saturation.py
   ```
   *(Nếu đã có sẵn file xuất CSV-R, có thể chạy nhanh: `python analysis/plot_saturation.py --csv results/g4_saturation_export.csv`.)*
3. Biên dịch 5 file `.tex` sang `.pdf` bằng `pdflatex`:
   ```bash
   for f in results/plots/saturation_0*.tex; do
     pdflatex -interaction=nonstopmode -halt-on-error -output-directory results/plots "$f"
   done
   ```

### Biểu đồ 6: So sánh nút ẩn khi tắt / bật RTS/CTS (`Scenario05` vs `Scenario07`)

6. `results/plots/hidden_rts.pdf` — Thông lượng tại B và PDR theo tải tổng `A + C` (`0,2 / 0,4 / 0,8 / 1,6 Mbit/s`, lưu lượng Poisson liên tục 2 s × 3 seed).

*Kết quả kiểm thử thực tế:*
- **PDR** (tải tổng `0,2 / 0,4 / 0,8 / 1,6 Mbit/s`): RTS tắt **`0,987 / 0,954 / 0,682 / 0,417`** vs RTS bật **`1,000 / 0,999 / 0,971 / 0,570`**.
- **Thông lượng tại B ở tải tổng 1,6 Mbit/s:** **`0,649 Mbit/s`** (RTS tắt) vs **`0,929 Mbit/s`** (RTS bật).

**Lệnh tái tạo:**

1. Chạy 24 lượt mô phỏng so sánh (lưu kết quả vào `results/hidden_cmp/`):
   - Trong `mingwenv` tại `simulations/`:
     ```bash
     sh ../analysis/hidden_rts.sh
     ```
   - Hoặc từ Git Bash tại `D:/MMT`:
     ```bash
     tools/opp.sh /d/MMT/CSMA_CA_Education/simulations 'sh ../analysis/hidden_rts.sh'
     ```
2. Sinh `results/plots/hidden_rts.tex` (tự động biên dịch sang `results/plots/hidden_rts.pdf` nếu có `xelatex` trong `PATH`):
   ```bash
   python analysis/plot_hidden_rts.py
   ```

---

## 10. Các giới hạn đã biết của INET 4.7.0 và quy ước diễn giải

1. **Kiểm tra phát trùng thời điểm (`sameTransmissionStartTimeCheck`):** `RadioMedium` mặc định đặt `"error"` và dừng mô phỏng nếu hai nút bắt đầu phát tại đúng cùng một thời điểm mô phỏng. Các cấu hình `Scenario04_Collision`, `Scenario08_RTSCollision` và `Scenario12_Saturation` đặt `sameTransmissionStartTimeCheck = "ignore"` **chỉ** để cho phép trường hợp tranh chấp đồng thời hợp lệ của DCF; phép tính công suất, cộng nhiễu, SNIR và giải mã hoàn toàn giữ nguyên.
2. **Không có hiệu ứng bắt tín hiệu muộn (late capture):** Trong INET 4.7.0, `ReceiverBase::computeIsReceptionAttempted()` giữ nguyên tín hiệu đang thu và `Radio::captureReception()` chưa được cài đặt (`Not yet implemented`). Vì vậy trong `Scenario10_NearFar`, máy thu B chỉ giải mã được tín hiệu mạnh C khi C **đến trước** (offset `0,1 µs`); khi tín hiệu yếu A đến trước (offset `2,4 µs`), B khóa vào A, giải mã hỏng do nhiễu C và bỏ qua khung C đến sau.
3. **Tốc độ và độ dài khung RTS:** `RateSelection::computeControlFrameMode()` chọn `fastestMandatoryMode` và bỏ qua tham số `controlFrameBitrate = 1Mbps`. Do đó khung `RTS` chạy HR-DSSS **11 Mbit/s** và dài **207 µs** (192 µs PHY + 15 µs phần RTS) thay vì 352 µs ở 1 Mbit/s. `CTS` và `ACK` đi theo nhánh response nên vẫn đúng **1 Mbit/s** (**304 µs**).
4. **Nguồn phát RTS tự đặt NAV:** `Tx::radioTransmissionFinished()` đặt NAV theo `durationField` sau mọi lần phát. Do đó trong `Scenario08_RTSCollision`, dù va chạm RTS và hết thời gian chờ CTS lúc `1,429 ms`, chính A và C vẫn giữ NAV tới `4,293 ms` trước khi thử RTS lại.
5. **Lỗi `StochasticErrorModel` và cơ chế tạo mất ACK ở Scenario 09:** Trong bản INET 4.7.0 này, `StochasticErrorModel::initialize()` không gọi `ErrorModelBase::initialize()` nên phát sinh lỗi `Unknown corruption mode` khi có khung hỏng. Vì vậy `Scenario09_ACKLoss` sử dụng `Ieee80211NistErrorModel` với `snirOffset = -29.5 dB` **chỉ trên máy thu của A** (nơi chỉ nhận ACK từ B) kết hợp `separateReceptionParts = true` để tạo hỏng header PHY của ACK và kích hoạt `startRxTimeout` thật; đây là lỗi có kiểm soát, không phải va chạm. Ngoài ra serializer PCAP của INET ghi trường Sequence Control theo thứ tự MSB-first (4 bit fragment rồi 12 bit sequence).
6. **Lượt `cs=off` ở Scenario 06 chỉ mang tính đối chứng:** Việc nâng `energyDetection` của C lên `-60 dBm` không phải hành vi DCF chuẩn, mà chỉ dùng để chứng minh hai liên kết `B→A` và `C→D` có thể phát đồng thời mà vẫn đạt `SINR ≈ 13,96 dB > 4 dB`.
7. **Diễn giải số liệu va chạm, PDR và `resetCw`:**
   - Khi hai khung chồng lấn tại máy thu, INET chỉ thử giải mã một khung (`unsuccessfully`) và ghi khung kia là `not attempting`/`ignoring`. Do đó tỷ lệ `packetDropIncorrectlyReceived / packetReceivedFromLower` trong S12 là **chỉ báo lỗi thu (proxy)** chứ không phải xác suất va chạm của mọi lần phát.
   - `PendingQueue` mặc định chứa tối đa 100 gói; ở mức tải bão hòa của S12, PDR thấp bao gồm cả tràn hàng đợi và gói còn nằm trong hàng đợi khi hết cửa sổ 5 s (và ở tải thấp PDR cửa sổ hữu hạn có thể hơi vượt 100% do gói sinh trước warmup).
   - Bản INET release biên dịch với `NDEBUG` nên lược bỏ log `EV_DEBUG`/`EV_TRACE` (tối đa mức `DETAIL`); việc xác minh `resetCw` (S04) được kiểm tra trực tiếp trong `.elog`.
8. **Giới hạn hiển thị trực quan:** Qtenv chỉ vẽ vòng tròn vùng giải mã (~790 m), không vẽ vòng cảm nhận sóng mang (~1115 m) và tắt vòng nhiễu (~14 km). `MacStateVisualizer` dùng signal công khai của INET nên gộp cả DIFS/EIFS và backoff thành nhãn `DIFS+BACKOFF`, và nhãn `COLLISION/RX ERROR` chỉ xác nhận lỗi thu `INCORRECTLY_RECEIVED` chứ không tự phân biệt nguyên nhân nhiễu hay va chạm.

---

Tài liệu do Antigravity soạn từ kết quả mô phỏng đã chạy; Claude kiểm tra.
