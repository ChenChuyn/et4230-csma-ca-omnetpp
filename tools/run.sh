#!/bin/sh
# Chạy mô phỏng: tools/run.sh <Cmdenv|Qtenv> <config> [tham số opp_run khác]
# Dùng trong môi trường OMNeT++ (tools/opp.sh lo việc này).
ui=$1; cfg=$2; shift 2
INET=/d/MMT/deps/inet-4.7.0
cd /d/MMT/src/csmaca && opp_run -u $ui -c $cfg --result-dir=/d/MMT/results/$cfg "$@"
