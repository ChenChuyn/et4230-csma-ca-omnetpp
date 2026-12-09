# ET4230 – Đề 04: CSMA/CA (IEEE 802.11 DCF) – OMNeT++ 6.5 / INET 4.7

Bộ mô phỏng giáo dục 12 kịch bản CSMA/CA trên một mạng 4 nút cố định (A, B, C, D): DIFS, backoff, đóng băng, ACK, va chạm và nhân đôi CW, RTS/CTS và NAV, nút ẩn, nút lộ, gần–xa, trễ lan truyền, tải nặng.

## Cấu trúc
| Thư mục | Nội dung |
|---|---|
| [`CSMA_CA_Education/`](CSMA_CA_Education/README.md) | Mô phỏng: mạng `CSMA4Nodes`, `omnetpp.ini` (12 `[Config Scenario01..12]`), hai module hiển thị tự viết, tài liệu từng kịch bản (`docs/`), file nhấp đúp để chạy (`chay_kich_ban/`), script phân tích và kiểm thử (`analysis/`) |
| `report/` | Báo cáo LaTeX (`main.tex`, XeLaTeX). Số liệu S12 trong `report/data/` |
| `tools/opp.sh` | Chạy một lệnh trong môi trường OMNeT++ từ Git Bash |
| `deps/` | INET 4.7.0 (không nộp kèm, tải từ https://github.com/inet-framework/inet/releases/tag/v4.7.0, giải nén thành `deps/inet-4.7.0`) |

## Môi trường
- Windows 11, OMNeT++ 6.5.0 tại `C:\omnetpp` (clang64, `make MODE=release`)
- INET 4.7.0 tại `deps/inet-4.7.0`, cần các tính năng `Ieee80211`, `Udp`, `Ipv4`, `VisualizationCanvas`
- Python 3 (thư viện chuẩn; PyMuPDF chỉ để dựng lại hình), TinyTeX (XeLaTeX, pgfplots)

## Chạy
- Xem từng kịch bản: nhấp đúp file trong `CSMA_CA_Education/chay_kich_ban/`, bấm **Run** trong Qtenv. Hướng dẫn và kết quả mong đợi: [`HUONG_DAN.md`](CSMA_CA_Education/chay_kich_ban/HUONG_DAN.md).
- Từ Git Bash (thư mục này):
```sh
tools/opp.sh /d/MMT/CSMA_CA_Education 'sh run.sh Qtenv Scenario07_RTS_CTS'           # một kịch bản trong Qtenv
tools/opp.sh /d/MMT/CSMA_CA_Education/simulations 'sh ../analysis/timelines.sh'     # log Cmdenv -> results/timelines/*.txt
python CSMA_CA_Education/analysis/verify_scenarios.py                                 # kiểm cơ chế từng lượt (14/14 PASS)
cd report && latexmk -xelatex main.tex                                                # báo cáo PDF
```
Chi tiết (build lại thư viện C++, tạo lại hình và tài liệu): [`CSMA_CA_Education/README.md`](CSMA_CA_Education/README.md).

## Ghi chú
- Mã INET: LGPL v3, không sửa. Hai module `PacketRayVisualizer`, `MacStateVisualizer` chỉ quan sát signal, không đổi kết quả mô phỏng.
- `EduDcf` (bản sao `Dcf.ned` của INET) chỉ thay bộ chọn tốc độ để RTS theo `controlFrameBitrate` (2 Mbit/s, ≈ 272 µs), gần bằng DATA (≈ 312 µs) và CTS/ACK (≈ 304 µs).
- Mọi kịch bản chạy đủ RTS → CTS → DATA → ACK (`rtsThreshold = 0B`); `NavCtsPolicy` cho bên nhận trả CTS theo NAV như chuẩn 802.11. Mỗi nút hiện `muốn phát → X` khi có gói chờ gửi.
- Khai báo sử dụng AI: phụ lục D của báo cáo.
