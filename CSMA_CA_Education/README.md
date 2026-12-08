# CSMA/CA Education — 12 kịch bản minh họa IEEE 802.11 DCF

Bộ mô phỏng dùng để **hiểu CSMA/CA hoạt động thế nào**: DIFS, backoff ngẫu nhiên, đóng băng backoff, ACK, va chạm, nhân đôi CW, RTS/CTS và NAV, nút ẩn, nút lộ.
- Chạy trên **OMNeT++ 6.5.0** + **INET 4.7.0**.
- Dùng một mạng **4 nút cố định A, B, C, D** cho cả 12 kịch bản.
- Va chạm do mô hình radio (SNIR) của INET quyết định, không ép kết quả.

## 1. Topo chung

```text
   A ─────────────┐
   │  300 m        \  522 m
   │                 C ──────── 700 m ──────── D
   │                /  522 m
   B ─────────────┘
```

| Cặp nút | Khoảng cách | Nghe nhau? |
|---|---|---|
| A–B | 300 m | có |
| A–C, B–C | 522 m | có |
| C–D | 700 m | có |
| A–D, B–D | 1210 m | **không** (ngoài tầm giải mã ~790 m và tầm cảm nhận sóng mang ~1115 m) |

Tọa độ (m): A(200,150), B(200,450), C(700,300), D(1400,300).

**Tham số chung:**
- 802.11b DCF, công suất phát 20 mW.
- DATA 100 B ở 11 Mbit/s (≈ 312 µs trên kênh), dài gần bằng ACK, CTS (1 Mbit/s, ≈ 304 µs) và RTS (≈ 207 µs), để xem hoạt hình không phải chờ lâu.
- Khe 20 µs, SIFS 10 µs, DIFS 50 µs, CW 31…1023.

## 2. Hiển thị trong Qtenv

**Thanh trạng thái trắng** ở đầu khung:
- Hiện thời gian mô phỏng, kèm `ĐANG PHÁT: A` (chữ xanh), `ĐANG CHỜ...` hoặc `MẠNG RỖI`, và trạng thái từng nút (ví dụ `A: BACKOFF   C: NAV`).
- Dấu chấm nhảy theo từng khe 20 µs. Lúc không có tia nào (đang DIFS, backoff, chờ ACK), dấu chấm vẫn nhảy nghĩa là mô phỏng vẫn chạy, cứ đợi.

**Tốc độ hoạt hình:** mỗi khung chạy khoảng 1 giây, tia lan tới nút kề trong khoảng nửa giây (đặt trong `omnetpp.ini`, `signal*AnimationSpeed`). Lúc chỉ có DIFS, backoff thì Qtenv chạy nhanh qua. Muốn chậm/nhanh hơn nữa thì kéo thanh trượt tốc độ.

**Tia màu** (module `PacketRayVisualizer`):
- Khi một nút phát, một tia chạy từ nút đó tới **mọi nút lân cận trong tầm giải mã**.
- Đầu và đuôi tia đi theo trễ lan truyền và thời lượng khung thật.
- Tia tới nút đích dày hơn và có mũi tên.

| Màu tia | Khung |
|---|---|
| cam | RTS |
| tím | CTS |
| xanh dương | DATA |
| xanh lá | ACK |
| đỏ nét đứt | gói thu hỏng (va chạm / lỗi) |

**Màu và nhãn trên nút** (module `MacStateVisualizer`):

| Nhãn | Màu | Ý nghĩa |
|---|---|---|
| *(không chữ)* | xám | rỗi |
| `BACKOFF` | vàng | chờ DIFS và đếm lùi backoff |
| `FREEZE` | vàng sẫm | backoff đóng băng vì kênh bận |
| `BUSY` | cam | có gói chờ nhưng kênh bận, hoãn |
| `NAV` | cam đậm | hoãn theo NAV (trường Duration) |
| `TX` | xanh dương | đang phát |
| `RX` | xanh lá | đang thu |
| `WAIT ACK` / `WAIT CTS` | tím | chờ phản hồi |
| `ERROR` | đỏ | thu hỏng |
| `RETRY cw=63` | hồng | chờ phát lại, CW đã tăng |

Cả hai module chỉ quan sát signal của INET: không tạo message, không rút số ngẫu nhiên, không thay đổi kết quả.

## 3. 12 kịch bản

