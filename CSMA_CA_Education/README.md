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
- Bốn loại khung dài gần bằng nhau trên kênh, để hoạt hình đều nhịp: DATA 100 B ở 11 Mbit/s ≈ 312 µs, ACK và CTS ở 1 Mbit/s ≈ 304 µs, RTS ở 2 Mbit/s ≈ 272 µs.
- Khe 20 µs, SIFS 10 µs, DIFS 50 µs, CW 31…1023.
- **RTS/CTS bật cho mọi kịch bản** (`rtsThreshold = 0B`): mỗi gói đi đủ DIFS + backoff → RTS → CTS → DATA → ACK; nút nghe được RTS/CTS đặt NAV, nút đang backoff thì đóng băng (FREEZE).

## 2. Hiển thị trong Qtenv

**Thanh trạng thái trắng** ở đầu khung:
- Hiện thời gian mô phỏng, kèm `ĐANG PHÁT: A` (chữ xanh), `ĐANG CHỜ...` hoặc `MẠNG RỖI`, và trạng thái cả 4 nút cùng lúc, kèm đích nút đó đang muốn phát (ví dụ `A: BACKOFF [muốn phát→B]   C: NAV [muốn phát→B]   D: rỗi`).
- Dưới tên mỗi nút có dòng thứ hai: `muốn phát → X` (có gói trong hàng đợi MAC chờ gửi cho X, ghi số gói nếu nhiều hơn 1) hoặc `không có gói`. Log Cmdenv ghi dòng `[QUEUE] A B t=...` mỗi lần giá trị này đổi.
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

| Nhãn (dòng 1, có đồng hồ) | Màu | Ý nghĩa |
|---|---|---|
| *(không chữ)* | xám | rỗi |
| `DIFS còn 30 µs, rồi 15 khe` | vàng | kênh rỗi, đang đợi hết DIFS (EIFS nếu vừa thu hỏng) |
| `BACKOFF còn 12 khe` | vàng | đếm lùi backoff, mỗi khe 20 µs |
| `FREEZE, giữ 17 khe` | vàng sẫm | backoff đóng băng vì kênh bận, giữ số khe còn lại |
| `BUSY (kênh bận)` | cam | có gói chờ nhưng kênh bận, hoãn |
| `NAV còn 650 µs` | cam đậm | hoãn theo NAV (trường Duration của RTS/CTS/DATA nghe được) |
| `SIFS` | tím | khoảng SIFS giữa các khung của chính trao đổi mình |
| `TX RTS` / `TX CTS` / `TX DATA` / `TX ACK` | xanh dương | đang phát khung đó |
| `RX` | xanh lá | đang thu |
| `WAIT CTS, hết giờ sau 180 µs` / `WAIT ACK, …` | tím | chờ phản hồi; hết giờ = SIFS + 1 khe + 192 µs PLCP = 222 µs sau cuối RTS/DATA (nếu lúc đó đang thu thì đợi thu xong) |
| `ERROR (thu hỏng)` | đỏ | thu hỏng |
| `CTS TIMEOUT` / `ACK TIMEOUT` (+ nguyên nhân) | hồng / theo trạng thái | đã hết giờ chờ CTS/ACK; dòng dưới là đồng hồ NAV/DIFS/backoff của lần phát lại |
| `cw=63` | | CW đã tăng sau hết giờ |

Khi có nút đang hoạt động, Qtenv chạy chậm đều (1 s thật ≈ 333 µs mô phỏng) để đọc kịp đồng hồ; mạng rỗi thì chạy nhanh qua. Log Cmdenv có thêm dòng `[BACKOFF]` (số khe, IFS, thời điểm hết backoff) và `[TIMEOUT]` (nút, CTS/ACK), `timeline.py` đưa vào `results/timelines/`, `verify_scenarios.py` kiểm theo quy tắc của INET.

Cả hai module chỉ quan sát signal của INET: không tạo message, không rút số ngẫu nhiên, không thay đổi kết quả.

## 3. 12 kịch bản

