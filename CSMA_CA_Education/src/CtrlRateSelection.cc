#include "inet/linklayer/ieee80211/mac/rateselection/RateSelection.h"

namespace csmaedu {

// INET's RateSelection ignores controlFrameBitrate for originator control frames
// (RTS always goes at the fastest mandatory rate, 11 Mbit/s in 802.11b). This
// subclass honours it, so RTS can be as long on air as CTS/ACK.
class CtrlRateSelection : public inet::ieee80211::RateSelection
{
  protected:
    virtual const inet::physicallayer::IIeee80211Mode *computeControlFrameMode(const inet::Ptr<const inet::ieee80211::Ieee80211MacHeader>& header) override
    {
        return controlFrameMode ? controlFrameMode : RateSelection::computeControlFrameMode(header);
    }

    // The inherited inline versions call inet::internal helpers that libINET.dll
    // does not export; they only serve displayStringTextFormat, unset here.
    virtual void refreshDisplay() const override { omnetpp::cSimpleModule::refreshDisplay(); }

  public:
    virtual std::string resolveExpression(const char *expression) const override
    {
        throw omnetpp::cRuntimeError("CtrlRateSelection: displayStringTextFormat expressions unsupported: %s", expression);
    }
};

Define_Module(CtrlRateSelection);

} // namespace csmaedu
