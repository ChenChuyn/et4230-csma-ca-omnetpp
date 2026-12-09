S12_saturation.dat: Scenario12_Saturation, trung bình 3 lần lặp (seed 0,1,2), sim 5 s, warmup 0,5 s.
Cột: senders (1=A, 2=A+B, 3=A+B+D ẩn), loadidx (0 low,1 medium,2 high,3 saturated), offered_Mbps mỗi nguồn,
rx_mean/rx_sd: gói C nhận (app[0] packetReceived:count, đo 4,5 s), thr_Mbps = rx*100B*8/4,5 s,
okX: gói của nguồn X tới ứng dụng ở C (demux theo tên gói), txX: số khung DATA X phát (packetSentToPeer trừ RTS, gồm phát lại),
dropX: số gói X bỏ vì quá số lần thử (retryLimitReached). Sinh bằng: python analysis/s12_table.py (trong CSMA_CA_Education/), từ results/Scenario12_Saturation/*.sca. Mọi gói dùng RTS/CTS.
