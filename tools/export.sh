#!/bin/sh
# Xuất scalar + itervar + histogram (endToEndDelay) của các kịch bản ra CSV-R. Chạy trong môi trường OMNeT++.
for cfg in ${@:-S1_NumSta S2_Load S3_CW S4_RtsSize S5_Hidden}; do
  opp_scavetool export -F CSV-R -o /d/MMT/results/$cfg.csv \
    -f "type =~ scalar OR type =~ itervar OR type =~ histogram OR type =~ statistics" /d/MMT/results/$cfg/*.sca
done
