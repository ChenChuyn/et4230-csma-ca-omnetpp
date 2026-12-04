#!/bin/sh
# Chạy toàn bộ 5 kịch bản (Cmdenv, song song) rồi xuất scalar ra CSV. Chạy trong môi trường OMNeT++.
INET=/d/MMT/deps/inet-4.7.0
cd /d/MMT/src/csmaca
for cfg in S1_NumSta S2_Load S3_CW S4_RtsSize S5_Hidden; do
  echo "== $cfg"
  opp_runall -j14 opp_run -u Cmdenv -c $cfg --result-dir=/d/MMT/results/$cfg > /d/MMT/results/$cfg.log 2>&1
  grep -c "Error" /d/MMT/results/$cfg.log
  sh /d/MMT/tools/export.sh $cfg
done
