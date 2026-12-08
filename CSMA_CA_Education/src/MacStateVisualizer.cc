#include <algorithm>
#include <cstring>
#include <map>
#include <string>
#include <vector>
#include <omnetpp.h>

#include "inet/common/InitStages.h"
#include "inet/common/Simsignals_m.h"
#include "inet/common/packet/Packet.h"
#include "inet/linklayer/ieee80211/mac/Ieee80211Frame_m.h"
#include "inet/linklayer/ieee80211/mac/Ieee80211Mac.h"
#include "inet/linklayer/ieee80211/mac/Rx.h"
#include "inet/linklayer/ieee80211/mac/contention/Contention.h"
#include "inet/physicallayer/wireless/common/contract/packetlevel/IRadio.h"

namespace csmaedu {

using namespace omnetpp;
using namespace inet;
using namespace inet::ieee80211;
using inet::physicallayer::IRadio;

class MacStateVisualizer : public cSimpleModule, public cListener
{
  private:
    struct NodeState {
        cModule *node = nullptr;
        int contention = Contention::IDLE;
        int reception = IRadio::RECEPTION_STATE_IDLE;
        int receivedPart = physicallayer::IRadioSignal::SIGNAL_PART_NONE;
        int cw = -1;
        int cwMin = -1;
        int generatedSlots = 0;
        bool transmitting = false;
        bool sequenceActive = false;
        bool frozen = false;
        bool interruptedWithSlots = false;
        bool retry = false;
        simtime_t backoffEnd = SIMTIME_ZERO;
        simtime_t navEnd = SIMTIME_ZERO;
        simtime_t errorUntil = SIMTIME_ZERO;
        std::string responseAfterTx;
        std::string waitingFor;
        std::string label;
    };
    std::map<cModule *, NodeState> nodes;
    std::vector<simsignal_t> subscriptions;
    // Thanh trạng thái trên cùng canvas: cho biết mô phỏng vẫn chạy (kể cả lúc không có tia nào).
    cRectangleFigure *bannerBox = nullptr;
    cTextFigure *bannerText = nullptr;

    void createBanner() {
        auto canvas = getSimulation()->getSystemModule()->getCanvas();
        bannerBox = new cRectangleFigure("statusBox");
        bannerBox->setBounds(cFigure::Rectangle(330, 8, 1000, 30));
        bannerBox->setFilled(true);
        bannerBox->setFillColor(cFigure::WHITE);
        bannerBox->setLineColor(cFigure::GREY);
        bannerBox->setCornerRx(6);
        bannerBox->setCornerRy(6);
        canvas->addFigure(bannerBox);
        bannerText = new cTextFigure("statusText");
        bannerText->setPosition(cFigure::Point(342, 23));
        bannerText->setAnchor(cFigure::ANCHOR_W);
        bannerText->setFont(cFigure::Font("", 13, cFigure::FONT_BOLD));
        canvas->addFigure(bannerText);
    }

    // "t = 3.215 ms | ĐANG PHÁT: A | B RX, C NAV" hoặc "ĐANG CHỜ ..." khi không nút nào phát.
    void updateBanner() const {
        if (!bannerText) return;
        std::vector<const NodeState *> sorted;
        for (const auto& entry : nodes) sorted.push_back(&entry.second);
        std::sort(sorted.begin(), sorted.end(), [](const NodeState *a, const NodeState *b) {
            return strcmp(a->node->getName(), b->node->getName()) < 0; });
        std::string tx, others;
        for (auto s : sorted) {
            auto label = labelFor(*s);
            if (label == "TRANSMITTING")
                tx += std::string(tx.empty() ? "" : ", ") + s->node->getName();
            else if (label != "IDLE")
                others += std::string(others.empty() ? "" : "   ") + s->node->getName() + ": " + shortLabel(label);
        }
        char t[32];
        snprintf(t, sizeof(t), "t = %.3f ms", simTime().dbl() * 1e3);
        // Dấu chấm đổi theo từng khe 20 µs: nhìn thấy mô phỏng đang tiến dù kênh rỗi.
        int dots = (int)(simTime().dbl() / 20e-6) % 4;
        std::string head;
        if (!tx.empty()) head = "ĐANG PHÁT: " + tx;
        else if (!others.empty()) head = "ĐANG CHỜ" + std::string(dots, '.') + std::string(3 - std::min(dots, 3), ' ');
        else head = "MẠNG RỖI, chờ gói tiếp theo" + std::string(dots, '.');
        std::string text = std::string(t) + "    " + head + (others.empty() ? "" : "    |    " + others);
        bannerText->setText(text.c_str());
        bannerText->setColor(!tx.empty() ? cFigure::Color("dodgerblue") : cFigure::Color("dimgray"));
    }

