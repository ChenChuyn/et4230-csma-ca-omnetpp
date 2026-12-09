"""Verify the mechanisms in results/timelines using only the Python standard library.

Run from any directory: python analysis/verify_scenarios.py [SXX ...]
Times below are microseconds. No assertion depends on an absolute start time.
Queue arrival is observable only through the first contention/defer state, not
through an application event. Optimized first access in S08/S10/S11 may be
immediate after an already idle channel; imposing a new DIFS there is incorrect.

Evidence limits: packet names are not MAC sequence numbers or addresses. Routes
are the experiment's declared routes. S09 additionally reads S09.log for the Retry
flag and duplicate suppression. Its PHY-part reception
messages must not be mistaken for reception of a complete ACK. S06 and S12 are
finite excerpts: pending traffic at the end need not have completed. S12 cannot
prove long-run throughput, queue saturation, or fairness from a short excerpt.
"""

import argparse
from dataclasses import dataclass
import math
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
SIFS, DIFS, SLOT = 10.0, 50.0, 20.0
TOL = 0.5                 # Protocol interval tolerance requested by the task.
STAMP_TOL = 0.03          # Two independently rounded 0.01-us timestamps.
POSITIONS = {"A": (200, 150), "B": (200, 450),
             "C": (700, 300), "D": (1400, 300)}
TX = "Transmission started"
OK = "Reception ended: successfully"
BAD = "Reception ended: unsuccessfully"
LINE = re.compile(
    r"\s*(\d+(?:\.\d+)?) us\s+([A-D]) "
    r"(?:state (.+?) \(cw=(\d+)\)|radio "
    r"(Transmission started|Reception ended: (?:successfully|unsuccessfully)) (\S+))\s*"
)
EXTRA = re.compile(
    r"\s*(\d+(?:\.\d+)?) us\s+([A-D]) "
    r"(?:timeout (CTS|ACK) reason=(timeout|rxerror|unexpected)|"
    r"backoff (\d+) slots ifs=(\d+)us end=(\d+(?:\.\d+)?)us)\s*"
)
QUEUE = re.compile(
    r"\s*(\d+(?:\.\d+)?) us\s+([A-D]) queue "
    r"(?:-|[A-D?](?: x(?:[2-9]|[1-9]\d+))?)\s*"
)
DATA_NAME = re.compile(
    r"(?:UdpBasicAppData|ACKLoss-A|NearFar-[AC]|Propagation-[AC]|Source[ABD])-\d+"
)


def require(condition, reason):
    """Assertions stay enabled even if Python is invoked with -O."""
    if not condition:
        raise AssertionError(reason)


def near(actual, expected, reason, tolerance=TOL):
    require(abs(actual - expected) <= tolerance,
            f"{reason}: got {actual:.2f} us, expected {expected:.2f} +/- {tolerance:g}")


def slots(interval, cw, reason):
    k = round((interval - DIFS) / SLOT)
    require(0 <= k <= cw, f"{reason}: {interval:.2f} us gives k={k}, outside 0..{cw}")
    near(interval, DIFS + k * SLOT, reason + " (DIFS + k*slot)")
    return k


def delay(source, receiver):
    a, b = POSITIONS[source], POSITIONS[receiver]
    return math.hypot(a[0] - b[0], a[1] - b[1]) / 299792458 * 1e6


def kind(packet):
    if packet.startswith("RTS"):
        return "RTS"
    if packet.startswith("CTS"):
        return "CTS"
    if packet == "WlanAck":
        return "ACK"
    require(DATA_NAME.fullmatch(packet), f"unrecognized packet name {packet!r}")
    return "DATA"


@dataclass(frozen=True)
class Event:
    time: float
    node: str
    action: str
    packet: str = ""
    cw: int = 0
    line: int = 0


@dataclass(frozen=True)
class Frame:
    event: Event
    end: float | None
    cw: int

    @property
    def time(self):
        return self.event.time

    @property
    def node(self):
        return self.event.node

    @property
    def packet(self):
        return self.event.packet

    @property
    def kind(self):
        return kind(self.packet)


@dataclass(frozen=True)
class Timeout:
    time: float
    node: str
    what: str
    reason: str
    line: int


@dataclass(frozen=True)
class Backoff:
    time: float
    node: str
    slots: int
    ifs: float
    end: float
    line: int


