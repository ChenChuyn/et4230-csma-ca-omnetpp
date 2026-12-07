Nhiệm vụ: viết lại 12 file tài liệu tiếng Việt docs/Scenario01_IdleChannel.md ... docs/Scenario12_Saturation.md (ghi đè đúng 12 file đó, tên giữ nguyên, không sửa/tạo file nào khác).

Mục tiêu người dùng: CHỈ minh họa để hiểu CSMA/CA hoạt động thế nào, cơ chế nào. Viết NGẮN GỌN, dễ hiểu cho sinh viên. Mỗi file khoảng 50–80 dòng. Không viết phần thống kê, không bảng tham số dài, không nói về code C++.

Nguồn sự thật (chỉ dùng số liệu từ đây, KHÔNG bịa số):
- @simulations/omnetpp.ini : cấu hình 12 kịch bản (topo chung, ai gửi cho ai, tham số riêng).
- @results/timelines/ : diễn biến thật từ mô phỏng, mỗi dòng "<thời điểm µs> <nút> ...". File: S01..S09, S10a, S10b, S11a, S11b, S12 (.txt). "state X" là trạng thái MAC; "radio Transmission started <gói>" là bắt đầu phát (UdpBasicAppData/ACKLoss/NearFar/Propagation/Source... = DATA, WlanAck = ACK, RTS, CTS); "Reception ended: successfully/unsuccessfully" là kết quả thu. cw = cửa sổ tranh chấp.
- @docs/img/ : ảnh lý thuyết docs/img/SXX_theory.png đã vẽ sẵn (S10, S11 mỗi ảnh có hai phần (a)/(b)). Chèn bằng ![...](img/SXX_theory.png). KHÔNG chèn ảnh nào khác, không lấy ảnh từ bài báo/tài liệu có sẵn, không tạo ảnh mới. Không nhắc tới ảnh chụp Qtenv cũ (*.jpg).

Bối cảnh chung (đúng cho mọi kịch bản):
- OMNeT++ 6.5 + INET 4.7, IEEE 802.11b DCF, DATA 500 B ở 2 Mbit/s (~2,45 ms trên kênh), ACK/RTS/CTS ở 1 Mbit/s. Khe 20 µs, SIFS 10 µs, DIFS 50 µs, CWmin 31, CWmax 1023.
- Topo cố định 4 nút: A(200,150) B(200,450) C(700,300) D(1400,300) m. A–B 300 m, A–C = B–C ≈ 522 m, C–D 700 m: A, B, C nghe nhau; C, D nghe nhau. A–D = B–D ≈ 1210 m: D không nghe A, B (ngoài tầm giải mã ~790 m và tầm cảm nhận sóng mang ~1115 m). Trễ lan truyền A–C ≈ 1,74 µs.
- Va chạm chỉ do mô hình radio (SNIR) của INET quyết định, không ép kết quả.
- Trong Qtenv: tia màu chạy từ nút phát tới mọi nút lân cận: RTS cam, CTS tím, DATA xanh dương, ACK xanh lá; tia tới nút đích dày hơn và có mũi tên; gói thu hỏng thành nét đứt đỏ. Nút đổi màu/nhãn trạng thái: TX, RX, BACKOFF, FREEZE, BUSY, NAV, WAIT ACK, WAIT CTS, ERROR, RETRY (cw=... hiện khi CW đã tăng).
- Chạy: nhấp đúp file trong thư mục chay_kich_ban\ (S01_IdleChannel.cmd, S02_BusyChannel.cmd, S03_RandomBackoff.cmd, S04_Collision.cmd, S05_HiddenTerminal.cmd, S06_ExposedTerminal.cmd, S07_RTS_CTS.cmd, S08_RTSCollision.cmd, S09_ACKLoss.cmd, S10a_NearFar_0.1us.cmd, S10b_NearFar_1.2us.cmd, S11a_PropagationDelay_1us.cmd, S11b_PropagationDelay_10us.cmd, S12_Saturation.cmd), rồi bấm Run trong Qtenv.