    NodeState *findNode(cComponent *source) {
        auto module = dynamic_cast<cModule *>(source);
        auto system = getSimulation()->getSystemModule();
        while (module && module->getParentModule() != system)
            module = module->getParentModule();
        auto it = nodes.find(module);
        return it == nodes.end() ? nullptr : &it->second;
    }

    // A single badge prioritizes a frozen sender over its simultaneous reception.
    // IFS and backoff cannot be separated using Contention's public signals.
    std::string labelFor(const NodeState& s) const {
        if (s.transmitting) return "TRANSMITTING";
        if (s.errorUntil > simTime()) return "COLLISION/RX ERROR";
        // NAV is the real reason a frozen node waits once the frame it heard has ended (S02, S08).
        if (s.frozen) return s.navEnd > simTime() ? "NAV WAIT" : "BACKOFF FREEZE";
        // Nút đang chờ truyền lại: báo truyền lại trước NAV (INET đặt NAV cả theo khung của chính nút).
        if (s.retry && s.reception != IRadio::RECEPTION_STATE_RECEIVING) return "RETRANSMISSION";
        if (!s.waitingFor.empty() && s.reception != IRadio::RECEPTION_STATE_RECEIVING) return s.waitingFor;
        // NAV (từ trường Duration của RTS/CTS/DATA) là lý do hoãn quan trọng hơn cảm nhận sóng mang.
        if (s.navEnd > simTime() && s.reception != IRadio::RECEPTION_STATE_RECEIVING) return "NAV WAIT";
        // Có gói chờ phát mà kênh bận: hiện "hoãn" dù radio đang nghe tín hiệu của nút khác.
        if (s.contention == Contention::DEFER) return s.navEnd > simTime() ? "NAV WAIT" : "CHANNEL BUSY/DEFER";
        if (s.reception == IRadio::RECEPTION_STATE_RECEIVING) return "RECEIVING";
        if (!s.waitingFor.empty()) return s.waitingFor;
        if (s.navEnd > simTime()) return "NAV WAIT";
        if (s.retry) return "RETRANSMISSION";
        if (s.contention == Contention::IFS_AND_BACKOFF) return "DIFS+BACKOFF";
        if (s.reception == IRadio::RECEPTION_STATE_BUSY) return "CHANNEL BUSY/DEFER";
        return "IDLE";
    }

    static std::string shortLabel(const std::string& l) {
        if (l == "IDLE") return "";
        if (l == "TRANSMITTING") return "TX";
        if (l == "RECEIVING") return "RX";
        if (l == "CHANNEL BUSY/DEFER") return "BUSY";
        if (l == "DIFS+BACKOFF") return "BACKOFF";
        if (l == "BACKOFF FREEZE") return "FREEZE";
        if (l == "NAV WAIT") return "NAV";
        if (l == "COLLISION/RX ERROR") return "ERROR";
        if (l == "RETRANSMISSION") return "RETRY";
        return l;  // WAIT ACK, WAIT CTS
    }

    const char *colorFor(const std::string& label) const {
        if (label == "TRANSMITTING") return "dodgerblue";
        if (label == "RECEIVING") return "limegreen";
        if (label == "WAIT ACK" || label == "WAIT CTS") return "mediumpurple";
        if (label == "BACKOFF FREEZE") return "goldenrod";
        if (label == "DIFS+BACKOFF") return "yellow";
        if (label == "CHANNEL BUSY/DEFER") return "orange";
        if (label == "NAV WAIT") return "darkorange";
        if (label == "COLLISION/RX ERROR") return "red";
        if (label == "RETRANSMISSION") return "lightcoral";
        return "gray";
    }

