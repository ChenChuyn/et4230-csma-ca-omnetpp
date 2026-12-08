#!/bin/sh
# Chạy lại từng lượt minh họa bằng Cmdenv (log chi tiết) và rút diễn biến gọn vào results/timelines/<tên>.txt:
# trạng thái MAC (stateVis), khung phát (loại, nút nhận) và kết quả thu. Dùng: tools/opp.sh <simulations> 'sh ../analysis/timelines.sh'
out=../results/timelines; mkdir -p $out
while read name cfg run lim; do
  opp_run -u Cmdenv -c $cfg -r $run --sim-time-limit=$lim --result-dir=$out/raw --cmdenv-express-mode=false \
    --record-eventlog=false --**.cmdenv-log-level=detail --cmdenv-log-prefix="[t=%t %M] " 2>&1 \
    | sed 's/\x1b\[[0-9;]*m//g' > $out/$name.log
  python ../analysis/timeline.py $out/$name.log > $out/$name.txt
  echo "$name: $(wc -l < $out/$name.txt) dòng"
done <<'LIST'
S01 Scenario01_IdleChannel 0 20ms
S02 Scenario02_BusyChannel 0 20ms
S03 Scenario03_RandomBackoff 0 20ms
S04 Scenario04_Collision 0 25ms
S05 Scenario05_HiddenTerminal 0 12ms
S06 Scenario06_ExposedTerminal 0 10ms
S07 Scenario07_RTS_CTS 0 12ms
S08 Scenario08_RTSCollision 0 20ms
S09 Scenario09_ACKLoss 0 20ms
S10a Scenario10_NearFar 0 8ms
S10b Scenario10_NearFar 1 8ms
S11a Scenario11_PropagationDelay 0 15ms
S11b Scenario11_PropagationDelay 1 15ms
S12 Scenario12_Saturation 33 12ms
LIST
