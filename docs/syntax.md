# Language coverage

Globin parses one UTF-8 source with one explicit language and goal. The
[executable matrix](cases.md) and [exact sources and verdicts](cases.jsonl)
are a compact regression contract. Each row has a positive example, a
negative example, or both. The larger upstream suites cover combinations
outside this contract. Passing the examples alone cannot establish full
language conformance.

## Selecting a grammar

| `--lang` | Runtime grammar | Angle brackets | Type declarations |
|---|---|---|---|
| `js` | JavaScript | Comparisons and shifts | No |
| `jsx` | JavaScript with JSX | JSX in expression-start positions | No |
| `ts` | TypeScript | Assertions, generics, comparisons and shifts | Yes |
| `tsx` | TypeScript with JSX | JSX and generics. Use `as` for assertions | Yes |
| `dts` | Ambient TypeScript | Type syntax, no JSX | Declaration-file restrictions |

Module is the default. It enables strict mode, static import and export,
top-level await and `import.meta`. Script starts non-strict, honors
directive prologues and has web-compatibility syntax. CommonJS adds
wrapper-level return and `new.target`. A file extension can select a
default in the CLI. The library never guesses a project configuration.
TypeScript has its own external and internal module syntax. The goal does
not promise compatibility with a particular module loader.

`--attach` assigns comment owners independently of grammar checks. Every
mode collects hashbangs, line and block comments. See [the API](api.md) for
lifetime rules, source goals, location units and edit fallbacks. See [the
tree guide](ast.md) for child order, flags, decoding and diagnostic numbers.

## Parsing and optional checks

| Area | Ordinary parse | Extra work with `--check` |
|---|---|---|
| Text | Escaped and non-ASCII names, private names, strings, legacy octal restrictions, numeric separators, radix literals, bigint, comments, line terminators and hashbangs | Leading TypeScript triple-slash reference syntax |
| Expressions | Unary, update, exponentiation, binary, logical and assignment operators, destructuring conversion, ternaries, arrows, spreads, chains, tagged and untagged templates | Binding conflicts, private-name resolution and selected context restrictions |
| Regular expressions | Choose the slash goal, scan escapes, classes, delimiter and flags `dgimsuvy`. Reject unterminated tokens and incompatible flags | Pattern grammar including quantifiers, groups, modifiers, captures, references, property escapes, Unicode sets, set operations and strings in sets |
| Statements | ASI, directive prologues, blocks, labels, loops, switch, try/catch/finally, jumps, with, debugger, declarations, explicit resource management and async iteration | Lexical, var, catch and parameter scope checks, duplicate declarations and strict-mode restrictions |
| Functions and classes | Named and anonymous forms, async and generator forms, methods, computed keys, fields, private identifiers, static blocks, accessors, decorators, super and new.target | Additional class, parameter, private and modifier checks |
| Modules | Named, default and namespace import/export, re-exports, import() options, attributes, import.meta and import phases | Duplicate and missing local exports where applicable, attribute and ambient restrictions |
| TypeScript types | Qualified names, unions, intersections, literals, type predicates, assertions, mapped and conditional types, infer constraints, template literal types, lookup, queries, generic signatures, tuples with labels and rest, import types and instantiation expressions | Selected constraints on infer, readonly, tuple elements, signatures and modifiers |
| TypeScript declarations | Type aliases, interfaces, variance, const type parameters, enums, namespaces, module augmentation, overloads, parameter properties, abstract members, ambient declarations, import aliases, export assignments and type-only imports/exports | Declaration files, resolution modes, ambient initializers, overload and member syntax, selected erased and emitted binding rules |
| JSX and TSX | Elements, fragments, quoted attributes, namespaced and member names, spread attributes and children, nested expressions, empty containers and TSX type arguments | Check the embedded JS or TS with the same rules |

The ordinary parser already enforces many early errors. For example, an
invalid assignment target, a misplaced return, and a newline after throw
can produce diagnostics in either mode. Additional checks run on a
syntactically clean tree. After a syntax error Globin repairs ranges on the
partial tree and omits that extra pass to reduce cascades. It never calls a
second parser. A depth or speculation restart can run the Blood grammar on
a bounded explicit stack. A stopped tree has a diagnostic and can be
partial. Check both `stopped` and the diagnostic count.

