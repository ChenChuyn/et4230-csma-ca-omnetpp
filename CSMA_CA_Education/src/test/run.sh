#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../../simulations"
configs=(G5_VisContention G5_VisControl G5_VisRtsCts G5_VisHiddenCollision G5_VisRetryLimit G5_VisDefer G5_VisFakeGui)
if (( $# )); then configs=("$@"); fi
for config in "${configs[@]}"; do
    opp_run -u Cmdenv -f omnetpp.ini -f g5_vis.ini -c "$config" \
        -n '.;../src;../../deps/inet-4.7.0/src' \
        -l ../../deps/inet-4.7.0/src/INET -l ../src/csmaedu \
        --cmdenv-express-mode=false 2>&1 \
        | sed 's/\x1b\[[0-9;]*m//g' > "../results/$config.log"
    echo "$config completed"
done
