# Scenario09_ACKLoss — Mất khung ACK và loại bỏ gói trùng (Duplicate Removal)

## 1. Tên kịch bản

- **Tên cấu hình trong `simulations/omnetpp.ini`:** `Scenario09_ACKLoss` (kế thừa `Scenario01_IdleChannel`)
- **Tên tiếng Việt:** Mất khung ACK — truyền lại cùng số thứ tự MAC (`Retry = 1`), phía nhận loại bỏ bản trùng và vẫn gửi lại ACK
- **Mạng dùng chung:** `CSMA4Nodes` (`simulations/CSMA4Nodes.ned`, 4 nút `AdhocHost`: A, B, C, D)

## 2. Mục đích

- Minh họa cơ chế **đảm bảo độ tin cậy ở lớp MAC (ARQ Stop-and-Wait)** khi khung **DATA đã tới B thành công**, nhưng khung **ACK phản hồi bị hỏng/mất** trên đường về A.
- Cho thấy rõ ràng toàn bộ chuỗi xử lý chuẩn IEEE 802.11:
  1. A không nhận được ACK nên hết thời gian chờ (**`startRxTimeout`**) và truyền lại khung DATA với **cùng `sequenceNumber` ở header MAC** nhưng bật cờ **`Retry = true` (`1`)**.
  2. B nhận bản truyền lại, bộ lọc trùng lặp (`LegacyDuplicateRemoval`) phát hiện trùng `(Sequence Number, Fragment, Retry)` và **hủy gói trùng** (`Dropping duplicate packet`) để **tầng ứng dụng `UdpSink` của B chỉ nhận đúng 1 gói**.
  3. Dù hủy bản trùng ở tầng chuyển lên, B **vẫn phải gửi lại khung ACK** để A biết dữ liệu đã đến và dừng truyền lại.

## 3. Sơ đồ topology

Bốn nút nằm thẳng hàng trên trục $y = 250\text{ m}$ giống `Scenario01_IdleChannel` ($d(A,B) = 300\text{ m}$); chỉ riêng máy thu của A được đặt mô hình lỗi có kiểm soát để đánh hỏng ACK đầu tiên:

```text
  x = 100 m                    x = 400 m            x = 700 m            x = 1000 m
    [ A ] ===1. DATA (seq=1, Retry=0)===> [ B ]       [ C ]                [ D ]
    [ A ] <==2. ACK #1 (HỎNG HEADER!)==== [ B ]     (Thụ động,           (Thụ động,
      |                                   (Đã giao   chỉ nghe)            chỉ nghe)
      | startRxTimeout (t = 4,300 ms)      gói lên
      v                                    UdpSink)
    [ A ] ===3. DATA (seq=1, Retry=1)===> [ B ]
                                          (Phát hiện trùng -> Dropping duplicate packet!)
    [ A ] <==4. ACK #2 (THÀNH CÔNG)====== [ B ] (Vẫn gửi ACK #2 để A ngừng retry!)

  |<--------- 300 m ---------->|<--- 300 m --->|<--- 300 m --->|

  Lưu ý mô hình lỗi có kiểm soát:
  - Chỉ receiver của A dùng Ieee80211NistErrorModel với snirOffset = -29,5 dB và
    separateReceptionParts = true (mọi khung đi vào A chỉ là WlanAck từ B).
  - Receiver của B, C, D giữ mặc định; B giải mã cả hai DATA hoàn toàn bình thường (Pr = 21,74 pW).
```

## 4. Vị trí và vai trò của 4 nút

Tọa độ kế thừa từ `[General]` / `Scenario01_IdleChannel` trong `simulations/omnetpp.ini`:

