# Kiểm chứng g2_classic

Đã chạy OMNeT++ 6.5.0 + INET 4.7.0 bằng Cmdenv, ngày 06/12/2026. **Đạt cả bốn hiện tượng**, gồm hai lượt `cs=on,off` ở Scenario06. Chỉ ghi `simulations/g2_classic.ini`, báo cáo này và `results/**`; giữ nguyên mạng bốn nút và cấu hình chung.

## Tái lập

Từ Git Bash tại `D:/MMT`, lệnh đã chạy:

```bash
tools/opp.sh /d/MMT/CSMA_CA_Education/simulations 'bash ../results/run_g2.sh'
python CSMA_CA_Education/results/verify_g2.py
```

Script chạy từng tên cấu hình 05, 07, 06, 08 bằng lệnh sau, bỏ mã màu ANSI và lưu `results/<Config>.log`:

```bash
opp_run -u Cmdenv -f omnetpp.ini -f g2_classic.ini -c "$config" --cmdenv-express-mode=false
```

Scenario06 tự chạy cả `cs=on,off`; có thể chọn riêng bằng `-r 0` / `-r 1`. Các cấu hình đều `seed-set=0`, log detail, DATA 500 B ứng dụng, 2 Mbit/s; CTS/ACK 1 Mbit/s. PHY scalar/free-space 2.412 GHz, 20 mW, sensitivity -85 dBm, ED -88 dBm, SNIR tối thiểu 4 dB, nhiễu nền -110 dBm. Tọa độ bên dưới tính bằng mét, mọi nút có y=250, z=0. Log trích ghép thời điểm/module của event gần nhất với dòng thông báo; `[L...]` là số dòng trong log, `...` là phần lược bỏ.

## Scenario05_HiddenTerminal — Đạt

A=100, B=700, C=1300, D=5000; D chỉ có sink, không phát. RTS tắt (threshold 3000 B). A→B và C→B mỗi nguồn 3 gói; bắt đầu 1 / 1.8 ms, chu kỳ 3 ms, stopTime 7.1 / 7.9 ms; mô phỏng 50 ms, seed 0, backoffOptimization=false.

Friis: `Pr = 0.02 × (299792458/(4π × 2.412e9 × d))² W`. Với d=1200 m: 1.35873 pW = -88.669 dBm < -88 dBm; với d=600 m: 5.43494 pW = -82.648 dBm > -85 dBm. Log xác nhận cả hai công suất, nên A/C có thể tới B nhưng không cảm nhận nhau. DATA A [1.350,3.798] ms và C [1.850,4.298] ms chồng lấn; công suất tại B bằng nhau khiến giải mã thất bại. Sau đó `startRxTimeout` + `Data/Mgmt frame transmission failed` xác nhận ACK timeout, rồi CW tăng và truyền lại.

```text
t=0.001350000000 A.wlan[0].radio [L6309] Transmission started: (WirelessSignal)UdpBasicAppData-0 (2.448 ms 570 B) ... startTime = 0.00135, endTime = 0.003798
t=0.001354002769 C.wlan[0].radio [L6317] Reception started: not attempting (WirelessSignal)UdpBasicAppData-0 (2.448 ms 570 B) ... power = 1.35873 pW, centerFrequency = 2.412 GHz
t=0.001850000000 C.wlan[0].radio [L6361] Transmission started: (WirelessSignal)UdpBasicAppData-0 (2.448 ms 570 B) ... startTime = 0.00185, endTime = 0.004298
t=0.003800001385 B.wlan[0].radio [L6385] Reception ended: unsuccessfully for (WirelessSignal)UdpBasicAppData-0 (2.448 ms 570 B) ... power = 5.43494 pW, centerFrequency = 2.412 GHz
t=0.004020000000 A.wlan[0].mac.dcf [L6418] ** Event #50  t=0.00402  on startRxTimeout (omnetpp::cMessage)  in CSMA4Nodes.A.wlan[0].mac.dcf (Dcf, id=71)    8% completed  (8% total)
t=0.004020000000 A.wlan[0].mac.dcf [L6420] Data/Mgmt frame transmission failed
t=0.004020000000 A.wlan[0].mac.dcf [L6424] Starting contention: cw = 63, slots = 59, slotTime = 0.00002, ifs = 0.00005, eifs = 0.000364
t=0.004520000000 C.wlan[0].mac.dcf [L6452] Data/Mgmt frame transmission failed
t=0.004722000000 C.wlan[0].radio [L6471] Transmission started: (WirelessSignal)UdpBasicAppData-0 (2.448 ms 570 B) ... startTime = 0.004722, endTime = 0.00717
t=0.029688001385 B.app[0] [L6992] Received packet: (inet::Packet)UdpBasicAppData-0 (500 B) ...
```

