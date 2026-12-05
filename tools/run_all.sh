#!/bin/sh
# Chạy kịch bản (mặc định cả 6; Cmdenv, song song) rồi xuất scalar ra CSV. Chạy trong môi trường OMNeT++.
# Dùng: tools/run_all.sh [S1_NumSta S2_Load ...]   Số luồng: JOBS=8 tools/run_all.sh
ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT/src/csmaca"
for cfg in ${@:-S1_NumSta S2_Load S3_CW S4_RtsSize S5_Hidden S6_Exposed}; do
  echo "== $cfg"
  opp_runall -j${JOBS:-14} opp_run -u Cmdenv -c $cfg --result-dir="$ROOT/results/$cfg" > "$ROOT/results/$cfg.log" 2>&1
  grep -c "Error" "$ROOT/results/$cfg.log"
  sh "$ROOT/tools/export.sh" $cfg
done
