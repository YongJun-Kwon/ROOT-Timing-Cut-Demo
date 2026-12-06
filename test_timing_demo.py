import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np
import uproot

from timing_demo import TREE, analyze, generate


class TimingDemoTest(unittest.TestCase):
    def test_exact_cut_and_histograms(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            source = base / "known.root"
            times = np.array([0, -0.5, 1, -1, 2.0])
            with uproot.recreate(source) as root_file:
                tree = root_file.mktree(TREE, {
                    "t_ref_ns": "float64", "t_hit_ns": "float64", "is_signal": "bool",
                })
                tree.extend({
                    "t_ref_ns": np.zeros(5), "t_hit_ns": times,
                    "is_signal": np.array([True, True, True, False, False]),
                })
            out = base / "out"
            result = analyze(source, out, window=1)
            self.assertEqual(result["kept_signal"], 2)
            self.assertEqual(result["kept_background"], 0)
            self.assertAlmostEqual(result["signal_efficiency"], 2 / 3)
            self.assertEqual(result["background_acceptance"], 0)
            with uproot.open(out / "histograms.root") as root_file:
                self.assertEqual(root_file["all_events"].values().sum(), 5)
                self.assertEqual(root_file["selected_events"].values().sum(), 2)
            with (out / "window_scan.csv").open(newline="") as handle:
                rows = list(csv.DictReader(handle))
            for field in ("kept_signal", "kept_background"):
                values = [int(row[field]) for row in rows]
                self.assertEqual(values, sorted(values))

    def test_seed_and_command_line(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            first, second = base / "first.root", base / "second.root"
            script = Path(__file__).with_name("timing_demo.py")
            subprocess.run([sys.executable, str(script), "generate", str(first),
                            "--events", "1000", "--seed", "42"], check=True)
            generate(second, events=1000, seed=42)
            with uproot.open(first) as a, uproot.open(second) as b:
                for branch in ("t_ref_ns", "t_hit_ns", "is_signal"):
                    np.testing.assert_array_equal(a[TREE][branch].array(library="np"),
                                                  b[TREE][branch].array(library="np"))
            out = base / "cli"
            run = subprocess.run([sys.executable, str(script), "analyze", str(first),
                                  str(out)], check=True, capture_output=True, text=True)
            report = json.loads(run.stdout)
            self.assertEqual(report, json.loads((out / "summary.json").read_text()))
            self.assertEqual(report["input_signal"], 500)
            self.assertGreater(report["signal_efficiency"], 0.8)
            self.assertLess(report["background_acceptance"], 0.15)


if __name__ == "__main__":
    unittest.main()