Ở cửa sổ 50 ms: B nhận 3/6 gói (đều từ A); 12 lần DATA thất bại dẫn tới ACK timeout, 12 lần truyền lại DATA đã bắt đầu. Ba gói của C chưa được giao khi hết thời gian; một lần phát còn đang diễn ra. Không có drop do retry limit. Không gọi ba gói chưa tới là mất vĩnh viễn. Tại B có 7 reception `unsuccessfully`, 5 `ignoring`, 3 `successfully` đã kết thúc; `ignoring` không được cộng như một phép giải mã thất bại riêng.

## Scenario07_RTS_CTS — Đạt

`extends=Scenario05_HiddenTerminal`, cùng vị trí, lưu lượng, seed 0 và 50 ms; thay đổi cơ chế duy nhất là `rtsThreshold=0B`. A RTS → B CTS; C giải mã CTS và đặt NAV 2.772 ms tại 1.875002770 ms. C chỉ phát RTS đầu ở 4.701005540 ms, sau khi NAV hết và ACK kết thúc. DATA A được B nhận rồi ACK. RTS/CTS vẫn có thể va chạm: ở 8.372011080 / 8.432011080 ms hai RTS chồng lấn, gây hai CTS timeout; sau đó phục hồi.

```text
t=0.001350000000 A.wlan[0].radio [L6309] Transmission started: (WirelessSignal)RTS (207 us 26 B) ... startTime = 0.00135, endTime = 0.001557
t=0.001569001385 B.wlan[0].radio [L6352] Transmission started: (WirelessSignal)CTS (304 us 20 B) ... startTime = 0.001569001385, endTime = 0.001873001385
t=0.001875002770 C.wlan[0].radio [L6411] Reception ended: successfully for (WirelessSignal)CTS (304 us 20 B) ... power = 5.43494 pW, centerFrequency = 2.412 GHz
t=0.001875002770 C.wlan[0].mac [L6424] Setting NAV to 0.002772
t=0.001885002770 A.wlan[0].radio [L6435] Transmission started: (WirelessSignal)UdpBasicAppData-0 (2.448 ms 570 B) ... startTime = 0.00188500277, endTime = 0.00433300277
t=0.004335004155 B.app[0] [L6515] Received packet: (inet::Packet)UdpBasicAppData-0 (500 B) ...
t=0.004345004155 B.wlan[0].radio [L6526] Transmission started: (WirelessSignal)WlanAck (304 us 20 B) ... startTime = 0.004345004155, endTime = 0.004649004155
t=0.004647002770 C.wlan[0].mac.rx [L6545] The radio channel has become free according to the NAV
t=0.004701005540 C.wlan[0].radio [L6595] Transmission started: (WirelessSignal)RTS (207 us 26 B) ... startTime = 0.00470100554, endTime = 0.00490800554
t=0.008372011080 A.wlan[0].radio [L6915] Transmission started: (WirelessSignal)RTS (207 us 26 B) ... startTime = 0.00837201108, endTime = 0.00857901108
t=0.008432011080 C.wlan[0].radio [L6938] Transmission started: (WirelessSignal)RTS (207 us 26 B) ... startTime = 0.00843201108, endTime = 0.00863901108
t=0.008801011080 A.wlan[0].mac.dcf [L6995] RTS frame transmission failed
t=0.008861011080 C.wlan[0].mac.dcf [L7002] RTS frame transmission failed
```

So sánh cùng cửa sổ 50 ms, cùng 6 gói ứng dụng:

| Chỉ số | 05 không RTS | 07 có RTS |
|---|---:|---:|
| Gói B nhận (A / C) | 3 (3 / 0) | 6 (3 / 3) |
| DATA bắt đầu phát | 16 | 6 |
| Truyền lại DATA đã bắt đầu | 12 | 0 |
| DATA thất bại / ACK timeout | 12 | 0 |
| RTS bắt đầu phát | 0 | 8 |
| Truyền lại RTS / CTS timeout | 0 / 0 | 2 / 2 |
| Gói chưa giao tại 50 ms | 3 | 0 |
| Drop do retry limit | 0 | 0 |

