#!/bin/sh
# Mở Qtenv một kịch bản và dừng ở thời điểm cho trước: snap.sh <Config> <run> <time>
cd /d/MMT && exec tools/opp.sh /d/MMT/CSMA_CA_Education "sh run.sh Qtenv $1 -r '$2' --sim-time-limit=$3 --result-dir=../results/qtenv"
