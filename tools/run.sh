#!/bin/sh
# Chạy mô phỏng: tools/run.sh <Cmdenv|Qtenv> <config> [tham số opp_run khác]
# Dùng trong môi trường OMNeT++ (tools/opp.sh lo việc này). Kết quả ghi vào results/<config>/.
ROOT=$(cd "$(dirname "$0")/.." && pwd)
ui=$1; cfg=$2; shift 2
cd "$ROOT/src/csmaca" && opp_run -u $ui -c $cfg --result-dir="$ROOT/results/$cfg" "$@"