def read_timeline(path):
    """Validate every line, including auxiliary records and their ordering.

    Keep auxiliary records separate so existing state/radio checks cannot treat
    a queue, timeout or backoff record as a state badge with CW=0.
    """
    events, timeouts, backoffs = [], [], []
    previous_time = -math.inf
    with path.open(encoding="utf-8-sig") as stream:
        for number, line in enumerate(stream, 1):
            match = LINE.fullmatch(line)
            extra, queue = EXTRA.fullmatch(line), QUEUE.fullmatch(line)
            require(match or extra or queue,
                    f"line {number}: malformed timeline (expected state/radio, queue, "
                    f"timeout CTS|ACK reason=timeout|rxerror|unexpected, or backoff "
                    f"with nonnegative slots/IFS/end): {line.strip()!r}")
            time = float((match or extra or queue).group(1))
            require(math.isfinite(time) and time >= previous_time,
                    f"line {number}: timestamps are not ordered")
            previous_time = time
            if match:
                _, node, state, cw, radio, packet = match.groups()
                event = Event(time, node, state or radio, packet or "", int(cw or 0), number)
                if event.packet:
                    kind(event.packet)
                events.append(event)
            elif extra:
                _, node, what, reason, k, ifs, end = extra.groups()
                if what:
                    timeouts.append(Timeout(time, node, what, reason, number))
                else:
                    backoffs.append(Backoff(time, node, int(k), float(ifs), float(end), number))
    require(events, "empty timeline")
    return events, timeouts, backoffs


def read_events(path):
    return read_timeline(path)[0]


def select(events, node=None, action=None, packet_kind=None, start=-math.inf, end=math.inf):
    return [e for e in events if (node is None or e.node == node)
            and (action is None or e.action == action)
            and (packet_kind is None or (e.packet and kind(e.packet) == packet_kind))
            and start - STAMP_TOL <= e.time <= end + STAMP_TOL]


def transmitted_frames(events, open_tail=False):
    """Use the TRANSMITTING badge's real CW, shared with Check.frames."""
    frames = []
    starts = select(events, action=TX)
    for event in starts:
        badges = [e for e in events if e.node == event.node
                  and e.line > event.line and not e.packet]
        require(badges and badges[0].action == "TRANSMITTING"
                and abs(badges[0].time - event.time) <= STAMP_TOL,
                f"{event.node} {event.packet}: missing TRANSMITTING state")
        endings = [e for e in badges[1:] if e.action != "TRANSMITTING"]
        end = endings[0].time if endings else None
        require(end is not None or (open_tail and event == starts[-1]),
                f"{event.node} {event.packet}: timeline ends before transmission completes")
        frames.append(Frame(event, end, badges[0].cw))
    return frames