Điểm riêng đã kiểm chứng (dùng đúng ý này):
- S01: A→B, kênh rỗi. C nghe DATA và ACK nên đặt NAV. D không nghe thấy gì.
- S02: A→B; gói của C (gửi B) đến lúc 2 ms khi A đang phát → C hoãn, sau ACK chờ DIFS + backoff rồi phát. D nghe DATA của C.
- S03: A và C cùng có gói lúc 1 ms; A rút 3 khe, C rút 20; A phát, C đóng băng còn 17 khe và sau đó dùng tiếp 17 khe (không rút số mới).
- S04: A và C cùng rút 13 khe → phát cùng lúc 1310 µs → B thu hỏng, không có ACK → hết giờ ACK, CW 31→63, rút lại; C phát lại trước, A đóng băng rồi phát sau.
- S05: nút ẩn: A và D cùng gửi cho C. D không nghe A nên thấy kênh rỗi và phát đè → C thu hỏng; lặp lại với CW 63, 127, 255 (xem timeline). (B nhận được DATA của A chỉ là nghe ké.)
- S06: nút lộ: B→A, C muốn gửi D. Gói C đến 1,8 ms khi B đang phát → C hoãn tới khi B xong (DATA+ACK) dù đích D ở ngoài vùng của B. Chỉ một lượt chạy. Ghi trung thực: trong topo này A cũng nghe C nên việc C hoãn không hoàn toàn thừa; kịch bản minh họa hành vi "nghe thấy bận thì hoãn", không có lượt đối chứng.
- S07: như S05 nhưng bật RTS/CTS: A gửi RTS, C trả CTS, D nghe CTS → đặt NAV và không phát đè; A gửi DATA, C ACK; sau đó D mới gửi RTS.
- S08: A và C (đều gửi B) bật backoffOptimization nên phát RTS ngay cùng lúc 1 ms → va chạm RTS tại B, hết giờ CTS, CW 63; A thắng lần sau. Ý chính: va chạm RTS (khung ngắn ~200 µs) tốn ít thời gian hơn va chạm DATA.
- S09: A→B; ACK của B tới A bị hỏng (riêng bộ thu của A bị làm kém đi) → A hết giờ ACK, phát lại cùng số thứ tự với cờ Retry, CW 63; B nhận bản trùng, loại bỏ, vẫn gửi ACK.
- S10 (gần–xa): riêng kịch bản này A phát 40 mW, C 10 mW → tại B tín hiệu A mạnh hơn C 10,8 dB. C phát lúc 1 ms, A trễ 0,1 µs (lượt a) hoặc 1,2 µs (lượt b); cả hai phát trước khi nghe được nhau. (a) tín hiệu mạnh A tới B trước → B nhận A thành công, C hết giờ ACK. (b) tín hiệu yếu C tới B trước → B khóa vào C, A là nhiễu mạnh → C hỏng, A bị bỏ qua, cả hai phát lại. Ý chính: máy thu khóa vào tín hiệu tới trước.
- S11 (trễ lan truyền): A và C gửi B; C bắt đầu sau A một khoảng δ. (a) δ = 1 µs < τ ≈ 1,74 µs → C chưa nghe thấy A, phát → va chạm tại B. (b) δ = 10 µs > τ → C đã nghe A, hoãn.
- S12 (tải nặng, lượt minh họa 3 nguồn, tải bão hòa): A, B, D cùng gửi C liên tục. A và B nghe nhau nên luân phiên/đóng băng; D không nghe A, B nên phát đè → va chạm tại C (nút ẩn khi tải nặng), CW tăng. Không đưa số liệu thống kê.

Cấu trúc bắt buộc của mỗi file (dùng đúng các tiêu đề này):
# Kịch bản NN – <tên tiếng Việt>
## 1. Mục đích            (1–3 câu: cơ chế nào được minh họa)
## 2. Topo và luồng gửi   (ai gửi cho ai; ai nghe ai; tham số riêng nếu có)
## 3. Cơ chế CSMA/CA       (giải thích ngắn cơ chế, 4–8 gạch đầu dòng)
## 4. Giản đồ lý thuyết    (chèn ảnh + 1–2 câu chú thích)
## 5. Mô phỏng chạy lần lượt  (danh sách đánh số 5–8 bước với thời điểm µs/ms LẤY TỪ timeline; với S10, S11 tách lượt a/b)
## 6. Quan sát trong Qtenv (tia màu nào xuất hiện, nhãn nào trên nút, điểm cần chú ý)
## 7. Cách chạy            (tên file .cmd)
## 8. Câu hỏi              (2–3 câu hỏi ngắn)

Văn phong: tiếng Việt có dấu, câu ngắn, dùng dấu phẩy thập phân kiểu Việt (2,45 ms). Không dùng emoji.
Sau khi ghi xong, in ra danh sách file đã ghi và số dòng mỗi file.
