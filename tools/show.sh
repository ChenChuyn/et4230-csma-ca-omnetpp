#!/bin/sh
# Mở Qtenv cho một điểm tiêu biểu của kịch bản, bật hiển thị tín hiệu và liên kết.
# Dùng (trong môi trường OMNeT++): tools/show.sh S1|S2|S3|S4|S5|S6
# Kết quả ghi vào results/qtenv/ để không ghi đè số liệu của các lần chạy chính.
ROOT=$(cd "$(dirname "$0")/.." && pwd)
case $1 in
  S1) cfg=S1_NumSta;  f='$N==20 && $rts==3000 && $repetition==0' ;;  # 20 trạm, truy nhập cơ bản
  S2) cfg=S2_Load;    f='$L==10 && $repetition==0' ;;               # 10 trạm, tải tổng 10 Mbit/s
  S3) cfg=S3_CW;      f='$N==20 && $cw==7 && $repetition==0' ;;     # CWmin = 7: va chạm nhiều
  S4) cfg=S4_RtsSize; f='$size==1500 && $rts==0 && $repetition==0' ;; # RTS/CTS bật, gói 1500 B
  S5) cfg=S5_Hidden;  f='$R==4 && $rts==3000 && $repetition==0' ;;  # nút ẩn, RTS/CTS tắt
  S6) cfg=S6_Exposed; f='$d==200 && $rts==3000 && $repetition==0' ;; # nút lộ, RTS/CTS tắt
  *) echo "Dùng: tools/show.sh S1|S2|S3|S4|S5|S6"; exit 1 ;;
esac
cd "$ROOT/src/csmaca" && opp_run -u Qtenv -c $cfg -r "$f" --result-dir="$ROOT/results/qtenv" \
  --*.visualizer.mediumVisualizer.displaySignals=true \
  --*.visualizer.physicalLinkVisualizer.displayLinks=true \
  --*.visualizer.dataLinkVisualizer.displayLinks=true \
  --*.visualizer.dataLinkVisualizer.packetFilter='"UDP*"'