class Check:
    """Associate frames by sender, name AND propagated end time, never name alone.

    A and C often both use UdpBasicAppData-0. Bystanders also log successful
    reception, so neither a matching name nor overhearing WlanAck proves delivery.
    """

    def __init__(self, events, routes, optimized=False, open_tail=False):
        self.events, self.routes = events, routes
        self.frames = transmitted_frames(events, open_tail)
        require(self.frames, "no transmitted frames")
        self.common(optimized)
        rts_handshakes(self)  # CSMA/CA đầy đủ: mọi DATA đi sau RTS -> CTS

    def tx(self, node=None, packet_kind="DATA"):
        return [f for f in self.frames if (node is None or f.node == node)
                and f.kind == packet_kind]

    def states(self, node, action, start=-math.inf, end=math.inf):
        return select(self.events, node, action, start=start, end=end)

    def rx(self, frame, receiver, action=OK):
        if frame.end is None:
            return []
        return [e for e in select(self.events, receiver, action)
                if e.packet == frame.packet
                and abs(e.time - frame.end - delay(frame.node, receiver)) <= STAMP_TOL]

    def response(self, frame, receiver, packet_kind):
        receptions = self.rx(frame, receiver)
        if not receptions:
            return None
        candidates = [f for f in self.tx(receiver, packet_kind)
                      if abs(f.time - receptions[0].time - SIFS) <= TOL]
        require(len(candidates) <= 1, f"{receiver}: ambiguous {packet_kind} response")
        return candidates[0] if candidates else None

    def ack(self, frame):
        return self.response(frame, self.routes[frame.node], "ACK")

    def delivered(self, frame):
        ack = self.ack(frame)
        return bool(ack and self.rx(ack, frame.node))

    def first(self, node, packet_kind="DATA"):
        frames = self.tx(node, packet_kind)
        require(frames, f"{node}: no {packet_kind} transmission")
        return frames[0]

    def failed(self, frame, receiver=None):
        receiver = receiver or self.routes[frame.node]
        require(self.rx(frame, receiver, BAD),
                f"{receiver}: no failed {frame.kind} reception for {frame.node} {frame.packet}")

    def retry(self, frame, next_frame=None, cw=63):
        require(frame.end is not None, f"{frame.node}: incomplete failed attempt")
        stop = next_frame.time if next_frame else math.inf
        waiting = "WAIT CTS" if frame.kind == "RTS" else "WAIT ACK"
        require(self.states(frame.node, waiting, frame.end, frame.end),
                f"{frame.node}: no {waiting} after failed {frame.kind} transmission")
        retries = [e for e in self.states(frame.node, "RETRANSMISSION", frame.end, stop)
                   if e.cw == cw and e.time > frame.end]
        require(retries, f"{frame.node}: no RETRANSMISSION cw={cw} after {frame.packet}")
        if frame.kind == "DATA":
            require(not self.delivered(frame),
                    f"{frame.node}: retry despite a complete addressed ACK")
        return retries[0]

    def all_delivered(self):
        for node in self.routes:
            packets = {f.packet for f in self.tx(node)}
            require(packets, f"{node}: no DATA")
            for packet in sorted(packets):
                require(any(self.delivered(f) for f in self.tx(node) if f.packet == packet),
                        f"{node} {packet}: no successful DATA -> ACK exchange")

    def clean(self):
        errors = select(self.events, action=BAD)
        require(not errors, "unexpected failed reception: " +
                (f"{errors[0].node} {errors[0].packet} at {errors[0].time:.2f} us" if errors else ""))
        require(all(e.cw == 31 for e in self.events if not e.packet),
                "CW changed in a collision-free scenario (expected always 31)")

    def after_ack(self, winner, loser):
        ack = self.ack(winner)
        require(ack, f"{winner.node}: no ACK from intended receiver")
        heard = self.rx(ack, loser.node)
        require(heard, f"{loser.node}: no complete overheard ACK before deferred transmission")
        return slots(loser.time - heard[0].time, loser.cw,
                     f"{loser.node}: access after winner's ACK ends locally")

    def common(self, optimized):
        for f in self.frames:
            require(f.cw in (31, 63, 127, 255, 511, 1023),
                    f"{f.node}: invalid CW {f.cw}")
            if f.kind in ("DATA", "RTS"):
                require(f.node in self.routes, f"unexpected sender {f.node}")
            if f.end is not None:
                near(f.end - f.time, {"DATA": 312, "RTS": 272, "CTS": 304, "ACK": 304}[f.kind],
                     f"{f.node} {f.packet}: frame airtime")

        # Validate both directions: every addressed successful DATA needs an ACK;
        # every transmitted ACK must respond to an addressed successful DATA.
        for f in self.tx():
            receiver = self.routes[f.node]
            if self.rx(f, receiver):
                require(self.ack(f), f"{receiver}: no ACK at SIFS=10 us after {f.node} {f.packet}")
        for ack in self.tx(packet_kind="ACK"):
            causes = [f for f in self.tx() if self.routes[f.node] == ack.node and self.ack(f) == ack]
            require(len(causes) == 1, f"{ack.node}: ACK at {ack.time:.2f} us has no unique DATA/SIFS cause")

        for node in self.routes:
            first = next((f for f in self.frames if f.node == node and f.kind in ("DATA", "RTS")), None)
            require(first is not None, f"{node}: no initial access")
            pending = self.states(node, "DIFS+BACKOFF", end=first.time)
            require(pending, f"{node}: no observable contention before first access")
            start = pending[0]
            blockers = [e for e in self.events if e.node == node and not e.packet
                        and start.line < e.line < first.event.line
                        and e.action in ("BACKOFF FREEZE", "CHANNEL BUSY/DEFER", "NAV WAIT")]
            if not blockers:
                interval = first.time - start.time
                if optimized:
                    near(interval, 0, f"{node}: optimized first access", STAMP_TOL)
                else:
                    slots(interval, start.cw, f"{node}: initial idle access")

        # Badges can repeat cw=63 while listening; only a new transmission
        # attempt requires the next CW. Do not treat every badge as a timeout.
        for node in self.routes:
            for packet_kind in ("DATA", "RTS"):
                previous = {}
                for f in self.tx(node, packet_kind):
                    old = previous.get(f.packet)
                    if old is not None:
                        if packet_kind == "RTS":
                            # RTS has no packet id; a new successful exchange is
                            # not necessarily a retry of the previous RTS.
                            if self.response(old, self.routes[node], "CTS"):
                                previous[f.packet] = f
                                continue
                        expected = min(2 * (old.cw + 1) - 1, 1023)
                        require(f.cw == expected,
                                f"{node} {f.packet}: retry CW {old.cw}->{f.cw}, expected {expected}")
                        self.retry(old, f, expected)
                    previous[f.packet] = f


