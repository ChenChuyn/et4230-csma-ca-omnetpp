"""Verify actual Cmdenv results, signal traces, display changes, and passivity.

Run after run.sh: python CSMA_CA_Education/src/test/verify.py
"""
from pathlib import Path
import hashlib
import re
import shlex

PROJECT = Path(__file__).resolve().parents[2]
RESULTS = PROJECT / "results"
CONFIGS = (
    "G5_VisContention", "G5_VisControl", "G5_VisRtsCts",
    "G5_VisHiddenCollision", "G5_VisRetryLimit", "G5_VisDefer", "G5_VisFakeGui",
)
STATE = re.compile(r"\[STATE\] ([A-D]) (.*?) cw=(-?\d+) t=([\d.e+-]+)s")


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def artifact(config, suffix):
    files = list((RESULTS / config).glob(f"*.{suffix}"))
    require(len(files) == 1, f"Expected one {suffix} file for {config}: {files}")
    return files[0].read_text(encoding="utf-8")


logs = {}
states = {}
for config in CONFIGS:
    log = (RESULTS / f"{config}.log").read_text(encoding="utf-8")
    require("Simulation time limit reached" in log, f"{config} did not finish")
    require("<!> Error:" not in log and "Warning:" not in log, f"{config}: error/warning")
    logs[config] = log
    states[config] = STATE.findall(log)
    for node in "ABCD":
        times = [float(t) for n, _, _, t in states[config] if n == node]
        require(times == sorted(times), f"{config}: nonmonotonic trace for {node}")

main = states["G5_VisContention"]
require({n for n, _, _, _ in main} == set("ABCD"), "Missing node observations")
for label in ("IDLE", "DIFS+BACKOFF", "BACKOFF FREEZE", "TRANSMITTING",
              "RECEIVING", "WAIT ACK", "NAV WAIT"):
    require(any(s == label for _, s, _, _ in main), f"Missing {label}")
require(not states["G5_VisControl"], "Disabled observer emitted state logs")
require(any(s == "WAIT CTS" for _, s, _, _ in states["G5_VisRtsCts"]), "Missing WAIT CTS")
require(any(s == "CHANNEL BUSY/DEFER" for n, s, _, _ in states["G5_VisDefer"] if n == "C"),
        "C did not defer on an already busy channel")
hidden = states["G5_VisHiddenCollision"]
require(any(n == "B" and s == "COLLISION/RX ERROR" for n, s, _, _ in hidden),
        "No erroneous reception at B in hidden-node run")
require(any(s == "RETRANSMISSION" and int(cw) > 31 for _, s, cw, _ in hidden),
        "No increasing-CW retry in hidden-node run")
for config in ("G5_VisContention", "G5_VisRtsCts", "G5_VisRetryLimit"):
    require("COLLISION/RX ERROR" not in logs[config], f"False RX error in {config}")
require("[RETRY LIMIT] A" in logs["G5_VisRetryLimit"], "Retry-limit signal not observed")
last_a = [s for n, s, _, _ in states["G5_VisRetryLimit"] if n == "A"][-1]
require(last_a == "IDLE", "Retry-limit abandonment left a stale retry badge")

# Strip only run/configuration metadata; compare every recorded scalar/statistic,
# every vector declaration/sample, and every scheduled event header in order.
def data_lines(config, suffix):
    prefixes = ("scalar ", "statistic ", "field ", "bin ") if suffix == "sca" else ("vector ",)
    return [line for line in artifact(config, suffix).splitlines()
            if line.startswith(prefixes) or (suffix == "vec" and re.match(r"^\d+\s", line))]


def event_lines(config):
    return [line for line in artifact(config, "elog").splitlines() if line.startswith("E # ")]


counts = {}
for suffix in ("sca", "vec", "elog"):
    reader = event_lines if suffix == "elog" else lambda cfg: data_lines(cfg, suffix)
    reference = reader("G5_VisControl")
    require(reference, f"Empty control data for {suffix}")
    for config in ("G5_VisContention", "G5_VisFakeGui"):
        if suffix == "elog" and config == "G5_VisFakeGui":
            # INET's GUI visualizers allocate packet copies, shifting object IDs.
            # Event number/time/module/cause must still match exactly.
            normalize = lambda lines: [re.sub(r" msg -?\d+", "", line) for line in lines]
            require(normalize(reader(config)) == normalize(reference),
                    "Fake GUI changed event order/time/module/cause")
            continue
        require(reader(config) == reference, f"Observer changed protocol results: {config}/{suffix}")
    counts[suffix] = len(reference)
    digest = hashlib.sha256("\n".join(reference).encode()).hexdigest()
    print(f"PASS identical {suffix}: {len(reference)} records, sha256={digest}")

for config in ("G5_VisContention", "G5_VisRtsCts", "G5_VisDefer", "G5_VisFakeGui"):
    require("scalar CSMA4NodesVis.B.app[0] packetReceived:count 2" in artifact(config, "sca"),
            f"{config}: B did not receive both UDP packets")

# Cmdenv fake GUI invokes the actual refreshDisplay(); its event log records the
# resulting display strings. Validate colors/text and preservation of the icon.
elog = artifact("G5_VisFakeGui", "elog")
node_ids = {}
for line in elog.splitlines():
    match = re.match(r"MC id (\d+) .* pid 1 n ([A-D]) cm 1$", line)
    if match:
        node_ids[match[1]] = match[2]
require(len(node_ids) == 4, "Expected exactly four host display targets")
colors = {
    "IDLE": "gray", "DIFS+BACKOFF": "yellow", "BACKOFF FREEZE": "goldenrod",
    "TRANSMITTING": "dodgerblue", "RECEIVING": "limegreen", "WAIT ACK": "mediumpurple",
    "WAIT CTS": "mediumpurple", "NAV WAIT": "darkorange", "CHANNEL BUSY/DEFER": "orange",
    "COLLISION/RX ERROR": "red", "RETRANSMISSION": "lightcoral",
}
seen = set()
hosts = set()
for line in elog.splitlines():
    if not line.startswith("MDC "):
        continue
    tokens = shlex.split(line)
    if tokens[2] not in node_ids:
        continue
    display = tokens[4].replace("\\=", "=")
    tags = dict(tag.split("=", 1) for tag in display.split(";") if "=" in tag)
    text = tags.get("t", "")
    if " cw=" not in text:
        continue
    label, cw = text.rsplit(" cw=", 1)
    require(cw.isdigit(), f"Invalid CW text: {display}")
    require(tags["i"] == f"device/laptop,{colors[label]},70", f"Invalid icon/color: {display}")
    seen.add(label)
    hosts.add(node_ids[tokens[2]])
require(hosts == set("ABCD"), "Display changes did not cover every host")
require({"IDLE", "DIFS+BACKOFF", "BACKOFF FREEZE", "TRANSMITTING", "RECEIVING", "WAIT ACK", "NAV WAIT"} <= seen,
        f"Fake GUI missed expected visible states: {seen}")
require("[STATE]" in artifact("G5_VisContention", "elog"), "States absent from event log")
print(f"PASS display strings: {len(hosts)} hosts; {', '.join(sorted(seen))}")
print(f"PASS all {len(CONFIGS)} configurations, signal traces, delivery, and passivity")