    void report(NodeState& s) {
        auto label = labelFor(s);
        if (label != s.label) {
            s.label = label;
            EV_INFO << "[STATE] " << s.node->getName() << " " << label
                    << " cw=" << s.cw << " t=" << simTime() << "s\n";
        }
    }

  protected:
    int numInitStages() const override { return NUM_INIT_STAGES; }

    void initialize(int stage) override {
        if (stage != INITSTAGE_LOCAL || !par("enabled").boolValue())
            return;
        auto system = getSimulation()->getSystemModule();
        for (auto name : {"A", "B", "C", "D"}) {
            auto node = system->getSubmodule(name);
            if (!node)
                throw cRuntimeError("MacStateVisualizer requires network node %s", name);
            NodeState state;
            state.node = node;
            // Initial CW signal can precede this observer's initialization.
            auto access = node->getModuleByPath(".wlan[0].mac.dcf.channelAccess");
            if (access)
                state.cw = state.cwMin = access->par("cwMin").intValue();
            nodes.emplace(node, state);
        }
        for (auto name : {"stateChanged", "backoffStarted", "backoffStopped",
                "backoffPeriodGenerated", "navChanged", "contentionWindowChanged",
                "frameSequenceStarted", "frameSequenceFinished", "transmissionStateChanged",
                "receptionStateChanged", "receivedSignalPartChanged", "packetDropped",
                "retryLimitReached", "packetSentToLower", "packetReceivedFromPeer"}) {
            auto id = registerSignal(name);
            system->subscribe(id, this);
            subscriptions.push_back(id);
        }
        for (auto& entry : nodes)
            report(entry.second);
        createBanner();
    }

    void handleMessage(cMessage *) override {
        throw cRuntimeError("MacStateVisualizer is a signal-only observer");
    }

    void refreshDisplay() const override {
        updateBanner();
        for (const auto& entry : nodes) {
            const auto& s = entry.second;
            auto label = labelFor(s);
            // Nhãn ngắn trên nút; cw chỉ hiện khi đã tăng (sau va chạm/mất ACK). Log [STATE] giữ tên đầy đủ.
            auto text = shortLabel(label);
            if (s.cw > s.cwMin && s.cwMin >= 0)
                text += (text.empty() ? "cw=" : " cw=") + std::to_string(s.cw);
            auto& target = s.node->getDisplayString();
            cDisplayString display(target);
            // Preserve the existing icon and all unrelated display tags.
            display.setTagArg("i", 1, colorFor(label));
            display.setTagArg("i", 2, "70");
            display.setTagArg("t", 0, text.c_str());
            // Commit color and text together; avoid mixed intermediate badges
            // and redundant display-change notifications on every GUI refresh.
            if (std::string(target.str()) != display.str())
                target = display;
        }
    }

  public:
    ~MacStateVisualizer() override {
        auto system = getSimulation()->getSystemModule();
        if (system)
            for (auto id : subscriptions)
                system->unsubscribe(id, this);
    }

    void receiveSignal(cComponent *source, simsignal_t id, intval_t value, cObject *) override {
        auto s = findNode(source);
        if (!s) return;
        std::string name = getSignalName(id);
        if (name == "stateChanged" && dynamic_cast<Contention *>(source)) {
            s->contention = value;
            if (value == Contention::DEFER)
                s->frozen = s->interruptedWithSlots;
            else
                s->frozen = false;
        }
        else if (name == "backoffPeriodGenerated" && dynamic_cast<Contention *>(source)) {
            s->generatedSlots = value;
            s->interruptedWithSlots = false;
            s->frozen = false;
            s->waitingFor.clear();
        }
        else if (name == "contentionWindowChanged") {
            if (s->cw >= 0 && value > s->cw) {
                s->retry = true;
                s->waitingFor.clear();
            }
            else if (value < s->cw)
                s->retry = false;
            s->cw = value;
        }
        else if (dynamic_cast<IRadio *>(source)) {
            if (name == "transmissionStateChanged") {
                bool wasTransmitting = s->transmitting;
                s->transmitting = value == IRadio::TRANSMISSION_STATE_TRANSMITTING;
                if (s->transmitting) {
                    s->retry = false;
                    s->frozen = false;
                    s->errorUntil = SIMTIME_ZERO;
                    s->waitingFor.clear();
                }
                else if (wasTransmitting && s->sequenceActive)
                    s->waitingFor = s->responseAfterTx;
            }
            else if (name == "receptionStateChanged")
                s->reception = value;
            else if (name == "receivedSignalPartChanged")
                s->receivedPart = value;
        }
        report(*s);
    }

