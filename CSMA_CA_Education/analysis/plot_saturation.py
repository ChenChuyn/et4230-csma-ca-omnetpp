#!/usr/bin/env python3
"""Export OMNeT++ scalars as CSV-R, aggregate replicates, and plot saturation.

Uses only the standard library; matplotlib is optional. Without it, each figure
is a standalone pgfplots .tex document (compile with pdflatex). Run --help for
dataset/module/load selectors, which also allow later RTS comparison campaigns.
Never estimates per-source reception from offered traffic.
"""

import argparse
import csv
import json
import math
import re
import shlex
import shutil
import statistics
import subprocess
from collections import defaultdict
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[1]
DEFAULT_LOADS = ("low", "medium", "high", "saturated")


def seconds(value):
    match = re.fullmatch(r"\s*([\d.eE+-]+)\s*(s|ms|us|ns)?\s*", value)
    if not match:
        raise ValueError(f"Unsupported time quantity: {value!r}")
    return float(match[1]) * {None: 1, "s": 1, "ms": 1e-3,
                             "us": 1e-6, "ns": 1e-9}[match[2]]


def export_csv(args, destination):
    files = sorted(args.results.glob("*.sca"))
    if not files:
        raise ValueError(f"No .sca files in {args.results}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    command = [args.scavetool, "export", "-F", "CSV-R", "-o",
               destination.as_posix(), *(p.resolve().as_posix() for p in files)]
    if shutil.which(args.scavetool):
        subprocess.run(command, check=True)
    elif args.opp_wrapper.is_file():
        bash = shutil.which("bash")
        if not bash:
            raise ValueError("Cannot find bash for tools/opp.sh; use --csv or --scavetool")
        subprocess.run([bash, args.opp_wrapper.as_posix(),
                        args.results.resolve().as_posix(), shlex.join(command)], check=True)
    else:
        raise ValueError("Cannot find opp_scavetool; supply --scavetool or --csv")
    if not destination.is_file() or destination.stat().st_size == 0:
        raise ValueError("opp_scavetool did not produce CSV-R output")


def read_runs(path):
    runs = defaultdict(lambda: {"attrs": {}, "config": {}, "scalars": {}, "stats": {}})
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not {"run", "type", "module", "name"}.issubset(reader.fieldnames or []):
            raise ValueError("Expected opp_scavetool CSV-R (not CSV-S)")
        for row in reader:
            run = runs[row["run"]]
            kind = row["type"]
            if kind in ("runattr", "itervar"):
                run["attrs"][row["attrname"]] = row["attrvalue"].strip('"')
            elif kind == "config":
                run["config"][row["attrname"]] = row["attrvalue"]
            elif kind == "scalar":
                key = (row["module"], row["name"])
                if key in run["scalars"]:
                    raise ValueError(f"Duplicate scalar in {row['run']}: {key}")
                run["scalars"][key] = float(row["value"])
            elif kind in ("statistic", "histogram"):
                run["stats"][(row["module"], row["name"])] = row
    return runs


