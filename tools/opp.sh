#!/bin/sh
# Chạy một lệnh trong môi trường OMNeT++ (MinGW clang64 trên Windows). Dùng: tools/opp.sh <thư_mục> '<lệnh bash>'
# OMNeT++ lấy từ OMNETPP_ROOT, nếu không có thì thử các chỗ cài thường gặp (như chay_kich_ban/_opp.cmd).
# Trên Linux/macOS không cần script này: chạy `. setenv` trong thư mục OMNeT++ rồi gọi lệnh trực tiếp.
for d in "$OMNETPP_ROOT" /c/omnetpp /c/omnetpp-6.5.0 /d/omnetpp /d/omnetpp-6.5.0 "$HOME/omnetpp-6.5.0"; do
  [ -n "$d" ] && [ -x "$d/tools/win32.x86_64/usr/bin/bash.exe" ] && { OPP=$d; break; }
done
[ -n "$OPP" ] || { echo "Không tìm thấy OMNeT++ 6.5.0; đặt OMNETPP_ROOT=<thư mục cài>" >&2; exit 1; }
dir="$1"; shift
HOME=$OPP MSYSTEM=CLANG64 CHERE_INVOKING=1 PATH=/usr/bin \
  $OPP/tools/win32.x86_64/usr/bin/bash.exe -lc "cd '$OPP' && . ./setenv -q >/dev/null 2>&1; cd '$dir' && $*"
