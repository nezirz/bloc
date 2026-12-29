# bloc 0.2.0 — Blood Lines of Code

[Read the Flutter benchmark](benchmarks/bloc-vs-cloc.md) · [Reproduce the comparison](benchmarks/README.md) · [Raw data](benchmarks/results/runs.csv)

bloc counts files, blank lines, comments, and lines of code by programming language. The executable is written in Blood and runs without Perl, Python, or cloc. Git features require a local Git installation.

## Quick start

```sh
bloc .
bloc src tests --by-file
bloc --json --by-file-by-lang --out=report.json .
bloc --include-ext=py,js,ts --exclude-dir=vendor,dist .
bloc --match-f='\.test\.ts$' src
bloc --ignore-regex='Python|^import ' .
bloc --vcs=git .
bloc --git HEAD
bloc --git --diff HEAD~1 HEAD
bloc --diff old/ new/
bloc sources.tar.gz
printf '# comment\nprint(1)\n' | bloc --stdin-name=example.py -
bloc --show-lang
bloc --show-ext=ts
bloc --explain=Python
bloc --help
```

## How bloc counts lines

Each physical line belongs to exactly one category. A line containing both code and a comment counts as code. Blank lines inside block comments count as blank. bloc handles LF, CRLF, and CR line endings, a UTF-8 BOM, and a final line without a trailing newline.

### File selection

- **Language detection.** The catalog covers 418 languages and formats and 1,022 extensions. bloc checks filenames, compound extensions, file contents, and shebangs. Extensions are case-sensitive by default. Use `--ignore-case-ext` to lowercase extensions or `--force-lang=Python,custom` to treat files ending in `.custom` as Python.
- **Duplicates.** By default, bloc skips empty files, unknown formats, binary files containing a NUL byte, and files with identical content. It uses BLAKE3 to detect duplicates. When scanning a single directory, it keeps the lexicographically last recognized path for each group of identical files. Use `--skip-uniqueness` to count every copy. When comparing tools, use the same duplicate policy for both.
- **Directories.** Directory scans skip `.git`, `.hg`, `.svn`, `.blood`, `.toolchain`, and `.browser-profile`. Use `--include-deps` to include `node_modules`, `target`, `.venv`, and `__pycache__`. Ordinary directory scans ignore `.gitignore` rules. Use `--vcs=git` to count files tracked by Git.
- **Symlinks and file size.** bloc follows symlinks to files. Use `--follow-links` to follow symlinks to subdirectories. Directory scans limit each file to 100 MiB by default. Pass a whole number of MiB to `--max-file-size` to change the limit.
- **Archives.** Pass ZIP, TAR, TAR.GZ, or TGZ files directly as arguments. bloc reads archives in memory without extracting files to disk. Both the archive and its uncompressed contents must fit within 256 MiB each. Blood libraries may impose additional limits. bloc skips nested archives.

### Comments and filters

Python docstrings count as comments by default. Use `--docstring-as-code` to count them as code.

The counting rules follow cloc’s filters and can differ from a language’s syntax. For example, `/*` inside a string can start a multiline comment. Use `--strip-str-comments` to protect strings in languages such as C, Go, and Groovy. Behavior varies by language. The Python filter still treats lines containing `/*` or `*/` as comments, even in glob patterns.

The options `--include-content`, `--exclude-content`, `--match-f`, `--not-match-f`, `--match-d`, `--not-match-d`, and `--ignore-regex` use the subset of PCRE supported by Blood’s regex library. To ignore matching lines, repeat `--ignore-regex='Language1,Language2|pattern'` as needed or use `*` for all languages.

## Reports

bloc supports plain text, JSON, XML, YAML, CSV, Markdown, and SQL for SQLite.

- Use `--by-file`, `--by-file-by-lang`, or `--total` to choose how to group results.
- Use `--percent` or `--by-percent=cmb` for percentages.
- Use `--3` to estimate equivalent lines of code in a third-generation language. The conversion factor defaults to 1 when the source provides no value.

The default output already matches the behavior of `--quiet`, `--hide-rate`, and `--sum-one`. Reports omit processing rates.

```sh
bloc --csv --csv-delimiter=';' --out=counts.csv src
bloc --sql=counts.sql --sql-project=demo src
bloc --counted=counted.txt --ignored=ignored.txt src
bloc --strip-comments=code --strip-code=comments --original-dir src/main.c
```

Reports overwrite the specified output file. When extracting code or comments, bloc creates **new files** with the requested suffix and refuses to overwrite existing files. Lines containing both code and comments remain intact in the code output. Extraction works with local files and directories.

### Comparing revisions and directories

`--diff` matches files by relative path and uses the Myers diff algorithm to compare code and comments separately. It supports text and JSON output, `--by-file`, `--ignore-case`, and `--ignore-whitespace`. Both sets of lines stay in memory. Results can differ from cloc in how the tools handle renames, blank line placement, and the classification of changes. bloc reads Git revisions without checking them out.

### Exit codes

| Code | Meaning |
| ---: | --- |
| 0 | Success |
| 1 | Read or write error |
| 2 | Invalid arguments or path list |

## Building and testing

Tested with [Blood 0.0.26](https://github.com/anomalyco/blood/releases/tag/v0.0.26). The `package.lock` file pins the regex, zip, and tar dependencies. Run the following commands from the project root with the Blood compiler in `.toolchain` or on your `PATH`.

```sh
export PATH="$PWD/.toolchain:$PATH"
blood pkg fetch
blood check
blood lint
blood test --release
blood build --release -o bloc
python3 tools/test_cli.py ./bloc
```

## Compatibility with cloc 2.13

The comparison uses the [cloc 2.13 test inputs](https://github.com/AlDanial/cloc/tree/c06fce0ed268ec2a497e7997b5bd33422445cf62/tests/inputs). It checks the set of file paths, each file’s language and counts of blank lines, comments, and code, and the overall totals. The [recorded results](compatibility.txt) come from a local run on macOS.

| Counting mode | Exact file matches |
| --- | ---: |
| Default deduplication | 454/454 |
| All copies with `--skip-uniqueness` | 532/532 |
| All copies with `--strip-str-comments` | 532/532 |
| All copies with `--docstring-as-code` | 532/532 |
| All copies with `--only-count-files` | 532/532 |

```sh
python3 tools/compare.py .toolchain/cloc ./bloc --strict --matrix
```

The first argument is the path to a local clone of cloc at commit `c06fce0ed268ec2a497e7997b5bd33422445cf62`. The script requires Perl to run cloc. Without `--matrix`, it runs only the all-copies comparison with `--skip-uniqueness`. With `--strict`, it exits with an error if paths, per-file counts, or totals differ.

These results cover the five configurations above. Matching counts do not guarantee identical classification of every line across all languages and inputs. Output headers and supported options differ. bloc supports a subset of cloc’s archive formats and does not yet support custom language definitions, parallel processing, or combining existing reports.

## Language catalog

[tools/catalog.py](tools/catalog.py) generates `catalog.blood` from the output of `cloc --write-lang-def-incl-dup` and additional rules. To regenerate the catalog, run `python3 tools/catalog.py .toolchain/cloc/cloc`.

Source data from [cloc](https://github.com/AlDanial/cloc) © 2006–2026 Al Danial, licensed under GPL-2.0-or-later. See [COPYING](COPYING) for the license.