| Nút | Tọa độ `(x, y, z)` (m) | Ứng dụng cấu hình | Vai trò trong kịch bản |
|---|---|---|---|
| **A** | `(100, 250, 0)` | `UdpSink` (`app[0]`) + `UdpBasicApp` (`app[1]`, đích `B:5000`, `packetName = "ACKLoss-A"`, `startTime = 1 ms`, `stopTime = 2 ms`) | Nút phát 1 gói UDP `500 B`; máy thu có lỗi có kiểm soát (`snirOffset = -29,5 dB`, `separateReceptionParts = true`); gắn `pcapRecorder[0]` để ghi header MAC thực (`seq`, `Retry`). |
| **B** | `(400, 250, 0)` | `UdpSink` (`app[0]`, cổng 5000) | Nút nhận; giải mã DATA lần 1 (giao lên UDP, gửi ACK 1), giải mã DATA lần 2 (loại bỏ bản trùng ở MAC, vẫn gửi ACK 2). |
| **C** | `(700, 250, 0)` | `UdpSink` (`app[0]`, cổng 5000) | Nút thụ động, không phát; máy thu giữ mặc định. |
| **D** | `(1000, 250, 0)` | `UdpSink` (`app[0]`, cổng 5000) | Nút thụ động, không phát; máy thu giữ mặc định. |

## 5. Tham số cấu hình

Trích từ `[General]`, `[Config Scenario01_IdleChannel]` và `[Config Scenario09_ACKLoss]` trong `simulations/omnetpp.ini`:

| Nhóm | Tham số | Giá trị | Ghi chú |
|---|---|---|---|
| Mô phỏng | `sim-time-limit` | `20 ms` | Đủ cho 1 lần truyền, mất ACK, truyền lại và nhận ACK 2 |
| Mô phỏng | `seed-set` | **`10`** | Đã chọn qua quét seed 0–15 để mất đúng ACK 1 ở header và ACK 2 thành công |
| Mô phỏng | `**.cmdenv-log-level` | `detail` | Ghi chi tiết header MAC, lỗi PHY header, timeout và duplicate drop |
| Lớp vật lý | Mô hình radio chung | `Ieee80211ScalarRadio`, `FreeSpacePathLoss`, `20 mW` | `sensitivity = -85 dBm`, `energyDetection = -88 dBm`, `snirThreshold = 4 dB` |
| Lỗi có kiểm soát (chỉ A) | `*.A.wlan[0].radio.receiver.errorModel.typename` | **`Ieee80211NistErrorModel`** | Dùng NIST thay cho `StochasticErrorModel` (xem giải thích ở Mục 10) |
| Lỗi có kiểm soát (chỉ A) | `*.A.wlan[0].radio.receiver.errorModel.snirOffset` | **`-29.5 dB`** | Suy giảm SNIR đầu vào mô hình xác suất lỗi chỉ tại máy thu của A |
| Lỗi có kiểm soát (chỉ A) | `*.A.wlan[0].radio.separateReceptionParts` | **`true`** | Nhận tách phần PHY header/data để hỏng header thật sự gây `startRxTimeout` |
| Lớp MAC | Chuẩn, tốc độ, CW, RTS | 802.11b (`2 Mbps` DATA, `1 Mbps` ACK), `cwMin = 31`, `cwMax = 1023`, `rtsThreshold = 3000 B` | `backoffOptimization = false` |
| Ghi header (chỉ A) | `pcapRecorder[0]` + `checksumMode` / `fcsMode` | `${resultdir}/ACKLoss-A.pcap`, `"computed"` | Quan sát trực tiếp `sequenceNumber` và `retry` trong `Ieee80211DataHeader` |
| Ứng dụng | Luồng A → B | `packetName = "ACKLoss-A"`, `500 B`, `startTime = 1 ms`, `stopTime = 2 ms` | Sinh đúng `1` gói UDP (`ACKLoss-A-0`) |

## 6. Trình tự hoạt động của giao thức

<!-- fig:theory -->
![Giản đồ lý thuyết S09](img/S09_theory.png)

*Giản đồ lý thuyết (vẽ mới bằng TikZ, `analysis/theory_figs.py`): trình tự theo kết quả mô phỏng, trục thời gian không theo tỉ lệ.*
<!-- /fig -->