| # | Kịch bản | Luồng gửi | Cơ chế minh họa | Tài liệu |
|---|---|---|---|---|
| 01 | Kênh rỗi | A→B | DIFS + backoff → RTS → CTS → DATA → ACK | [S01](docs/Scenario01_IdleChannel.md) |
| 02 | Kênh bận | A→B, C→B | cảm nhận kênh bận, hoãn, rồi DIFS + backoff | [S02](docs/Scenario02_BusyChannel.md) |
| 03 | Backoff ngẫu nhiên | A→B, C→B | số khe nhỏ thắng, bên kia đóng băng phần còn lại | [S03](docs/Scenario03_RandomBackoff.md) |
| 04 | Va chạm | A→B, C→B | trùng khe → va chạm RTS, hết giờ CTS, CW 31→63 | [S04](docs/Scenario04_Collision.md) |
| 05 | Nút ẩn | A→C, D→C | A, D không nghe nhau → va chạm RTS tại C; sau đó CTS của C báo NAV cho A | [S05](docs/Scenario05_HiddenTerminal.md) |
| 06 | Nút lộ | B→A, C→D | C nghe B nên hoãn dù đích là D | [S06](docs/Scenario06_ExposedTerminal.md) |
| 07 | RTS/CTS | A→C, D→C | D nghe CTS của C → NAV, hết va chạm | [S07](docs/Scenario07_RTS_CTS.md) |
| 08 | Va chạm RTS | A→B, C→B | cùng phát RTS không cần trùng khe (backoff 0) → hết giờ CTS | [S08](docs/Scenario08_RTSCollision.md) |
| 09 | Mất ACK | A→B | hết giờ ACK, làm lại RTS/CTS/DATA cùng số thứ tự, lọc bản trùng | [S09](docs/Scenario09_ACKLoss.md) |
| 10 | Gần–xa | A→B, C→B | máy thu khóa vào tín hiệu tới trước (riêng S10: A 40 mW, C 10 mW) | [S10](docs/Scenario10_NearFar.md) |
| 11 | Trễ lan truyền | A→B, C→B | δ < τ ≈ 1,74 µs → va chạm; δ > τ → hoãn kịp | [S11](docs/Scenario11_PropagationDelay.md) |
| 12 | Tải nặng | A, B, D → C | tranh chấp liên tục; RTS của D ẩn va chạm, D bị bỏ đói | [S12](docs/Scenario12_Saturation.md) |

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