## Deliberate policies

* Identifier tables use [Unicode 17.0 derived properties](https://www.unicode.org/Public/17.0.0/ucd/DerivedCoreProperties.txt)
  with JavaScript's additions. Regular expressions use [property aliases](https://www.unicode.org/Public/17.0.0/ucd/PropertyValueAliases.txt).
  Retain [the Unicode license](../LICENSE-UNICODE) with the generated data.
  The byte API rejects invalid UTF-8. String escapes can still encode lone
  UTF-16 surrogates. The decoder preserves them.
* In non-strict scripts, assignments such as `f() = x` can parse and
  then fail at runtime. Logical assignments remain invalid. See
  [ECMAScript Annex B](https://tc39.es/ecma262/multipage/additional-ecmascript-features-for-web-browsers.html#sec-runtime-errors-for-function-call-assignment-targets).
  HTML comment forms, certain block functions, for-in initializers and
  string escapes also depend on goal and strictness.
* Pattern validation follows the [ECMAScript pattern grammar](https://tc39.es/ecma262/multipage/text-processing.html#sec-patterns)
  and permits a repeated capture name in mutually exclusive alternatives.
  The AST stores the pattern and flag mask, with no matcher, runtime
  compilation or regex syntax subtree. The checker accepts `\A`, `\Z` and
  `\z` as [buffer-boundary assertions](https://github.com/tc39/proposal-regexp-buffer-boundaries)
  in Unicode modes (`u` or `v`). It rejects them inside a character class
  and rejects a quantifier applied directly to one of these assertions.
  Without a Unicode flag these spellings are legacy identity escapes.
  This extension can differ from the regexp syntax in a target runtime.
* The parser includes [decorators](https://github.com/tc39/proposal-decorators),
  [source-phase imports](https://tc39.es/proposal-source-phase-imports/) and
  [deferred imports](https://tc39.es/proposal-defer-import-eval/).
  It also accepts older `assert` import clauses, TypeScript parameter
  decorators and some newer syntax that differs between compiler versions.
  These features have no plugin switches. Parsing says nothing about their
  availability in the target runtime.
* A TSX single unconstrained type parameter on an arrow needs a
  disambiguator such as `<T,>`. A single `<T>` can start a JSX element.
  Generic call, type argument, conditional return annotation and shift
  ambiguities use grammar context. TypeScript, Babel and JavaScript
  engines can choose different parses on edge cases.
* A missing result annotation on an index signature can imply any. Globin
  accepts the syntax. Compiler options such as
  [noImplicitAny](https://www.typescriptlang.org/tsconfig/noImplicitAny.html)
  can diagnose it. The checker handles selected syntax-sensitive erasure
  rules such as module `await` bindings. It neither lowers nor type-checks
  the program. For example, assigning a string to a number-annotated variable
  produces a syntax tree without a type error.
* JSX cooking recognizes the HTML 4 single-code-point names, `apos` and
  numeric references, preserving unknown text. It is not a web browser's
  HTML tokenizer or a JSX whitespace transform. The raw span remains
  available. See [JSX syntax](https://react.github.io/jsx/).

## Boundaries

There is no project or module resolution, control-flow type analysis,
emitter, linter, ESTree adapter or JavaScript execution. Flow, JSDoc type
parsing, a JSX transform, plugin-specific proposals such as pipeline
operators and record/tuple literals, and source encodings other than UTF-8
are outside the supported interface. A comment can contain JSDoc without
a separate JSDoc subtree. The parser retains comment ranges and raw source
spans. It does not emit a token list or whitespace nodes.

Error recovery is best effort. Invalid programs can receive different error
locations, counts and partial trees than other parsers. A clean parse on a
damaged input does not prove the author intended that syntax. Use
`--check` when the extra early errors matter. Resource limits are described
in [the depth guide](limits.md).