def calculate(runs, args):
    output = []
    nodes = args.sender_nodes.split(",")
    for run_id, run in runs.items():
        attrs, config, scalars = run["attrs"], run["config"], run["scalars"]
        if args.config and attrs.get("configname") != args.config:
            continue
        senders = int(attrs[args.senders_var])
        load = attrs[args.load_var]
        if senders < 1 or senders > len(nodes):
            raise ValueError(f"{run_id}: senders outside --sender-nodes")
        duration = seconds(config["sim-time-limit"]) - seconds(config.get("warmup-period", "0s"))
        if duration <= 0:
            raise ValueError(f"{run_id}: nonpositive measurement interval")

        def get(module, name):
            try:
                return scalars[(module, name)]
            except KeyError as error:
                raise ValueError(f"{run_id}: missing required scalar {module}.{name}") from error

        receiver = args.receiver
        sink = f"{receiver}.app[0]"
        mac = f"{receiver}.wlan[0].mac"
        received = get(sink, "packetReceived:count")
        received_bytes = get(sink, "packetReceived:sum(packetBytes)")
        phy_failed = get(mac, "packetDropIncorrectlyReceived:count")
        phy_delivered = get(mac, "packetReceivedFromLower:count")
        if phy_failed > phy_delivered:
            raise ValueError(f"{run_id}: invalid failed reception counter")
        delay_stat = run["stats"].get((sink, "endToEndDelay:stats"))
        if delay_stat is None:
            raise ValueError(f"{run_id}: missing endToEndDelay:stats")
        if float(delay_stat["count"]) != received:
            raise ValueError(f"{run_id}: delay sample count differs from UDP receives")
        result = dict(run=run_id, senders=senders, load=load,
                      repetition=int(attrs["repetition"]), seed=int(attrs["seedset"]),
                      duration_s=duration, received_packets=received,
                      throughput_bps=received_bytes * 8 / duration,
                      delay_s=float(delay_stat["mean"]),
                      b_incorrect_frames=phy_failed, b_phy_frames=phy_delivered,
                      collision_proxy_rate=phy_failed / phy_delivered if phy_delivered else math.nan,
                      collision_proxy_per_s=phy_failed / duration)
        sent = retry = queue_drops = retry_drops = source_bytes = source_packets = 0
        flows = []
        network = receiver.rsplit(".", 1)[0]
        for index, node in enumerate(nodes):
            active = index < senders
            app = f"{network}.{node}.app[1]"
            dcf = f"{network}.{node}.wlan[0].mac.dcf"
            tx = get(app, "packetSent:count") if active else 0
            tx_bytes = get(app, "packetSent:sum(packetBytes)") if active else 0
            # A source with zero deliveries has no demux scalar; sum checks below
            # ensure missing/unconfigured demultiplexing cannot silently pass.
            label = f"{args.source_prefix}{node}:packetReceived:"
            rx = scalars.get((sink, label + "count(demuxApp)"), 0)
            rx_bytes = scalars.get((sink, label + "sum(packetBytes(demuxApp))"), 0)
            if not active and (rx or tx or (app, "packetSent:count") in scalars):
                raise ValueError(f"{run_id}: inactive sender {node} has traffic/app")
            if active and tx_bytes != tx * args.packet_bytes:
                raise ValueError(f"{run_id}: unexpected UDP payload size from {node}")
            if rx_bytes != rx * args.packet_bytes:
                raise ValueError(f"{run_id}: inconsistent received payload for {node}")
            rate = rx_bytes * 8 / duration
            result.update({f"sent_{node}": tx, f"received_{node}": rx,
                           f"throughput_{node}_bps": rate,
                           f"offered_{node}_bps": tx_bytes * 8 / duration})
            source_bytes += rx_bytes
            source_packets += rx
            if active:
                flows.append(rate)
                sent += tx
                retry += get(dcf, "packetSentToPeerWithRetry:count")
                queue_drops += get(dcf, "packetDropQueueOverflow:count")
                retry_drops += get(dcf, "packetDropRetryLimitReached:count")
        if source_bytes != received_bytes or source_packets != received:
            raise ValueError(f"{run_id}: per-source received totals do not match B UdpSink")
        result.update(sent_packets=sent, pdr=received / sent if sent else math.nan,
                      retries=retry, queue_overflow_drops=queue_drops,
                      retry_limit_drops=retry_drops,
                      jain_fairness=sum(flows)**2 / (senders * sum(v*v for v in flows))
                      if any(flows) else math.nan)
        output.append(result)
    if not output:
        raise ValueError("No matching runs")
    return sorted(output, key=lambda r: (r["senders"], args.load_order.index(r["load"]), r["repetition"]))


def summarize(runs, args):
    groups = defaultdict(list)
    for run in runs:
        groups[(run["senders"], run["load"])].append(run)
    metrics = [key for key in runs[0] if key not in
               ("run", "senders", "load", "repetition", "seed", "duration_s")]
    summary = []
    for (senders, load), values in groups.items():
        reps = [v["repetition"] for v in values]
        if len(set(reps)) != len(reps):
            raise ValueError(f"Duplicate repetitions for {senders}, {load}")
        row = dict(senders=senders, load=load, repetitions=len(values),
                   offered_mbps_per_sender=args.offered_mbps[args.load_order.index(load)])
        for metric in metrics:
            data = [v[metric] for v in values]
            row[metric + "_mean"] = statistics.mean(data)
            row[metric + "_sd"] = statistics.stdev(data) if len(data) > 1 else 0.0
        summary.append(row)
    return summary


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def validate(runs, summary, args):
    checks = []

    def check(name, passed, detail):
        checks.append(dict(check=name, passed=bool(passed), detail=detail))

    observed = {(s["senders"], s["load"]) for s in summary}
    check("complete_matrix", observed == {(n, load) for n in args.expected_senders for load in args.load_order},
          f"{len(runs)} runs, {len(summary)} sender/load cells")
    check("repetitions_and_seeds", all(
        {r["repetition"] for r in runs if r["senders"] == s["senders"] and r["load"] == s["load"]}
        == set(range(args.expected_repetitions)) for s in summary)
        and all(r["seed"] == r["repetition"] for r in runs),
        f"Expected repetitions/seeds 0..{args.expected_repetitions - 1}")
    check("finite_metrics", all(math.isfinite(value) for r in runs for value in r.values()
                                if isinstance(value, (int, float))), "No NaN/inf metrics")
    low = [r for r in runs if r["load"] == args.load_order[0]]
    check("low_load_pdr", all(0.97 <= r["pdr"] <= 1.03 for r in low),
          f"Per-run range {min(r['pdr'] for r in low):.6f}..{max(r['pdr'] for r in low):.6f}; boundary packets are not clipped")
    saturated = sorted((s for s in summary if s["load"] == args.saturated_label), key=lambda s: s["senders"])
    rates = [s["throughput_bps_mean"] for s in saturated]
    errors = [s["collision_proxy_rate_mean"] for s in saturated]
    check("saturated_below_phy_rate", all(0 < v < 2e6 for v in rates), f"Throughput bit/s: {rates}")
    check("saturated_plateau", max(rates) / min(rates) <= 1.10,
          "Plateau tolerance 10% (DCF sharing can reduce idle slots); rates=" + str(rates))
    check("collision_proxy_increases", all(b > a for a, b in zip(errors, errors[1:])),
          "B incorrectly-received / PHY-delivered frames: " + str(errors))
    check("fairness_bounds", all(1 / r["senders"] - 1e-12 <= r["jain_fairness"] <= 1 + 1e-12 for r in runs),
          "Jain computed from B's actual per-source received byte rates")
    return checks