| # | Kịch bản | Luồng gửi | Cơ chế minh họa | Tài liệu |
|---|---|---|---|---|
| 01 | Kênh rỗi | A→B | DIFS + backoff → DATA → SIFS → ACK | [S01](docs/Scenario01_IdleChannel.md) |
| 02 | Kênh bận | A→B, C→B | cảm nhận kênh bận, hoãn, rồi DIFS + backoff | [S02](docs/Scenario02_BusyChannel.md) |
| 03 | Backoff ngẫu nhiên | A→B, C→B | số khe nhỏ thắng, bên kia đóng băng phần còn lại | [S03](docs/Scenario03_RandomBackoff.md) |
| 04 | Va chạm | A→B, C→B | trùng khe → va chạm, hết giờ ACK, CW 31→63 | [S04](docs/Scenario04_Collision.md) |
| 05 | Nút ẩn | A→C, D→C | A, D không nghe nhau → va chạm tại C | [S05](docs/Scenario05_HiddenTerminal.md) |
| 06 | Nút lộ | B→A, C→D | C nghe B nên hoãn dù đích là D | [S06](docs/Scenario06_ExposedTerminal.md) |
| 07 | RTS/CTS | A→C, D→C | D nghe CTS của C → NAV, hết va chạm | [S07](docs/Scenario07_RTS_CTS.md) |
| 08 | Va chạm RTS | A→B, C→B | va chạm khung RTS ngắn thay vì DATA dài | [S08](docs/Scenario08_RTSCollision.md) |
| 09 | Mất ACK | A→B | hết giờ ACK, phát lại cùng số thứ tự, lọc bản trùng | [S09](docs/Scenario09_ACKLoss.md) |
| 10 | Gần–xa | A→B, C→B | máy thu khóa vào tín hiệu tới trước (riêng S10: A 40 mW, C 10 mW) | [S10](docs/Scenario10_NearFar.md) |
| 11 | Trễ lan truyền | A→B, C→B | δ < τ ≈ 1,74 µs → va chạm; δ > τ → hoãn kịp | [S11](docs/Scenario11_PropagationDelay.md) |
| 12 | Tải nặng | A, B, D → C | tranh chấp liên tục; D ẩn phát đè | [S12](docs/Scenario12_Saturation.md) |

Mỗi tài liệu có hai ảnh lý thuyết vẽ bằng TikZ:
- **giản đồ ngang** (`docs/img/SXX_theory.png`): topo cùng trục thời gian của từng nút;
- **giản đồ nguồn–đích** (`docs/img/SXX_ladder.png`): mỗi nút một cột dọc, mỗi khung là một dải xiên từ bên phát sang bên nhận, DIFS, SIFS, backoff là ô nhỏ bên cột.

Mỗi tài liệu cũng có các bước mô phỏng chạy lần lượt. Thời điểm trong các bước lấy từ log thật ở `results/timelines/`.

## 4. Cách chạy

### Nhấp đúp file trong `chay_kich_ban/` (dễ nhất)

Hướng dẫn chi tiết cho từng kịch bản (xem gì, kết quả mong đợi): [chay_kich_ban/HUONG_DAN.md](chay_kich_ban/HUONG_DAN.md).

| File | Kịch bản |
|---|---|
| `S01_IdleChannel.cmd` … `S09_ACKLoss.cmd` | S01–S09 |
| `S10a_NearFar_0.1us.cmd` / `S10b_NearFar_1.2us.cmd` | S10: tín hiệu mạnh tới trước / tín hiệu yếu tới trước |
| `S11a_PropagationDelay_1us.cmd` / `S11b_PropagationDelay_10us.cmd` | S11: δ < τ / δ > τ |
| `S12_Saturation.cmd` | S12, lượt 3 nguồn, tải bão hòa |

Qtenv mở lên, bấm **Run**. Các file dùng OMNeT++ tại `C:\omnetpp`; cài chỗ khác thì sửa dòng `set "OPP=..."` trong `chay_kich_ban/_chay.cmd`.

### Từ dòng lệnh

Trong cửa sổ OMNeT++ (`mingwenv`), tại thư mục này:

```bash
./run.sh                                     # Qtenv, chọn kịch bản trong hộp thoại
./run.sh Qtenv Scenario05_HiddenTerminal
./run.sh Cmdenv Scenario10_NearFar -r 1      # lượt 1 = offset 1,2 µs
```

Từ Git Bash (thư mục cha `D:/MMT`):

```bash
tools/opp.sh /d/MMT/CSMA_CA_Education 'sh run.sh Qtenv Scenario07_RTS_CTS'
```

