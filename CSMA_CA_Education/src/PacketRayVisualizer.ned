package csmaedu;

// Passive observer: draws one coloured ray per transmitted frame from the sender
// to every neighbour within 'range' (RTS orange, CTS purple, DATA blue, ACK green,
// failed reception red). Ray ends follow real propagation (c) and frame timing.
// No messages, timers, RNG draws, or protocol writes.
simple PacketRayVisualizer
{
    parameters:
        @class(csmaedu::PacketRayVisualizer);
        bool enabled = default(true);
        double range @unit(m) = default(790m);           // tầm giải mã ứng với refPower (~790 m, xem omnetpp.ini)
        double refPower @unit(W) = default(20mW);        // nút phát công suất khác: tầm = range*sqrt(P/refPower)
        double failedLinger @unit(s) = default(300us);   // tia hỏng giữ thêm để kịp nhìn
        double legendX = default(20);
        double legendY = default(20);
        @display("i=block/app");
}