RESPONSE_TIMEOUT = SIFS + SLOT + 192.0   # INET: SIFS + slot + PHY-RXSTART delay (DSSS long PLCP)
AIRTIME = {"DATA": 312.0, "RTS": 272.0, "CTS": 304.0, "ACK": 304.0}


def check_timeouts_backoff(path, events):
    """Check each wait/attempt and conserve slots across interrupted contention."""
    parsed, timeouts, backoffs = read_timeline(path)
    require(parsed == events, "state/radio events do not match the timeline")
    frames = transmitted_frames(events, open_tail=True)
    by_line = {f.event.line: f for f in frames}

    def receptions(frame, node, action=OK):
        # The radio also reports PLCP-part successes (notably in S09). Only a
        # complete propagated frame end can satisfy or abort a MAC receive step.
        end = frame.time + AIRTIME[frame.kind] + delay(frame.node, node)
        return [e for e in select(events, node, action)
                if e.packet == frame.packet and abs(e.time - end) <= STAMP_TOL]

    # Recover the destination of each CTS/ACK through its causal RTS/DATA,
    # successful reception and SIFS. Names alone cannot distinguish an overheard
    # CTS for A from the CTS C was waiting for (S10a).
    response_to = {}
    for reply in frames:
        if reply.kind not in ("CTS", "ACK"):
            continue
        sent = "RTS" if reply.kind == "CTS" else "DATA"
        causes = [f for f in frames if f.kind == sent and f.node != reply.node
                  and any(abs(reply.time - e.time - SIFS) <= STAMP_TOL
                          for e in receptions(f, reply.node))]
        require(len(causes) == 1,
                f"{reply.node} {reply.kind} at {reply.time:.2f} us: no unique request/SIFS cause")
        response_to[reply.event.line] = causes[0]

    # Check the actual RTS attempts, not radio Event.cw (which is always zero).
    for node in "ABCD":
        mine = [f for f in frames if f.node == node and f.kind == "RTS"]
        for prev, cur in zip(mine, mine[1:]):
            if cur.cw > prev.cw:
                require(any(x.node == node and prev.event.line < x.line < cur.event.line
                            for x in timeouts),
                        f"{node}: CW {prev.cw}->{cur.cw} at {cur.time:.2f} us "
                        "without a CTS/ACK timeout")

    waiting = {}
    for record in sorted(events + timeouts, key=lambda e: e.line):
        node = record.node
        pending = waiting.get(node)
        if isinstance(record, Timeout):
            tag = (f"line {record.line}: {node} {record.what} timeout "
                   f"reason={record.reason} at {record.time:.2f} us")
            require(pending is not None,
                    tag + ": no active wait (response already received or wait already aborted)")
            expected = "CTS" if pending.kind == "RTS" else "ACK"
            require(record.what == expected, tag + f": waiting for {expected}, not {record.what}")
            end = pending.time + AIRTIME[pending.kind]
            deadline = end + RESPONSE_TIMEOUT
            require(record.time >= end - STAMP_TOL, tag + ": before request frame ended")
            if record.reason == "timeout":
                near(record.time, deadline, tag + ": receive-start deadline")
                require(not any(response_to.get(f.event.line) == pending
                                and receptions(f, node)
                                and end - STAMP_TOL <= receptions(f, node)[0].time <= deadline + STAMP_TOL
                                for f in frames),
                        tag + ": addressed response received before deadline")
            else:
                action = BAD if record.reason == "rxerror" else OK
                ended = [f for f in frames if f.node != node
                         and any(abs(e.time - record.time) <= STAMP_TOL
                                 for e in receptions(f, node, action))]
                require(ended, tag + f": no complete '{action}' at that time")
                # INET 4.7 mac/coordinationfunction/Dcf.cc::handleMessage
                # suppresses startRxTimeout while Rx::isReceptionInProgress().
                # A failed reception may thus abort later than the deadline;
                # it must have started before it, not be an unrelated later RX.
                if record.reason == "rxerror":
                    # Dcf::corruptedFrameReceived aborts only after startRxTimer
                    # is no longer scheduled; earlier PHY errors are ignored.
                    require(record.time >= deadline - TOL,
                            tag + ": rxerror before receive-start deadline")
                    require(any(f.time + delay(f.node, node) <= deadline + STAMP_TOL
                                for f in ended),
                            tag + ": failed reception started after deadline")
                else:
                    # Dcf::processLowerFrame passes an overheard response to
                    # FrameSequenceHandler after the timer expires; in
                    # framesequence/PrimitiveFrameSequences.cc RtsCtsFs::completeStep
                    # rejects it unless isForUs && ST_CTS. This is S10a's CTS
                    # for A, successfully overheard by C, not a CTS for C.
                    require(any(response_to.get(f.event.line) != pending for f in ended),
                            tag + ": received the expected addressed response")
            waiting.pop(node)
        elif record.action == TX and kind(record.packet) in ("RTS", "DATA"):
            require(pending is None,
                    f"{node}: new {kind(record.packet)} at {record.time:.2f} us "
                    "before previous CTS/ACK wait completed or timed out")
            waiting[node] = by_line[record.line]
        elif record.action == OK and pending is not None:
            if any(response_to.get(f.event.line) == pending
                   and record in receptions(f, node) for f in frames):
                waiting.pop(node)

    blockers = {"BACKOFF FREEZE", "NAV WAIT", "CHANNEL BUSY/DEFER"}
    for b in backoffs:
        tag = f"line {b.line}: {b.node} backoff at {b.time:.2f} us"
        # mac/contention/Contention.cc::scheduleTransmissionRequest can reduce
        # the wait with backoffOptimization. The visualizer reports IFS=0 and
        # remaining slots from the deadline; k need not be zero.
        require(b.ifs in (0.0, DIFS, 364.0), tag + f": invalid IFS {b.ifs:g} us")
        near(b.end, b.time + b.ifs + b.slots * SLOT,
             tag + f": end = t + IFS + {b.slots} slots", STAMP_TOL)
        badges = [e for e in events if e.node == b.node and not e.packet]
        # backoffStarted is emitted before the observer reports its new badge,
        # including a CW increase at the same timestamp (S09).
        current = next((e for e in badges if e.line > b.line
                        and abs(e.time - b.time) <= STAMP_TOL), None)
        if current is None:
            current = next((e for e in reversed(badges) if e.line < b.line), None)
        require(current is not None, tag + ": no state with current CW")
        require(0 <= b.slots <= current.cw,
                tag + f": {b.slots} slots outside 0..{current.cw}")

    for node in "ABCD":
        mine = [b for b in backoffs if b.node == node]
        previous_access = 0
        for f in frames:
            if f.node != node or f.kind != "RTS":
                continue  # CTS/ACK/DATA within SIFS do not start contention.
            candidates = [b for b in mine if previous_access < b.line < f.event.line]
            require(candidates, f"{node} RTS at {f.time:.2f} us: missing preceding backoff")
            b = candidates[-1]
            near(f.time, b.end, f"{node}: RTS after backoff at {b.time:.2f} us", STAMP_TOL)
            previous_access = f.event.line

        for old, new in zip(mine, mine[1:]):
            if any(f.node == node and old.line < f.event.line < new.line for f in frames):
                continue
            tag = (f"{node}: resumed backoff at {new.time:.2f} us "
                   f"after {old.time:.2f} us")
            require(new.slots <= old.slots,
                    tag + f": remaining slots increased {old.slots}->{new.slots}")
            # Contention::handleWithFSM emits stateChanged both before and
            # after the FSM transition. scheduleTransmissionRequest emits
            # backoffStarted inside that transition: a same-time DEFER badge
            # before DIFS+BACKOFF is the OLD state, not another freeze. S05 at
            # 8052.75 us and S12 at 9940.86 us expose this ordering explicitly.
            activation = next((e for e in events if e.node == node
                               and old.line < e.line < new.line
                               and e.action == "DIFS+BACKOFF"
                               and abs(e.time - old.time) <= STAMP_TOL), None)
            start_line = activation.line if activation else old.line
            stops = [e for e in events if e.node == node and start_line < e.line < new.line
                     and e.action in blockers]
            if stops and stops[0].time <= old.end + STAMP_TOL:
                # INET 4.7 mac/contention/Contention.cc::computeRemainingBackoffSlots:
                # remainingSlots = ceil((scheduledTransmissionTime-now)/slotTime);
                # if (remainingSlots < backoffSlots) backoffSlots = remainingSlots;
                # The min excludes any unfinished IFS; never add IFS as slots.
                stop = stops[0].time
                low, high = [min(old.slots, max(0, math.ceil((old.end - stop + eps) / SLOT)))
                             for eps in (-STAMP_TOL, STAMP_TOL)]
                require(low <= new.slots <= high,
                        tag + f": {new.slots} slots left, expected {low}..{high} "
                        f"at freeze {stop:.2f} us (old end {old.end:.2f} us)")
            # The badge prioritizes NAV/error/retry over contention, so a stop
            # may be hidden or only become visible after the old deadline.
            # Without a reliable stop timestamp, only monotonicity is provable.
    return timeouts


