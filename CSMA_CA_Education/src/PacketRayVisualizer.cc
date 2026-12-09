#include <cmath>
#include <list>
#include <map>
#include <string>
#include <omnetpp.h>

#include "inet/common/InitStages.h"
#include "inet/common/Simsignals_m.h"
#include "inet/common/packet/Packet.h"
#include "inet/mobility/contract/IMobility.h"
#include "inet/networklayer/common/NetworkInterface.h"
#include "inet/linklayer/ieee80211/mac/Ieee80211Frame_m.h"
#include "inet/linklayer/ieee80211/mac/Ieee80211Mac.h"
#include "inet/physicallayer/wireless/common/contract/packetlevel/IRadio.h"
#include "inet/physicallayer/wireless/common/contract/packetlevel/ITransmission.h"

namespace csmaedu {

using namespace omnetpp;
using namespace inet;
using namespace inet::ieee80211;
using inet::physicallayer::IRadio;
using inet::physicallayer::ITransmission;

class PacketRayVisualizer : public cSimpleModule, public cListener
{
  private:
    static constexpr double C = 299792458.0;

    struct Pending { const char *kind = "OTHER"; MacAddress receiver; };
    struct Ray {
        cModule *target = nullptr;
        Coord from, to;
        double d = 0;
        simtime_t ts, te;
        simtime_t failedUntil = SIMTIME_ZERO;   // != 0: thu hỏng, tô đỏ đến thời điểm này
        cLineFigure *line = nullptr;
    };

    std::map<cModule *, Pending> pending;
    std::vector<cModule *> nodes;
    std::vector<simsignal_t> subscriptions;
    mutable std::list<Ray> rays;
    cGroupFigure *group = nullptr;
    double range = 0, refPower = 0;
    simtime_t failedLinger;

    cModule *nodeOf(cComponent *source) const {
        auto module = dynamic_cast<cModule *>(source);
        auto system = getSimulation()->getSystemModule();
        while (module && module->getParentModule() != system)
            module = module->getParentModule();
        return module;
    }

    static Coord positionOf(cModule *node) {
        return check_and_cast<IMobility *>(node->getSubmodule("mobility"))->getCurrentPosition();
    }

    static const char *colorOf(const char *kind) {
        std::string k = kind;
        if (k == "RTS") return "orange";
        if (k == "CTS") return "darkviolet";
        if (k == "DATA") return "royalblue";
        if (k == "ACK") return "forestgreen";
        return "gray";
    }

    cModule *nodeWithMac(const MacAddress& address) const {
        for (auto node : nodes)
            if (check_and_cast<NetworkInterface *>(node->getModuleByPath(".wlan[0]"))->getMacAddress() == address)
                return node;
        return nullptr;
    }

    void startRays(cModule *sender, const ITransmission *tx) {
        auto p = pending[sender];
        Coord from = tx ? tx->getStartPosition() : positionOf(sender);
        cModule *addressed = p.receiver.isMulticast() ? nullptr : nodeWithMac(p.receiver);
        // Suy hao không gian tự do: tầm giải mã tỉ lệ căn bậc hai công suất phát.
        double power = sender->getModuleByPath(".wlan[0].radio.transmitter")->par("power").doubleValue();
        double senderRange = range * std::sqrt(power / refPower);
        for (auto node : nodes) {
            if (node == sender) continue;
            Coord to = positionOf(node);
            double d = from.distance(to);
            if (d > senderRange || d <= 0) continue;
            Ray r;
            r.target = node;
            r.from = from;
            r.to = to;
            r.d = d;
            r.ts = tx ? tx->getStartTime() : simTime();
            r.te = tx ? tx->getEndTime() : simTime();
            r.line = new cLineFigure("ray");
            r.line->setLineColor(cFigure::Color(colorOf(p.kind)));
            r.line->setLineWidth(node == addressed ? 5 : 2);
            r.line->setCapStyle(cFigure::CAP_ROUND);
            r.line->setLineOpacity(node == addressed ? 1.0 : 0.45);
            r.line->setZoomLineWidth(false);
            if (node == addressed)
                r.line->setEndArrowhead(cFigure::ARROW_TRIANGLE);
            r.line->setStart(cFigure::Point(from.x, from.y));
            r.line->setEnd(cFigure::Point(from.x, from.y));
            r.line->setVisible(false);
            group->addFigure(r.line);
            rays.push_back(r);
        }
    }

    void markFailed(cModule *receiver) {
        simtime_t now = simTime();
        for (auto& r : rays) {
            if (r.target != receiver) continue;
            bool headArrived = (now - r.ts).dbl() * C >= r.d;
            bool recentlyEnded = (now - r.te).dbl() * C <= r.d + 50e-6 * C;
            if (headArrived && recentlyEnded) {
                r.failedUntil = now + failedLinger;
                r.line->setLineColor(cFigure::Color("red"));
                r.line->setLineStyle(cFigure::LINE_DASHED);
                r.line->setLineOpacity(1.0);
            }
        }
    }