Diễn biến thực đo theo log trong `analysis/verify_g3_reliab.md`:

```text
Thời gian (ms)   A (100 m, lỗi chỉ ở receiver)           B (400 m, receiver chuẩn)
--------------   -----------------------------           -------------------------
1,000            Sinh gói ACKLoss-A-0 (500 B)
                 -> DIFS + backoff
1,630            Phát DATA lần 1 (Ieee80211DataHeader:   Bắt đầu thu DATA lần 1
                 sequenceNumber = 1, retry = false)
4,079            Kết thúc DATA -> WAIT ACK               Thu xong DATA lần 1 thành công
                                                         -> Giao lên B.app[0] (gói #1)
                                                         -> Chờ SIFS (10 us)
4,089001         Bắt đầu thu ACK #1                      Phát WlanAck #1 (304 us)
4,282001         Reception ended: unsuccessfully
                 cho WlanAck #1 (phần HEADER,
                 power = 21,7398 pW)
4,300000         startRxTimeout (ACK timeout!)
                 -> Retrying frame ACKLoss-A-0
                 (CW tăng, rút backoff mới)
4,744001         Truyền lại DATA lần 2 (cùng             Bắt đầu thu DATA lần 2
                 sequenceNumber = 1, retry = true)
7,193002         Kết thúc DATA -> WAIT ACK               Thu xong DATA lần 2 thành công
                                                         -> recipientMacDataService:
                                                            "Dropping duplicate packet ACKLoss-A-0"
                                                         -> KHÔNG đẩy lên B.app[0]!
7,203002         Bắt đầu thu ACK #2                      Vẫn phát WlanAck #2 (304 us)
7,508003         Reception ended: successfully
                 cho WlanAck #2 (phần DATA) -> xong!
20,000           packetSent = 1                          B.app[0]: received 1 packets
                                                         packetDropDuplicateDetected = 1
```

## 7. Hướng dẫn chạy mô phỏng

- **Trong cửa sổ OMNeT++ (`mingwenv`) tại `CSMA_CA_Education`:**
  ```sh
  ./run.sh Qtenv Scenario09_ACKLoss
  ```
  (Hoặc `./run.sh` rồi chọn `Scenario09_ACKLoss`; chạy Cmdenv bằng `./run.sh Cmdenv Scenario09_ACKLoss`.)
- **Từ Git Bash:**
  ```sh
  ../tools/opp.sh /d/MMT/CSMA_CA_Education 'sh run.sh Qtenv Scenario09_ACKLoss'
  ```
- **Xem Sequence Chart & PCAP:**
  - Mở `results/Scenario09_ACKLoss/*.elog` trong OMNeT++ IDE để theo dõi hai lần gửi DATA, hai lần gửi ACK, sự kiện `startRxTimeout` ở `4,300 ms` và lần loại bỏ gói trùng tại `7,193 ms`.
  - File `results/Scenario09_ACKLoss/ACKLoss-A.pcap` lưu hai khung DATA do A phát ra; lưu ý về bố cục trường Sequence Control của INET ở Mục 10.

## 8. Các sự kiện cần quan sát trong Qtenv

- **Vùng vô tuyến:**
  - *(Để gọn, mặc định không vẽ vòng tròn ở kịch bản này; muốn xem thì thêm `--*.visualizer.mediumVisualizer.displayCommunicationRanges=true` khi chạy.)* Vòng tròn xanh quanh A và B (`displayCommunicationRanges = true`, **vùng giải mã** $\approx 790\text{ m}$) phủ kín lẫn nhau (`300 m < 790 m`).
  - **Vùng cảm nhận sóng mang** ($\approx 1115\text{ m}$, `-88 dBm`) **không được vẽ** trong Qtenv (`displayInterferenceRanges = false` vì vùng nhiễu INET ~14 km đã tắt).