def tex_escape(text):
    return text.replace("_", r"\_").replace("%", r"\%")


def plot_figure(path, title, xlabel, ylabel, series, pyplot, logx=False):
    """series = [(label, [(x, mean, sample_sd), ...]), ...]."""
    lines = [r"\documentclass[border=5pt]{standalone}", r"\usepackage{pgfplots}",
             r"\pgfplotsset{compat=1.18}", r"\begin{document}", r"\begin{tikzpicture}",
             r"\begin{axis}[width=13cm,height=8cm,grid=major,",
             f"title={{{tex_escape(title)}}},xlabel={{{tex_escape(xlabel)}}},ylabel={{{tex_escape(ylabel)}}},",
             r"legend pos=outer north east,",
             r"xmode=log," if logx else r"xtick=data,",
             r"error bars/y dir=both,error bars/y explicit]"]
    for label, points in series:
        coordinates = " ".join(f"({x:.10g},{y:.10g}) +- (0,{sd:.10g})" for x, y, sd in points)
        lines.extend([r"\addplot+[mark=*,error bars/.cd,y dir=both,y explicit] coordinates {" + coordinates + "};",
                      r"\addlegendentry{" + tex_escape(label) + "}"])
    lines.extend([r"\end{axis}", r"\end{tikzpicture}", r"\end{document}"])
    path.with_suffix(".tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    if pyplot is not None:
        fig, ax = pyplot.subplots(figsize=(8, 5))
        for label, points in series:
            x, y, sd = zip(*points)
            ax.errorbar(x, y, yerr=sd, marker="o", capsize=3, label=label)
        if logx:
            ax.set_xscale("log")
        else:
            ax.set_xticks(sorted({p[0] for _, points in series for p in points}))
        ax.set(title=title, xlabel=xlabel, ylabel=ylabel)
        ax.grid(True, alpha=0.3)
        ax.legend()
        fig.tight_layout()
        fig.savefig(path.with_suffix(".png"), dpi=180)
        pyplot.close(fig)


def make_plots(summary, args):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as pyplot
    except ImportError:
        pyplot = None
        print("matplotlib unavailable: wrote CSV and standalone pgfplots .tex figures")
    saturated = [s for s in summary if s["load"] == args.saturated_label]
    nodes = args.sender_nodes.split(",")

    def point(row, metric, x, scale=1):
        return x, row[metric + "_mean"] * scale, row[metric + "_sd"] * scale

    path = args.output_dir
    plot_figure(path / "saturation_01_throughput_senders", "Saturated throughput (mean +/- sample SD)",
                "Active senders", "UDP payload throughput (Mbit/s)",
                [("Total at B", [point(s, "throughput_bps", s["senders"], 1e-6) for s in saturated])]
                + [(f"{n} received at B", [point(s, f"throughput_{n}_bps", s["senders"], 1e-6)
                                           for s in saturated if nodes.index(n) < s["senders"]]) for n in nodes], pyplot)
    plot_figure(path / "saturation_02_collision_senders", "Saturated reception error proxy (mean +/- sample SD)",
                "Active senders", "Incorrect frames / PHY-delivered frames at B (%)",
                [("Reception error proxy", [point(s, "collision_proxy_rate", s["senders"], 100) for s in saturated])], pyplot)
    for number, metric, title, ylabel, scale in [
        (3, "throughput_bps", "Throughput vs offered load", "UDP payload throughput (Mbit/s)", 1e-6),
        (4, "delay_s", "End-to-end delay vs offered load", "Mean delivered-packet delay (ms)", 1e3),
        (5, "pdr", "PDR vs offered load", "Received / generated UDP packets (%)", 100),
    ]:
        series = [(f"{n} sender(s)", [point(s, metric, s["offered_mbps_per_sender"], scale)
                                      for s in summary if s["senders"] == n])
                  for n in sorted({s["senders"] for s in summary})]
        plot_figure(path / f"saturation_{number:02d}_{metric}_load", title + " (mean +/- sample SD)",
                    "Offered load per sender (Mbit/s, logarithmic)", ylabel, series, pyplot, logx=True)


def write_table(summary, path, nodes):
    lines = ["Mean of independent repetitions; throughput is received UDP payload at B.", "",
             "| N | Load | Total Mbit/s | " + " | ".join(f"{n} Mbit/s" for n in nodes) +
             " | PDR % | Delay ms | Retries | B bad frames | B bad % | Jain |",
             "|" + "---|" * (9 + len(nodes))]
    for s in summary:
        values = [str(s["senders"]), s["load"], f"{s['throughput_bps_mean'] / 1e6:.4f}"]
        values += [f"{s[f'throughput_{n}_bps_mean'] / 1e6:.4f}" for n in nodes]
        values += [f"{s['pdr_mean'] * 100:.3f}", f"{s['delay_s_mean'] * 1e3:.3f}",
                   f"{s['retries_mean']:.1f}", f"{s['b_incorrect_frames_mean']:.1f}",
                   f"{s['collision_proxy_rate_mean'] * 100:.3f}", f"{s['jain_fairness_mean']:.4f}"]
        lines.append("| " + " | ".join(values) + " |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=PROJECT / "results/Scenario12_Saturation")
    parser.add_argument("--csv", type=Path, help="Read an existing CSV-R export instead of exporting scalars")
    parser.add_argument("--export-csv", type=Path, default=PROJECT / "results/g4_saturation_export.csv")
    parser.add_argument("--output-dir", type=Path, default=PROJECT / "results/plots")
    parser.add_argument("--data-dir", type=Path, default=PROJECT / "results")
    parser.add_argument("--prefix", default="g4_saturation", help="Names for tables, validation and metrics CSV")
    parser.add_argument("--config", default="Scenario12_Saturation")
    parser.add_argument("--receiver", default="CSMA4Nodes.B")
    parser.add_argument("--sender-nodes", default="A,C,D", help="Ordered sender activation list")
    parser.add_argument("--source-prefix", default="Source", help="packetName before the source node letter")
    parser.add_argument("--senders-var", default="senders")
    parser.add_argument("--load-var", default="load")
    parser.add_argument("--load-order", nargs="+", default=list(DEFAULT_LOADS))
    parser.add_argument("--offered-mbps", nargs="+", type=float, default=[0.1, 0.4, 0.8, 8.0])
    parser.add_argument("--saturated-label", default="saturated")
    parser.add_argument("--packet-bytes", type=int, default=500)
    parser.add_argument("--expected-repetitions", type=int, default=3)
    parser.add_argument("--expected-senders", nargs="+", type=int, default=[1, 2, 3])
    parser.add_argument("--scavetool", default="opp_scavetool")
    parser.add_argument("--opp-wrapper", type=Path, default=PROJECT.parent / "tools/opp.sh")
    args = parser.parse_args()
    if len(args.load_order) != len(args.offered_mbps):
        parser.error("--load-order and --offered-mbps must have the same length")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    args.data_dir.mkdir(parents=True, exist_ok=True)
    if args.csv is None:
        export_csv(args, args.export_csv.resolve())
    runs = calculate(read_runs(args.csv or args.export_csv), args)
    summary = summarize(runs, args)
    write_csv(args.data_dir / f"{args.prefix}_runs.csv", runs)
    write_csv(args.data_dir / f"{args.prefix}_summary.csv", summary)
    write_table(summary, args.data_dir / f"{args.prefix}_table.md", args.sender_nodes.split(","))
    checks = validate(runs, summary, args)
    (args.data_dir / f"{args.prefix}_validation.json").write_text(
        json.dumps(checks, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    make_plots(summary, args)
    for check in checks:
        print(f"{'PASS' if check['passed'] else 'FAIL'} {check['check']}: {check['detail']}")
    print(f"Analyzed {len(runs)} runs; {len(summary)} cells. CSV: {args.data_dir}; plots: {args.output_dir}")
    return 0 if all(check["passed"] for check in checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
