# Hướng dẫn chạy từng kịch bản

## Cách chạy chung

1. Mở thư mục `D:\MMT\CSMA_CA_Education\chay_kich_ban\` trong File Explorer.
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

**Nhãn khi backoff đóng băng:** **NAV** (cam đậm) ưu tiên hơn **FREEZE** nếu NAV còn hiệu lực. **FREEZE** chỉ hiện khi đang nghe khung mà chưa có NAV, hoặc NAV đã hết. Thu xong DATA/RTS của nút khác có thể làm nhãn chuyển từ FREEZE sang NAV.

## Từng kịch bản

| File nhấp đúp | Xem gì | Kết quả khi chạy lại (Cmdenv) |
|---|---|---|
| `S01_IdleChannel.cmd` | A: BACKOFF → tia DATA tới B, C → B trả ACK. D không có tia nào. | B nhận 1/1 gói |
| `S02_BusyChannel.cmd` | Lúc A đang phát, C hiện **BUSY**; sau ACK, C mới backoff rồi phát. | B nhận 2/2 |
| `S03_RandomBackoff.cmd` | A, C cùng BACKOFF; A phát trước, C chuyển **FREEZE** khi đang thu DATA rồi **NAV** khi thu xong. Sau đó C dùng tiếp số khe còn lại. | B nhận 2/2 |
| `S04_Collision.cmd` | A, C phát cùng lúc → tia đỏ ở B → cả hai **RETRY cw=63** → C rồi A phát lại thành công. Khi chờ C, A hiện **FREEZE** rồi **NAV**. | B nhận 2/2 (sau 1 lần va chạm) |
| `S05_HiddenTerminal.cmd` | A và D cùng gửi C, không nghe nhau → tia đỏ ở C, cả hai **RETRY cw=63** → D rồi A phát lại thành công. | C nhận 6/6 |
| `S06_ExposedTerminal.cmd` | B gửi A; C muốn gửi D nhưng nghe B → **BUSY** rồi **NAV**, chờ B xong mới phát. Khi C phát, B hiện **FREEZE** rồi **NAV**. | A nhận 5/5, D nhận 5/5 |
| `S07_RTS_CTS.cmd` | Đủ 4 màu: RTS cam → CTS tím (tới cả D) → D chuyển **NAV** → DATA → ACK. Không còn tia đỏ ở C. | C nhận 6/6 |
| `S08_RTSCollision.cmd` | Hai tia RTS cam cùng lúc → đỏ ở B → hết giờ CTS → A thắng lần sau. C hiện **FREEZE** khi đang thu RTS của A, rồi **NAV** khi thu xong. | B nhận 2/2 |
| `S09_ACKLoss.cmd` | B gửi ACK nhưng A thu hỏng → A **RETRY** → B nhận bản trùng và bỏ đi. | B nhận 1 gói (bản trùng bị loại) |
| `S10a_NearFar_0.1us.cmd` | Tín hiệu mạnh của A tới B trước → B nhận A ngay lần đầu, C phải phát lại. | B nhận 40/40 trong 20 vòng |
| `S10b_NearFar_1.2us.cmd` | Tín hiệu yếu của C tới B trước → B khóa vào C → cả hai hỏng (tia đỏ), cùng RETRY. | B nhận 40/40 (sau phát lại) |
| `S11a_PropagationDelay_1us.cmd` | C phát khi sóng của A chưa tới → va chạm tại B → phát lại. | B nhận 2/2 |
| `S11b_PropagationDelay_10us.cmd` | C đã nghe A nên **BUSY**, không va chạm. | B nhận 2/2 |
| `S12_Saturation.cmd` | A, B luân phiên, hiện **FREEZE** khi đang thu DATA của nhau rồi **NAV** khi thu xong; D (ẩn) phát đè → tia đỏ ở C liên tục, cw các nút tăng. Chạy 5 s, nên bấm Fast sau khi xem vài giây đầu. | C nhận 4812 gói trong 4,5 s đo (bỏ 0,5 s khởi động, lượt -r 33): A 2372, B 2374, **D 66**. Nút ẩn D rất hiếm khi phát thành công. |

**Mẹo:**
- Các kịch bản xảy ra trong vài ms đầu. Sau đó mô phỏng chạy tới hết thời gian giới hạn, thanh trắng báo `MẠNG RỖI`. Lúc đó có thể bấm **Fast** để kết thúc.
- Muốn xem lại từ đầu: menu *Simulate → Rebuild Network*.

## Chạy không cần giao diện (lấy số liệu)

Mở *OMNeT++ 6.5.0 Shell*, chuyển tới `D:\MMT\CSMA_CA_Education` rồi chạy:

```bash
./run.sh Cmdenv Scenario05_HiddenTerminal
./run.sh Cmdenv Scenario10_NearFar -r 1      # lượt 1 = offset 1,2 µs
```

Kết quả ghi vào `results/<Config>/`.

## Nếu có lỗi

- Cửa sổ đen dừng lại kèm thông báo: đọc dòng lỗi.
- Nếu OMNeT++ không cài ở `C:\omnetpp`: sửa dòng `set "OPP=..."` trong `_chay.cmd`.
- Lỗi *Cannot remove old output vector file ... Permission denied*: đang có một Qtenv khác chạy cùng kịch bản. Đóng cửa sổ đó rồi chạy lại.