Truyền lại DATA đếm theo các lần phát sau lần đầu của cùng `(nguồn, tên gói)`; không lấy tổng số gói ứng dụng trừ tùy tiện. 07 có 8 RTS để hoàn tất 6 exchange, gồm 2 RTS truyền lại sau hai thất bại. Kết quả này là một lần chạy có kiểm soát, không phải thống kê nhiều seed.

## Scenario06_ExposedTerminal — Đạt cả on và off

A=100, B=300, C=1100, D=1300. B→A và C→D mỗi nguồn 5 gói; bắt đầu 1 / 1.8 ms, chu kỳ 1 ms, stopTime 5.1 / 5.9 ms. RTS tắt, seed 0, 50 ms. `${cs=on,off}`: on ED(C)=-88 dBm; off chỉ nâng ED(C)=-60 dBm; sensitivity và mô hình nhiễu giữ nguyên. **Off chỉ để chứng minh khả năng phát đồng thời, không phải hành vi DCF chuẩn.**

Log B tại C: 3.05715 pW = -85.147 dBm > -88 dBm (nhưng < sensitivity -85 dBm), nên C cảm nhận B mà không giải mã khung/NAV của B. Công suất mong muốn tại A/D: 48.9144 pW, nhiễu nguồn đối diện: 1.95658 pW. Khi DATA chồng lấn, SINR tính cả nền 0.01 pW là `10log10(48.9144/(1.95658+0.01)) ≈ 13.957 dB > 4 dB`. Bằng chứng quyết định là hai reception thành công trong lượt off khi DATA thực sự chồng lấn.

```text
t=0.001350000000 B.wlan[0].radio [L6310] Transmission started: (WirelessSignal)UdpBasicAppData-0 (2.448 ms 570 B) ... startTime = 0.00135, endTime = 0.003798
t=0.001352668513 C.wlan[0].radio [L6318] Reception started: not attempting (WirelessSignal)UdpBasicAppData-0 (2.448 ms 570 B) ... power = 3.05715 pW, centerFrequency = 2.412 GHz
t=0.001352668513 C.wlan[0].radio [L6319] Changing radio reception state from IDLE to BUSY.
t=0.001800000000 C.wlan[0].mac [L6350] Starting contention: cw = 31, slots = 0, slotTime = 0.00002, ifs = 0.00005, eifs = 0.000364
t=0.004166002769 C.wlan[0].radio [L6586] Transmission started: (WirelessSignal)UdpBasicAppData-0 (2.448 ms 570 B) ... startTime = 0.004166002769, endTime = 0.006614002769
t=0.001350000000 B.wlan[0].radio [L14155] Transmission started: (WirelessSignal)UdpBasicAppData-0 (2.448 ms 570 B) ... startTime = 0.00135, endTime = 0.003798
t=0.001850000000 C.wlan[0].radio [L14208] Transmission started: (WirelessSignal)UdpBasicAppData-0 (2.448 ms 570 B) ... startTime = 0.00185, endTime = 0.004298
t=0.003798667128 A.wlan[0].radio [L14306] Reception ended: successfully for (WirelessSignal)UdpBasicAppData-0 (2.448 ms 570 B) ... power = 48.9144 pW, centerFrequency = 2.412 GHz
t=0.004298667128 D.wlan[0].radio [L14449] Reception ended: successfully for (WirelessSignal)UdpBasicAppData-0 (2.448 ms 570 B) ... power = 48.9144 pW, centerFrequency = 2.412 GHz
t=0.003798667128 A.app[0] [L14333] Received packet: (inet::Packet)UdpBasicAppData-0 (500 B) ...
t=0.004298667128 D.app[0] [L14476] Received packet: (inet::Packet)UdpBasicAppData-0 (500 B) ...
```

