"""Mô hình Bianchi (2000) cho 802.11 DCF bão hòa, dùng thông số 802.11g ERP-OFDM như trong INET.
Chỉ dùng thư viện chuẩn. Chạy: python bianchi.py  -> in bảng N, tau, p, S(Mbit/s)."""
import math

SLOT, SIFS = 9e-6, 10e-6
DIFS = SIFS + 2 * SLOT


def ofdm_dur(nbytes, rate_mbps):
    # preamble 16 µs + SIGNAL 4 µs + ký hiệu OFDM 4 µs (16 bit SERVICE + 6 bit tail) + 6 µs signal extension (ERP)
    nsym = math.ceil((16 + 8 * nbytes + 6) / (4 * rate_mbps))
    return 20e-6 + nsym * 4e-6 + 6e-6


def mpdu_bytes(payload):
    return payload + 8 + 20 + 8 + 24 + 4  # UDP + IPv4 + LLC/SNAP + MAC header + FCS


def solve_tau(n, W, m):
    """Giải hệ phương trình điểm bất động tau(p), p(tau) bằng chia đôi."""
    def tau_of_p(p):
        # dạng tương đương của Bianchi, không kỳ dị tại p = 0.5
        return 2 / (1 + W + p * W * sum((2 * p) ** i for i in range(m)))
    if n == 1:
        return tau_of_p(0.0), 0.0
    lo, hi = 0.0, 0.999
    for _ in range(200):
        p = (lo + hi) / 2
        f = p - (1 - (1 - tau_of_p(p)) ** (n - 1))
        lo, hi = (p, hi) if f < 0 else (lo, p)
    return tau_of_p(p), p


def throughput(n, payload=1000, cwmin=15, cwmax=1023, rts=False, data_rate=54, ctrl_rate=24, eifs=False):
    """eifs=True: sau va chạm các trạm chờ EIFS = SIFS + DIFS + T_ACK(6 Mbit/s) thay vì DIFS,
    theo cách hiệu chỉnh T_c trong mã tham chiếu Bianchi11g.m của ns-3 (BSD-3-Clause,
    https://github.com/nsnam/ns-3-dev-git/blob/master/src/wifi/examples/reference/Bianchi11g.m)."""
    W = cwmin + 1
    m = round(math.log2((cwmax + 1) / W))
    tau, p = solve_tau(n, W, m)
    ptr = 1 - (1 - tau) ** n
    ps = n * tau * (1 - tau) ** (n - 1) / ptr
    t_data = ofdm_dur(mpdu_bytes(payload), data_rate)
    t_ack, t_rts, t_cts = (ofdm_dur(b, ctrl_rate) for b in (14, 20, 14))
    if rts:
        ts = t_rts + SIFS + t_cts + SIFS + t_data + SIFS + t_ack + DIFS
        tc = t_rts + DIFS
    else:
        ts = t_data + SIFS + t_ack + DIFS
        tc = t_data + DIFS
    if eifs:  # EIFS - DIFS = SIFS + ACK ở tốc độ cơ sở thấp nhất
        tc += SIFS + ofdm_dur(14, 6)
    s = ps * ptr * 8 * payload / ((1 - ptr) * SLOT + ptr * ps * ts + ptr * (1 - ps) * tc)
    return tau, p, s / 1e6


def write_dat(outdir):
    """Xuất đường lý thuyết cho S1 (theo N), S3 (theo CWmin), S4 (theo kích thước gói)."""
    import os
    with open(os.path.join(outdir, "bianchi_S1.dat"), "w") as f:
        print("N S_bas p_bas S_rts p_rts S_bas_eifs S_rts_eifs", file=f)
        for n in range(1, 51):
            _, p, s = throughput(n)
            _, pr, sr = throughput(n, rts=True)
            se, sre = throughput(n, eifs=True)[2], throughput(n, rts=True, eifs=True)[2]
            print(f"{n} {s:.4f} {p:.4f} {sr:.4f} {pr:.4f} {se:.4f} {sre:.4f}", file=f)
    with open(os.path.join(outdir, "bianchi_S3.dat"), "w") as f:
        print("cw S5 S20 S50 p5 p20 p50", file=f)
        for cw in (7, 15, 31, 63, 127, 255):
            r = [throughput(n, cwmin=cw) for n in (5, 20, 50)]
            print(cw, *(f"{x[2]:.4f}" for x in r), *(f"{x[1]:.4f}" for x in r), file=f)
    with open(os.path.join(outdir, "bianchi_S4.dat"), "w") as f:
        print("size S_bas S_rts", file=f)
        for size in (100, 250, 500, 750, 1000, 1250, 1500):
            print(size, f"{throughput(20, payload=size)[2]:.4f}", f"{throughput(20, payload=size, rts=True)[2]:.4f}", file=f)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        write_dat(sys.argv[1])
    # tự kiểm tra: N=1 không có va chạm, p=0
    assert throughput(1)[1] == 0.0
    for rts in (False, True):
        print("RTS" if rts else "Basic")
        for n in (1, 2, 5, 10, 15, 20, 30, 40, 50):
            tau, p, s = throughput(n, rts=rts)
            print(f"{n:3d} tau={tau:.4f} p={p:.4f} S={s:.2f} Mbit/s")
