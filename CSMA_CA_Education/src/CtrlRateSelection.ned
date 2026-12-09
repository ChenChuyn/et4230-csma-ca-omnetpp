package csmaedu;

import inet.linklayer.ieee80211.mac.rateselection.RateSelection;

// RateSelection that uses controlFrameBitrate for RTS (INET's ignores it).
simple CtrlRateSelection extends RateSelection
{
    parameters:
        @class(csmaedu::CtrlRateSelection);
}
