# Using Globin

Globin parses one complete UTF-8 source at a time. It preserves parentheses,
byte ranges and comment records. It returns a tree even when it reports an
error. It never executes input, loads imports or reads a project configuration.

## Command line

```sh
bash build.sh cli
printf '%s\n' 'export const view = <b title="x&amp;">{42}</b>' |
  .work/bin/globin --lang tsx --check --attach --json -
.work/bin/globin --check lib.ts app.jsx types.d.ts
```

The CLI writes one JSON object per line. Its default output contains file
statistics and diagnostics. `--json` adds a postorder `nodes` array and
`comments`. This representation avoids deeply nested JSON. Every node
includes its exact numeric tag. The first index and byte range have the
same meaning as in the native interface. Number literals include their
binary64 bits in 16 hexadecimal digits. JSON string escapes preserve lone
surrogates. Recoverable invalid values can be null.

`--lang js|ts|jsx|tsx|dts` forces a grammar. A path ending in `.d.ts`,
`.d.mts` or `.d.cts` uses the declaration grammar. The CLI also recognizes
`.jsx`, `.tsx`, `.ts`, `.mts` and `.cts`. Other paths and standard input
default to JS. `--module` is the default except for `.cjs` and `.cts`, which
use `--commonjs`. Use `--script` for a classic script. A lone `-` or an empty
file list reads stdin. `--` ends option processing. A zero exit code means
all sources passed. Exit code 1 means a source had diagnostics or stopped.
Usage and I/O errors return 2.

`--check` enables extra early errors, including regular expression grammar,
binding conflicts and TypeScript syntax restrictions. `--attach` computes
one owner per comment. Each option is independent. See the
[syntax matrix](syntax.md) for the distinction between parsing and checking.

### Live edit stream

```sh
printf '%s\n' '{"start":0,"end":0,"text":"let x: number = 1"}' \
  '{"start":16,"end":17,"text":"42"}' | .work/bin/globin --lang ts --edits --check
```

`--edits` starts with the one supplied file. Omit it or pass `-` to
start empty. Standard input now carries **one JSON object per line**.
Each edit has exactly three fields in any order. `start` and `end` are
nonnegative integer byte offsets in the **current** UTF-8 text. Replace
`[start,end)` with the JSON string `text`. An insertion has equal offsets.
An empty string deletes the range. No file is modified.

Revision zero is emitted immediately. Every accepted edit emits the next
revision, including syntax errors. Use `--json` for all records. The
`update.kind` field records the splice or fallback. For a splice, the
`start` and `end` in `update` describe the reparsed window of the new
text. `removed` and `inserted` count replaced node records. `repaired`
counts suffix records shifted by a byte or ID delta.

The process exits 0 or 1 according to the **final** syntax tree. Invalid
edit JSON, an out-of-bounds or non-scalar-aligned range, unpaired JSON surrogates,
bad UTF-8 or a size violation terminates the stream with exit code 2 and
a message on stderr. Byte ranges alone cannot detect a stale edit that
still names valid boundaries. The caller must maintain revision order.
A record and a resulting source each have a 268,435,455-byte limit. To
send JS source containing a literal backslash, escape it in JSON as usual.

## Blood

Use the `src` directory as a workspace member. Its package and namespace are
both `globin`. A second package uses `deps: [Dep { name: "globin" }]`.
[The client test](../examples/blood/client_tests.blood) builds in a separate
package via [the workspace script](../scripts/client.sh).

```blood
let opts = globin.Options {language:.Tsx, goal:.Module, attach:true, check:true}
let text = "const view = <b title=\"x&amp;\">{42}</b>"
let tree = globin.parse(text,opts)
assert tree.ok()
let values = tree.materialize(text,globin.Values {})
let walk = tree.preorder()
while true {
    let id = walk.next(tree) ?? globin.NO_OWNER
    if id == globin.NO_OWNER { break }
    let n = tree.nodes[id.to_u64()]
    if n.kind() == globin.N_JSXSTRING {
        if values.text(tree,text,id) is .Some(v) { assert v.eq("x&") }
    }
}
tree = globin.parse_text("let next = 0",opts,move tree)
```

