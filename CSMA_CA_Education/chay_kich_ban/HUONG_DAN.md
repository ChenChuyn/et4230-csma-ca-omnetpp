# Hướng dẫn chạy từng kịch bản

## Cách chạy chung

0. Lần đầu sau khi clone: nhấp đúp `setup.cmd` ở thư mục gốc repo (cần OMNeT++ 6.5.0, xem [README gốc](../../README.md#cài-đặt)).
1. Mở thư mục `CSMA_CA_Education\chay_kich_ban\` trong File Explorer.
2. **Nhấp đúp** file `.cmd` của kịch bản muốn xem. Một cửa sổ dòng lệnh đen mở ra; để nguyên, Qtenv sẽ hiện lên sau vài giây.
3. Trong Qtenv, dùng các nút trên thanh công cụ:

| Nút | Phím | Dùng khi |
|---|---|---|
| **Run** | F5 | Xem hoạt hình (dùng nút này) |
| **Step** | F4 | Đi từng sự kiện một, để soi kỹ |
| **Fast** | F6 | Chạy nhanh, gần như không có hoạt hình |
| **Stop** | F8 | Tạm dừng |

4. Mỗi khung (RTS, CTS, DATA, ACK) dài gần bằng nhau, chạy khoảng 1 giây. Thanh trượt tốc độ ở góc phải trên: kéo sang trái nếu thấy quá nhanh, sang phải nếu muốn nhanh hơn.
5. Thanh trắng ở đầu khung hiện trạng thái:
   - `ĐANG PHÁT`: có nút đang phát.
   - `ĐANG CHỜ...`: các nút đang DIFS, backoff hay chờ ACK. Dấu chấm vẫn nhảy nghĩa là mô phỏng vẫn chạy, cứ đợi.
6. Khi hiện hộp thoại *Simulation time limit reached* là đã chạy xong. Đây không phải lỗi. Đóng Qtenv thì cửa sổ đen tự tắt.

**Màu tia:** RTS cam · CTS tím · DATA xanh dương · ACK xanh lá · nét đứt đỏ = thu hỏng.

**Mọi kịch bản đều chạy đủ RTS → CTS → DATA → ACK** (ngưỡng RTS = 0 B). Dưới tên mỗi nút có dòng `muốn phát → X` (đang có gói chờ gửi cho X, kèm số gói nếu nhiều hơn 1) hoặc `không có gói`. Thanh trắng trên cùng ghi trạng thái cả 4 nút cùng lúc.

**NAV khi nghe lén:** Nút đã nghe RTS/CTS/DATA của một cặp khác giữ nhãn **NAV** suốt trao đổi đó, kể cả lúc đang thu khung kế tiếp (không nhảy sang RX).

**Đồng hồ trên nút:** dòng 1 dưới tên nút ghi trạng thái kèm số đếm ngược: `DIFS còn … µs`, `BACKOFF còn … khe`, `FREEZE, giữ … khe`, `NAV còn … µs`, `WAIT CTS/ACK, hết giờ sau … µs`, `SIFS`. Hết giờ thật thì hiện `CTS TIMEOUT` / `ACK TIMEOUT`. Khi có nút đang hoạt động, Qtenv tự chạy chậm để đọc kịp.

**Nhãn khi backoff đóng băng:** **NAV** (cam đậm) ưu tiên hơn **FREEZE** nếu NAV còn hiệu lực. **FREEZE** chỉ hiện khi đang nghe khung mà chưa có NAV, hoặc NAV đã hết. Thu xong RTS/CTS/DATA của nút khác có thể làm nhãn chuyển từ FREEZE sang NAV.

## Từng kịch bản

| File nhấp đúp | Xem gì | Kết quả khi chạy lại (Cmdenv) |
|---|---|---|
| `S01_IdleChannel.cmd` | A `muốn phát → B` → BACKOFF → RTS cam → CTS tím → DATA xanh dương → ACK xanh lá. C nghe RTS nên **NAV**. | B nhận 1/1 gói |
| `S02_BusyChannel.cmd` | Gói của C đến khi A đang phát RTS → C **BUSY** rồi **NAV**; sau ACK, C mới backoff và làm đủ RTS → CTS → DATA → ACK. | B nhận 2/2 |
| `S03_RandomBackoff.cmd` | A, C cùng BACKOFF; A phát RTS trước, C chuyển **FREEZE** (còn 17 khe) rồi **NAV**. Sau ACK của A, C đếm tiếp 17 khe còn lại. | B nhận 2/2 |
| `S04_Collision.cmd` | A, C phát RTS cùng khe → tia đỏ ở B, không có CTS → cả hai **CTS TIMEOUT**, đồng hồ BACKOFF với cw=63 → C rồi A làm lại đủ 4 khung. Khi chờ C, A hiện **FREEZE** rồi **NAV**. | B nhận 2/2 (sau 1 lần va chạm RTS) |
| `S05_HiddenTerminal.cmd` | A và D cùng gửi C, không nghe nhau → RTS hỏng ở C, cả hai **CTS TIMEOUT**, cw=63. Khi C trả CTS cho D, A nghe CTS nên **NAV**. Hàng đợi của A dồn lên vài gói. | C nhận 6/6 |
| `S06_ExposedTerminal.cmd` | B gửi A; C `muốn phát → D` nhưng nghe B → **BUSY** rồi **NAV** (nghe cả RTS và CTS), chờ B xong mới phát. Khi C phát, B hiện **FREEZE** rồi **NAV**. | A nhận 5/5, D nhận 5/5 |
| `S07_RTS_CTS.cmd` | CTS của C tới cả D (ẩn với A) → D chuyển **NAV**, không phát đè DATA của A. Không có tia đỏ ở C. | C nhận 6/6 |
| `S08_RTSCollision.cmd` | A, C phát RTS cùng lúc (kênh đã rỗi lâu nên cả hai phát ngay, không backoff) → đỏ ở B → hết giờ CTS → A thắng lần sau. C hiện **FREEZE** khi đang thu RTS của A, rồi **NAV**. | B nhận 2/2 |
| `S09_ACKLoss.cmd` | B gửi ACK nhưng A thu hỏng → A **ACK TIMEOUT**, đồng hồ DIFS/BACKOFF, làm lại RTS → CTS → DATA (cờ Retry) → B nhận bản trùng và bỏ đi, vẫn gửi ACK. | B nhận 1 gói (bản trùng bị loại) |
| `S10a_NearFar_0.1us.cmd` | RTS mạnh của A tới B trước → B trả CTS cho A ngay lần đầu, C hết giờ CTS và phát lại. | B nhận 40/40 trong 20 vòng |
| `S10b_NearFar_1.2us.cmd` | RTS yếu của C tới B trước → B khóa vào C → hỏng (tia đỏ), không CTS, cả hai CTS TIMEOUT. | B nhận 40/40 (sau phát lại) |
| `S11a_PropagationDelay_1us.cmd` | C phát RTS khi sóng của A chưa tới → va chạm RTS tại B → phát lại. | B nhận 2/2 |
| `S11b_PropagationDelay_10us.cmd` | C đã nghe RTS của A nên **BUSY** rồi **NAV**, không va chạm. | B nhận 2/2 |
| `S12_Saturation.cmd` | A, B luân phiên, hiện **FREEZE** rồi **NAV** khi nghe nhau; D (ẩn với A, B) phát RTS đè → tia đỏ ở C, cw của D tăng, hàng đợi D dồn tới hàng chục gói. Chạy 5 s, nên bấm Fast sau vài giây đầu. | Trung bình 3 lần lặp, 4,5 s đo: C nhận ≈ 2740 gói, A ≈ 1348, B ≈ 1344, **D ≈ 48**. Nút ẩn D gần như bị bỏ đói. |

**Mẹo:**
- Các kịch bản xảy ra trong vài ms đầu. Sau đó mô phỏng chạy tới hết thời gian giới hạn, thanh trắng báo `MẠNG RỖI`. Lúc đó có thể bấm **Fast** để kết thúc.
- Muốn xem lại từ đầu: menu *Simulate → Rebuild Network*.

## Chạy không cần giao diện (lấy số liệu)

Mở *OMNeT++ 6.5.0 Shell*, chuyển tới thư mục `CSMA_CA_Education` của repo rồi chạy:

```bash
./run.sh Cmdenv Scenario05_HiddenTerminal
./run.sh Cmdenv Scenario10_NearFar -r 1      # lượt 1 = offset 1,2 µs
```

Kết quả ghi vào `results/<Config>/`.

## Nếu có lỗi

- Cửa sổ đen dừng lại kèm thông báo: đọc dòng lỗi.
- *Khong tim thay OMNeT++*: đặt biến môi trường `OMNETPP_ROOT` trỏ tới thư mục cài OMNeT++ 6.5.0.
- *Chua co INET 4.7.0*: nhấp đúp `setup.cmd` ở thư mục gốc repo.
- Lỗi *Cannot remove old output vector file ... Permission denied*: đang có một Qtenv khác chạy cùng kịch bản. Đóng cửa sổ đó rồi chạy lại.
