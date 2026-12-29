# I built a line counter in Blood. Then I ran it on Flutter.

I expected to spend this benchmark thinking about milliseconds. Instead, I ended up staring at three lines of Dart. When a test writes a comment into a string, which column should that line go in?

I built **bloc** (Blood Lines of Code) as a Blood implementation of the idea behind **cloc**. Both tools split a source tree into code, comments and blank lines. Before I timed anything, I wanted to see both tools agree on the files they counted.

On Flutter’s framework library, they did. Both found **316,069 lines of code** across 681 files. On my M2 Max, bloc returned the result in **188 ms**. cloc took **1,131 ms**. That’s a 6.0× speedup for the same file-by-file result.

Then I widened the search to every tracked Dart source file in Flutter.

## Five scans, two questions

For each input, I checked the language and all three line counts for every reported path. I then timed the summary command a developer might run in a terminal. Each time below is the median of eight fresh processes, including startup.

| Input | Files counted | Physical lines | bloc | cloc | Speedup |
| --- | ---: | ---: | ---: | ---: | ---: |
| Flutter animation module | 8 | 5,218 | 6.19 ms | 93.13 ms | 15.05× |
| FaceFusion Python | 202 | 20,426 | 19.42 ms | 217.93 ms | 11.22× |
| cloc test inputs | 454 | 35,669 | 27.73 ms | 244.54 ms | 8.82× |
| Flutter framework library | 681 | 547,471 | 188.25 ms | 1,130.93 ms | 6.01× |
| Flutter Dart tree | 6,121 | 2,360,005 | 888.36 ms | 6,430.34 ms | 7.24× |

**The first four rows matched file for file.** In the last row, the tools found the same paths and agreed on 6,035 of 6,121 files. The 7.24× figure measures how quickly they completed that scan with their default counting rules.

The biggest ratio came from eight files. Starting a new process is a larger share of a small job, and the stopwatch included that cost. I’d use the 6.01× framework result as the headline. It covers more than half a million lines, and the two tools agreed on every file.

## The 992 lines that changed columns

Across Flutter’s Dart tree, both tools found exactly 2,360,005 physical lines. Their breakdowns tell different stories.

| Category | bloc | cloc | Difference |
| --- | ---: | ---: | ---: |
| Blank | 254,596 | 254,596 | 0 |
| Comment | 311,474 | 312,466 | −992 |
| Code | 1,793,935 | 1,792,943 | +992 |

