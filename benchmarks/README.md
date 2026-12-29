# Reproducing the bloc and cloc comparison

Run these commands from the bloc project root on macOS. The harness uses Python 3.10+ and macOS `wait4` memory units. The two measured processes need Git snapshots only during preparation. Perl with Digest::MD5 is needed for cloc. The reference run used the pinned Blood 0.0.26 compiler and a release binary.

1. Place Git clones of [Flutter](https://github.com/flutter/flutter) and [FaceFusion](https://github.com/facefusion/facefusion) in a common directory as `flutter` and `facefusion`. The commits in [environment.json](results/environment.json) must be present. Local edits and the currently checked out commits do not affect these two inputs. The script copies regular blobs from Git, keeping the original paths under `.toolchain/bench-inputs`.
2. Use a clean checkout of [cloc](https://github.com/AlDanial/cloc) at `.toolchain/cloc` pinned to `c06fce0ed268ec2a497e7997b5bd33422445cf62`. Preserve its fixture symlinks. The benchmark reads its tests/inputs directory directly.
3. Build the measured version and run the script. Use a new output directory to keep the published observations intact.

```sh
.toolchain/blood build --release -o bloc
python3 benchmarks/run.py --repos .. --output benchmarks/repeat --pairs 8
python3 benchmarks/summarize.py benchmarks/repeat
```

For just the correctness audit, pass `--check-only`. For just the three-line example, run the two commands below.

```sh
./bloc --json benchmarks/string.dart
.toolchain/cloc/cloc --json benchmarks/string.dart
```

Each tool first runs an untimed file-level audit on each input, then one untimed summary immediately before the measured pairs for that input. Each pair contains one process of each tool. Order alternates, starting with bloc. All measured runs request JSON and use default duplicate filtering. Timing starts before process creation and stops when the process exits. Output goes to the null device. No cache flushing, process reuse or trimming of observations.

The [raw observations](results/runs.csv) contain elapsed, user and system milliseconds and peak RSS in bytes. The [summary](results/summary.csv) contains minimum, median and maximum elapsed times and peak RSS, plus ratios computed before rounding. The [audit](results/checks.json) stores totals, exact matches and all differences. Each difference lists bloc first, then cloc. Inputs overlap, so do not add the rows or treat them as independent repository samples.