    void addLegend() {
        struct { const char *text; const char *color; } items[] = {
            {"RTS", "orange"}, {"CTS", "darkviolet"}, {"DATA", "royalblue"},
            {"ACK", "forestgreen"}, {"hỏng", "red"}};
        double x = par("legendX").doubleValue(), y = par("legendY").doubleValue();
        auto legend = new cGroupFigure("frameLegend");
        legend->setZIndex(20);
        getSimulation()->getSystemModule()->getCanvas()->addFigure(legend);
        auto box = new cRectangleFigure("legendBox");
        box->setBounds(cFigure::Rectangle(x, y, 130, 126));
        box->setFilled(true);
        box->setFillColor(cFigure::WHITE);
        box->setLineColor(cFigure::Color("#cbd5e1"));
        box->setCornerRadius(8);
        legend->addFigure(box);
        y += 10;
        for (auto& item : items) {
            auto sample = new cLineFigure("frameColor");
            sample->setStart(cFigure::Point(x + 12, y + 9));
            sample->setEnd(cFigure::Point(x + 42, y + 9));
            sample->setLineColor(cFigure::Color(item.color));
            sample->setLineWidth(4);
            sample->setCapStyle(cFigure::CAP_ROUND);
            if (strcmp(item.color, "red") == 0)
                sample->setLineStyle(cFigure::LINE_DASHED);
            legend->addFigure(sample);
            auto text = new cTextFigure("legend");
            text->setText(item.text);
            text->setColor(cFigure::Color("#334155"));
            text->setFont(cFigure::Font("", 12, cFigure::FONT_BOLD));
            text->setPosition(cFigure::Point(x + 54, y));
            text->setAnchor(cFigure::ANCHOR_NW);
            legend->addFigure(text);
            y += 22;
        }
    }

  protected:
    int numInitStages() const override { return NUM_INIT_STAGES; }

    void initialize(int stage) override {
        if (stage != INITSTAGE_LOCAL || !par("enabled").boolValue())
            return;
        range = par("range").doubleValue();
        refPower = par("refPower").doubleValue();
        failedLinger = par("failedLinger").doubleValue();
        auto system = getSimulation()->getSystemModule();
        for (auto name : {"A", "B", "C", "D"}) {
            auto node = system->getSubmodule(name);
            if (!node)
                throw cRuntimeError("PacketRayVisualizer requires network node %s", name);
            nodes.push_back(node);
        }
        group = new cGroupFigure("packetRays");
        group->setZIndex(1);
        system->getCanvas()->addFigure(group);
        addLegend();
        for (auto name : {"packetSentToLower", "transmissionStateChanged", "packetDropped"}) {
            auto id = registerSignal(name);
            system->subscribe(id, this);
            subscriptions.push_back(id);
        }
    }

    void handleMessage(cMessage *) override {
        throw cRuntimeError("PacketRayVisualizer is a signal-only observer");
    }

    void refreshDisplay() const override {
        simtime_t now = simTime();
        for (auto it = rays.begin(); it != rays.end();) {
            auto& r = *it;
            bool failed = r.failedUntil != SIMTIME_ZERO;
            double head = std::min(r.d, (now - r.ts).dbl() * C);
            double tail = failed ? 0 : std::max(0.0, (now - r.te).dbl() * C);
            bool gone = failed ? now > r.failedUntil : tail >= r.d;
            if (gone) {
                r.line->getParentFigure()->removeFigure(r.line);
                delete r.line;
                it = rays.erase(it);
                continue;
            }
            Coord u = (r.to - r.from) / r.d;
            // Clip only the drawing to the node rims; propagation and expiry stay unchanged.
            double visibleTail = std::max(28.0, tail);
            double visibleHead = std::min(r.d - 28.0, std::max(head, 0.0));
            Coord a = r.from + u * visibleTail, b = r.from + u * visibleHead;
            r.line->setStart(cFigure::Point(a.x, a.y));
            r.line->setEnd(cFigure::Point(b.x, b.y));
            r.line->setVisible(visibleHead > visibleTail);
            ++it;
        }
    }

  public:
    ~PacketRayVisualizer() override {
        auto system = getSimulation()->getSystemModule();
        if (system)
            for (auto id : subscriptions)
                system->unsubscribe(id, this);
    }

    void receiveSignal(cComponent *source, simsignal_t id, intval_t value, cObject *) override {
        if (id != IRadio::transmissionStateChangedSignal || value != IRadio::TRANSMISSION_STATE_TRANSMITTING)
            return;
        auto radio = dynamic_cast<IRadio *>(source);
        auto sender = nodeOf(source);
        if (!radio || !sender || std::find(nodes.begin(), nodes.end(), sender) == nodes.end())
            return;
        startRays(sender, radio->getTransmissionInProgress());
    }

    void receiveSignal(cComponent *source, simsignal_t id, cObject *value, cObject *details) override {
        auto node = nodeOf(source);
        if (!node || std::find(nodes.begin(), nodes.end(), node) == nodes.end())
            return;
        std::string name = getSignalName(id);
        if (name == "packetSentToLower" && dynamic_cast<Ieee80211Mac *>(source)) {
            auto packet = dynamic_cast<Packet *>(value);
            if (!packet) return;  // radio-mode commands are not frames
            const auto& header = packet->peekAtFront<Ieee80211MacHeader>();
            Pending p;
            switch (header->getType()) {
                case ST_RTS: p.kind = "RTS"; break;
                case ST_CTS: p.kind = "CTS"; break;
                case ST_ACK: p.kind = "ACK"; break;
                default: p.kind = dynamicPtrCast<const Ieee80211DataHeader>(header) ? "DATA" : "OTHER";
            }
            p.receiver = header->getReceiverAddress();
            pending[node] = p;
        }
        else if (name == "packetDropped") {
            auto drop = dynamic_cast<PacketDropDetails *>(details);
            if (drop && drop->getReason() == INCORRECTLY_RECEIVED)
                markFailed(node);
        }
    }
};

Define_Module(PacketRayVisualizer);

} // namespace csmaedu