All 86 disagreements went in the same direction. bloc counted more code. The largest gap was 88 lines in [a Flutter test that generates source files](https://github.com/flutter/flutter/blob/3b62efc2a3da49882f43c372e0bc53daef7295a6/dev/tools/gen_defaults/test/gen_defaults_test.dart#L38-L42). I reduced the behavior to three lines and ran both tools on them.

```dart
const template = '''
// This is part of the string.
''';
```

bloc reported three lines of code. cloc reported two lines of code and one comment. The middle line is part of the string in the Dart program. If the program writes that string to a source file, the same line becomes a comment in the generated file.

I found triple quotes in 83 of the 86 files. That makes multiline strings a useful place to investigate. The three-line example demonstrates one cause, and I haven’t traced every difference to it.

This also explains why the original compatibility milestone needs context. Before this benchmark, bloc matched all 532 files in [cloc’s test corpus](https://github.com/AlDanial/cloc/tree/c06fce0ed268ec2a497e7997b5bd33422445cf62/tests/inputs) with duplicates included. With default duplicate filtering, both tools retained 454 files and agreed on all of them. Flutter exposed behavior that the smaller corpus missed.

## How much memory did the scans use?

I recorded the peak resident set size of each child process, then took the median of those peaks. On the full Dart scan, bloc used **10.73 MiB** and cloc used **80.74 MiB**, a reduction of 86.7%.

| Input | bloc peak RSS | cloc peak RSS |
| --- | ---: | ---: |
| Flutter animation module | 3.42 MiB | 27.41 MiB |
| FaceFusion Python | 3.73 MiB | 26.95 MiB |
| cloc test inputs | 4.17 MiB | 31.08 MiB |
| Flutter framework library | 6.07 MiB | 48.72 MiB |
| Flutter Dart tree | 10.73 MiB | 80.74 MiB |

The full Dart runs were consistent. Every bloc run finished between 883 and 915 ms. Every cloc run finished between 6.385 and 6.480 seconds. The median gap was about **5.54 seconds per scan** on this machine.

## How I ran it

I used bloc 0.2.0, built in release mode with Blood 0.0.26, and cloc 2.13 running on Perl 5.34.1. The machine was an Apple M2 Max with 12 CPU cores and 32 GiB of memory, running macOS 27.2.1.

The [Flutter snapshot](https://github.com/flutter/flutter/tree/3b62efc2a3da49882f43c372e0bc53daef7295a6) contained 6,153 tracked regular files ending in `.dart`. I measured the animation directory, its parent framework library under `packages/flutter/lib`, and the complete Dart tree. Those inputs overlap. The [FaceFusion snapshot](https://github.com/facefusion/facefusion/tree/5b7d145aa7659a5997f304dc059bce5005270c1d) contained 221 tracked Python files. I copied the Git blobs directly, so uncommitted edits and build products stayed out. The table shows the files each tool counted after its normal filtering.

```sh
./bloc --json "$input"
.toolchain/cloc/cloc --json "$input"
```

I ran a separate untimed `--by-file` audit, then warmed each tool once per input and verified the summary totals. The timed runs alternated which tool went first. I used Python’s monotonic clock around process creation and exit, sent JSON output to the null device and collected peak RSS with `os.wait4`. I kept all 80 observations. Speedup is the median cloc time divided by the median bloc time.

These are warm-cache measurements on one Mac. They tell me what to expect when I rerun a count while working. They don’t establish cold-disk performance or isolate the contribution of the programming language, runtime or scanner.

## What I’d change next

I’d add the Dart example to the regression suite and make the choice explicit. For measuring the program I’m editing, I want the text inside a string counted as code. For a team comparing years of cloc reports, I’d want a compatibility option that preserves the old convention. A change in counting rules can look like a change in the codebase.

## Source and data

[Entry point](https://github.com/nezirz/bloc/blob/4bdea7e048da0eded919e8cc3346ae4d66e48155/main.blood) · [Scanner](https://github.com/nezirz/bloc/blob/4bdea7e048da0eded919e8cc3346ae4d66e48155/scan.blood) · [Tests](https://github.com/nezirz/bloc/blob/4bdea7e048da0eded919e8cc3346ae4d66e48155/tests.blood) · [Compatibility](https://github.com/nezirz/bloc/blob/4bdea7e048da0eded919e8cc3346ae4d66e48155/compatibility.txt) · [Dart example](https://github.com/nezirz/bloc/blob/4bdea7e048da0eded919e8cc3346ae4d66e48155/benchmarks/string.dart) · [Reproduction guide](https://github.com/nezirz/bloc/blob/4bdea7e048da0eded919e8cc3346ae4d66e48155/benchmarks/README.md) · [Benchmark script](https://github.com/nezirz/bloc/blob/4bdea7e048da0eded919e8cc3346ae4d66e48155/benchmarks/run.py) · [Analysis script](https://github.com/nezirz/bloc/blob/4bdea7e048da0eded919e8cc3346ae4d66e48155/benchmarks/summarize.py) · [Raw runs](https://github.com/nezirz/bloc/blob/4bdea7e048da0eded919e8cc3346ae4d66e48155/benchmarks/results/runs.csv) · [Summary](https://github.com/nezirz/bloc/blob/4bdea7e048da0eded919e8cc3346ae4d66e48155/benchmarks/results/summary.csv) · [File differences](https://github.com/nezirz/bloc/blob/4bdea7e048da0eded919e8cc3346ae4d66e48155/benchmarks/results/checks.json) · [Environment](https://github.com/nezirz/bloc/blob/4bdea7e048da0eded919e8cc3346ae4d66e48155/benchmarks/results/environment.json)
