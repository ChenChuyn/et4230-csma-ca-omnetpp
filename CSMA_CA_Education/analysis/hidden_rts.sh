#!/bin/sh
# Biểu đồ 6: nút ẩn RTS/CTS tắt (Scenario05) và bật (Scenario07), cùng vị trí và tham số radio,
# lưu lượng Poisson liên tục 2 s, 4 mức tải mỗi nút x 3 seed. Chạy: tools/opp.sh <simulations> 'sh ../analysis/hidden_rts.sh'
out=../results/hidden_cmp
for cfg in Scenario05_HiddenTerminal Scenario07_RTS_CTS; do
 for iv in 5ms 10ms 20ms 40ms; do
  for s in 0 1 2; do
   opp_run -u Cmdenv -c $cfg --sim-time-limit=2s --seed-set=$s --record-eventlog=false \
     --**.vector-recording=false --*.radioMedium.sameTransmissionStartTimeCheck='"ignore"' --cmdenv-express-mode=true --**.cmdenv-log-level=off \
     --*.A.app[1].stopTime=-1s --*.C.app[1].stopTime=-1s \
     --*.A.app[1].sendInterval="exponential($iv)" --*.C.app[1].sendInterval="exponential($iv)" \
     --result-dir=$out --output-scalar-file="$out/$cfg-iv$iv-s$s.sca" >/dev/null 2>&1 || echo "FAIL $cfg $iv $s"
  done
 done
done
opp_scavetool export -F CSV-R -o $out/hidden.csv $out/*.sca >/dev/null && echo exported
