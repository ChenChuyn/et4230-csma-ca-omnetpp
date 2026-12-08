#!/bin/sh
# Chạy mọi lần chạy của Scenario01-11 bằng Cmdenv, log chi tiết vào results/check/. Dùng: tools/opp.sh <simulations> 'sh ../analysis/run_check.sh'
mkdir -p ../results/check
for c in Scenario01_IdleChannel Scenario02_BusyChannel Scenario03_RandomBackoff Scenario04_Collision Scenario05_HiddenTerminal Scenario06_ExposedTerminal Scenario07_RTS_CTS Scenario08_RTSCollision Scenario09_ACKLoss Scenario10_NearFar Scenario11_PropagationDelay; do
  n=$(opp_run -c $c -q numruns 2>/dev/null | sed -n 's/Number of runs: //p')
  i=0; while [ $i -lt $n ]; do
    opp_run -u Cmdenv -c $c -r $i --cmdenv-express-mode=false --**.cmdenv-log-level=detail \
      --cmdenv-log-prefix="[t=%t %M] " 2>&1 | sed 's/\x1b\[[0-9;]*m//g' > ../results/check/$c-$i.log
    echo "$c #$i: $(grep -c . ../results/check/$c-$i.log) lines, $(grep -c 'Error' ../results/check/$c-$i.log) errors, $(tail -1 ../results/check/$c-$i.log)"
    i=$((i+1))
  done
done
