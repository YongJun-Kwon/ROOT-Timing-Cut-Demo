"""Generate and analyze a synthetic two-channel timing sample in ROOT format."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
import uproot

TREE = "Events"
EDGES = np.linspace(-30, 30, 121)
WINDOWS = (0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 5.0)


def generate(output, events=10_000, seed=17):
    """Write one paired time measurement per event, with toy-only truth labels."""
    if events < 2:
        raise ValueError("Use at least two events.")
    rng = np.random.default_rng(seed)
    signal = np.arange(events) < events // 2
    rng.shuffle(signal)
    reference = rng.uniform(0.0, 1000.0, events)
    delta = rng.uniform(-25.0, 25.0, events)
    delta[signal] = rng.normal(0.0, 0.8, np.count_nonzero(signal))
    output.parent.mkdir(parents=True, exist_ok=True)
    with uproot.recreate(output) as root_file:
        tree = root_file.mktree(TREE, {
            "t_ref_ns": "float64", "t_hit_ns": "float64", "is_signal": "bool",
        })
        tree.extend({
            "t_ref_ns": reference, "t_hit_ns": reference + delta, "is_signal": signal,
        })


def analyze(source, output, window=1.5):
    """Compare spectra and report truth-labeled acceptance for a fixed cut."""
    if not np.isfinite(window) or window <= 0:
        raise ValueError("The timing window must be finite and positive.")
    with uproot.open(source) as root_file:
        tree = root_file[TREE]
        delta = tree["t_hit_ns"].array(library="np") - tree["t_ref_ns"].array(library="np")
        signal = tree["is_signal"].array(library="np")
    if not np.isfinite(delta).all():
        raise ValueError("The input contains non-finite times.")
    n_signal, n_background = int(signal.sum()), int((~signal).sum())
    if min(n_signal, n_background) == 0:
        raise ValueError("Both toy truth categories must be present.")

    def summarize(width):
        mask = np.abs(delta) < width
        kept_signal = int(np.count_nonzero(mask & signal))
        kept_background = int(np.count_nonzero(mask & ~signal))
        return {
            "window_ns": width,
            "kept_signal": kept_signal,
            "kept_background": kept_background,
            "signal_efficiency": kept_signal / n_signal,
            "background_acceptance": kept_background / n_background,
        }

    selected = np.abs(delta) < window
    output.mkdir(parents=True, exist_ok=True)
    bins = {"all_events": delta, "signal": delta[signal],
            "background": delta[~signal], "selected_events": delta[selected]}
    with uproot.recreate(output / "histograms.root") as root_file:
        for name, values in bins.items():
            root_file[name] = np.histogram(values, bins=EDGES)
    rows = [summarize(width) for width in sorted(set(WINDOWS + (window,)))]
    with (output / "window_scan.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    result = {
        "input_signal": n_signal, "input_background": n_background,
        "cut": "abs(t_hit_ns - t_ref_ns) < window_ns",
        **summarize(window),
    }
    (output / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    gen = modes.add_parser("generate", help="write a newly simulated ROOT TTree")
    gen.add_argument("output", type=Path)
    gen.add_argument("--events", type=int, default=10_000)
    gen.add_argument("--seed", type=int, default=17)
    ana = modes.add_parser("analyze", help="histogram times and scan timing cuts")
    ana.add_argument("input", type=Path)
    ana.add_argument("output_dir", type=Path)
    ana.add_argument("--window", type=float, default=1.5)
    args = parser.parse_args()
    try:
        if args.mode == "generate":
            generate(args.output, args.events, args.seed)
        else:
            print(json.dumps(analyze(args.input, args.output_dir, args.window), indent=2))
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