| Entry point | Contract |
|---|---|
| `parse(s, options)` | Start with fresh tree storage. `s` is a Blood string. |
| `parse_text(s, options, move storage)` | Consume the previous tree and reuse capacity. A Blood string is already UTF-8. |
| `parse_bytes(s, options, move storage)` | Check input bytes for UTF-8. Invalid input yields a stopped empty Program and `D_UTF8` at zero. |
| `json_into(tree, bytes, path, full, mut out)` | Write one complete JSON line into a reusable byte buffer. |

`Options {}` selects `.Js` and `.Module` with both extra passes off. Language
alternatives are `.Ts`, `.Jsx`, `.Tsx` and `.Dts`. Goal alternatives are
`.Script` and `.CommonJs`. `max_errors` defaults to 64 and `max_depth` to
65,536. The parser may change from native calls to a heap work stack at
much shallower depth. That transition sets `tree.heap` and is a successful
execution strategy. `tree.stopped` signals an incomplete result. See
[the resource limits](limits.md) before changing budgets.

Keep the original bytes unchanged as long as you need text or values. The
tree owns its vectors. It does not own or copy the input. A parse or edit
invalidates IDs, cursors, indices and caches from previous versions. The
bytes passed to a method must belong to the same tree. All native views
are read-only. To parse on multiple threads use separate mutable storage
per worker.

## Layout and traversal

A node is a 16-byte record of four unsigned 32-bit fields in this order.

| Field | Meaning |
|---|---|
| `start`, `end` | Half-open byte interval in the source. `end` may equal its byte length. |
| `first` | First **descendant record** in postorder, or the node's own ID for a leaf. |
| `tag` | Bits 0–7 are a kind. Bits 8–15 are an operator, keyword or kind-specific payload. Bits 16–31 carry kind-specific flags. |

The Program root is the last record. All records from `nodes[id].first`
through `id` inclusive constitute one subtree. If `first < id`, the last
direct child is `id - 1`. Moving to `nodes[child].first - 1` visits the
previous sibling if `nodes[child].first` exceeds the parent's `first`. This
gives constant-time subtree skips in reverse order. It also explains why
`first` alone generally does not identify the first direct child.

* A sequential scan of `tree.nodes` is a full bottom-up walk with no index.
  `tree.children(id, mut ids)` fills a reusable vector of direct child IDs
  in source order.
* `tree.preorder()` produces an iterative root-first cursor. Use
  `walk.next(tree)` until it returns `.None`. `tree.preorder_index()`
  materializes one ID per node for repeated passes.
* `tree.sibling_index()` costs four bytes per node. Obtain the first child
  with `first_child(tree, next.view_of(), id)`. A leaf returns `NO_OWNER`.
  The sibling links are circular. Visit the last child `id - 1` once and
  stop before following its link.
* `tree.capacity_bytes()` counts retained node, comment and diagnostic
  vector capacity. It excludes the input, working storage and optional
  indices. `tree.statements` counts top-level statements.

[The generated schema](schema.json) lists the kind and token numbers,
keyword spellings and precedence table. Use `n.kind()`, `n.op()`,
`n.has(mask)`, `kind_name(k)` and `operator_name(op)`. Flag aliases depend
on the kind. For example, `F_CTOR` on Method and `F_INITIALIZER` on a
declaration share a bit. The [AST guide](ast.md) describes child roles.

## Reading values

For a name from a successful parse, call `n.borrowed_name(bytes)` with the
original source. It returns the cooked bytes as a borrowed slice for plain
identifiers, bindings, properties, private names (without the hash), labels,
JSX names, type references and type predicates. Unicode needs no copy.
Escaped names, invalid spans and other node kinds return `.None`. For an
escaped identifier use `decode_into` or the existing `Values.text` index.

The C equivalent is `globin_borrowed_name(source, bytes, node)`. Its
`GLOBIN_TEXT` result points into the original source. If a known identifier
returns `GLOBIN_NO_VALUE`, use `globin_value_into` for decoding. Neither
accessor builds an index or extends the source lifetime.