def overlap(a, b, receiver=None):
    require(a.end is not None and b.end is not None, "cannot establish overlap of incomplete frames")
    da = delay(a.node, receiver) if receiver else 0
    db = delay(b.node, receiver) if receiver else 0
    return max(a.time + da, b.time + db) < min(a.end + da, b.end + db) - STAMP_TOL


def two_clean(events, routes):
    c = Check(events, routes)
    c.clean()
    require(len(c.tx()) == 2 and len(c.tx(packet_kind="ACK")) == 2,
            "expected exactly two DATA transmissions and two ACKs")
    c.all_delivered()
    return c


def check_S01(events):
    c = Check(events, {"A": "B"})
    c.clean()
    for k in ("RTS", "CTS", "DATA", "ACK"):
        require(len(c.tx(packet_kind=k)) == 1, f"expected exactly one {k}")
    c.all_delivered()


def check_S02(events):
    c = two_clean(events, {"A": "B", "C": "B"})
    a, other = c.first("A", "RTS"), c.first("C", "RTS")
    require(c.states("C", "CHANNEL BUSY/DEFER", a.time, a.end),
            "C did not defer while A was transmitting RTS")
    c.after_ack(c.first("A"), other)


def check_S03(events):
    c = two_clean(events, {"A": "B", "C": "B"})
    winner, loser = sorted((c.first(n, "RTS") for n in ("A", "C")), key=lambda f: f.time)
    starts = [c.states(f.node, "DIFS+BACKOFF")[0] for f in (winner, loser)]
    near(starts[0].time, starts[1].time, "contenders must start together", STAMP_TOL)
    frozen = c.states(loser.node, "BACKOFF FREEZE", winner.time, winner.end)
    require(frozen, f"{loser.node}: no BACKOFF FREEZE during winner's RTS")
    near(frozen[0].time - winner.time, delay(winner.node, loser.node),
         "freeze follows arrival of winner's carrier", STAMP_TOL)
    remaining = c.after_ack(c.first(winner.node), loser)
    consumed = math.floor((frozen[0].time - starts[1].time - DIFS + STAMP_TOL) / SLOT)
    winning_slots = slots(winner.time - starts[0].time, 31, "winner initial backoff")
    require(remaining > 0 and consumed >= 0 and winning_slots < consumed + remaining <= 31,
            "loser must resume positive remaining slots within its original CW=31")


