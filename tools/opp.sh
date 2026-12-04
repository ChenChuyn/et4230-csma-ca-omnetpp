#!/bin/sh
# Chạy một lệnh trong môi trường OMNeT++ (MinGW clang64 trên Windows). Dùng: tools/opp.sh <thư_mục> '<lệnh bash>'
# OMNETPP_ROOT mặc định /c/omnetpp; đổi nếu cài chỗ khác, vd. OMNETPP_ROOT=/d/omnetpp-6.5.0 tools/opp.sh ...
# Trên Linux/macOS không cần script này: chạy `. setenv` trong thư mục OMNeT++ rồi gọi lệnh trực tiếp.
OPP=${OMNETPP_ROOT:-/c/omnetpp}
dir="$1"; shift
HOME=$OPP MSYSTEM=CLANG64 CHERE_INVOKING=1 PATH=/usr/bin \
  $OPP/tools/win32.x86_64/usr/bin/bash.exe -lc "cd '$OPP' && . ./setenv -q >/dev/null 2>&1; cd '$dir' && $*"
