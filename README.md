# ET4230 – Đề 04: CSMA/CA (IEEE 802.11 DCF) – OMNeT++ 6.5 / INET 4.7

Bộ mô phỏng giáo dục 12 kịch bản CSMA/CA trên một mạng 4 nút cố định (A, B, C, D): DIFS, backoff, đóng băng, ACK, va chạm và nhân đôi CW, RTS/CTS và NAV, nút ẩn, nút lộ, gần–xa, trễ lan truyền, tải nặng.

## Cấu trúc
| Thư mục | Nội dung |
|---|---|
| [`CSMA_CA_Education/`](CSMA_CA_Education/README.md) | Mô phỏng: mạng `CSMA4Nodes`, `omnetpp.ini` (12 `[Config Scenario01..12]`), hai module hiển thị tự viết, tài liệu từng kịch bản (`docs/`), file nhấp đúp để chạy (`chay_kich_ban/`), script phân tích và kiểm thử (`analysis/`) |
| `report/` | Báo cáo LaTeX (`main.tex`, XeLaTeX). Số liệu S12 trong `report/data/` |
| `tools/opp.sh` | Chạy một lệnh trong môi trường OMNeT++ từ Git Bash |
| `deps/` | INET 4.7.0 (không nằm trong repo; `setup.cmd` tải bản đã build vào `deps/inet-4.7.0`) |
| `setup.cmd` | Cài đặt một lần sau khi clone |

## Cài đặt

Chỉ cần làm một lần trên máy Windows 10/11 (x64).

1. **Cài OMNeT++ 6.5.0** (đúng phiên bản này, vì `src/libcsmaedu.dll` và gói INET được build cho nó): tải `omnetpp-6.5.0-windows-x86_64.zip` tại https://omnetpp.org/download/, giải nén thành `C:\omnetpp`, rồi làm theo *Installation Guide* phần Windows: mở `mingwenv.cmd`, chạy `./configure && make`. Cài ở chỗ khác thì đặt biến môi trường `OMNETPP_ROOT` trỏ tới thư mục đó.
2. **Clone repo** (đường dẫn không nên có dấu cách):
   ```sh
   git clone https://github.com/ChenChuyn/et4230-csma-ca-omnetpp.git
   ```
3. **Nhấp đúp `setup.cmd`** ở thư mục gốc repo. Script tự tìm OMNeT++ rồi tải INET 4.7.0 đã build sẵn (~30 MB, [Release `inet-4.7.0-win64`](https://github.com/ChenChuyn/et4230-csma-ca-omnetpp/releases/tag/inet-4.7.0-win64)) vào `deps/inet-4.7.0`.

Không cần build C++ của dự án: `CSMA_CA_Education/src/libcsmaedu.dll` đã có sẵn trong repo.

<details><summary>Không tải được gói INET, hoặc dùng Linux/macOS: build INET từ mã nguồn (~30–60 phút)</summary>

Trong cửa sổ OMNeT++ (`mingwenv.cmd` trên Windows, hoặc shell đã `. setenv`), tại thư mục gốc repo:

```sh
mkdir -p deps && cd deps
curl -LO https://github.com/inet-framework/inet/releases/download/v4.7.0/inet-4.7.0-src.tgz
tar xzf inet-4.7.0-src.tgz && cd inet-4.7.0
. ./setenv && make makefiles && make MODE=release -j8
cd ../../CSMA_CA_Education/src && bash build.sh      # build lại libcsmaedu cho máy này
```
</details>

Tùy chọn: Python 3 để chạy `analysis/verify_scenarios.py`; XeLaTeX (MiKTeX hoặc TeX Live) để biên dịch báo cáo.

## Chạy

- **Xem từng kịch bản:** nhấp đúp file trong `CSMA_CA_Education/chay_kich_ban/` (ví dụ `S05_HiddenTerminal.cmd`), Qtenv mở lên, bấm **Run**. Hướng dẫn và kết quả mong đợi: [`HUONG_DAN.md`](CSMA_CA_Education/chay_kich_ban/HUONG_DAN.md).
- **Từ Git Bash**, tại thư mục gốc repo:
```sh
tools/opp.sh "$PWD/CSMA_CA_Education" 'sh run.sh Qtenv Scenario07_RTS_CTS'            # một kịch bản trong Qtenv
tools/opp.sh "$PWD/CSMA_CA_Education" 'sh run.sh Cmdenv Scenario01_IdleChannel'        # không giao diện
tools/opp.sh "$PWD/CSMA_CA_Education/simulations" 'sh ../analysis/timelines.sh'      # log -> results/timelines/*.txt
python CSMA_CA_Education/analysis/verify_scenarios.py                                  # kiểm cơ chế từng lượt (14/14 PASS)
cd report && latexmk -xelatex main.tex                                                 # báo cáo PDF (bản dựng sẵn: report/main.pdf)
```
Chi tiết (build lại thư viện C++, tạo lại hình và tài liệu): [`CSMA_CA_Education/README.md`](CSMA_CA_Education/README.md).

## Ghi chú
- Mã INET: LGPL v3, không sửa. Hai module `PacketRayVisualizer`, `MacStateVisualizer` chỉ quan sát signal, không đổi kết quả mô phỏng.
- `EduDcf` (bản sao `Dcf.ned` của INET) chỉ thay bộ chọn tốc độ để RTS theo `controlFrameBitrate` (2 Mbit/s, ≈ 272 µs), gần bằng DATA (≈ 312 µs) và CTS/ACK (≈ 304 µs).
- Mọi kịch bản chạy đủ RTS → CTS → DATA → ACK (`rtsThreshold = 0B`); `NavCtsPolicy` cho bên nhận trả CTS theo NAV như chuẩn 802.11. Mỗi nút hiện `muốn phát → X` khi có gói chờ gửi.
- Khai báo sử dụng AI: phụ lục D của báo cáo.