- **Trạng thái và màu sắc trên các nút (`MacStateVisualizer`, nhãn ngắn, đối chiếu tên đầy đủ ở README mục 8):**
  - `t = 1,630 ms`: A chuyển `TRANSMITTING` (xanh dương — `dodgerblue`), B chuyển `RECEIVING` (xanh lá — `limegreen`).
  - `t ≈ 4,079 ms`: A chuyển `WAIT ACK` (tím — `mediumpurple`); mũi tên `dataLinkVisualizer` xuất hiện từ A sang B báo hiệu gói đã đến đích thành công ngay lần đầu!
  - `t = 4,089 ms`: B chuyển `TRANSMITTING` (xanh dương) phát `ACK #1`. Tại `t = 4,282 ms`, sóng ACK tới A bị lỗi ở phần header nên A không nhận được ACK (xem log sự kiện `Reception ended: unsuccessfully ... HEADER`).
  - `t = 4,300 ms`: Hết `startRxTimeout`, A chuyển sang **`RETRANSMISSION`** (hồng đỏ — `lightcoral`) với `cw` tăng lên (xem giá trị trên nhãn nút / log), rồi phát lại DATA lúc `t = 4,744 ms` (`TRANSMITTING`, xanh dương).
  - `t = 7,193 ms`: B nhận xong bản DATA thứ hai và loại bỏ bản trùng tại `recipientMacDataService` (xem log "Dropping duplicate packet"), nhưng **ngay sau đó ở `t = 7,203 ms`** B vẫn chuyển `TRANSMITTING` (xanh dương) để gửi `ACK #2`.
  - `t = 7,508 ms`: A nhận thành công `ACK #2` và trở về `IDLE` (xám — `gray`). C và D chỉ thụ động nhận/nghe sóng, không bao giờ chuyển sang màu xanh dương.

<!-- fig:run -->
### Ảnh mô phỏng và diễn biến

![S09_ACKLoss](img/S09_ACKLoss.jpg)

*B gửi ACK cho bản phát lại (TX); A vẫn mang nhãn RETRY cw=63 vì đang ở lượt phát lại (cw đã nhân đôi).*

**Mô phỏng chạy lần lượt:**

1. t = 1,63 ms: A **TX** DATA (Retry = 0), B **RX**.
2. t ≈ 4,08 ms: mũi tên A → B, gói được giao lên ứng dụng của B; B **TX** ACK.
3. ACK tới A bị hỏng (lỗi có kiểm soát chỉ ở máy thu của A): A **RX** nhưng không nhận được ACK hợp lệ, hết giờ lúc 4,30 ms → **RETRY cw=63**.
4. t ≈ 4,74 ms: A **TX** lại cùng số thứ tự, cờ Retry = 1; B nhận nhưng loại bỏ vì trùng, vẫn gửi ACK.
5. t ≈ 7,51 ms: A nhận ACK lần 2 → xong. Ứng dụng của B chỉ nhận đúng 1 gói.
<!-- /fig -->

## 9. Kết quả dự kiến và kết quả kiểm thử thực tế

### Kết quả dự kiến

- B nhận đúng DATA lần 1 và chuyển lên `UdpSink`, nhưng ACK lần 1 bị lỗi tại máy thu của A dẫn tới ACK timeout (`startRxTimeout`).
- A truyền lại DATA với cùng MAC `sequenceNumber` và cờ `Retry = true`.
- B nhận bản truyền lại, phát hiện và hủy gói trùng ở lớp MAC (nên tầng ứng dụng vẫn chỉ có `1` gói), đồng thời gửi lại ACK lần 2 giúp A kết thúc giao dịch.

### Kết quả kiểm thử thực tế

Số liệu từ `analysis/verify_g3_reliab.md` và xác nhận chạy lại (`seed-set = 10`, `sim-time-limit = 20 ms`):

