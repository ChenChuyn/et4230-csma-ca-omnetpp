# Kiểm chứng g3_reliab — ĐẠT cả ba config

Đã chạy thực tế bằng OMNeT++ 6.5.0 / INET 4.7.0 ngày 06/12/2026. Tổng cộng **5 lượt chạy cuối thành công**: ACKLoss một lượt, NearFar hai offset, PropagationDelay hai delta. Kết luận dựa trên log, `.sca`, vector SNIR và header MAC; không dựa riêng vào ACK timeout.

Chỉ tạo/sửa `simulations/g3_reliab.ini`, báo cáo này và `results/**`. Giữ mạng bốn AdhocHost A/B/C/D. Mọi nút đều ở y=250 m, z=0. Các nút thụ động vẫn nghe sóng nhưng không phát. Các mô hình vật lý kế thừa `[General]`: scalar/free-space, 20 mW, 802.11b, DATA 2 Mbit/s, ACK 1 Mbit/s, sensitivity −85 dBm, energyDetection −88 dBm, SNIR threshold 4 dB. Không sinh lưu lượng TCP, không thêm định tuyến, không sửa C++.

## Lệnh đã chạy và cách tái lập

Từ Git Bash tại `D:/MMT`, chạy toàn bộ cấu hình cuối:

```bash
tools/opp.sh /d/MMT/CSMA_CA_Education/simulations 'bash ../results/g3_reliab_run.sh'
python CSMA_CA_Education/results/g3_reliab_verify.py
```

Script chạy lần lượt đúng ba lệnh sau trong môi trường OMNeT++, working directory `simulations`:

```bash
opp_run -u Cmdenv -f omnetpp.ini -f g3_reliab.ini -c Scenario09_ACKLoss --cmdenv-express-mode=false > ../results/Scenario09_ACKLoss.log 2>&1
opp_run -u Cmdenv -f omnetpp.ini -f g3_reliab.ini -c Scenario10_NearFar --cmdenv-express-mode=false > ../results/Scenario10_NearFar.log 2>&1
opp_run -u Cmdenv -f omnetpp.ini -f g3_reliab.ini -c Scenario11_PropagationDelay --cmdenv-express-mode=false > ../results/Scenario11_PropagationDelay.log 2>&1
```

Không có `-r` nên mỗi config có biến lặp chạy cả hai giá trị. File kết quả phân biệt bằng `nearFarOffset=...` hoặc `delta=...`. `.elog` được giữ để mở Sequence Chart; `.clean.log` là bản log bỏ mã màu ANSI, không thay đổi sự kiện. Các trích đoạn dưới đây giữ thời gian và nội dung liên quan, dùng `[...]` để lược trường dài.

Kết quả máy kiểm tra: [g3_reliab_verification.txt](../results/g3_reliab_verification.txt), [g3_reliab_summary.json](../results/g3_reliab_summary.json). Script kiểm chứng dùng thư viện chuẩn Python, không sửa mô hình hay kết quả mô phỏng.

## Scenario09_ACKLoss — ĐẠT

Vị trí X: **A=100, B=400, C=700, D=1000 m**. A gửi một UDP 500 B tới B tại 1 ms, dừng ứng dụng ở 2 ms; mô phỏng 20 ms. **Seed 10**, backoffOptimization=false, cwMin=31. C/D không sinh gói.

Chỉ receiver của A dùng `Ieee80211NistErrorModel.snirOffset=-29.5dB`; các receiver khác giữ mặc định. Đây là suy giảm SNIR **đầu vào mô hình xác suất lỗi**, không giảm công suất truyền, không thêm nhiễu hay tạo collision. B giải mã cả hai DATA bình thường. B chỉ phát ACK về A; kiểm tra tất cả dòng `Reception started` tại A đều là `WlanAck`. C/D cũng có thể nghe lén ACK, nhưng receiver của chúng không bị thay đổi.

Đặt riêng `A.radio.separateReceptionParts=true` để ACK đầu hỏng ở header PHY và thật sự gây **startRxTimeout**. Nếu chỉ nhận WHOLE, INET có thể xử lý ACK hỏng ngay khi nhận xong thay vì hết timer; không gọi nhầm hai nhánh này là một. Recorder sẵn của INET trên A ghi `packetSentToLower`, giúp thấy **Sequence Number của MAC**, không nhầm với `ApplicationPacket.sequenceNumber=0`. Bật checksum IPv4/UDP và MAC FCS computed trên A để PCAP serialize được; không đổi số gói hoặc thời gian phát.

