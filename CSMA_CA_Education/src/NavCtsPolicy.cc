#include "inet/linklayer/ieee80211/mac/Rx.h"
#include "inet/linklayer/ieee80211/mac/recipient/CtsPolicy.h"

namespace csmaedu {

using namespace omnetpp;

// IEEE 802.11 (10.3.2.6): a STA answers an RTS with CTS if its NAV is idle; only
// virtual carrier sense counts. INET's CtsPolicy also requires the physical
// medium to be idle, so a captured RTS gets no CTS while a weaker overlapping
// frame is still on air (S10a). This policy tracks the NAV from Rx's navChanged.
class NavCtsPolicy : public inet::ieee80211::CtsPolicy  // already a cListener (ModeSetListener)
{
  protected:
    simtime_t navEnd = SIMTIME_ZERO;
    using CtsPolicy::receiveSignal;

    virtual void initialize(int stage) override
    {
        CtsPolicy::initialize(stage);
        if (stage == inet::INITSTAGE_LOCAL)
            getModuleByPath(par("rxModule"))->subscribe(inet::ieee80211::Rx::navChangedSignal, this);
    }

    // navChanged carries the remaining interval; the last emission wins.
    virtual void receiveSignal(cComponent *, simsignal_t, const SimTime& interval, cObject *) override
    {
        navEnd = simTime() + interval;
    }

    // The inherited inline versions call inet::internal helpers that libINET.dll
    // does not export; they only serve displayStringTextFormat, unset here.
    virtual void refreshDisplay() const override { cSimpleModule::refreshDisplay(); }

  public:
    virtual std::string resolveExpression(const char *expression) const override
    {
        throw cRuntimeError("NavCtsPolicy: displayStringTextFormat expressions unsupported: %s", expression);
    }

    virtual bool isCtsNeeded(const inet::Ptr<const inet::ieee80211::Ieee80211RtsFrame>&) const override
    {
        return simTime() >= navEnd;
    }
};

Define_Module(NavCtsPolicy);

} // namespace csmaedu
