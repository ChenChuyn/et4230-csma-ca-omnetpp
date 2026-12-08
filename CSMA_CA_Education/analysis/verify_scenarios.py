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


def read_events(path):
    events = []
    with path.open(encoding="utf-8-sig") as stream:
        for number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            match = LINE.fullmatch(line)
            require(match, f"line {number}: malformed timeline: {line.strip()!r}")
            t, node, state, cw, radio, packet = match.groups()
            event = Event(float(t), node, state or radio, packet or "", int(cw or 0), number)
            require(not events or event.time >= events[-1].time,
                    f"line {number}: timestamps are not ordered")
            if event.packet:
                kind(event.packet)
            events.append(event)
    require(events, "empty timeline")
    return events


def select(events, node=None, action=None, packet_kind=None, start=-math.inf, end=math.inf):
    return [e for e in events if (node is None or e.node == node)
            and (action is None or e.action == action)
            and (packet_kind is None or (e.packet and kind(e.packet) == packet_kind))
            and start - STAMP_TOL <= e.time <= end + STAMP_TOL]


class Check:
    """Associate frames by sender, name AND propagated end time, never name alone.

    A and C often both use UdpBasicAppData-0. Bystanders also log successful
    reception, so neither a matching name nor overhearing WlanAck proves delivery.
    """

    def __init__(self, events, routes, optimized=False, open_tail=False):
        self.events, self.routes = events, routes
        self.frames = []
        for event in select(events, action=TX):
            badges = [e for e in events if e.node == event.node
                      and e.line > event.line and not e.packet]
            require(badges and badges[0].action == "TRANSMITTING"
                    and abs(badges[0].time - event.time) <= STAMP_TOL,
                    f"{event.node} {event.packet}: missing TRANSMITTING state")
            endings = [e for e in badges[1:] if e.action != "TRANSMITTING"]
            end = endings[0].time if endings else None
            require(end is not None or (open_tail and event == select(events, action=TX)[-1]),
                    f"{event.node} {event.packet}: timeline ends before transmission completes")
            self.frames.append(Frame(event, end, badges[0].cw))
        require(self.frames, "no transmitted frames")
        self.common(optimized)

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
                near(f.end - f.time, {"DATA": 312, "RTS": 207, "CTS": 304, "ACK": 304}[f.kind],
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
    require(len(c.tx()) == 1 and len(c.tx("A")) == 1, "expected exactly one DATA from A")
    require(len(c.tx(packet_kind="ACK")) == 1, "expected exactly one ACK")
    c.all_delivered()


def check_S02(events):
    c = two_clean(events, {"A": "B", "C": "B"})
    a, other = c.first("A"), c.first("C")
    require(c.states("C", "CHANNEL BUSY/DEFER", a.time, a.end),
            "C did not defer while A was transmitting DATA")
    c.after_ack(a, other)


def check_S03(events):
    c = two_clean(events, {"A": "B", "C": "B"})
    winner, loser = sorted(c.tx(), key=lambda f: f.time)
    starts = [c.states(f.node, "DIFS+BACKOFF")[0] for f in (winner, loser)]
    near(starts[0].time, starts[1].time, "contenders must start together", STAMP_TOL)
    frozen = c.states(loser.node, "BACKOFF FREEZE", winner.time, winner.end)
    require(frozen, f"{loser.node}: no BACKOFF FREEZE during winner's DATA")
    near(frozen[0].time - winner.time, delay(winner.node, loser.node),
         "freeze follows arrival of winner's carrier", STAMP_TOL)
    remaining = c.after_ack(winner, loser)
    consumed = math.floor((frozen[0].time - starts[1].time - DIFS + STAMP_TOL) / SLOT)
    winning_slots = slots(winner.time - starts[0].time, 31, "winner initial backoff")
    require(remaining > 0 and consumed >= 0 and winning_slots < consumed + remaining <= 31,
            "loser must resume positive remaining slots within its original CW=31")


def check_S04(events):
    c = Check(events, {"A": "B", "C": "B"})
    a, other = c.first("A"), c.first("C")
    near(a.time, other.time, "first DATA must start simultaneously", STAMP_TOL)
    require(overlap(a, other, "B"), "first DATA do not overlap at B")
    c.failed(a)
    for f in (a, other):
        c.retry(f)
        require(len(c.tx(f.node)) >= 2, f"{f.node}: missing DATA retry")
    c.all_delivered()


def check_S05(events):
    c = Check(events, {"A": "C", "D": "C"})
    a, d = c.first("A"), c.first("D")
    require(overlap(a, d) and overlap(a, d, "C"), "hidden A/D DATA must overlap at C")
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
    b, other = c.first("B"), c.first("C")
    require(c.rx(b, "C"), "C did not overhear B's DATA addressed to A")
    require(c.states("C", "CHANNEL BUSY/DEFER", b.time, b.end),
            "C did not defer to B despite having destination D")
    require(not c.rx(b, "D"), "D unexpectedly decoded B's DATA")
    c.after_ack(b, other)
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
    a, other = c.first("A"), c.first("C")
    require(0 < a.time - other.time < delay("A", "C"),
            "A must start after C but before C's carrier reaches A")
    require(overlap(a, other, "B"), "near/far DATA do not overlap at B")
    c.all_delivered()
    return c, a, other


def check_S10a(events):
    c, a, other = near_far(events)
    require(a.time + delay("A", "B") < other.time + delay("C", "B"),
            "strong A signal did not arrive first at B")
    require(c.delivered(a), "B failed to decode/ACK strong A despite its earlier arrival")
    require(not c.rx(other, "B") and not c.delivered(other), "weak C unexpectedly succeeded during overlap")
    require(not select(events, "B", BAD), "B logged a reception error instead of capturing A")
    c.retry(other)
    require(len(c.tx("A")) == 1 and len(c.tx("C")) >= 2, "only weak C should retry")


def check_S10b(events):
    c, a, other = near_far(events)
    require(other.time + delay("C", "B") < a.time + delay("A", "B"),
            "weak C signal did not arrive first at B")
    c.failed(other)
    require(not c.rx(a, "B") and not c.delivered(a), "unexpected late capture of strong A")
    for f in (a, other):
        c.retry(f)
        require(len(c.tx(f.node)) >= 2, f"{f.node}: no retry after first-signal lock failure")


def check_S11a(events):
    c = Check(events, {"A": "B", "C": "B"}, optimized=True)
    a, other = c.first("A"), c.first("C")
    require(0 < other.time - a.time < delay("A", "C"), "delta must be below A-C propagation delay")
    require(overlap(a, other, "B"), "DATA did not overlap at B despite delta < tau")
    c.failed(a)
    for f in (a, other):
        c.retry(f)
        require(len(c.tx(f.node)) >= 2, f"{f.node}: no retry after propagation collision")
    c.all_delivered()


def check_S11b(events):
    c = Check(events, {"A": "B", "C": "B"}, optimized=True)
    c.clean()
    a, other = c.first("A"), c.first("C")
    busy = c.states("C", "CHANNEL BUSY/DEFER", a.time, a.end)
    require(busy, "C did not defer when its packet arrived after A's carrier")
    require(busy[0].time - a.time > delay("A", "C"), "delta must exceed propagation delay")
    require(c.states("C", "RECEIVING", a.time, busy[0].time), "C was not receiving A before deferral")
    require(not overlap(a, other, "B"), "DATA collided despite delta > tau")
    c.after_ack(a, other)
    require(len(c.tx()) == 2, "expected one DATA per source without retransmissions")
    c.all_delivered()


def check_S12(events):
    c = Check(events, {"A": "C", "B": "C", "D": "C"}, open_tail=True)
    for node in ("A", "B"):
        require(len({f.packet for f in c.tx(node)}) >= 2, f"{node}: no sustained multi-packet traffic")
        require(c.states(node, "BACKOFF FREEZE"), f"{node}: no contention freeze under load")
        require(any(c.delivered(f) for f in c.tx(node)), f"{node}: no successful exchange under load")
        require(any(e.cw >= 63 for e in c.states(node, "RETRANSMISSION")), f"{node}: no CW growth")
    for a in c.tx("A"):
        for b in c.tx("B"):
            if a.end is not None and b.end is not None:
                require(not overlap(a, b, "C"), "sensing peers A/B overlapped in this evidence run")
    errors = select(events, "C", BAD, "DATA")
    require(len(errors) >= 2, "no repeated DATA collisions at C under heavy load")
    for peer in ("A", "B"):
        pairs = [(d, f) for d in c.tx("D") for f in c.tx(peer)
                 if d.end is not None and f.end is not None and overlap(d, f, "C")]
        require(any(c.rx(d, "C", BAD) or c.rx(f, "C", BAD) for d, f in pairs),
                f"no failed reception caused by hidden D/{peer} overlap")
    d_attempts = c.tx("D")
    require(len(d_attempts) >= 3 and len({f.packet for f in d_attempts}) == 1,
            "hidden D did not repeatedly retry its blocked packet")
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
            events = read_events(ROOT / "results" / "timelines" / (name + ".txt"))
            CHECKS[name](events)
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