Trích 10 dòng từ [Scenario09_ACKLoss.clean.log](../results/Scenario09_ACKLoss.clean.log):

```text
[t=0.00163 INFO CSMA4Nodes.A.pcapRecorder[0] [...]] Recording packet, [...] Ieee80211DataHeader, [...] retry = false, [...] sequenceNumber = 1, [...]
[t=0.004089000692 INFO CSMA4Nodes.B.wlan[0].radio [...]] Transmission started: [...] WlanAck [...]
[t=0.004282001384 INFO CSMA4Nodes.A.wlan[0].radio [...]] Reception ended: unsuccessfully for [...] WlanAck [...] HEADER [...] power = 21.7398 pW [...]
** Event #48  t=0.0043  on startRxTimeout [...] in CSMA4Nodes.A.wlan[0].mac.dcf [...]
[t=0.0043 INFO CSMA4Nodes.A.wlan[0].mac.dcf [...]] Retrying frame ACKLoss-A-0.
[t=0.004744001384 INFO CSMA4Nodes.A.pcapRecorder[0] [...]] Recording packet, [...] Ieee80211DataHeader, [...] retry = true, [...] sequenceNumber = 1, [...]
[t=0.007193002076 WARN CSMA4Nodes.B.wlan[0].mac.dcf.recipientMacDataService [...]] Dropping duplicate packet [...] ACKLoss-A-0 [...]
[t=0.007203002076 INFO CSMA4Nodes.B.wlan[0].radio [...]] Transmission started: [...] WlanAck [...]
[t=0.007508002768 INFO CSMA4Nodes.A.wlan[0].radio [...]] Reception ended: successfully for [...] WlanAck [...] DATA [...]
[t=0.02 INFO CSMA4Nodes.B.app[0] [...]] CSMA4Nodes.B.app[0]: received 1 packets
```

Scalar cuối: `A.app[1].packetSent:count=1`; `B.app[0].packetReceived:count=1`; `B.wlan[0].mac.dcf.recipientMacDataService.packetDropDuplicateDetected:count=1`. MAC tổng cũng ghi duplicate=1; đây là cùng sự kiện lan truyền signal, **không cộng thành hai duplicate**. Hai lần phát DATA đều MAC seq=1, Retry lần lượt false/true; B phát hai ACK, ACK sau thành công. Timer thứ hai tại 7.414001384 ms xuất hiện khi đang nhận ACK nên không gây retry, đúng `Dcf::handleMessage()`.

Giới hạn và nguồn đã kiểm tra:

- `StochasticErrorModel.ned` đúng là có `packetErrorRate`, nhưng implementation `StochasticErrorModel.cc::initialize()` không gọi `ErrorModelBase::initialize()`. Thử chạy thực tế PER=0.5 (kèm BER/SER=0) lỗi `Unknown corruption mode` khi ACK hỏng. Vì vậy dùng NIST sẵn, không sửa C++. Chứng cứ thử nghiệm: `results/g3_reliab_ACKLoss_seed2.log`; các lượt thử không phải kết quả cuối.
- Đã quét seed 0–15 với cấu hình nhận từng phần; seed 10 cho đúng một ACK mất ở header, một retry, ACK sau thành công. Log quét: `results/g3_reliab_parts_seed*.log`, kết quả tương ứng trong `results/g3_reliab_seed_scan/parts_seed*/`.
- [Radio.ned](../../deps/inet-4.7.0/src/inet/physicallayer/wireless/common/radio/packetlevel/Radio.ned) khai báo `separateReceptionParts`; [ErrorModelBase.ned](../../deps/inet-4.7.0/src/inet/physicallayer/wireless/common/base/packetlevel/ErrorModelBase.ned) khai báo `snirOffset`. NIST dùng offset khi tính PER. [Dcf.cc](../../deps/inet-4.7.0/src/inet/linklayer/ieee80211/mac/coordinationfunction/Dcf.cc) xử lý timer khi không còn reception; [LegacyDuplicateRemoval.cc](../../deps/inet-4.7.0/src/inet/linklayer/ieee80211/mac/duplicateremoval/LegacyDuplicateRemoval.cc) kiểm tra seq/fragment/Retry; recipient gửi ACK trước bước duplicate removal.
- PCAP phụ trợ: [ACKLoss-A.pcap](../results/Scenario09_ACKLoss/ACKLoss-A.pcap). INET `Ieee80211MacHeaderSerializer.cc:328–329` ghi fragment 4 bit rồi sequence 12 bit theo MSB-first; vì vậy không dùng bộ giải mã Sequence Control little-endian thông thường để suy ra seq của mô hình. Script đọc đúng layout của INET và đối chiếu hai dòng recorder có `sequenceNumber=1`.