| Chỉ số | cs=on | cs=off |
|---|---:|---:|
| Gói nhận tại A / D | 5 / 5 | 5 / 5 |
| Cặp DATA B/C chồng lấn | 0 | 4 |
| DATA thất bại / truyền lại | 0 / 0 | 0 / 0 |
| Gói ứng dụng cuối tới đích (ms) | 30.640024 | 19.968007 |
| Thời gian từ lúc sinh gói đầu 1 ms đến giao đủ 10 gói (ms) | 29.640024 | 18.968007 |
| Goodput hữu hạn: 10×500×8 / thời gian trên (Mbit/s) | 1.349527 | 2.108814 |

Goodput trên đo đến khi giao đủ gói, không chia cố định 50 ms (chia 50 ms thì cả hai cùng 0.8 Mbit/s). Off hoàn tất sớm hơn 36.01%; ED tại B vẫn bình thường nên các lượt sau có thể còn hoãn, không khẳng định mọi DATA luôn đồng thời. Trong 4 cặp DATA chồng lấn, tất cả các khung đích ở A/D đều nhận thành công.

## Scenario08_RTSCollision — Đạt

A=100, B=400, C=700, D=5000, D không phát. A/C nghe nhau ở khoảng cách 600 m (5.43494 pW > cả ED lẫn sensitivity). A→B và C→B mỗi nguồn 1 gói, cùng startTime=1 ms, stopTime=1.1 ms; seed 0; RTS bật; mô phỏng 30 ms. Chọn phương án đề cho phép: `backoffOptimization=true` khiến hai nguồn được cấp kênh ngay sau khoảng rỗi dài, trước khi sóng từ nguồn kia tới. Số khe rút ban đầu vẫn khác nhau (A=21, C=0), nhưng `waitInterval=0`; không giả là rút cùng khe. Không cần quét seed.

Đặt `radioMedium.sameTransmissionStartTimeCheck="ignore"` vì INET mặc định báo lỗi khi hai phát bắt đầu chính xác đồng thời. Đây chỉ là tắt kiểm tra thời điểm trùng, không thay đổi công suất, nhiễu hay kết quả thu. Hai RTS [1.000,1.207] ms cùng tới B [1.001000692,1.208000692] ms; một reception thất bại, reception còn lại bị bỏ qua. Không có CTS cho cặp đầu. A/C cùng timeout ở 1.429 ms, CW 31→63, SRC 0→1, backoff mới 3/59 khe; RTS truyền lại rồi cả hai DATA thành công.

```text
t=0.001000000000 A.wlan[0].mac [L6318] Scheduling contention end: backoffslots = 21, slotTime = 0.00002, lastBusyTime = -4611686.018427387903, lastIdle = -4611686.018427387903, waitInterval = 0.
t=0.001000000000 C.wlan[0].mac [L6325] Scheduling contention end: backoffslots = 0, slotTime = 0.00002, lastBusyTime = -4611686.018427387903, lastIdle = -4611686.018427387903, waitInterval = 0.
t=0.001000000000 A.wlan[0].radio [L6339] Transmission started: (WirelessSignal)RTS (207 us 26 B) ... startTime = 0.001, endTime = 0.001207
t=0.001000000000 C.wlan[0].radio [L6353] Transmission started: (WirelessSignal)RTS (207 us 26 B) ... startTime = 0.001, endTime = 0.001207
t=0.001208000692 B.wlan[0].radio [L6411] Reception ended: unsuccessfully for (WirelessSignal)RTS (207 us 26 B) ... power = 21.7398 pW, centerFrequency = 2.412 GHz
t=0.001429000000 A.wlan[0].mac.dcf [L6431] RTS frame transmission failed
t=0.001429000000 A.wlan[0].mac.dcf [L6433] For the current frame exchange, we have CW = 63 SRC = 1 LRC = 0 SSRC = 1 and SLRC = 0
t=0.001429000000 A.wlan[0].mac.dcf [L6435] Starting contention: cw = 63, slots = 3, slotTime = 0.00002, ifs = 0.00005, eifs = 0.000364
t=0.001429000000 C.wlan[0].mac.dcf [L6438] RTS frame transmission failed
t=0.001429000000 C.wlan[0].mac.dcf [L6442] Starting contention: cw = 63, slots = 59, slotTime = 0.00002, ifs = 0.00005, eifs = 0.000364
t=0.004403000000 A.wlan[0].radio [L6460] Transmission started: (WirelessSignal)RTS (207 us 26 B) ... startTime = 0.004403, endTime = 0.00461
t=0.004621000692 B.wlan[0].radio [L6513] Transmission started: (WirelessSignal)CTS (304 us 20 B) ... startTime = 0.004621000692, endTime = 0.004925000692
t=0.007385002076 B.app[0] [L6621] Received packet: (inet::Packet)UdpBasicAppData-0 (500 B) ...
t=0.008870002769 C.wlan[0].radio [L6704] Transmission started: (WirelessSignal)RTS (207 us 26 B) ... startTime = 0.008870002769, endTime = 0.009077002769
t=0.011852004845 B.app[0] [L6864] Received packet: (inet::Packet)UdpBasicAppData-0 (500 B) ...
```

