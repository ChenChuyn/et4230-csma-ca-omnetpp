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
#include "inet/linklayer/ieee80211/mac/channelaccess/Dcaf.h"
#include "inet/networklayer/common/NetworkInterface.h"
#include "inet/mobility/contract/IMobility.h"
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
        Dcaf *access = nullptr;
        cTextFigure *nameText = nullptr;
        cTextFigure *stateText = nullptr;
        cRectangleFigure *stateBox = nullptr;
        std::string wants;  // "" = không có gói; "B" hoặc "B (2 gói)" = muốn phát tới B
        int contention = Contention::IDLE;
        int reception = IRadio::RECEPTION_STATE_IDLE;
        int receivedPart = physicallayer::IRadioSignal::SIGNAL_PART_NONE;
        int cw = -1;
        int loggedCw = -1;  // cw trong dòng [STATE] gần nhất
        int cwMin = -1;
        int generatedSlots = 0;
        bool transmitting = false;
        bool sequenceActive = false;
        bool frozen = false;
        bool interruptedWithSlots = false;
        bool retry = false;
        simtime_t backoffEnd = SIMTIME_ZERO;
        simtime_t navEnd = SIMTIME_ZERO;
        simtime_t heardNavEnd = SIMTIME_ZERO; // NAV do nghe khung của nút khác (không tính khung của chính nút)
        simtime_t lastTxEnd = -1;
        simtime_t lastRxEnd = -1;
        simtime_t errorUntil = SIMTIME_ZERO;
        std::string responseAfterTx;
        std::string waitingFor;
        std::string label;
        std::string txFrame;              // loại khung đang phát: RTS/CTS/DATA/ACK
        simtime_t responseDeadline = -1;  // hết giờ chờ CTS/ACK (cuối khung + timeout của INET)
        std::string lastTimeout;          // "CTS TIMEOUT"/"ACK TIMEOUT" tới lần phát kế tiếp
        int slots = 0;                    // số khe backoff còn lại (như Contention::backoffSlots)
        simtime_t ifsEnd = -1;            // hết DIFS/EIFS, bắt đầu đếm khe
        simtime_t ifsStart = -1;
        simtime_t respondUntil = -1;      // vừa thu RTS/DATA gửi cho mình: SIFS trước khi phát CTS/ACK
        simtime_t lastRxErrorAt = -1;     // lúc thu hỏng khung gần nhất
    };
    std::map<cModule *, NodeState> nodes;
    simtime_t slotTime, responseTimeout;
    double animationSpeed = 0;

    // Chuỗi trao đổi bị hủy khi còn chờ CTS/ACK = hết giờ (FrameSequenceHandler::abortFrameSequence).
    void noteTimeout(NodeState& s) {
        if (s.waitingFor.empty()) return;
        // Ba nguyên nhân hủy trong INET: không bắt đầu thu khung nào trước hạn (startRxTimer),
        // thu được nhưng hỏng (Dcf::corruptedFrameReceived), thu được khung khác (processResponse).
        const char *reason = s.lastRxErrorAt == simTime() ? "rxerror" : s.lastRxEnd == simTime() ? "unexpected" : "timeout";
        std::string frame = s.waitingFor == "WAIT CTS" ? "CTS" : "ACK";
        s.lastTimeout = frame + " TIMEOUT" + (strcmp(reason, "rxerror") == 0 ? " (" + frame + " thu hỏng)"
                : strcmp(reason, "unexpected") == 0 ? std::string(" (thu khung khác)") : std::string());
        EV_INFO << "[TIMEOUT] " << s.node->getName() << " " << frame << " reason=" << reason
                << " t=" << simTime() << "s\n";
        s.responseDeadline = -1;
    }

    // Ngay sau khung mình vừa phát/thu (trong SIFS + sai lệch nhỏ): đang chờ phát khung kế tiếp của trao đổi.
    bool inOwnExchange(const NodeState& s) const {
        return simTime() - std::max(s.lastTxEnd, s.lastRxEnd) <= SimTime(15, SIMTIME_US);
    }

    static std::string us(simtime_t d) {
        char b[32];
        snprintf(b, sizeof(b), "%.0f µs", std::max(0.0, d.dbl() * 1e6));
        return b;
    }

    // Dòng 1 trên nút: trạng thái kèm đồng hồ đếm ngược (chỉ để hiển thị, log [STATE] dùng labelFor).
    std::string clockText(const NodeState& s, const std::string& label) const {
        simtime_t now = simTime();
        auto slotsLeft = [&]() {
            int64_t rem = (s.backoffEnd - now).raw(), slot = slotTime.raw();
            return rem <= 0 ? 0 : (int)std::min<int64_t>(s.slots, (rem + slot - 1) / slot);
        };
        std::string t;
        if (label == "TRANSMITTING") return "TX " + s.txFrame;
        if (label == "RECEIVING") t = "RX";
        else if (label == "COLLISION/RX ERROR") t = "ERROR (thu hỏng)";
        else if (label == "WAIT CTS" || label == "WAIT ACK")
            t = label + (s.responseDeadline > now ? ", hết giờ sau " + us(s.responseDeadline - now) : " (đang thu)");
        else if (label == "NAV WAIT")
            t = "NAV còn " + us(s.navEnd - now) + (s.frozen && s.slots > 0 ? ", giữ " + std::to_string(s.slots) + " khe" : "");
        else if (label == "BACKOFF FREEZE") t = "FREEZE, giữ " + std::to_string(s.slots) + " khe";
        else if (label == "DIFS+BACKOFF") {
            if (now < s.ifsEnd)
                t = std::string(s.ifsEnd - s.ifsStart > SimTime(100, SIMTIME_US) ? "EIFS" : "DIFS") + " còn " + us(s.ifsEnd - now)
                    + ", rồi " + std::to_string(s.slots) + " khe";
            else t = "BACKOFF còn " + std::to_string(slotsLeft()) + " khe";
        }
        else if (label == "CHANNEL BUSY/DEFER") t = "BUSY (kênh bận)";
        else if (label == "RETRANSMISSION")
            // INET còn giữ NAV theo Duration của chính RTS/DATA vừa phát (Rx::frameTransmitted).
            t = s.navEnd > now ? "NAV tự đặt còn " + us(s.navEnd - now) : "chờ phát lại";
        else if (label == "SIFS") t = "SIFS";
        if (!s.lastTimeout.empty())
            t = s.lastTimeout + (t.empty() ? "" : "\n" + t);  // dòng riêng: nhãn dài bị cắt ở nút sát mép
        return t;
    }
    std::vector<simsignal_t> subscriptions;
    // Status panel below the Qtenv toolbar; node badges are drawn above rays.
    cRectangleFigure *bannerBox = nullptr;
    cTextFigure *bannerText = nullptr;

    void createBanner() {
        auto canvas = getSimulation()->getSystemModule()->getCanvas();
        bannerBox = new cRectangleFigure("statusBox");
        bannerBox->setBounds(cFigure::Rectangle(350, 55, 1180, 78));
        bannerBox->setZIndex(20);
        bannerBox->setFilled(true);
        bannerBox->setFillColor(cFigure::WHITE);
        bannerBox->setLineColor(cFigure::Color("#cbd5e1"));
        bannerBox->setCornerRadius(8);
        canvas->addFigure(bannerBox);
        bannerText = new cTextFigure("statusText");
        bannerText->setPosition(cFigure::Point(364, 65));
        bannerText->setAnchor(cFigure::ANCHOR_NW);
        bannerText->setFont(cFigure::Font("", 12, cFigure::FONT_BOLD));
        bannerText->setZIndex(21);
        canvas->addFigure(bannerText);
        if (!getEnvir()->isGUI()) return;
        for (auto& entry : nodes) {
            auto& s = entry.second;
            auto badge = new cGroupFigure("macBadge");
            badge->setZIndex(10);
            badge->setAssociatedObject(s.node);
            canvas->addFigure(badge);
            s.nameText = new cTextFigure("nodeName");
            s.nameText->setText(s.node->getName());
            s.nameText->setFont(cFigure::Font("", 16, cFigure::FONT_BOLD));
            s.nameText->setAnchor(cFigure::ANCHOR_CENTER);
            s.nameText->setColor(cFigure::Color("#172033"));
            badge->addFigure(s.nameText);
            s.stateBox = new cRectangleFigure("stateBox");
            s.stateBox->setFilled(true);
            s.stateBox->setFillColor(cFigure::WHITE);
            s.stateBox->setLineColor(cFigure::Color("#cbd5e1"));
            s.stateBox->setCornerRadius(6);
            badge->addFigure(s.stateBox);
            s.stateText = new cTextFigure("stateText");
            s.stateText->setAnchor(cFigure::ANCHOR_N);
            s.stateText->setAlignment(cFigure::ALIGN_CENTER);
            s.stateText->setFont(cFigure::Font("", 12, cFigure::FONT_BOLD));
            badge->addFigure(s.stateText);
        }
    }

    // "t = 3.215 ms | ĐANG PHÁT: A | B RX, C NAV" hoặc "ĐANG CHỜ ..." khi không nút nào phát.
    void updateBanner() const {
        if (!bannerText) return;
        std::vector<const NodeState *> sorted;
        for (const auto& entry : nodes) sorted.push_back(&entry.second);
        std::sort(sorted.begin(), sorted.end(), [](const NodeState *a, const NodeState *b) {
            return strcmp(a->node->getName(), b->node->getName()) < 0; });
        std::string tx, others;
        bool busy = false;
        int index = 0;
        for (auto s : sorted) {
            auto label = labelFor(*s);
            if (label == "TRANSMITTING")
                tx += std::string(tx.empty() ? "" : ", ") + s->node->getName();
            auto wants = pretty(wantsOf(*s));
            busy |= label != "IDLE" || !wants.empty();
            // Mọi nút: trạng thái MAC + có muốn phát không (đích của gói đầu hàng đợi).
            others += std::string(index == 0 ? "" : index == 2 ? "\n" : "    |    ") + s->node->getName() + ": "
                    + (label == "IDLE" ? "rỗi" : shortLabel(label))
                    + (wants.empty() ? "" : " [muốn phát→" + wants + "]");
            ++index;
        }
        char t[32];
        snprintf(t, sizeof(t), "t = %.3f ms", simTime().dbl() * 1e3);
        // Dấu chấm đổi theo từng khe 20 µs: nhìn thấy mô phỏng đang tiến dù kênh rỗi.
        int dots = (int)(simTime().dbl() / 20e-6) % 4;
        std::string head;
        if (!tx.empty()) head = "ĐANG PHÁT: " + tx;
        else if (busy) head = "ĐANG CHỜ" + std::string(dots, '.') + std::string(3 - std::min(dots, 3), ' ');
        else head = "MẠNG RỖI, chờ gói tiếp theo" + std::string(dots, '.');
        std::string text = std::string(t) + "    |    " + head + "\n" + others;
        bannerText->setText(text.c_str());
        bannerText->setColor(!tx.empty() ? cFigure::Color("dodgerblue") : cFigure::Color("dimgray"));
    }

    // Nút "muốn phát" khi DCF còn khung chưa xong: trong hàng đợi chờ, hoặc đang trao đổi/chờ phát lại.
    // Chỉ đọc hàng đợi, không kéo gói ra (không gọi hasInProgressFrames(), hàm đó sửa hàng đợi).
    // "B (2 gói)" for the GUI from wantsOf's ASCII "B x2".
    static std::string pretty(std::string w) {
        auto x = w.rfind(" x");
        return x == std::string::npos ? w : w.substr(0, x) + " (" + w.substr(x + 2) + " gói)";
    }

    std::string wantsOf(const NodeState& s) const {
        if (!s.access) return "";
        auto pending = s.access->getPendingQueue();
        auto inProgress = s.access->getInProgressFrames();
        if (!pending || !inProgress) return "";  // Dcaf chưa khởi tạo xong
        int n = pending->getNumPackets() + inProgress->getLength();
        if (n == 0) return "";
        Packet *first = inProgress->getLength() > 0 ? inProgress->getFrames(0) : pending->getPacket(0);
        std::string dest = "?";
        auto receiver = first->peekAtFront<Ieee80211MacHeader>()->getReceiverAddress();
        for (const auto& entry : nodes)
            if (check_and_cast<NetworkInterface *>(entry.first->getModuleByPath(".wlan[0]"))->getMacAddress() == receiver)
                dest = entry.first->getName();
        return n > 1 ? dest + " x" + std::to_string(n) : dest;  // ASCII: also goes to the Cmdenv log
    }

    void updateQueues() {
        for (auto& entry : nodes) {
            auto& s = entry.second;
            auto w = wantsOf(s);
            if (w != s.wants) {
                s.wants = w;
                EV_INFO << "[QUEUE] " << s.node->getName() << " " << (w.empty() ? "-" : w) << " t=" << simTime() << "s\n";
            }
        }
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
        // Nút thứ ba đã nghe RTS/CTS/DATA của cặp khác: giữ NAV suốt trao đổi đó, kể cả khi đang thu khung kế tiếp.
        if (s.heardNavEnd > simTime() && s.waitingFor.empty()) return "NAV WAIT";
        // NAV is the real reason a frozen node waits once the frame it heard has ended (S02, S08).
        if (s.frozen) return s.navEnd > simTime() ? "NAV WAIT" : "BACKOFF FREEZE";
        // Nút đang chờ truyền lại: báo truyền lại trước NAV (INET đặt NAV cả theo khung của chính nút).
        if (s.retry && s.reception != IRadio::RECEPTION_STATE_RECEIVING && s.contention != Contention::IFS_AND_BACKOFF) return "RETRANSMISSION";
        if (!s.waitingFor.empty() && s.reception != IRadio::RECEPTION_STATE_RECEIVING) return s.waitingFor;
        // NAV (từ trường Duration của RTS/CTS/DATA) là lý do hoãn quan trọng hơn cảm nhận sóng mang.
        // Khoảng SIFS giữa các khung của chính trao đổi mình (INET cũng đặt NAV theo khung mình vừa phát):
        // bên gửi giữa CTS và DATA, bên nhận ngay sau khi phát CTS. Không phải hoãn vì NAV.
        if (s.respondUntil > simTime() && s.reception != IRadio::RECEPTION_STATE_RECEIVING) return "SIFS";
        if (s.navEnd > simTime() && s.reception != IRadio::RECEPTION_STATE_RECEIVING && inOwnExchange(s)) return "SIFS";
        if (s.navEnd > simTime() && s.reception != IRadio::RECEPTION_STATE_RECEIVING) return "NAV WAIT";
        // Có gói chờ phát mà kênh bận: hiện "hoãn" dù radio đang nghe tín hiệu của nút khác.
        if (s.contention == Contention::DEFER) return s.navEnd > simTime() ? "NAV WAIT" : "CHANNEL BUSY/DEFER";
        if (s.reception == IRadio::RECEPTION_STATE_RECEIVING) return "RECEIVING";
        if (!s.waitingFor.empty()) return s.waitingFor;
        if (s.navEnd > simTime()) return "NAV WAIT";
        if (s.contention == Contention::IFS_AND_BACKOFF) return "DIFS+BACKOFF";
        if (s.retry) return "RETRANSMISSION";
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

    const char *colorFor(const std::string& label, bool text = false) const {
        if (label == "TRANSMITTING") return text ? "#1565c0" : "dodgerblue";
        if (label == "RECEIVING") return text ? "#237a35" : "limegreen";
        if (label == "WAIT ACK" || label == "WAIT CTS") return text ? "#6741a5" : "mediumpurple";
        if (label == "BACKOFF FREEZE") return text ? "#856000" : "goldenrod";
        if (label == "DIFS+BACKOFF") return text ? "#806000" : "yellow";
        if (label == "CHANNEL BUSY/DEFER") return text ? "#985000" : "orange";
        if (label == "NAV WAIT") return text ? "#ad4d00" : "darkorange";
        if (label == "SIFS") return text ? "#6741a5" : "mediumpurple";
        if (label == "COLLISION/RX ERROR") return text ? "#c62828" : "red";
        if (label == "RETRANSMISSION") return text ? "#aa3545" : "lightcoral";
        return text ? "#56616f" : "gray";
    }

    void report(NodeState& s) {
        updateQueues();
        auto label = labelFor(s);
        if (label != s.label || s.cw != s.loggedCw) {  // CW đổi riêng (vd. reset về 31 sau ACK) cũng ghi log
            s.label = label;
            s.loggedCw = s.cw;
            EV_INFO << "[STATE] " << s.node->getName() << " " << label
                    << " cw=" << s.cw << " t=" << simTime() << "s\n";
        }
    }

  protected:
    int numInitStages() const override { return NUM_INIT_STAGES; }

    void initialize(int stage) override {
        if (stage != INITSTAGE_LOCAL || !par("enabled").boolValue())
            return;
        slotTime = par("slotTime");
        responseTimeout = par("responseTimeout");
        animationSpeed = par("animationSpeed");
        expiryTimer = new cMessage("labelExpiry");
        auto system = getSimulation()->getSystemModule();
        for (auto name : {"A", "B", "C", "D"}) {
            auto node = system->getSubmodule(name);
            if (!node)
                throw cRuntimeError("MacStateVisualizer requires network node %s", name);
            NodeState state;
            state.node = node;
            // Initial CW signal can precede this observer's initialization.
            auto access = node->getModuleByPath(".wlan[0].mac.dcf.channelAccess");
            if (access) {
                state.cw = state.cwMin = access->par("cwMin").intValue();
                state.access = check_and_cast<Dcaf *>(access);
            }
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

    // Hẹn giờ duy nhất của module: ghi lại nhãn khi ERROR/SIFS hết hạn mà không có signal nào (log [STATE]).
    // Không gửi gì vào mạng nên không đổi kết quả mô phỏng.
    cMessage *expiryTimer = nullptr;

    void scheduleExpiry(simtime_t t) {
        Enter_Method_Silent();
        if (expiryTimer->isScheduled()) {
            if (expiryTimer->getArrivalTime() <= t) return;
            cancelEvent(expiryTimer);
        }
        scheduleAt(t, expiryTimer);
    }

    void handleMessage(cMessage *msg) override {
        if (msg != expiryTimer)
            throw cRuntimeError("MacStateVisualizer is a signal-only observer");
        simtime_t next = -1;
        for (auto& entry : nodes) {
            report(entry.second);
            for (auto t : {entry.second.errorUntil, entry.second.respondUntil})
                if (t > simTime() && (next < 0 || t < next)) next = t;
        }
        if (next > 0) scheduleAt(next, expiryTimer);
    }

    void refreshDisplay() const override {
        updateBanner();
        // Chạy chậm đều khi có nút đang làm gì, để đọc kịp đồng hồ DIFS/backoff/NAV/timeout.
        bool active = false;
        for (const auto& entry : nodes)
            active |= labelFor(entry.second) != "IDLE" || !entry.second.wants.empty();
        getSimulation()->getSystemModule()->getCanvas()->setAnimationSpeed(active ? animationSpeed : 0, this);
        for (const auto& entry : nodes) {
            const auto& s = entry.second;
            auto label = labelFor(s);
            // Nhãn ngắn trên nút; cw chỉ hiện khi đã tăng (sau va chạm/mất ACK). Log [STATE] giữ tên đầy đủ.
            auto text = clockText(s, label);
            if (s.cw > s.cwMin && s.cwMin >= 0)
                text += (text.empty() ? "cw=" : " cw=") + std::to_string(s.cw);
            // Dòng 2: nút có gói muốn phát hay không.
            auto wants = pretty(wantsOf(s));
            text += std::string(text.empty() ? "" : "\n") + (wants.empty() ? "không có gói" : "muốn phát → " + wants);
            auto& target = s.node->getDisplayString();
            cDisplayString display(target);
            display.setTagArg("b", 3, colorFor(label));
            display.removeTag("t");
            // Commit color and text together; avoid mixed intermediate badges
            // and redundant display-change notifications on every GUI refresh.
            if (std::string(target.str()) != display.str())
                target = display;
            if (s.stateText) {
                auto p = check_and_cast<IMobility *>(s.node->getSubmodule("mobility"))->getCurrentPosition();
                s.nameText->setPosition(cFigure::Point(p.x, p.y));
                s.stateText->setText(text.c_str());
                s.stateText->setColor(cFigure::Color(colorFor(label, true)));
                // Keep wide timeout/countdown badges inside the 1550-wide canvas.
                double halfWidth = s.stateText->getTextExtent().x / 2 + 10;
                double x = std::max(20 + halfWidth, std::min(p.x, 1530 - halfWidth));
                s.stateText->setPosition(cFigure::Point(x, p.y + 34));
                auto bounds = s.stateText->getBounds();
                s.stateBox->setBounds(cFigure::Rectangle(bounds.x - 10, bounds.y - 8,
                        bounds.width + 20, bounds.height + 16));
            }
        }
    }

  public:
    ~MacStateVisualizer() override {
        auto system = getSimulation()->getSystemModule();
        if (system)
            for (auto id : subscriptions)
                system->unsubscribe(id, this);
        cancelAndDelete(expiryTimer);
    }

    void receiveSignal(cComponent *source, simsignal_t id, intval_t value, cObject *) override {
        auto s = findNode(source);
        if (!s) return;
        std::string name = getSignalName(id);
        if (name == "stateChanged" && dynamic_cast<Contention *>(source)) {
            s->contention = value;
            if (value == Contention::IFS_AND_BACKOFF)
                s->errorUntil = SIMTIME_ZERO;  // đã sang DIFS/backoff: thôi giữ nhãn ERROR
            if (value == Contention::DEFER)
                s->frozen = s->interruptedWithSlots;
            else
                s->frozen = false;
        }
        else if (name == "backoffPeriodGenerated" && dynamic_cast<Contention *>(source)) {
            s->generatedSlots = value;
            s->slots = value;
            s->interruptedWithSlots = false;
            s->frozen = false;
            s->waitingFor.clear();
        }
        else if (name == "contentionWindowChanged") {
            if (s->cw >= 0 && value > s->cw) {
                noteTimeout(*s);  // INET tăng CW trước khi báo frameSequenceFinished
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
                if (wasTransmitting && !s->transmitting) {
                    s->lastTxEnd = simTime();
                    if (s->sequenceActive && !s->responseAfterTx.empty())
                        s->responseDeadline = simTime() + responseTimeout;
                }
                if (s->transmitting) {
                    s->respondUntil = -1;
                    s->lastTimeout.clear();
                    s->slots = 0;
                    s->retry = false;
                    s->frozen = false;
                    s->errorUntil = SIMTIME_ZERO;
                    s->waitingFor.clear();
                }
                else if (wasTransmitting && s->sequenceActive)
                    s->waitingFor = s->responseAfterTx;
            }
            else if (name == "receptionStateChanged") {
                if (s->reception == IRadio::RECEPTION_STATE_RECEIVING && value != IRadio::RECEPTION_STATE_RECEIVING)
                    s->lastRxEnd = simTime();
                s->reception = value;
            }
            else if (name == "receivedSignalPartChanged")
                s->receivedPart = value;
        }
        report(*s);
    }

    void receiveSignal(cComponent *source, simsignal_t id, const SimTime& value, cObject *) override {
        auto s = findNode(source);
        if (!s) return;
        std::string name = getSignalName(id);
        if (name == "navChanged" && dynamic_cast<Rx *>(source)) {
            s->navEnd = simTime() + value; // INET emits an interval, not an absolute time
            // INET cũng đặt NAV theo khung chính nút vừa phát (Rx::frameTransmitted): bỏ qua cho heardNavEnd.
            if (!s->transmitting && simTime() != s->lastTxEnd)
                s->heardNavEnd = s->navEnd;
        }
        else if (dynamic_cast<Contention *>(source)) {
            if (name == "backoffStarted") {
                s->backoffEnd = value; // INET emits the absolute access deadline
                // Contention::scheduleTransmissionRequest: deadline = now + (D/E)IFS + slots * slotTime.
                s->ifsStart = simTime();
                s->ifsEnd = value - s->slots * slotTime;
                // backoffOptimization: kênh đã rỗi đủ lâu nên INET cho truy nhập sớm (hạn < DIFS + khe): coi như không IFS, đếm khe còn lại.
                if (s->ifsEnd < simTime()) {
                    s->ifsEnd = simTime();
                    int64_t rem = (value - simTime()).raw(), slot = slotTime.raw();
                    s->slots = (int)((rem + slot - 1) / slot);
                }
                EV_INFO << "[BACKOFF] " << s->node->getName() << " slots=" << s->slots
                        << " ifs=" << (s->ifsEnd - simTime()).inUnit(SIMTIME_US) << "us end=" << value << "s t=" << simTime() << "s\n";
                s->interruptedWithSlots = false;
                s->frozen = false;
            }
            else if (name == "backoffStopped") {
                // Cancellation alone is insufficient: EIFS also cancels/restarts.
                // Only a subsequent DEFER state confirms that the medium became busy.
                s->interruptedWithSlots = s->generatedSlots > 0 && s->backoffEnd > simTime();
                // Như Contention::computeRemainingBackoffSlots: phần IFS chưa hết không tính vào khe.
                if (s->backoffEnd >= simTime()) {
                    int64_t rem = (s->backoffEnd - simTime()).raw(), slot = slotTime.raw();
                    int left = (int)((rem + slot - 1) / slot);
                    if (left < s->slots) s->slots = left;
                }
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
            noteTimeout(*s);
            s->sequenceActive = false;
            s->waitingFor.clear();
            s->responseAfterTx.clear();
        }
        else if (name == "retryLimitReached") {
            noteTimeout(*s);
            // The packet has been abandoned; do not leave a false retry badge.
            s->retry = false;
            s->waitingFor.clear();
            s->responseAfterTx.clear();
            EV_INFO << "[RETRY LIMIT] " << s->node->getName() << " t=" << simTime() << "s\n";
        }
        else if (name == "packetDropped") {
            auto drop = dynamic_cast<PacketDropDetails *>(details);
            if (drop && drop->getReason() == INCORRECTLY_RECEIVED) {
                s->errorUntil = simTime() + SimTime(100, SIMTIME_US);
                s->lastRxErrorAt = simTime();
                scheduleExpiry(s->errorUntil);
            }
        }
        else if (name == "packetReceivedFromPeer") {
            // DCF emits this after accepting a received frame, including ACK/CTS.
            auto packet = dynamic_cast<Packet *>(value);
            if (!packet) return;
            const auto& header = packet->peekAtFront<Ieee80211MacHeader>();
            // RTS/DATA gửi cho mình (RTS không đặt NAV ở bên nhận): SIFS rồi phát CTS/ACK.
            if (header->getType() == ST_RTS || dynamicPtrCast<const Ieee80211DataOrMgmtHeader>(header)) {
                s->respondUntil = simTime() + SimTime(15, SIMTIME_US);
                scheduleExpiry(s->respondUntil);
            }
            if ((header->getType() == ST_ACK && s->waitingFor == "WAIT ACK") ||
                    (header->getType() == ST_CTS && s->waitingFor == "WAIT CTS")) {
                s->waitingFor.clear();
                s->responseAfterTx.clear();
                s->responseDeadline = -1;
            }
        }
        else if (name == "packetSentToLower" && dynamic_cast<Ieee80211Mac *>(source)) {
            // Inspect the MAC header before PHY encapsulation; retain no packet pointers.
            auto packet = dynamic_cast<Packet *>(value);
            if (!packet) return; // radio-mode commands are not frames
            const auto& header = packet->peekAtFront<Ieee80211MacHeader>();
            s->responseAfterTx.clear();
            auto type = header->getType();
            s->txFrame = type == ST_RTS ? "RTS" : type == ST_CTS ? "CTS" : type == ST_ACK ? "ACK" : "DATA";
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