## Scenario10_NearFar — ĐẠT

Vị trí X: **A=100, B=800, C=850, D=1000 m**. A–B=700 m, C–B=50 m, A–C=750 m. **Seed 0**, backoffOptimization=true, giữ nguyên ngưỡng cảm nhận. A/C mỗi nút gửi **20 gói**, chu kỳ 20 ms, bắt đầu từ 1 ms và 1 ms+offset; stopTime=382 ms, mô phỏng 420 ms để truyền lại xong. D không phát.

`nearFarOffset={0.1us,2.4us}`: cả hai nhỏ hơn τ(A,C)=750/299792458=2.501731 µs nên C phát trước khi cảm nhận A. Lệch 0.1 µs thay cho trùng tuyệt đối để tránh giới hạn `RadioMedium.cc:491`, vốn báo lỗi khi hai transmission bắt đầu đúng cùng simulation time. Không giảm energyDetection; A/C vẫn nghe được nhau. Lượt offset=0 bị từ chối được lưu ở `results/g3_reliab_trials/simultaneous_rejected/`.

Công suất thu tại B lấy trực tiếp từ `power =` trong log:

| Nguồn | Công suất log | Đổi sang dBm |
| --- | ---: | ---: |
| A, xa 700 m | 3.99302 pW | −83.98699 dBm |
| C, gần 50 m | 782.631 pW | −61.06443 dBm |

Công thức: P[dBm]=10 log10(P[pW]×10⁻⁹), chênh lệch **22.92256 dB**. SINR (INET gọi SNIR) được đo bằng statistic sẵn `minSnir`, thêm recorder vector để ghép thời gian với frame tại B, không suy ra chỉ từ ACK timeout.

Trích 12 dòng từ [Scenario10_NearFar.clean.log](../results/Scenario10_NearFar.clean.log); sáu dòng đầu là offset=0.1 µs, sáu dòng sau offset=2.4 µs:

```text
[t=0.001 INFO CSMA4Nodes.A.wlan[0].mac.dcf ] Transmitting, frame = [...] NearFar-A-0 [...]
[t=0.0010001 INFO CSMA4Nodes.C.wlan[0].mac.dcf ] Transmitting, frame = [...] NearFar-C-0 [...]
[t=0.001000266782 INFO CSMA4Nodes.B.wlan[0].radio [...]] Reception started: attempting [...] NearFar-C-0 [...] power = 782.631 pW [...]
[t=0.001002334949 INFO CSMA4Nodes.B.wlan[0].radio [...]] Reception started: not attempting [...] NearFar-A-0 [...] power = 3.99302 pW [...]
[t=0.003448266782 INFO CSMA4Nodes.B.wlan[0].radio [...]] Reception ended: successfully for [...] NearFar-C-0 [...]
[t=0.003450334949 INFO CSMA4Nodes.B.wlan[0].radio [...]] Reception ended: ignoring [...] NearFar-A-0 [...]
[t=0.001 INFO CSMA4Nodes.A.wlan[0].mac.dcf ] Transmitting, frame = [...] NearFar-A-0 [...]
[t=0.001002334949 INFO CSMA4Nodes.B.wlan[0].radio [...]] Reception started: attempting [...] NearFar-A-0 [...] power = 3.99302 pW [...]
[t=0.0010024 INFO CSMA4Nodes.C.wlan[0].mac.dcf ] Transmitting, frame = [...] NearFar-C-0 [...]
[t=0.001002566782 INFO CSMA4Nodes.B.wlan[0].radio [...]] Reception started: not attempting [...] NearFar-C-0 [...] power = 782.631 pW [...]
[t=0.003450334949 INFO CSMA4Nodes.B.wlan[0].radio [...]] Reception ended: unsuccessfully for [...] NearFar-A-0 [...]
[t=0.003450566782 INFO CSMA4Nodes.B.wlan[0].radio [...]] Reception ended: ignoring [...] NearFar-C-0 [...]
```

