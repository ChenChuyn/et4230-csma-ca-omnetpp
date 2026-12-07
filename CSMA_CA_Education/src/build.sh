#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
opp_makemake -f --make-so -o csmaedu \
    -I../../deps/inet-4.7.0/src -L../../deps/inet-4.7.0/src \
    -lINET -KINET_PROJ=../../deps/inet-4.7.0
# Bypass the global ccache wrapper: its default cache is outside this workspace.
make MODE=release CXX=clang++ -j2
