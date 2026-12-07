package csmaedu;

// Passive observer: no messages, timers, RNG draws, or protocol writes.
simple MacStateVisualizer
{
    parameters:
        @class(csmaedu::MacStateVisualizer);
        bool enabled = default(true); // false permits an identical-network control run
        @display("i=block/app");
}