Kết quả ghi vào `results/<Config>/`. Kịch bản S01–S11 có thêm `.elog`, mở trong OMNeT++ IDE để xem Sequence Chart.

### Tạo lại diễn biến và ảnh lý thuyết

```bash
tools/opp.sh /d/MMT/CSMA_CA_Education/simulations 'sh ../analysis/timelines.sh'   # -> results/timelines/*.txt
python analysis/theory_figs.py                                                    # -> docs/img/SXX_theory.png (cần xelatex, PyMuPDF)
python analysis/ladder_figs.py                                                    # -> docs/img/SXX_ladder.png
python analysis/write_docs.py                                                     # -> docs/ScenarioXX.md
```

### Build lại thư viện `src/libcsmaedu.dll` (chỉ khi sửa C++)

```bash
tools/opp.sh /d/MMT/CSMA_CA_Education/src 'bash build.sh'
```

## 5. Cấu trúc thư mục

```text
CSMA_CA_Education/
├── README.md
├── run.sh                      # ./run.sh [Qtenv|Cmdenv] [Config] [tham số]
├── chay_kich_ban/              # mỗi kịch bản một file .cmd, nhấp đúp là chạy
├── simulations/
│   ├── CSMA4Nodes.ned          # mạng 4 nút + 2 module hiển thị
│   └── omnetpp.ini             # topo chung + 12 [Config Scenario01..12]
├── src/
│   ├── PacketRayVisualizer.*   # tia màu RTS/CTS/DATA/ACK
│   ├── MacStateVisualizer.*    # màu/nhãn trạng thái MAC + thanh trạng thái
│   └── build.sh
├── docs/
│   ├── Scenario01..12_*.md     # tài liệu từng kịch bản
│   └── img/SXX_theory.png, SXX_ladder.png   # giản đồ ngang và cột dọc (TikZ)
├── analysis/
│   ├── timelines.sh, timeline.py   # rút diễn biến từ log Cmdenv
│   ├── theory_figs.py, ladder_figs.py   # vẽ giản đồ ngang / cột dọc
│   ├── write_docs.py               # sinh 12 tài liệu kịch bản
│   └── run_check.sh                # chạy Cmdenv mọi lượt S01–S11
└── results/timelines/*.txt     # diễn biến thật của từng lượt minh họa
```

## 6. Giới hạn cần biết (INET 4.7.0)

- **NAV của chính nút phát:** INET đặt NAV theo trường Duration của cả khung RTS/DATA mà chính nút vừa phát. Sau va chạm, nút phải đợi hết NAV này dù đã hết giờ chờ ACK/CTS, nên khoảng trống sau va chạm dài hơn (S04 thêm ~92 µs với DATA, S08 thêm ~728 µs với RTS). Bên đang trao đổi cũng có thể hiện NAV ngắn trong SIFS.
- **NAV ưu tiên hơn FREEZE:** khi backoff đang đóng băng mà NAV còn hiệu lực, nút hiện **NAV** (cam đậm). **FREEZE** chỉ hiện khi đóng băng vì đang nghe khung mà chưa có NAV, hoặc NAV đã hết; ví dụ khi đang thu DATA của nút khác. Thu xong DATA/RTS có thể làm nhãn chuyển từ FREEZE sang NAV, nhưng backoff vẫn đóng băng.
- **Không có bắt tín hiệu muộn:** máy thu đã khóa vào tín hiệu tới trước thì không chuyển sang tín hiệu mạnh hơn tới sau (thấy rõ ở S10b).
- **RTS phát ở 11 Mbit/s** (dài ~207 µs) vì INET chọn tốc độ bắt buộc nhanh nhất cho RTS. CTS và ACK vẫn 1 Mbit/s (~304 µs).
- **Phát cùng thời điểm:** S04, S08, S12 đặt `sameTransmissionStartTimeCheck = "ignore"` để hai nút được phát đúng cùng lúc. Việc này không ảnh hưởng tới phép tính nhiễu/SNIR.
- **S09** làm kém riêng bộ thu của A (`Ieee80211NistErrorModel`, `snirOffset = -29.5dB`) để ACK hỏng. Đây là lỗi có kiểm soát, không phải va chạm.
- **S06:** topo này không có lượt đối chứng "C bỏ qua B": C giải mã được B, và tín hiệu D tới C còn yếu hơn tín hiệu B.
- **S10:** chỉ riêng kịch bản này đổi công suất phát (A 40 mW, C 10 mW), để chênh lệch tại B đủ lớn (10,8 dB) cho B nhận được tín hiệu mạnh.
