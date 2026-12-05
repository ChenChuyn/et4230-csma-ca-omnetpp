# Hướng dẫn chạy mô phỏng từng kịch bản (ET4230 – Đề 04, CSMA/CA)

Tài liệu này hướng dẫn cài môi trường, chạy lại từng kịch bản S1–S6, xem mô phỏng trực quan trong Qtenv và dựng lại số liệu, đồ thị, báo cáo. Mọi lệnh viết cho Windows + OMNeT++ (MinGW clang64); trên Linux/macOS xem mục 8.

## 1. Cài đặt

| Thành phần | Phiên bản | Ghi chú |
|---|---|---|
| OMNeT++ | 6.5.0 | cài vào `C:\omnetpp`, build `make MODE=release` |
| INET Framework | 4.7.0 | đặt tại `deps/inet-4.7.0` trong thư mục dự án |
| Python | 3.x | chỉ dùng thư viện chuẩn |
| LaTeX | TeX Live / TinyTeX | XeLaTeX, `pgfplots`, `latexmk` (chỉ cần để dựng báo cáo) |

1. Cài OMNeT++ 6.5.0 theo Installation Guide, mở **mingwenv.cmd**, chạy `./configure && make MODE=release`.
2. Tải INET 4.7.0 (https://github.com/inet-framework/inet/releases/tag/v4.7.0), giải nén thành `deps/inet-4.7.0`.
3. Trong mingwenv: `cd <dự án>/deps/inet-4.7.0 && . setenv && make makefiles && make MODE=release -j8`.
   Có thể tắt bớt tính năng không dùng bằng `opp_featuretool disable ...` để build nhanh hơn; cần giữ `Ieee80211`, `Udp`, `Ipv4`, `VisualizationCanvas`.

Script `tools/opp.sh` mở môi trường OMNeT++ rồi chạy lệnh, nên có thể gọi từ Git Bash bình thường:

```sh
tools/opp.sh <thư_mục_làm_việc> '<lệnh>'
# nếu OMNeT++ không ở C:\omnetpp:
OMNETPP_ROOT=/d/omnetpp-6.5.0 tools/opp.sh ...
```

Trong các lệnh dưới đây `<dự án>` là đường dẫn dạng MSYS tới thư mục này, ví dụ `/d/MMT`. Nếu đang ở sẵn trong cửa sổ mingwenv thì bỏ `tools/opp.sh <dự án>` và chạy phần lệnh trong dấu nháy.

**Chạy thử (khoảng 10 giây)** để kiểm tra cài đặt:

```sh
tools/opp.sh <dự án> "tools/run.sh Cmdenv S1_NumSta -r '\$N==5 && \$rts==3000 && \$repetition==0' --sim-time-limit=0.3s --result-dir=/tmp/thu"
```

Thấy dòng `Calling finish() at end of Run #20` và `End.` là được.

## 2. Cấu trúc chung của một lần chạy

- Mô hình: `src/csmaca/Networks.ned` (mạng `CsmaCaNet`, `HiddenNet`), cấu hình: `src/csmaca/omnetpp.ini`.
- Mỗi kịch bản là một `[Config ...]` trong `omnetpp.ini`, quét tham số bằng `${...}` và lặp 5 lần (`repeat = 5`, `seed-set = ${repetition}`).
- Mỗi lần chạy: 11 s mô phỏng, bỏ 1 s đầu (warm-up), đo trong 10 s.
- `tools/run.sh <Cmdenv|Qtenv> <Config> [tham số]` chạy một cấu hình, kết quả ghi vào `results/<Config>/`.
- `tools/run_all.sh [Config...]` chạy song song mọi lần chạy của cấu hình (mặc định cả 6 kịch bản, 14 luồng; đổi bằng `JOBS=8`), rồi gọi `tools/export.sh` xuất scalar ra `results/<Config>.csv`.
- Chọn một lần chạy cụ thể bằng bộ lọc `-r`, ví dụ `-r '$N==20 && $rts==0 && $repetition==0'`. Liệt kê các lần chạy: thêm `-q runs`.

## 3. Các kịch bản

Tổng cộng 310 lần chạy, khoảng 1 giờ với 14 luồng.

### S1 – Số trạm (`S1_NumSta`)
- **Mục đích:** thông lượng bão hòa và tỷ lệ thử lại theo số trạm; so với mô hình Bianchi.
- **Mạng:** `CsmaCaNet`, sink ở tâm, $N$ trạm trên đường tròn 50 m (mọi trạm nghe nhau). Tải bão hòa 40 Mbit/s mỗi trạm.
- **Tham số:** `N ∈ {1,2,5,10,20,30,50}`, `rts ∈ {3000 (tắt), 0 (bật)}` → 14 điểm × 5 seed = 70 lần chạy.
- **Chạy:**
  ```sh
  tools/opp.sh <dự án> 'tools/run_all.sh S1_NumSta'
  ```
- **Xem trực quan một điểm** (ví dụ N = 20, RTS tắt):
  ```sh
  tools/opp.sh <dự án> "tools/run.sh Qtenv S1_NumSta -r '\$N==20 && \$rts==3000 && \$repetition==0'"
  ```
- **Trong báo cáo:** Mục 4.1, Hình 4.1–4.3, Bảng 4.1; diễn biến từng bước: Bảng B.1.

### S2 – Tải (`S2_Load`)
- **Mục đích:** chuyển từ tải nhẹ sang quá tải: thông lượng, PDR, trễ.
- **Mạng:** `CsmaCaNet`, $N = 10$, gói 1000 B đến theo Poisson.
- **Tham số:** tải tổng `L ∈ {2,5,10,15,20,25,30,40}` Mbit/s → 8 × 5 = 40 lần chạy.
- **Chạy:** `tools/opp.sh <dự án> 'tools/run_all.sh S2_Load'`
- **Xem một điểm:** `-r '$L==2 && $repetition==0'` (tải nhẹ) hoặc `-r '$L==40 && $repetition==0'` (quá tải).
- **Trong báo cáo:** Mục 4.2, Hình 4.4–4.5; Bảng B.2.

### S3 – Cửa sổ tranh chấp (`S3_CW`)
- **Mục đích:** đánh đổi va chạm – thời gian rỗi theo $CW_{\min}$.
- **Tham số:** `N ∈ {5,20,50}`, `cw ∈ {7,15,31,63,127,255}` ($CW_{\max}=1023$), tải bão hòa → 18 × 5 = 90 lần chạy.
- **Chạy:** `tools/opp.sh <dự án> 'tools/run_all.sh S3_CW'`
- **Xem một điểm:** `-r '$N==5 && $cw==7 && $repetition==0'`
- **Trong báo cáo:** Mục 4.3, Hình 4.6–4.7; Bảng B.3, B.4.

### S4 – RTS/CTS theo kích thước gói (`S4_RtsSize`)
- **Mục đích:** chi phí của RTS/CTS khi không có nút ẩn.
- **Tham số:** $N=20$, tải trọng `size ∈ {100,500,1000,1500}` B, `rts ∈ {3000, 0}` → 8 × 5 = 40 lần chạy. Ngưỡng phân mảnh đặt 2346 B để gói 1500 B không bị phân mảnh.
- **Chạy:** `tools/opp.sh <dự án> 'tools/run_all.sh S4_RtsSize'`
- **Xem một điểm:** `-r '$size==1000 && $rts==0 && $repetition==0'`
- **Trong báo cáo:** Mục 4.4, Hình 4.8–4.9; Bảng B.5, B.6.

### S5 – Nút ẩn (`S5_Hidden`)
- **Mục đích:** hiệu quả RTS/CTS khi có nút ẩn; độ công bằng.
- **Mạng:** `HiddenNet`: staA và staC cách nhau 500 m (không nghe nhau, tầm 300 m), cùng cách sink 250 m; staD gần sink.
- **Tham số:** tải mỗi trạm `R ∈ {1,2,4,8,12}` Mbit/s, `rts ∈ {3000, 0}` → 10 × 5 = 50 lần chạy.
- **Chạy:** `tools/opp.sh <dự án> 'tools/run_all.sh S5_Hidden'`
- **Xem trực quan:** dùng cấu hình trình diễn (mục 5) `DemoHidden` và `DemoHiddenRts`.
- **Trong báo cáo:** Mục 4.5, Hình 4.10–4.12; Bảng B.7, B.8.

### S6 – Nút lộ (`S6_Exposed`)
- **Mục đích:** CSMA/CA hoãn phát không cần thiết khi hai trạm phát nghe nhau nhưng hai nút thu không bị nhiễu (mất tái sử dụng không gian); RTS/CTS có giúp không.
- **Mạng:** `ExposedNet`: sinkB ← staB … staC → sinkC trên một đường thẳng, mỗi trạm cách nút thu của mình 250 m, staB–staC cách nhau `d`.
- **Tham số:** `d ∈ {200, 350}` m (200 m: staB, staC nghe nhau; 350 m: hai cặp độc lập), `rts ∈ {3000, 0}`, tải bão hòa → 4 × 5 = 20 lần chạy.
- **Chạy:** `tools/opp.sh <dự án> 'tools/run_all.sh S6_Exposed'`
- **Xem trực quan:** `tools/opp.sh <dự án> 'sh tools/show.sh S6'` hoặc cấu hình `DemoExposed` (chọn run #0: d = 200 m, RTS/CTS tắt).
- **Trong báo cáo:** Mục 4.6, Hình 4.13–4.15, Bảng 4.2; Bảng B.9. Đánh giá điểm mạnh/yếu: Chương 5.

Chạy cả 6 kịch bản một lần: `tools/opp.sh <dự án> 'tools/run_all.sh'`.

## 4. Từ kết quả thô tới đồ thị và báo cáo

```sh
python scripts/analyze.py results    # results/<Config>.csv (hoặc .csv.gz) -> results/*_agg.dat, trung bình + CI 95%
python scripts/bianchi.py results    # đường lý thuyết Bianchi -> results/bianchi_*.dat
cd report && latexmk -xelatex main.tex   # đồ thị PGFPlots đọc trực tiếp các tệp .dat
```

Repo đã kèm `results/*.csv.gz` (scalar của cả 310 lần chạy) và các tệp `.dat`, nên có thể dựng lại đồ thị, báo cáo mà không cần chạy lại mô phỏng. Chạy lại mô phỏng sẽ sinh `results/<Config>.csv` (không nén); `analyze.py` ưu tiên tệp này.

Chỉ tiêu (xem Mục 3.5 của báo cáo): thông lượng = tổng byte UDP nhận × 8 / 10 s; PDR = gói nhận / gói gửi; trễ = `endToEndDelay` trung bình; tỷ lệ thử lại = 1 − DATA thành công / số lần truy nhập kênh; công bằng = chỉ số Jain.

## 5. Trình diễn trong Qtenv

Xem nhanh một điểm tiêu biểu của từng kịch bản (bật hiển thị tín hiệu, kết quả ghi vào `results/qtenv/`):

```sh
tools/opp.sh <dự án> 'sh tools/show.sh S1'   # S1..S6
```

```sh
tools/opp.sh <dự án> 'tools/run.sh Qtenv Demo'           # 5 trạm, RTS/CTS bật
tools/opp.sh <dự án> 'tools/run.sh Qtenv DemoHidden'     # nút ẩn, RTS/CTS tắt: thấy va chạm ở sink
tools/opp.sh <dự án> 'tools/run.sh Qtenv DemoHiddenRts'  # nút ẩn, RTS/CTS bật: CTS chặn trạm ẩn
tools/opp.sh <dự án> 'tools/run.sh Qtenv DemoExposed'    # nút lộ: staB phát thì staC phải chờ (chọn run #0)
```

Trong Qtenv bấm **Run** (hoặc **Fast**) rồi **Stop** ở thời điểm muốn xem; vòng tròn là tín hiệu đang lan truyền, mũi tên là liên kết vật lý/tầng liên kết. Ảnh trong báo cáo được xuất bằng *Export to PDF* (vùng *Module rectangle*).

## 6. Giản đồ thời gian (Hình 4.2, 4.4, 4.6, 4.8, 4.11, 4.14)

```sh
tools/opp.sh <dự án>/src/csmaca "opp_run -u Cmdenv -c DemoHidden --sim-time-limit=0.1s --**.vector-recording=true --result-dir=<dự án>/results/trace"
tools/opp.sh <dự án>/src/csmaca "opp_run -u Cmdenv -c DemoHiddenRts --sim-time-limit=0.1s --**.vector-recording=true --result-dir=<dự án>/results/trace"
```

Sau đó xuất vector `transmissionState` ra CSV bằng `opp_scavetool export -F CSV-R` và chạy `scripts/trace.py` (xem đầu tệp) để sinh `report/figs/trace_hidden_*.tex`.

Giản đồ của mọi kịch bản (S1–S6) dùng chung các tệp vector do `tools/step_logs.sh` ghi ở mục 7: sau khi chạy script đó, `python scripts/trace.py all` sinh toàn bộ `report/figs/trace_*.tex`.

## 7. Bảng diễn biến trao đổi bản tin (Phụ lục B)

```sh
tools/opp.sh <dự án> 'sh tools/step_logs.sh'   # ghi log sự kiện chi tiết của 7 lần chạy (20 ms đầu) vào results/steps/
python scripts/steps.py all                     # sinh report/figs/steps_*.tex
```

Mô phỏng tất định theo seed nên các bảng sinh lại giống hệt bảng trong báo cáo. Xem một khoảng thời gian bất kỳ:
`python scripts/steps.py results/steps/S1_N5.txt 6.6 7.7 - [nút1,nút2] [--arrivals]` (thời gian tính bằng ms).

## 8. Linux / macOS

Không cần `tools/opp.sh`: vào thư mục OMNeT++ chạy `. setenv`, rồi gọi trực tiếp `tools/run.sh`, `tools/run_all.sh`, `tools/export.sh`, `tools/step_logs.sh` từ thư mục dự án.

## 9. Lỗi thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| `opp_run: command not found` | Chưa vào môi trường OMNeT++: dùng `tools/opp.sh` hoặc mingwenv |
| `Cannot load library ... INET` | Chưa build INET hoặc INET không nằm ở `deps/inet-4.7.0` |
| Bộ lọc `-r '$N==5'` bị shell thay `$N` | Đặt trong nháy đơn, hoặc viết `\$N` khi cả lệnh nằm trong nháy kép |
| Qtenv không mở | Kiểm tra OMNeT++ được build kèm Qtenv (`WITH_QTENV=yes` trong `configure.user`) |
