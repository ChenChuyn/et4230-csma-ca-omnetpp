package csmaedu;

// Passive observer: no messages, timers, RNG draws, or protocol writes.
simple MacStateVisualizer
{
    parameters:
        @class(csmaedu::MacStateVisualizer);
        bool enabled = default(true); // false permits an identical-network control run
        // Chỉ dùng để hiển thị đồng hồ (802.11b DSSS): khe 20 µs; hết giờ CTS/ACK = SIFS + khe + PLCP 192 µs,
        // đúng công thức RtsPolicy::getCtsTimeout / OriginatorAckPolicy::getAckTimeout của INET.
        double slotTime @unit(s) = default(20us);
        double responseTimeout @unit(s) = default(222us);
        // Tốc độ hoạt hình khi có nút đang hoạt động (giây mô phỏng / giây thật), 0 = không yêu cầu.
        double animationSpeed = default(1/3000);
        @display("i=block/app");
}
