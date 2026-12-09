package csmaedu;

import inet.linklayer.ieee80211.mac.recipient.CtsPolicy;

// CtsPolicy answering RTS whenever the NAV is idle (802.11 virtual carrier sense only).
simple NavCtsPolicy extends CtsPolicy
{
    parameters:
        @class(csmaedu::NavCtsPolicy);
}