`n.raw(bytes)` returns the literal byte interval. `n.content(bytes)` removes
outer delimiters on quoted strings, the private-name hash or the bigint
suffix. Neither view decodes escapes. For `text_kind(n.kind())` nodes,
`n.decode_into(bytes, mut temp)` clears the scratch buffer and returns a
success flag. Its result is WTF-8. `n.text(bytes)` returns an owned Unicode
string when possible. A lone UTF-16 surrogate cannot be represented by
a Blood string. Keep the byte result or use JSON in that case. Bigint text
retains its source radix and removes separators and the `n` suffix.
An invalid escape in a tagged template has an absent cooked value.

`n.number(bytes)` returns a binary64 value for a valid Number node. A
leading minus belongs to the enclosing unary operation. Read a regular
expression with `n.regexp_pattern(bytes)` and inspect the original spelling
for the flags. Its `op` byte is a flag mask. No expression is evaluated.

`tree.materialize(bytes, move reuse)` stores numbers and decoded text in an
optional `Values` cache. It indexes blocks of 64 IDs with bitmaps, offsets
and rank. `values.text(tree, bytes, id)` borrows either the input or cooked
storage and `values.number(tree, id)` reads the indexed binary64 bits. Use
`Values {}` for a first call. `capacity_bytes()` reports the extra capacity.

`ValueBatch {}` separates common text from other value-bearing records in
an unordered consumer. Append at most 32 nodes. `text_mask()` covers names,
JSX text and template chunks. `other_mask()` covers private names, numbers,
bigints, quoted strings, JSX strings and regexps. Bit zero in either mask
is the last appended item. Test escape and invalid flags before using raw
text. `tree.value_batch(begin, end)` returns one batch as an option.

## Diagnostics and comments

A diagnostic contains `start`, `end`, `code` and `expected`. The latter
is a token ID or zero. Read `message(code)` and the original range.
A zero-width interval can mark missing syntax. Diagnostic order follows
discovery and can include later checks in reverse tree order. The first
error is not guaranteed to be the earliest source byte. A failed syntax
pass suppresses downstream checks. Tree geometry remains traversable, but
partial nodes and their children can be missing or repaired.

Missing JSX closing tags can mark the element or fragment with `F_INVALID`.
If a child tag is unclosed, a matching ancestor may keep its own closing tag.
A cascade can also be localized to one span, with the first diagnostic followed
by `D_SKIPPED` (33) for ignored punctuation or `D_OPERAND` (34) for an
error node in place of a missing expression. A missing expression can be
zero bytes wide. No placeholder identifier is part of the returned tree.
Always read spans against the original input. This bounded recovery does
not make the input valid. See [limits and recovery](limits.md).

`index_source(s)` builds an optional source index.
`index.locate(s, byte)` returns a zero-based line, UTF-16 column, byte
column and absolute byte position at a valid boundary. An interior byte of
a multibyte scalar is invalid. The index must match the original source.

Comments are retained in lexical order, including delimiters, with kinds
`C_LINE`, `C_BLOCK` and `C_HASHBANG`. Collection leaves `owner` equal to
`NO_OWNER`. Attachment descends to the smallest covering subtree. A
comment adjoining the previous child through horizontal space attaches
to it. A run can continue across horizontal gaps. Otherwise a following
child is preferred, then the enclosing node. The Program owns a hashbang.
This is one deterministic owner per comment. Consumers that need precise
whitespace can inspect source gaps between spans.

## Editing

```blood
let d = globin.document("let x = 1", globin.Options {})
d = globin.replace_range(move d,8,9,"200")
d = globin.apply_edit(move d,"let x = 0",globin.Edit {start:8,before:11,after:9})
assert d.tree().ok()
d = globin.reparse(move d,"let x = ;")
assert !d.tree().ok()
```

