#!/bin/sh
# Run a command inside the OMNeT++ clang64 environment. Usage: tools/opp.sh <workdir> <bash command>
dir="$1"; shift
HOME=/c/omnetpp MSYSTEM=CLANG64 CHERE_INVOKING=1 PATH=/usr/bin \
  /c/omnetpp/tools/win32.x86_64/usr/bin/bash.exe -lc "cd /c/omnetpp && . ./setenv -q >/dev/null 2>&1; cd '$dir' && $*"