def check_S04(events):
    c = Check(events, {"A": "B", "C": "B"})
    a, other = c.first("A", "RTS"), c.first("C", "RTS")
    near(a.time, other.time, "first RTS must start simultaneously", STAMP_TOL)
    require(overlap(a, other, "B"), "first RTS do not overlap at B")
    c.failed(a)
    require(not select(events, action=BAD, packet_kind="DATA"), "collision corrupted DATA rather than only RTS")
    for f in (a, other):
        c.retry(f)
        require(len(c.tx(f.node, "RTS")) >= 2, f"{f.node}: missing RTS retry")
    c.all_delivered()


def check_S05(events):
    c = Check(events, {"A": "C", "D": "C"})
    a, d = c.first("A", "RTS"), c.first("D", "RTS")
    require(overlap(a, d) and overlap(a, d, "C"), "hidden A/D RTS must overlap at C")
    require(not c.states("D", "BACKOFF FREEZE", a.time, d.time)
            and not c.states("D", "CHANNEL BUSY/DEFER", a.time, d.time),
            "D sensed/deferred to A before its hidden-terminal transmission")
    c.failed(a)
    c.retry(a)
    c.retry(d)
    c.all_delivered()


def check_S06(events):
    c = Check(events, {"B": "A", "C": "D"})
    c.clean()
    b, other = c.first("B", "RTS"), c.first("C", "RTS")
    require(c.rx(b, "C"), "C did not overhear B's RTS addressed to A")
    require(c.states("C", "CHANNEL BUSY/DEFER", b.time, b.end),
            "C did not defer to B despite having destination D")
    require(not c.rx(b, "D"), "D unexpectedly decoded B's RTS")
    c.after_ack(c.first("B"), other)
    c.all_delivered()
    # No counterfactual claim that C->D would succeed while B->A is active.


def rts_handshakes(c):
    for data in c.tx():
        cts = [f for f in c.tx(c.routes[data.node], "CTS")
               if c.rx(f, data.node) and
               abs(data.time - c.rx(f, data.node)[0].time - SIFS) <= TOL]
        require(len(cts) == 1, f"{data.node}: DATA lacks CTS -> SIFS -> DATA")
        require(any(c.response(rts, cts[0].node, "CTS") == cts[0]
                    for rts in c.tx(data.node, "RTS")),
                f"{data.node}: CTS lacks successful RTS -> SIFS -> CTS")