Vector `B.wlan[0].radio.minSnir:vector` của frame được B đồng bộ trong lần chồng lấn đầu:

| Offset C | Frame B đang nhận | t kết thúc (s) | SINR tuyến tính | SINR dB | Kết quả |
| --- | --- | ---: | ---: | ---: | --- |
| 0.1 µs | C-0, mạnh đến trước | 0.003448266782 | 195.5103691 | +22.91170 | Thành công, A bị bỏ qua |
| 2.4 µs | A-0, yếu đến trước | 0.003450334949 | 0.005101976 | −22.92262 | Thất bại, C đến sau bị bỏ qua |

Ngưỡng là 4 dB, tương ứng 2.511886. Khi C bị bỏ qua không có mẫu vector giải mã riêng của C cho lần đó; không báo SINR của frame A như thể đó là SINR frame C.

Thống kê từ log B.app[0] theo tên gói/địa chỉ nguồn A=10.0.0.1, C=10.0.0.3, đối chiếu `.sca` packetSent mỗi nguồn=20 và B packetReceived=40:

| Offset | Nút | UDP nhận/gửi | Thành công lần phát đầu | DATA B giải mã/số lần phát DATA |
| --- | --- | ---: | ---: | ---: |
| 0.1 µs | A | 20/20 = 100% | 0/20 = 0% | 20/40 = 50% |
| 0.1 µs | C | 20/20 = 100% | 20/20 = 100% | 20/20 = 100% |
| 2.4 µs | A | 20/20 = 100% | 0/20 = 0% | 20/40 = 50% |
| 2.4 µs | C | 20/20 = 100% | 0/20 = 0% | 20/40 = 50% |

Đếm thành công lần đầu bằng lần reception đầu tiên tại B của từng tên gói, không nhầm với UDP delivery sau retries. Kết quả 100% UDP cuối không có nghĩa là không xảy ra va chạm.

Giới hạn INET xác nhận bằng mã nguồn: [ReceiverBase.cc](../../deps/inet-4.7.0/src/inet/physicallayer/wireless/common/base/packetlevel/ReceiverBase.cc), `computeIsReceptionAttempted()` dòng 45 trở đi, giữ reception đang diễn ra; tín hiệu đồng thời được xét theo thời điểm đến và transmission ID. [Radio.cc](../../deps/inet-4.7.0/src/inet/physicallayer/wireless/common/radio/packetlevel/Radio.cc), `captureReception()` dòng 514, có TODO và ném `Not yet implemented`. Vì vậy đây là **giải mã tín hiệu mạnh đến trước khi có nhiễu yếu**, không phải late capture. Đối chứng 2.4 µs xác nhận thực nghiệm B không bắt lại tín hiệu mạnh đến sau.

## Scenario11_PropagationDelay — ĐẠT cả va chạm và đối chứng

Vị trí X: **A=100, B=600, C=1100, D=1000 m**. **Seed 0**, backoffOptimization=true, giữ tốc độ ánh sáng thực **299792458 m/s**, sim-time-limit=30 ms. A/C mỗi nút gửi một UDP 500 B tới B; A startTime=1 ms, C=1 ms+`${delta=1us,10us}`; stopTime=2 ms. D không phát.

τ(A,C)=d/v=1000/299792458=**3.335640952 µs**; τ(A,B)=τ(C,B)=1.667820476 µs. Tại C, tín hiệu A có công suất 1.95658 pW ≈−87.0850 dBm, lớn hơn energyDetection −88 dBm nhưng thấp hơn sensitivity −85 dBm: **cảm nhận được mà không giải mã DATA được**. Đây không phải hidden terminal.

Trích 14 dòng từ [Scenario11_PropagationDelay.clean.log](../results/Scenario11_PropagationDelay.clean.log); bảy dòng đầu delta=1 µs, bảy dòng sau delta=10 µs:

