#!/bin/sh
# Mở Qtenv một kịch bản và dừng ở thời điểm cho trước: snap.sh <Config> <run> <time>
E=$(cd "$(dirname "$0")/.." && pwd)
exec sh "$E/../tools/opp.sh" "$E" "sh run.sh Qtenv $1 -r '$2' --sim-time-limit=$3 --result-dir=../results/qtenv"