def check_S07(events):
    c = Check(events, {"A": "C", "D": "C"})
    rts_handshakes(c)
    require(not select(events, "C", BAD, "DATA"), "C still has failed DATA with RTS/CTS")
    a = c.first("A")
    cts = c.response(c.first("A", "RTS"), "C", "CTS")
    require(cts and c.rx(cts, "D"), "D did not overhear C's CTS for A")
    heard = c.rx(cts, "D")[0]
    require(c.states("D", "NAV WAIT", heard.time, a.time), "D did not enter NAV after CTS")
    ack = c.ack(a)
    require(ack and c.rx(ack, "D"), "D did not hear end of protected exchange")
    finish = c.rx(ack, "D")[0].time
    require(not select(events, "D", TX, start=heard.time, end=finish),
            "D transmitted during A's CTS-protected DATA/ACK exchange")
    slots(c.first("D", "RTS").time - finish, 31, "D access after protected exchange")
    c.all_delivered()


def check_S08(events):
    c = Check(events, {"A": "B", "C": "B"}, optimized=True)
    a, other = c.first("A", "RTS"), c.first("C", "RTS")
    require(overlap(a, other, "B"), "RTS frames do not overlap at B")
    c.failed(a)
    require(not select(events, action=BAD, packet_kind="DATA"), "collision corrupted DATA rather than only RTS")
    for f in (a, other):
        retry = c.retry(f)
        require(c.states(f.node, "WAIT CTS", f.end, retry.time), f"{f.node}: no CTS wait before retry")
        require(len(c.tx(f.node, "RTS")) >= 2, f"{f.node}: no retried RTS")
    rts_handshakes(c)
    c.all_delivered()


def check_S09(events):
    c = Check(events, {"A": "B"})
    attempts = c.tx("A")
    require(len(attempts) >= 2 and len({f.packet for f in attempts}) == 1,
            "A must retransmit the same named DATA")
    first, second = attempts[:2]
    require(c.rx(first, "B") and c.rx(second, "B"), "B must decode original and repeated DATA")
    ack = c.ack(first)
    require(ack, "B did not ACK the original DATA")
    require(not c.rx(ack, "A"), "A received a complete first ACK; ACK-loss mechanism absent")
    require(select(events, "A", BAD, "ACK", ack.time, ack.end + delay("B", "A")),
            "no failed first ACK/PHY-part reception at A")
    retry = c.retry(first, second)
    failures = select(events, "A", BAD, "ACK", ack.time, ack.end + delay("B", "A"))
    require(retry.time > failures[-1].time, "A retried before the first ACK reception failed")
    require(not select(events, action=BAD, packet_kind="DATA"), "DATA was lost instead of ACK")
    require(c.delivered(second), "A did not receive the complete ACK after retransmission")
    c.all_delivered()
    # Retry flag and duplicate suppression are only in the full Cmdenv log next to the timeline.
    log = (ROOT / "results" / "timelines" / "S09.log").read_text(encoding="utf8", errors="replace")
    require(log.count("retry = true") > 0, "retransmitted DATA does not carry Retry=1")
    require(log.count("B.wlan[0].mac.dcf.recipientMacDataService] Dropping duplicate") == 1,
            "B did not drop exactly one duplicate DATA")
    require("B.app[0]: received 1 packets" in log, "B's application did not receive exactly one packet")


def near_far(events):
    c = Check(events, {"A": "B", "C": "B"}, optimized=True)
    a, other = c.first("A", "RTS"), c.first("C", "RTS")
    require(0 < a.time - other.time < delay("A", "C"),
            "A must start after C but before C's carrier reaches A")
    require(overlap(a, other, "B"), "near/far RTS do not overlap at B")
    c.all_delivered()
    return c, a, other


def check_S10a(events):
    c, a, other = near_far(events)
    require(a.time + delay("A", "B") < other.time + delay("C", "B"),
            "strong A signal did not arrive first at B")
    require(c.response(a, "B", "CTS"), "B failed to decode/CTS strong A despite its earlier arrival")
    require(not c.rx(other, "B"), "weak C unexpectedly succeeded during overlap")
    require(not select(events, "B", BAD), "B logged a reception error instead of capturing A")
    c.retry(other)
    require(len(c.tx("A", "RTS")) == 1 and len(c.tx("C", "RTS")) >= 2, "only weak C should retry")


def check_S10b(events):
    c, a, other = near_far(events)
    require(other.time + delay("C", "B") < a.time + delay("A", "B"),
            "weak C signal did not arrive first at B")
    c.failed(other)
    require(not c.rx(a, "B"), "unexpected late capture of strong A")
    for f in (a, other):
        c.retry(f)
        require(len(c.tx(f.node, "RTS")) >= 2, f"{f.node}: no retry after first-signal lock failure")


