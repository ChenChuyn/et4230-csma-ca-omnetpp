#!/bin/sh
# Chạy một kịch bản. Dùng trong cửa sổ OMNeT++ (mingwenv) hoặc qua ../tools/opp.sh:
#   ./run.sh                          -> mở Qtenv, chọn kịch bản trong hộp thoại
#   ./run.sh Qtenv Scenario05_HiddenTerminal
#   ./run.sh Cmdenv Scenario12_Saturation
# Kết quả (.sca, .vec, .elog) ghi vào results/<Config>/.
ROOT=$(cd "$(dirname "$0")" && pwd)
cd "$ROOT/simulations" || exit 1
ui=${1:-Qtenv}; shift
[ -n "$1" ] && { cfg=$1; shift; exec opp_run -u $ui -c $cfg "$@"; }
exec opp_run -u $ui "$@"