Thời gian chiếm sóng của va chạm RTS đồng thời = **207 µs**, bằng chiều dài RTS thực đo. DATA cùng payload 500 B dài **2448 µs**, dài gấp 11.83 lần; đây là so sánh độ dài khung cùng tải. Với cặp DATA lệch nhau 500 µs của 05, hợp hai khoảng phát dài 2948 µs, phần giao dài 1948 µs; không gọi hợp này là chiều dài một DATA. CTS timeout xảy ra 429 µs sau đầu phát RTS; không đồng nhất timeout với thời gian chiếm sóng.

## Giới hạn INET và kiểm tra bổ sung

- `RateSelection.cc::computeControlFrameMode()` trả `fastestMandatoryMode`, bỏ qua `controlFrameMode` đã đọc từ tham số. Vì vậy RTS thực chạy HR-DSSS 11 Mbit/s, 192 µs PHY + 15 µs phần RTS = 207 µs, thay vì 352 µs nếu RTS 20 B ở 1 Mbit/s. CTS/ACK dùng nhánh response riêng nên đúng 1 Mbit/s, dài 304 µs. Không sửa C++ hay cấu hình chung; báo cáo dùng thời gian thực đo.
- `Tx.cc::radioTransmissionFinished()` đặt NAV theo durationField sau mọi lần phát. Do đó chính nguồn RTS còn giữ NAV 3.086 ms dù CTS timeout: trong 08, NAV của A/C hết tại 4.293 ms rồi A mới thử RTS lúc 4.403 ms. RTS ngắn giảm chiếm sóng, nhưng không suy ra thời gian phục hồi chỉ còn 207 µs.
- PHY packet-level có `attempting`, `not attempting`, `successfully`, `unsuccessfully`, `ignoring`; không phải hai khung chồng nhau luôn sinh hai dòng `unsuccessfully`. Luôn kiểm tra chồng lấn/công suất tại đích trước khi kết luận va chạm. `startRxTimeout` là tên timer chung cho ACK/CTS; loại khung đang chờ và dòng thất bại xác định loại timeout.
- Các cảnh báo unused-entry chỉ là mặc định sendInterval/stopTime trong General bị giá trị riêng ghi đè. Không có lỗi mô phỏng ở các log cuối. Script chạy qua Git Bash trong sandbox có cảnh báo HOME ban đầu; cả năm lượt Cmdenv kết thúc bình thường.
- Giữ nguyên cấu trúc AdhocHost chung: module TCP vẫn được khởi tạo sẵn, nhưng không có ứng dụng TCP hay kết nối TCP; chỉ sinh UDP, GlobalArp, không cấu hình routing.
- Đã đối chiếu số gói sinh/nhận và retry-limit drop với năm file `.sca`, kiểm tra log, lưu `.elog/.vec/.vci` dưới từng thư mục config. `results/verify_g2.py` kiểm tra tự động chồng lấn, công suất, NAV, timeout, CW, nhận đồng thời và tính các bảng từ log thực. `results/g2_verification.json` lưu danh sách kiểm tra đã đạt.

Nguồn tham số đã đọc trong INET: `UdpBasicApp.ned`, `Contention.ned`, `Dcaf.ned`, `RtsPolicy.ned`, `NarrowbandReceiverBase.ned`, `Ieee80211Radio.ned`, `RateSelection.ned`, `RadioMedium.ned`; giải thích hành vi từ `RateSelection.cc`, `FrameSequenceHandler.cc`, `Rx.cc`, `Tx.cc`. Không có C++ mới, không giả lập kết quả bên ngoài mô hình radio.

**Kết quả: 74 kiểm tra đạt; 5/5 lượt chạy mô phỏng kết thúc bình thường.**
