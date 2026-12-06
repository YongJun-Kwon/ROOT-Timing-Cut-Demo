# ROOT Timing-Cut Demo

A small portfolio demonstration of event timing analysis using a ROOT TTree and ROOT histograms. It illustrates the type of analysis I worked on during earlier particle-physics research. The code and sample were created independently for this demo; this is not the original analysis, experiment software, or a report of experimental performance.

## Method

Each generated event contains a reference time and a hit time in nanoseconds. The toy signal has a Gaussian time difference centered at zero (0.8 ns standard deviation); toy background is uniform from −25 to +25 ns. The analysis computes `Δt = t_hit − t_ref` and applies the symmetric coincidence cut `|Δt| < w`.

The cut uses only the times. Truth labels are used afterward to measure signal efficiency (selected signal / total signal) and background acceptance (selected background / total background). The scan shows the tradeoff: a wider window retains more prompt pairs but admits more accidental pairs. The toy labels and mixture are not available in real detector data and the toy rates are not detector estimates.

## Run

Use Python 3.9 or newer. Uproot reads and writes the native ROOT format, so a CERN ROOT installation is not required.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python timing_demo.py generate out/events.root --events 10000 --seed 17
python timing_demo.py analyze out/events.root out --window 1.5
python -m unittest -v
```

The three outputs are:

- `out/histograms.root`: original, signal, background, and post-cut time-difference histograms (`TH1D`).
- `out/window_scan.csv`: event counts, efficiencies, and acceptances across cut widths.
- `out/summary.json`: totals and fractions for the requested cut.

To inspect a histogram in CERN ROOT, if installed:

```sh
root -l out/histograms.root
```

At the ROOT prompt, run `selected_events->Draw();`. Generated files are not checked into the repository.