Qtenv mở lên, bấm **Run**. Lần đầu sau khi clone cần nhấp đúp `setup.cmd` ở thư mục gốc repo (xem [README gốc](../README.md#cài-đặt)). Các file tự tìm OMNeT++ ở `C:\omnetpp`, `C:\omnetpp-6.5.0`, `D:\omnetpp`…; cài chỗ khác thì đặt biến môi trường `OMNETPP_ROOT`.

### Từ dòng lệnh

Trong cửa sổ OMNeT++ (`mingwenv`), tại thư mục này:

```bash
./run.sh                                     # Qtenv, chọn kịch bản trong hộp thoại
./run.sh Qtenv Scenario05_HiddenTerminal
./run.sh Cmdenv Scenario10_NearFar -r 1      # lượt 1 = offset 1,2 µs
```

Từ Git Bash (thư mục gốc repo):

```bash
tools/opp.sh "$PWD/CSMA_CA_Education" 'sh run.sh Qtenv Scenario07_RTS_CTS'
```

Kết quả ghi vào `results/<Config>/`. Kịch bản S01–S11 có thêm `.elog`, mở trong OMNeT++ IDE để xem Sequence Chart.

### Tạo lại diễn biến và ảnh lý thuyết

```bash
../tools/opp.sh "$PWD/simulations" 'sh ../analysis/timelines.sh'   # -> results/timelines/*.txt
python analysis/theory_figs.py                                                    # -> docs/img/SXX_theory.png (cần xelatex, PyMuPDF)
python analysis/ladder_figs.py                                                    # -> docs/img/SXX_ladder.png
python analysis/write_docs.py                                                     # -> docs/ScenarioXX.md
```

### Build lại thư viện `src/libcsmaedu.dll` (chỉ khi sửa C++)

```bash
../tools/opp.sh "$PWD/src" 'bash build.sh'      # chạy tại CSMA_CA_Education/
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
│   ├── EduDcf.ned, CtrlRateSelection.*   # DCF của INET, RTS theo controlFrameBitrate
│   ├── NavCtsPolicy.*          # trả CTS khi NAV hết (theo chuẩn), không xét kênh vật lý
│   └── build.sh
├── docs/
│   ├── Scenario01..12_*.md     # tài liệu từng kịch bản
│   └── img/SXX_theory.png, SXX_ladder.png   # giản đồ ngang và cột dọc (TikZ)
├── analysis/
│   ├── timelines.sh, timeline.py   # rút diễn biến từ log Cmdenv
│   ├── theory_figs.py, ladder_figs.py   # vẽ giản đồ ngang / cột dọc
│   ├── write_docs.py               # sinh 12 tài liệu kịch bản
│   ├── s12_table.py                # bảng thông lượng S12 cho báo cáo
│   └── run_check.sh                # chạy Cmdenv mọi lượt S01–S11
└── results/timelines/*.txt     # diễn biến thật của từng lượt minh họa
```

## 6. Giới hạn cần biết (INET 4.7.0)

- **NAV của chính nút phát:** INET đặt NAV theo trường Duration của cả khung RTS/DATA mà chính nút vừa phát. Sau va chạm, nút phải đợi hết NAV này dù đã hết giờ chờ CTS, nên sau mỗi CTS TIMEOUT có khoảng lặng ~728 µs (S04, S05, S08, S10b, S11a, S12). Trong SIFS của chính trao đổi, nhãn hiện `SIFS` chứ không phải NAV.
- **Không dùng EIFS sau khi thu hỏng phản hồi:** chuẩn 802.11 dùng EIFS sau khung thu hỏng. Ở S09, A thu hỏng ACK đúng lúc đang chờ ACK; INET hủy trao đổi rồi cho A chờ **DIFS** (bộ tranh chấp đang rỗi nên bỏ qua sự kiện thu hỏng). Nút không tham gia trao đổi vẫn dùng EIFS bình thường.
- **Không xóa NAV khi RTS không có CTS:** chuẩn cho phép nút đã đặt NAV theo RTS xóa NAV nếu không thấy khung tiếp theo sau 2·SIFS + CTS + PHY-RXSTART + 2 khe. INET 4.7.0 không làm việc này, nên khi RTS va chạm (S05, S12) nút nghe RTS vẫn giữ NAV tới hết Duration của RTS (~950 µs).
- **Hết giờ CTS/ACK có ba nguyên nhân:** không bắt đầu thu khung nào trong 222 µs (`reason=timeout`), thu được phản hồi nhưng hỏng (`rxerror`, S09), hoặc thu được khung khác (`unexpected`, S10a: C nghe CTS gửi A). Log `[TIMEOUT]` ghi rõ nguyên nhân.
- **NAV khi nghe lén:** Nút đã nghe RTS/CTS/DATA của một cặp khác giữ nhãn **NAV** suốt trao đổi đó, kể cả lúc đang thu khung kế tiếp (không nhảy sang RX).
- **NAV ưu tiên hơn FREEZE:** khi backoff đang đóng băng mà NAV còn hiệu lực, nút hiện **NAV** (cam đậm). **FREEZE** chỉ hiện khi đóng băng vì đang nghe khung mà chưa có NAV, hoặc NAV đã hết; ví dụ khi đang thu DATA của nút khác. Thu xong DATA/RTS có thể làm nhãn chuyển từ FREEZE sang NAV, nhưng backoff vẫn đóng băng.
- **Không có bắt tín hiệu muộn:** máy thu đã khóa vào tín hiệu tới trước thì không chuyển sang tín hiệu mạnh hơn tới sau (thấy rõ ở S10b).
- **Tốc độ RTS:** INET gốc luôn phát RTS ở 11 Mbit/s (~207 µs), bỏ qua `controlFrameBitrate`. Dự án dùng `EduDcf` (bản sao `Dcf` của INET, chỉ thay `rateSelection` bằng `CtrlRateSelection` trong `src/`) để RTS theo `controlFrameBitrate = 2Mbps` (~272 µs). Không chọn 1 Mbit/s vì khi đó RTS quá bền, B vẫn giải mã được RTS của A ở S08 (không còn va chạm).
- **Luôn backoff khi gói tới kênh rỗi (S01–S07, S09, S12):** chuẩn 802.11 (mục 10.3.4.2) cho phép nút phát ngay nếu kênh đã rỗi ít nhất DIFS lúc gói tới; chỉ khi kênh bận (hoặc ngay sau một lần phát) mới phải rút backoff. Các kịch bản này đặt `backoffOptimization = false` để lần truy nhập nào cũng đi đủ DIFS + backoff (cách trình bày của Tanenbaum), nhờ đó thấy được đếm lùi, đóng băng và trùng khe. S08, S10, S11 bật `backoffOptimization = true` để thấy hành vi phát ngay theo chuẩn.
- **Phát cùng thời điểm:** S04, S08, S12 đặt `sameTransmissionStartTimeCheck = "ignore"` để hai nút được phát đúng cùng lúc. Việc này không ảnh hưởng tới phép tính nhiễu/SNIR.
- **Điều kiện trả CTS:** INET gốc chỉ trả CTS khi kênh vật lý và NAV đều rỗi; chuẩn 802.11 chỉ xét NAV. Ở S10a, B thu được RTS của A trong khi tín hiệu C vẫn còn trên kênh, nên INET gốc không trả CTS. `NavCtsPolicy` (trong `src/`, gán qua `ctsPolicy.typename`) dùng đúng quy tắc của chuẩn.
- **S09** làm kém riêng bộ thu của A (`Ieee80211NistErrorModel`, `snirOffset = -28.5dB`, `seed-set = 14`) để hỏng ACK. CTS và ACK cùng tốc độ nên có cùng xác suất hỏng; hạt giống 14 chọn lượt mà CTS tới được còn ACK thì hỏng. Đây là lỗi có kiểm soát, không phải va chạm.
- **S06:** topo này không có lượt đối chứng "C bỏ qua B": C giải mã được B, và tín hiệu D tới C còn yếu hơn tín hiệu B.
- **S10:** chỉ riêng kịch bản này đổi công suất phát (A 40 mW, C 10 mW), để chênh lệch tại B đủ lớn (10,8 dB) cho B nhận được tín hiệu mạnh.