```text
[t=0.001 INFO CSMA4Nodes.A.wlan[0].mac.dcf ] Transmitting, frame = [...] Propagation-A-0 [...]
[t=0.001001 INFO CSMA4Nodes.C.wlan[0].mac.dcf ] Transmitting, frame = [...] Propagation-C-0 [...]
[t=0.00100166782 INFO CSMA4Nodes.B.wlan[0].radio [...]] Reception started: attempting [...] Propagation-A-0 [...]
[t=0.00100266782 INFO CSMA4Nodes.B.wlan[0].radio [...]] Reception started: not attempting [...] Propagation-C-0 [...]
[t=0.001003335641 INFO CSMA4Nodes.C.wlan[0].radio [...]] Reception started: ignoring [...] Propagation-A-0 [...] power = 1.95658 pW [...]
[t=0.00344966782 INFO CSMA4Nodes.B.wlan[0].radio [...]] Reception ended: unsuccessfully for [...] Propagation-A-0 [...]
[t=0.00345066782 INFO CSMA4Nodes.B.wlan[0].radio [...]] Reception ended: ignoring [...] Propagation-C-0 [...]
[t=0.001 INFO CSMA4Nodes.A.wlan[0].mac.dcf ] Transmitting, frame = [...] Propagation-A-0 [...]
[t=0.00100166782 INFO CSMA4Nodes.B.wlan[0].radio [...]] Reception started: attempting [...] Propagation-A-0 [...]
[t=0.001003335641 INFO CSMA4Nodes.C.wlan[0].radio [...]] Reception started: not attempting [...] Propagation-A-0 [...] power = 1.95658 pW [...]
[t=0.00101 DETAIL CSMA4Nodes.C.wlan[0].mac.dcf.channelAccess.contention [...]] Starting contention: cw = 31, slots = 0, [...]
[t=0.00344966782 INFO CSMA4Nodes.B.wlan[0].radio [...]] Reception ended: successfully for [...] Propagation-A-0 [...]
[t=0.00381533564 INFO CSMA4Nodes.C.wlan[0].mac.dcf ] Transmitting, frame = [...] Propagation-C-0 [...]
[t=0.00381700346 INFO CSMA4Nodes.B.wlan[0].radio [...]] Reception started: attempting [...] Propagation-C-0 [...]
```

Delta=1 µs: C phát tại 1.001 ms, trước khi A tới C tại 1.003335641 ms. Hai DATA chồng lấn ở B; SINR frame A từ vector=**0.998723889** (≈−0.00555 dB), thấp hơn 4 dB. A thất bại, C bị bỏ qua; sau backoff/retry B nhận đủ một gói từ mỗi nguồn.

Delta=10 µs: A đã tới C trước lúc ứng dụng C sinh gói (1.010 ms). C chờ kênh và ACK của A xong rồi DIFS; thực phát lúc **3.815335640 ms**. A giải mã thành công với SINR=**782.6310208** (≈28.93557 dB); mỗi nguồn chỉ phát DATA đúng một lần. Hai lượt đều có `.sca` B.app[0].packetReceived:count=2, nhưng hành vi truy nhập đầu khác nhau rõ ràng.

Không phóng đại propagation delay, nên không cần bù ACK timeout. Giới hạn: INET chọn tín hiệu đến trước; trong va chạm chỉ frame A có quyết định giải mã thất bại, frame C được ghi `not attempting/ignoring`, không giả vờ cả hai đều có quyết định giải mã độc lập. `ConstantSpeedPropagation` và `PropagationBase.ned` xác nhận tên tham số `propagationSpeed` và giá trị mặc định dùng trong phép tính.

## Kiểm tra cuối

`results/g3_reliab_verify.py` đã chạy và trả **PASS**: năm lượt đến sim-time-limit, không có `<!> Error`; đúng số gói ứng dụng; ACK header lỗi trước timeout và retry; hai header MAC seq=1/Retry 0→1; duplicate=1; B gửi ACK lại; công suất/SNIR khớp kết quả giải mã; đúng thứ tự đến trong hai lượt near–far; δ dưới/trên τ gây va chạm/hoãn như yêu cầu; các nút thụ động không phát.

Các cảnh báo `configuration entry had no effect` chỉ là wildcard chung `sendInterval`/`stopTime` bị cấu hình riêng ghi đè; không phải tham số mới sai. Log thử nghiệm seed/mô hình lỗi được giữ làm chứng cứ điều tra, tách khỏi kết luận của năm lượt chạy cuối.