def check_S11a(events):
    c = Check(events, {"A": "B", "C": "B"}, optimized=True)
    a, other = c.first("A", "RTS"), c.first("C", "RTS")
    require(0 < other.time - a.time < delay("A", "C"), "delta must be below A-C propagation delay")
    require(overlap(a, other, "B"), "RTS did not overlap at B despite delta < tau")
    c.failed(a)
    for f in (a, other):
        c.retry(f)
        require(len(c.tx(f.node, "RTS")) >= 2, f"{f.node}: no retry after propagation collision")
    c.all_delivered()


def check_S11b(events):
    c = Check(events, {"A": "B", "C": "B"}, optimized=True)
    c.clean()
    a, other = c.first("A", "RTS"), c.first("C", "RTS")
    busy = c.states("C", "CHANNEL BUSY/DEFER", a.time, a.end)
    require(busy, "C did not defer when its packet arrived after A's carrier")
    require(busy[0].time - a.time > delay("A", "C"), "delta must exceed propagation delay")
    require(c.states("C", "RECEIVING", a.time, busy[0].time), "C was not receiving A before deferral")
    require(not overlap(a, other, "B"), "RTS collided despite delta > tau")
    c.after_ack(c.first("A"), other)
    require(len(c.tx()) == 2, "expected one DATA per source without retransmissions")
    c.all_delivered()


def check_S12(events):
    c = Check(events, {"A": "C", "B": "C", "D": "C"}, open_tail=True)
    for node in ("A", "B"):
        require(len({f.packet for f in c.tx(node)}) >= 2, f"{node}: no sustained multi-packet traffic")
        require(c.states(node, "BACKOFF FREEZE"), f"{node}: no contention freeze under load")
        require(any(c.delivered(f) for f in c.tx(node)), f"{node}: no successful exchange under load")
    for a in c.tx("A"):
        for b in c.tx("B"):
            if a.end is not None and b.end is not None:
                require(not overlap(a, b, "C"), "sensing peers A/B overlapped in this evidence run")
    require(any(e.cw >= 63 for n in ("A", "B") for e in c.states(n, "RETRANSMISSION")),
            "no CW growth at the sensing senders A/B")
    errors = select(events, "C", BAD, "RTS")
    require(len(errors) >= 2, "no repeated RTS collisions at C under heavy load")
    require(not select(events, "C", BAD, "DATA"), "DATA collided despite RTS/CTS")
    # Hidden D collides with A or B; with RTS/CTS the overlapping frames are RTS.
    pairs = [(d, f) for d in c.tx("D", "RTS") for peer in ("A", "B") for f in c.tx(peer, "RTS")
             if d.end is not None and f.end is not None and overlap(d, f, "C")]
    require(any(c.rx(d, "C", BAD) or c.rx(f, "C", BAD) for d, f in pairs),
            "no failed reception caused by a hidden D overlap")
    d_attempts = c.tx("D", "RTS")
    require(len(d_attempts) >= 2, "hidden D did not retry its blocked packet")
    require(any(e.cw >= 127 for e in c.states("D", "RETRANSMISSION")),
            "D's CW did not grow beyond its first retry")
    # Do not require D to succeed or the final in-flight B DATA to finish.


CHECKS = {name[6:]: function for name, function in list(globals().items())
          if name.startswith("check_S")}
NOTES = {
    "S12": "finite excerpt; final in-flight frame and long-run saturation/throughput are not verified",
}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenarios", nargs="*", metavar="SXX",
                        help="S01..S09, S10a/S10b, S11a/S11b, S12 (default: all)")
    args = parser.parse_args(argv)
    canonical = {name.upper(): name for name in CHECKS}
    failed = False
    for requested in args.scenarios or CHECKS:
        name = canonical.get(requested.upper(), requested)
        try:
            require(name in CHECKS, "unknown scenario; choose " + ", ".join(CHECKS))
            path = ROOT / "results" / "timelines" / (name + ".txt")
            events = read_events(path)
            CHECKS[name](events)
            timeouts = check_timeouts_backoff(path, events)
            if name == "S09":
                require(any(x.node == "A" and x.what == "ACK" and x.reason == "rxerror"
                            for x in timeouts), "S09: missing A timeout ACK reason=rxerror")
            if name == "S10a":
                require(any(x.node == "C" and x.what == "CTS" and x.reason == "unexpected"
                            for x in timeouts), "S10a: missing C timeout CTS reason=unexpected")
        except (AssertionError, OSError, UnicodeError) as error:
            print(f"FAIL {name}: {error}")
            failed = True
        else:
            print(f"PASS {name}")
        if name in NOTES:
            print(f"NOTE {name}: {NOTES[name]}", file=sys.stderr)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