    void receiveSignal(cComponent *source, simsignal_t id, const SimTime& value, cObject *) override {
        auto s = findNode(source);
        if (!s) return;
        std::string name = getSignalName(id);
        if (name == "navChanged" && dynamic_cast<Rx *>(source))
            s->navEnd = simTime() + value; // INET emits an interval, not an absolute time
        else if (dynamic_cast<Contention *>(source)) {
            if (name == "backoffStarted") {
                s->backoffEnd = value; // INET emits the absolute access deadline
                s->interruptedWithSlots = false;
                s->frozen = false;
            }
            else if (name == "backoffStopped") {
                // Cancellation alone is insufficient: EIFS also cancels/restarts.
                // Only a subsequent DEFER state confirms that the medium became busy.
                s->interruptedWithSlots = s->generatedSlots > 0 && s->backoffEnd > simTime();
            }
        }
        report(*s);
    }

    void receiveSignal(cComponent *source, simsignal_t id, cObject *value, cObject *details) override {
        auto s = findNode(source);
        if (!s) return;
        std::string name = getSignalName(id);
        if (name == "frameSequenceStarted") {
            s->sequenceActive = true;
            s->waitingFor.clear();
        }
        else if (name == "frameSequenceFinished") {
            s->sequenceActive = false;
            s->waitingFor.clear();
            s->responseAfterTx.clear();
        }
        else if (name == "retryLimitReached") {
            // The packet has been abandoned; do not leave a false retry badge.
            s->retry = false;
            s->waitingFor.clear();
            s->responseAfterTx.clear();
            EV_INFO << "[RETRY LIMIT] " << s->node->getName() << " t=" << simTime() << "s\n";
        }
        else if (name == "packetDropped") {
            auto drop = dynamic_cast<PacketDropDetails *>(details);
            if (drop && drop->getReason() == INCORRECTLY_RECEIVED)
                s->errorUntil = simTime() + SimTime(100, SIMTIME_US);
        }
        else if (name == "packetReceivedFromPeer") {
            // DCF emits this after accepting a received frame, including ACK/CTS.
            auto packet = dynamic_cast<Packet *>(value);
            if (!packet) return;
            const auto& header = packet->peekAtFront<Ieee80211MacHeader>();
            if ((header->getType() == ST_ACK && s->waitingFor == "WAIT ACK") ||
                    (header->getType() == ST_CTS && s->waitingFor == "WAIT CTS")) {
                s->waitingFor.clear();
                s->responseAfterTx.clear();
            }
        }
        else if (name == "packetSentToLower" && dynamic_cast<Ieee80211Mac *>(source)) {
            // Inspect the MAC header before PHY encapsulation; retain no packet pointers.
            auto packet = dynamic_cast<Packet *>(value);
            if (!packet) return; // radio-mode commands are not frames
            const auto& header = packet->peekAtFront<Ieee80211MacHeader>();
            s->responseAfterTx.clear();
            if (!header->getReceiverAddress().isMulticast()) {
                if (header->getType() == ST_RTS)
                    s->responseAfterTx = "WAIT CTS";
                else if (dynamicPtrCast<const Ieee80211DataOrMgmtHeader>(header))
                    s->responseAfterTx = "WAIT ACK";
            }
            if (header->getRetry()) s->retry = true;
        }
        report(*s);
    }
};

Define_Module(MacStateVisualizer);

} // namespace csmaedu