| Chỉ số / Sự kiện | Giá trị thực đo |
|---|---|
| `A.app[1].packetSent:count` | **`1`** (`ACKLoss-A-0`, `500 B`) |
| Lần phát DATA 1 (`t = 1,630 ms`) | `Ieee80211DataHeader`: **`sequenceNumber = 1`**, **`retry = false`** |
| Kết quả thu `WlanAck #1` tại A (`t = 4,282001 ms`) | `unsuccessfully` ở phần **`HEADER`** (`power = 21,7398 pW`) |
| Thời điểm `startRxTimeout` tại A | **`4,300000 ms`** → `Retrying frame ACKLoss-A-0` |
| Lần phát DATA 2 (`t = 4,744001 ms`) | `Ieee80211DataHeader`: **`sequenceNumber = 1`**, **`retry = true`** |
| Loại bỏ bản trùng tại B (`t = 7,193002 ms`) | `Dropping duplicate packet ACKLoss-A-0` (`packetDropDuplicateDetected:count = 1`) |
| Kết quả thu `WlanAck #2` tại A (`t = 7,508003 ms`) | `successfully` (phần `DATA`) |
| `B.app[0].packetReceived:count` | **`1`** (không bị nhân đôi gói ứng dụng) |

*Lưu ý về scalar:* Cả `B.wlan[0].mac.dcf.recipientMacDataService.packetDropDuplicateDetected:count` lẫn module MAC tổng đều ghi `1` — đây là cùng một sự kiện lan truyền signal trong cây module, **không cộng thành 2 gói trùng**.

Trích đoạn log thực tế (từ `analysis/verify_g3_reliab.md`):

```text
[t=0.00163 INFO CSMA4Nodes.A.pcapRecorder[0]] Recording packet, ... Ieee80211DataHeader, ... retry = false, ... sequenceNumber = 1
[t=0.004089000692 INFO CSMA4Nodes.B.wlan[0].radio] Transmission started: ... WlanAck ...
[t=0.004282001384 INFO CSMA4Nodes.A.wlan[0].radio] Reception ended: unsuccessfully for ... WlanAck ... HEADER ... power = 21.7398 pW
** Event #48  t=0.0043  on startRxTimeout ... in CSMA4Nodes.A.wlan[0].mac.dcf
[t=0.0043 INFO CSMA4Nodes.A.wlan[0].mac.dcf] Retrying frame ACKLoss-A-0.
[t=0.004744001384 INFO CSMA4Nodes.A.pcapRecorder[0]] Recording packet, ... Ieee80211DataHeader, ... retry = true, ... sequenceNumber = 1
[t=0.007193002076 WARN CSMA4Nodes.B.wlan[0].mac.dcf.recipientMacDataService] Dropping duplicate packet ... ACKLoss-A-0
[t=0.007203002076 INFO CSMA4Nodes.B.wlan[0].radio] Transmission started: ... WlanAck ...
[t=0.007508002768 INFO CSMA4Nodes.A.wlan[0].radio] Reception ended: successfully for ... WlanAck ... DATA
[t=0.02 INFO CSMA4Nodes.B.app[0]] CSMA4Nodes.B.app[0]: received 1 packets
```

## 10. Giải thích hiện tượng

