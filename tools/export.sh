#!/bin/sh
# Xuất scalar + itervar + histogram (endToEndDelay) của các kịch bản ra CSV-R. Chạy trong môi trường OMNeT++.
ROOT=$(cd "$(dirname "$0")/.." && pwd)
for cfg in ${@:-S1_NumSta S2_Load S3_CW S4_RtsSize S5_Hidden S6_Exposed}; do
  opp_scavetool export -F CSV-R -o "$ROOT/results/$cfg.csv" \
    -f "type =~ scalar OR type =~ itervar OR type =~ histogram OR type =~ statistics" "$ROOT"/results/$cfg/*.sca
done
