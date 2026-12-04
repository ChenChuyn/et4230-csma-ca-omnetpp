#!/bin/sh
# Ghi log sự kiện chi tiết (Cmdenv, không express) của 8 lần chạy dùng cho bảng diễn biến ở Phụ lục B,
# rồi bỏ mã màu ANSI. Chạy trong môi trường OMNeT++; sau đó: python scripts/steps.py all
ROOT=$(cd "$(dirname "$0")/.." && pwd)
mkdir -p "$ROOT/results/steps"
cd "$ROOT/src/csmaca"
while read name cfg filter; do
  opp_run -u Cmdenv -c $cfg -r "$filter" --sim-time-limit=20ms --warmup-period=0s \
    --cmdenv-express-mode=false --cmdenv-event-banners=true --result-dir="$ROOT/results/steps/out" \
    > "$ROOT/results/steps/$name.log" 2>&1
  sed 's/\x1b\[[0-9;]*m//g' "$ROOT/results/steps/$name.log" > "$ROOT/results/steps/$name.txt"
  echo "$name: $(wc -l < "$ROOT/results/steps/$name.txt") dòng"
done <<'EOF'
S1_N5 S1_NumSta $N==5 && $rts==3000 && $repetition==0
S2_L2 S2_Load $L==2 && $repetition==0
S3_cw7 S3_CW $N==5 && $cw==7 && $repetition==0
S3_cw255 S3_CW $N==5 && $cw==255 && $repetition==0
S4_rts S4_RtsSize $size==1000 && $rts==0 && $repetition==0
S5_basic DemoHidden $repetition==0
S5_rts DemoHiddenRts $repetition==0
EOF