- **Tại sao B vẫn phải gửi ACK cho một khung trùng đã bị hủy?** Trong giao thức xác nhận dương (Positive ACK), A chỉ dừng truyền lại khi nhận được ACK. Nếu B hủy khung trùng mà im lặng không gửi ACK, A sẽ lại hết `startRxTimeout` và tiếp tục truyền lại mãi cho đến khi chạm giới hạn retry (`shortRetryLimit` / `longRetryLimit`). Trong mã nguồn INET (`LegacyDuplicateRemoval.cc`), phía nhận luôn sinh ACK cho khung DATA hợp lệ trước (hoặc độc lập với) bước lọc bỏ bản trùng gửi lên tầng trên.
- **Nhận diện bản trùng dựa vào header MAC:** Nhờ A giữ nguyên `sequenceNumber = 1` ở header MAC (`Ieee80211DataHeader` — cần phân biệt với `ApplicationPacket.sequenceNumber = 0` ở tầng ứng dụng) và bật cờ `Retry = true`, bảng nhớ lịch sử nhận của `LegacyDuplicateRemoval` tại B nhận biết ngay đây là bản phát lại của khung đã nhận trước đó nên không giao thêm lần thứ hai cho `UdpSink`.
- **Các giới hạn kỹ thuật và lựa chọn mô phỏng (cần trình bày rõ):**
  1. **Lỗi có kiểm soát:** `Scenario09_ACKLoss` chủ động dùng `Ieee80211NistErrorModel` với `snirOffset = -29,5 dB` **chỉ trên máy thu của A** (làm giảm SNIR đầu vào công thức tính xác suất lỗi, không giảm công suất phát, không thêm nhiễu hay va chạm) để cô lập thuần túy hiện tượng mất ACK mà không làm hỏng DATA tới B.
  2. **Lý do dùng NIST thay `StochasticErrorModel`:** Trong bản INET 4.7.0 này, `StochasticErrorModel.cc::initialize()` không gọi `ErrorModelBase::initialize()`, gây lỗi thực thi `"Unknown corruption mode"` ngay lần hỏng khung đầu tiên; do đó dùng `Ieee80211NistErrorModel` có sẵn mà không sửa C++.
  3. **Lý do đặt `separateReceptionParts = true` trên A:** Khi ACK bị hỏng ở phần `HEADER` PHY, máy thu không báo nhận xong khung hỏng về MAC nên bộ định thời `startRxTimeout` tại `t = 4,300 ms` mới thật sự hết hạn (khác với chế độ nhận `WHOLE` có thể kết thúc phiên ngay khi thu xong khung hỏng). Ở lần ACK thứ hai, bộ định thời dự phòng tại `7,414001 ms` xảy ra khi A đang thu sóng ACK nên `Dcf::handleMessage()` không kích hoạt retry.
  4. **Lưu ý đọc file PCAP phụ trợ:** `Ieee80211MacHeaderSerializer.cc` của INET tuần tự hóa 4 bit fragment rồi 12 bit sequence theo thứ tự MSB-first, khác quy ước little-endian thông thường của Sequence Control; hãy đối chiếu trực tiếp trường `sequenceNumber = 1` trong log `pcapRecorder[0]`.

## 11. Câu hỏi dành cho sinh viên

1. Trong `Scenario09_ACKLoss`, tại sao B đã hủy gói DATA thứ hai (`Dropping duplicate packet`) nhưng vẫn phải gửi lại `WlanAck #2` cho A? Điều gì sẽ xảy ra nếu B không gửi `WlanAck #2`?
2. Bộ lọc trùng lặp `LegacyDuplicateRemoval` tại B dựa vào những trường nào trong header MAC (`Ieee80211DataHeader`) để nhận diện bản trùng? Tại sao không được nhầm `sequenceNumber = 1` của MAC với `sequenceNumber = 0` của gói ứng dụng?
3. Nếu tại `Scenario09_ACKLoss` không có cơ chế loại bỏ gói trùng ở lớp MAC mà tầng ứng dụng đang chạy UDP (không có số thứ tự kiểm soát trùng như TCP), `B.app[0]` sẽ nhận bao nhiêu gói? Điều đó gây hậu quả gì cho ứng dụng?
4. Giải thích ý nghĩa của hai tham số `snirOffset = -29.5 dB` và `separateReceptionParts = true` chỉ đặt trên máy thu của A. Tại sao kịch bản lại chỉ gắn hai tham số này cho A mà không gắn cho B?
5. So sánh sự khác nhau về trạng thái của nút nhận B sau lần truyền DATA đầu tiên trong hai trường hợp: va chạm DATA (`Scenario04_Collision`) và mất ACK (`Scenario09_ACKLoss`). Từ góc nhìn của nút phát A, hai sự cố này có biểu hiện giống nhau ở điểm nào?

---
*Tài liệu do Antigravity soạn từ kết quả mô phỏng đã chạy; Claude kiểm tra.*
