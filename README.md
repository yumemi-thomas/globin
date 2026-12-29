# Globin

*Fold source into structure.*

Globin is a native JavaScript, TypeScript, JSX and TSX parser written in [Blood](https://github.com/anomalyco/blood). It builds a flat syntax tree with UTF-8 byte ranges, preserves comments and reports errors alongside the parts of the file it could parse.

- **CLI** that prints diagnostics or the full tree as JSON.
- **Native API** for Blood and a static library for C and C++.
- **Edit sessions** that reuse unaffected parts of the tree when a file changes.
- **Performance** measured against Oxc and Yuku on an M4 Pro. See [benchmarks](#benchmarks).

**Build from source.** Globin has no packaged releases yet. The build targets Apple M4 on macOS and may not run on older Apple silicon. There are no JavaScript bindings or ESTree output. Globin parses one file at a time and does not resolve imports or check types.

## Quick start

You need an Apple M4 Mac, Xcode Command Line Tools and Python 3.13, available as `python3.13`. The first build downloads Blood 0.0.25 (about 136 MB) and verifies its SHA-256 checksum. The compiler and build products stay under `.work/`.

```sh
git clone https://github.com/yumemi-thomas/globin.git
cd globin
bash build.sh cli
printf '%s\n' 'const view = <b>{42}</b>;' | .work/bin/globin --lang tsx --check -
```

The CLI prints one JSON summary per input.

```json
{"path":"-","bytes":26,"statements":1,"nodeCount":11,"commentCount":0,"heap":false,"stopped":false,"diagnostics":[]}
```

Add `--json` to get the tree.

```sh
printf 'const answer = 42' | .work/bin/globin --lang ts --json -
```

Here is the resulting `nodes` array, formatted for readability.

```json
[
  {"kind":"Binding","start":6,"end":12,"first":0,"tag":3,"value":"answer"},
  {"kind":"Number","start":15,"end":17,"first":1,"tag":11,"bits":"4045000000000000","value":42.0},
  {"kind":"VariableItem","start":6,"end":17,"first":0,"tag":1048654},
  {"kind":"Variable","start":0,"end":17,"first":0,"tag":42317,"op":"const"},
  {"kind":"Program","start":0,"end":17,"first":0,"tag":1}
]
```

Children come before their parents. A node's position in the array is its ID, and `first` is the ID where its subtree begins. The [tree guide](docs/ast.md) explains the layout.

Pass paths to parse your own files. The extension selects the grammar, including `.d.ts`. Use `--lang` for stdin or to override it.

```sh
.work/bin/globin --json --attach app.tsx
.work/bin/globin --check index.js types.d.ts
```

`--attach` associates comments with nodes. `--check` adds early errors such as conflicting bindings, invalid regular expressions and some TypeScript restrictions.

| Exit code | Meaning |
| ---: | :--- |
| 0 | Every input parsed completely with no diagnostics |
| 1 | An input has diagnostics or parsing stopped early |
| 2 | Command or I/O error |

## Native library

Build the static library, then compile and run the visitor example.

```sh
bash build.sh
clang -std=c11 -O2 -Iinclude examples/visit.c .work/bin/libglobin.a -o .work/bin/visit
.work/bin/visit
```

Start with [globin.h](include/globin.h) for the C and C++ API. Examples cover [parsing](examples/parse.c), [tree traversal](examples/visit.c), [decoded values](examples/values.c) and [calling Globin from Blood](examples/blood/client_tests.blood).

## Incremental edits

Pass `--edits` to keep a document in memory. Each line replaces a half-open byte range in the current revision. This example creates a TypeScript document with 40 declarations, then changes the value of `x20` from `20` to `42`.

```sh
python3.13 - <<'PYTHON' | .work/bin/globin --lang ts --edits --check
import json

source = "".join(f"let x{i} = {i};\n" for i in range(40))
print(json.dumps({"start": 0, "end": 0, "text": source}))
offset = source.index("= 20") + 2  # ASCII input, so character and byte offsets agree.
print(json.dumps({"start": offset, "end": offset + 2, "text": "42"}))
PYTHON
```

Watch `update.kind` in the three replies. `Initial` opens an empty document. `Small` indicates a full parse because the previous document was under 256 bytes. `Splice` confirms that Globin reused part of the tree for the second edit.

See the [edit protocol](docs/api.md#live-edit-stream) and [native editor example](examples/editor.c).

## Benchmarks

### Full-file parsing

On eight distinct files from the Oxc and Yuku benchmark suites, Globin averaged **1.65× the syntax parsing throughput of Oxc** and **1.43× that of Yuku**. The largest input, `typescript.js`, took 10.29 ms per parse.

<p>
  <img src="docs/benchmarks/throughput.svg" width="49%" alt="Relative throughput across eight files. Globin 1.65×, Yuku 1.15×, Oxc 1.00×.">
  <img src="docs/benchmarks/latency.svg" width="49%" alt="Time to parse typescript.js. Globin 10.29 ms, Yuku 13.16 ms, Oxc 18.89 ms.">
</p>

Measured on an Apple M4 Pro using one thread, preloaded input and reusable storage. These figures cover full-file parsing with comment collection. They exclude file I/O, semantic checks, tree traversal and incremental edits.

<details>
<summary>Per-file timings and methodology</summary>

Median time per parse in milliseconds. Lower is faster.

| Input | Globin | Yuku 0.31.0 | Oxc 0.165.1 |
| :--- | ---: | ---: | ---: |
| App.tsx | 0.43476 | 0.59037 | 0.68731 |
| RadixUIAdoptionSection.jsx | 0.00210 | 0.00467 | 0.00352 |
| binder.ts | 0.14686 | 0.18964 | 0.22665 |
| checker.ts | 3.39853 | 4.46150 | 5.53402 |
| kitchen-sink.tsx | 1.37596 | 2.07676 | 2.12025 |
| lib.dom.d.ts | 1.13043 | 1.71257 | 2.13329 |
| react.development.js | 0.05836 | 0.07004 | 0.09098 |
| react.js | 0.05953 | 0.07035 | 0.08813 |
| typescript.js | 10.28860 | 13.16024 | 18.88989 |

We ran all three parsers through the same native driver on macOS 27.2.1 using [Oxc’s five fixtures](https://github.com/oxc-project/oxc/blob/b601131626e273f9ccac0bc91c3d781f645a3b84/tasks/common/src/test_file.rs#L62-L78) and [Yuku’s four fixtures](https://github.com/yuku-toolchain/parser-benchmark-files/tree/e25ab06730f743838b2c693d2126ea0162a661c6). These are our measurements. The benchmarked Globin code ran under its earlier name, Rill, before the [first public commit](https://github.com/yumemi-thomas/globin/commit/04fedb4963f4fe1e03172178000a31f0a87c280a).

Each cell is the median of nine batch averages after warmup, with engine order randomized in each round. We took the geometric mean of per-file throughput ratios, giving each distinct input equal weight. The two React files are byte-identical, so each gets half weight.

The parsers build different native trees. Globin can defer literal decoding. Oxc ran with identifier hashing, module records and regular expression parsing disabled. All nine cases passed separate checks for acceptance, source ranges, normalized tree structure and literal indexes. Results may vary with input, hardware and parser options.

The benchmark driver is not in this repository. The raw timings let you check the calculations, but not rerun the comparison.

[Raw timings](docs/benchmarks/trials.csv) · [Chart generator](docs/benchmarks/charts.py) · [Oxc revision](https://github.com/oxc-project/oxc/tree/b601131626e273f9ccac0bc91c3d781f645a3b84) · [Yuku revision](https://github.com/yuku-toolchain/yuku/tree/5422d84fc38708e8628d504545e638ec19a969af)

</details>

### Incremental parsing

Across 287 file changes from eight repositories, Globin took **34% less time** to update the syntax tree than to reparse each file from scratch. When the caller also read every node and value, the time saving was **25%**.

<img src="docs/benchmarks/edits.svg" width="680" alt="Median time for 574 updates. Building trees took 8.36 ms incrementally versus 12.71 ms with full reparsing. Including a full tree read took 13.61 ms versus 18.05 ms.">

Globin reused part of the tree on **203 of 574 updates**. The remaining 371 fell back to full parsing, and their entire cost is included. All 574 results matched a fresh parse, including node ranges, diagnostics and comment ownership.

<details>
<summary>How the edit benchmark works</summary>

This comparison uses Globin for both strategies. It was recorded on the Apple M4 Pro under the earlier Rill name. We selected Git revisions where both versions of the file passed the three-parser syntax comparison. Each cycle applied every change once and then undid it, keeping a separate session for each file pair.

Both strategies constructed the updated source from a byte range and replacement text, then built the tree with comments attached. The second workload also visited every node and read literal values. Initial parsing, file I/O and editor communication were outside the timer.

Each bar shows the median time per 574-update cycle across 11 randomized rounds. Each round used two warmup cycles and four timed cycles. The percentages use the median paired time reduction across rounds.

The edits came from the Git histories of [chakra-ui/chakra-ui](https://github.com/chakra-ui/chakra-ui/tree/189c4191324df4536ab618e826e82f5453950de0), [eslint/eslint](https://github.com/eslint/eslint/tree/08c27f8821d5a777ff00f1134f5394e944cec7ad), [lit/lit](https://github.com/lit/lit/tree/42d7d267dfecb5aeb5c72207a162b42027f9961a), [mui/material-ui](https://github.com/mui/material-ui/tree/46f27bf0ae631184bfaa4b555e895129dc27b136), [openlayers/openlayers](https://github.com/openlayers/openlayers/tree/0dabe71ab5ae5c135b4f3f6df7e8e74311087796), [radix-ui/primitives](https://github.com/radix-ui/primitives/tree/908134eaca6e6c7cf2376b20729ae8a218c72600), [Semantic-Org/Semantic-UI-React](https://github.com/Semantic-Org/Semantic-UI-React/tree/e0a42b5480eda8cb7346f7b4cf32ac1b852791d9), and [trpc/trpc](https://github.com/trpc/trpc/tree/31f6bb68c80cbb301e30aca005009c4acb59b5e6). The edit driver and source snapshots are outside this repository.

[Raw edit timings](docs/benchmarks/edits.csv) · [Chart generator](docs/benchmarks/charts.py)

</details>

## Development

Run `bash build.sh test` to build the CLI and library, run the Blood tests, exercise the C and C++ interfaces, and verify the documented examples and syntax cases.

The grammar lives in [src](src). After editing recursive productions, run `python3.13 scripts/steps.py` to regenerate the heap continuations used for deep inputs. Run `python3.13 scripts/header.py` after changing public tags.

- [CLI and library reference](docs/api.md)
- [Syntax coverage](docs/syntax.md) and [tested cases](docs/cases.md)
- [Tree layout](docs/ast.md), [node examples](docs/nodes.md) and [machine-readable schema](docs/schema.json)
- [Resource limits and error recovery](docs/limits.md)

## License

Globin is available under the [MIT license](LICENSE). Generated Unicode data is covered by the [Unicode license](LICENSE-UNICODE). See the [Blood notices](notices/Blood) for the toolchain.