A `Document` owns one source version, settings, tree and restart data.
`d.text()` and `d.tree()` borrow its current version. `apply_edit` takes
the complete next text and verifies both unchanged sides of the half-open
ranges `[start,before)` and `[start,after)`. Stale coordinates trigger a
full parse of the next version. `reparse` finds one covering edit by
comparing common prefixes and suffixes at UTF-8 boundaries.
`replace_range` takes only replacement text, constructs a new string and
leaves the document unchanged on an invalid range.

`d.last_update().kind` distinguishes `.Splice`, `.Same` and the reasons
for a full parse, including earlier diagnostics, small size, deep mode,
context, resynchronization and work budget. `.Initial` describes document
creation. `.InvalidRange` has the two distinct behaviors above. Suffix
repair shifts absolute spans and IDs, so a successful splice still has
work proportional to the changed window and remaining suffix. The optional
comment and checking passes rerun on the whole new tree.

## Native library

```sh
bash build.sh all
clang -std=c11 -O3 -Iinclude examples/values.c .work/bin/libglobin.a -o .work/bin/read-values
.work/bin/read-values
```

Include [globin.h](../include/globin.h). This wrapper includes the generated
ABI, the [kind and diagnostic names](../include/globin_tags.h), the
[borrowed value view](../include/globin_values.h) and the
[editor](../include/globin_edit.h). The tested ABI is 64-bit
Apple arm64. Combine one language and one goal with `GLOBIN_CHECK` and/or
`GLOBIN_ATTACH` as needed. Supply disjoint, correctly aligned buffers with
valid lengths. All strings are pointer-plus-length. JSON and text outputs
have no terminating NUL.

* [parse.c](../examples/parse.c) and [native.c](../tests/native.c) show `globin_parse_into`, `globin_value_into`
  and `globin_json_into`. A short buffer returns `GLOBIN_NEED_SPACE` with size
  information. Retry the call with enough room. Parsing into caller-owned
  storage copies the records. A sizing pass followed by a retry parses twice.
* [visit.c](../examples/visit.c) uses `globin_visit` with one or more
  `globin_Request` ranges into a shared block. Ranges are half-open bytes.
  Spans inside a visit are relative to its individual source.
* [values.c](../examples/values.c) uses `globin_visit_values` and
  `globin_value_at`. This path builds the value cache once per tree and
  exposes a borrowed view. It avoids repeated runtime entry on each lookup.
* [editor.c](../examples/editor.c) opens a synchronous `globin_editor` session.
  Its callback sees revision zero, then each updated tree with the same
  configuration. `GLOBIN_REPLACE` takes a replacement and old byte interval
  `[start,before)`. `GLOBIN_REPARSE` takes the full next text. `GLOBIN_APPLY`
  takes the full next text and byte offsets `start`, `before` and `after`.
  A bad replacement interval terminates the session with
  `GLOBIN_BAD_ARGUMENT`. An inconsistent `GLOBIN_APPLY` edit falls back to a
  full parse, with `GLOBIN_INVALID_RANGE`. Return `GLOBIN_END` for normal
  completion or `GLOBIN_ABORT` for `GLOBIN_CANCELLED`. For a splice,
  `update.start` and `update.end` delimit the reparsed window of the
  new text. Removed, inserted and repaired counts refer to nodes.
  `change.text` must point to host-owned UTF-8 bytes that remain valid
  until the next callback or the end of the session. The empty string
  permits a null pointer. See the [editor tests](../tests/editor.c) for
  nested calls, threads and examples of each operation.

Callbacks run synchronously. All views expire on return from that callback.
Copy what you need to retain. In the two visit APIs a nonzero callback result requests cancellation.
Never unwind through the Blood frame. `GLOBIN_OK` describes the API call.
Always inspect error counts and the stopped flag. A runtime trap returns
zero. Read `blood_last_trap_code()` and `blood_last_trap_msg()` immediately
on the calling thread. Invalid UTF-8 passes to the parser as a diagnostic
in a parse or visit. The editor rejects it with `GLOBIN_BAD_ARGUMENT` because
its source and every requested replacement must be valid UTF-8.
