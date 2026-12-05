# ET4230 – Đề 04: CSMA/CA (IEEE 802.11 DCF) – OMNeT++ 6.5 / INET 4.7

Mô phỏng tranh chấp kênh vô tuyến CSMA/CA: 5 kịch bản (số trạm, tải, contention window, RTS/CTS, nút ẩn), 5 seed mỗi điểm, đối chiếu mô hình Bianchi.

## Cấu trúc
| Thư mục | Nội dung |
|---|---|
| `src/csmaca/` | `Networks.ned` (CsmaCaNet, HiddenNet, ExposedNet), `omnetpp.ini` (S1–S6, Demo, DemoHidden, DemoHiddenRts, DemoExposed) |
| `scripts/` | `bianchi.py` (mô hình giải tích), `analyze.py` (tổng hợp CSV → .dat, CI 95%), `trace.py` (giản đồ thời gian TikZ từ vector trạng thái radio), `steps.py` (bảng diễn biến trao đổi bản tin từ log Cmdenv: `python scripts/steps.py all`) |
| `tools/` | `opp.sh` (chạy lệnh trong môi trường OMNeT++), `run.sh` (1 cấu hình), `run_all.sh` (toàn bộ), `export.sh` (xuất scalar + histogram trễ ra CSV), `step_logs.sh` (log sự kiện cho bảng diễn biến) |
| `results/` | `*.csv.gz` (scalar thô của 310 lần chạy, nén), `*_agg.dat` (đã tổng hợp), `bianchi_*.dat` |
| `report/` | Báo cáo LaTeX (`main.tex`, biên dịch bằng XeLaTeX) |
| `deps/` | INET 4.7.0 (không nộp kèm, tải từ https://github.com/inet-framework/inet/releases/tag/v4.7.0) |

## Môi trường
- Windows 11, OMNeT++ 6.5.0 tại `C:\omnetpp` (clang64, `make MODE=release`)
- INET 4.7.0 tại `deps/inet-4.7.0`; tắt các tính năng không dùng (`opp_featuretool disable -f TSN ...`), giữ `Ieee80211`, `Udp`, `Ipv4`, `VisualizationCanvas`
- Python 3 (chỉ thư viện chuẩn), TinyTeX (XeLaTeX, pgfplots)

## Chạy lại
Hướng dẫn đầy đủ cho từng kịch bản S1–S6: **[HUONG_DAN_CHAY.md](HUONG_DAN_CHAY.md)**. Tóm tắt (Windows, Git Bash; `/d/MMT` là thư mục dự án):
```sh
tools/opp.sh /d/MMT 'tools/run_all.sh'        # 310 lần chạy, ~1 giờ với 14 luồng
python scripts/bianchi.py results              # đường lý thuyết
python scripts/analyze.py results              # trung bình + CI 95%
cd report && latexmk -xelatex main.tex         # báo cáo PDF
tools/opp.sh /d/MMT 'tools/run.sh Qtenv Demo'  # trình diễn (hoặc DemoHidden, DemoHiddenRts, DemoExposed)
# giản đồ thời gian nút ẩn: ghi vector trạng thái radio 0,1 s rồi sinh TikZ
tools/opp.sh /d/MMT/src/csmaca 'opp_run -u Cmdenv -c DemoHidden --sim-time-limit=0.1s --**.vector-recording=true --result-dir=/d/MMT/results/trace'
```
Chạy một lần nhỏ để thử: `tools/opp.sh /d/MMT 'tools/run.sh Cmdenv S1_NumSta -r 0 --sim-time-limit=2s'`.

## Ghi chú
- Tỷ lệ thử lại = 1 − (gói thành công / số lần truy nhập kênh); lần truy nhập là khung DATA (RTS tắt) hoặc RTS (RTS bật). INET không đặt bit Retry cho RTS phát lại nên không dùng thống kê `packetSentToPeerWithRetry`.
- S4 đặt `fragmentationThreshold = 2346B`: với ngưỡng mặc định 1500 B của INET, gói UDP 1500 B (khung 1564 B) bị phân mảnh MAC.
- Mã INET: LGPL v3, không sửa. Khai báo AI: xem phụ lục báo cáo.
