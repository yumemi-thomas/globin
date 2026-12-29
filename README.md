# Globin

*Fold source into structure.*

A native JavaScript, TypeScript, JSX and TSX parser written in [Blood](https://github.com/anomalyco/blood). Globin builds a flat syntax tree with UTF-8 byte ranges, preserves comments and reports errors alongside the parts of the file it could parse.

Use the CLI to inspect a file, link the static library from C or C++, or keep an editor session open to reparse changes. Globin never executes the input or resolves imports. Its optional checks cover early errors, including conflicting bindings and some TypeScript restrictions. It does not infer types or check a project.

## Quick start

The build currently targets **Apple M4 on macOS**. Install Xcode Command Line Tools and Python 3.13 first. The first build downloads the macOS arm64 release of Blood 0.0.25 and verifies its SHA-256 checksum. The compiler and build products stay under `.work/`, with a temporary compiler database outside the checkout.

```sh
git clone https://github.com/yumemi-thomas/globin.git
cd globin
bash build.sh cli
printf '%s\n' 'const view = <b>{42}</b>;' | .work/bin/globin --lang tsx --check -
```

The default output is one JSON summary per input.

```json
{"path":"-","bytes":26,"statements":1,"nodeCount":11,"commentCount":0,"heap":false,"stopped":false,"diagnostics":[]}
```

Add `--json` for the tree and `--attach` to associate comments with nodes. File extensions select the grammar, including declaration files such as `.d.ts`. Use `--lang` for stdin or to override detection.

```sh
.work/bin/globin --json --attach app.tsx
.work/bin/globin --check index.js types.d.ts
```

A complete parse has no diagnostics and `stopped: false`. Exit code 1 indicates diagnostics or incomplete parsing. Exit code 2 indicates a command or I/O error.

## Incremental edits

Pass `--edits` to keep a document in memory. Each line replaces a half-open byte range in the current revision. This example first creates a TypeScript document, then replaces `1` with `42`.

```sh
printf '%s\n' '{"start":0,"end":0,"text":"let x: number = 1"}' \
  '{"start":16,"end":17,"text":"42"}' | .work/bin/globin --lang ts --edits --check
```

Globin reuses unaffected statements when it can establish a safe boundary and falls back to a full parse otherwise. See the [edit protocol](docs/api.md#live-edit-stream) and [native editor example](examples/editor.c).

## Native library

```sh
bash build.sh
clang -std=c11 -O2 -Iinclude examples/visit.c .work/bin/libglobin.a -o .work/bin/visit
.work/bin/visit
```

Start with [globin.h](include/globin.h) for the C and C++ API. Examples cover [parsing](examples/parse.c), [tree traversal](examples/visit.c), [decoded values](examples/values.c) and [calling Globin from Blood](examples/blood/client_tests.blood).

## Development

Run `bash build.sh test` to build the CLI and library, run the Blood tests, exercise the C and C++ interfaces, and verify the documented examples and syntax cases.

The grammar lives in [src](src). After editing recursive productions, run `python3.13 scripts/steps.py` to regenerate the heap continuations used for deep inputs. Run `python3.13 scripts/header.py` after changing public tags.

- [CLI and library reference](docs/api.md)
- [Syntax coverage](docs/syntax.md) and [tested cases](docs/cases.md)
- [Tree layout](docs/ast.md), [node examples](docs/nodes.md) and [machine-readable schema](docs/schema.json)
- [Resource limits and error recovery](docs/limits.md)

## Third-party notices

See the [Unicode license](LICENSE-UNICODE) for generated Unicode data and the [Blood notices](notices/Blood) for the toolchain.
