"""Compare cloc and bloc per file and in aggregate. No timing measurements."""
import argparse
import json
import pathlib
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("root", type=pathlib.Path, help="cloc repository")
parser.add_argument("bloc", type=pathlib.Path)
parser.add_argument("--strict", action="store_true", help="exit nonzero on differences")
parser.add_argument("--matrix", action="store_true", help="also exercise duplicate and comment options")
args = parser.parse_args()
inputs = (args.root / "tests/inputs").resolve()


def run(exe, flags):
    cmd = [str(exe.resolve()), "--json", "--by-file", *flags, str(inputs)]
    data = json.loads(subprocess.check_output(cmd))
    totals = data.pop("SUM")
    data.pop("header")
    if not data or totals["nFiles"] != len(data):
        raise ValueError(f"{exe}: empty or inconsistent reference run")
    return data, totals


def compare(flags):
    print(" ".join(flags) or "Default deduplication")
    expected, totals = run(args.root / "cloc", flags)
    actual, received = run(args.bloc, flags)
    print("cloc", totals)
    print("bloc", received)
    different = {k for k in expected if expected[k] != actual.get(k)}
    extra = actual.keys() - expected.keys()
    print("Exact", len(expected)-len(different), "/", len(expected), "extra", len(extra))
    for k in sorted(different | extra):
        print(pathlib.Path(k).relative_to(inputs), expected.get(k), "=>", actual.get(k))
    return not different and not extra and totals == received


cases = [["--skip-uniqueness"]]
if args.matrix:
    cases.append([])
    for flag in ("--strip-str-comments", "--docstring-as-code", "--only-count-files"):
        cases.append(["--skip-uniqueness", flag])
results = [compare(case) for case in cases]
if args.strict and not all(results):
    raise SystemExit(1)
