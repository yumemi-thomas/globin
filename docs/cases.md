# Tested grammar cases

Run `bash build.sh test` to check every row in both CLI modes. The [case ledger](cases.jsonl) gives the precise input, mode, required productions, checked diagnostic codes and emitted node kinds. Each count represents one source file. Use the [language guide](syntax.md) for policy and limitations.

| Family | Grammar | Goal | Behavior | Accepted in both | Rejected in both | Rejected only with `--check` |
|---|---|---|---|---:|---:|---:|
| JS | js | module | Unicode and escaped names | 1 | 1 | 0 |
| JS | js | module | Lexical trivia | 1 | 1 | 0 |
| JS | js | module | Radices, separators and bigint | 1 | 3 | 0 |
| JS | js | module | Escapes and continuations | 1 | 1 | 0 |
| JS | js | module | Templates | 1 | 1 | 0 |
| JS | js | module | Division and pattern goals | 1 | 3 | 0 |
| JS | js | module | Pattern structure | 1 | 0 | 3 |
| JS | js | module | Unicode sets and properties | 1 | 0 | 2 |
| JS | js | module | Operators and precedence | 1 | 2 | 0 |
| JS | js | module | Assignments and updates | 1 | 1 | 0 |
| JS | js | module | Optional chains | 1 | 3 | 0 |
| JS | js | module | Object methods and rest | 1 | 1 | 0 |
| JS | js | module | Array holes and destructuring | 1 | 1 | 0 |
| JS | js | module | Arrow and cover grammar | 1 | 3 | 0 |
| JS | js | module | Generators and async functions | 1 | 1 | 0 |
| JS | js | module | Function scopes | 1 | 0 | 2 |
| JS | js | module | Loops, ASI and labels | 1 | 3 | 0 |
| JS | js | module | Async iteration and disposal | 1 | 2 | 0 |
| JS | js | module | Control flow | 1 | 1 | 0 |
| JS | js | module | New and meta properties | 1 | 1 | 0 |
| JS | js | module | Classes, private names and static blocks | 1 | 0 | 1 |
| JS | js | module | Decorator expressions | 1 | 1 | 0 |
| JS | js | module | Modules and attributes | 1 | 0 | 1 |
| JS | js | module | Dynamic imports | 1 | 1 | 0 |
| JS | js | module | Import phases | 1 | 0 | 0 |
| JS | js | module | Binding collisions | 1 | 0 | 2 |
| JS | js | module | Strict and module restrictions | 1 | 4 | 0 |
| JS | js | module | Language isolation | 1 | 2 | 0 |
| Script | js | script | Web legacy syntax | 1 | 2 | 0 |
| Script | js | script | Script trivia and loop heads | 1 | 1 | 0 |
| CommonJS | js | commonjs | Wrapper context | 1 | 1 | 0 |
| TS | ts | module | Type annotations and parameters | 1 | 1 | 0 |
| TS | ts | module | Conditional and infer types | 1 | 0 | 1 |
| TS | ts | module | Union, intersection and lookup | 1 | 0 | 0 |
| TS | ts | module | Mapped type remapping | 1 | 0 | 0 |
| TS | ts | module | Tuples and variadic types | 1 | 0 | 1 |
| TS | ts | module | Index and property signatures | 1 | 0 | 0 |
| TS | ts | module | Implicit any index result | 1 | 0 | 0 |
| TS | ts | module | Call and construct signatures | 1 | 0 | 0 |
| TS | ts | module | Type guards and assertion signatures | 1 | 0 | 0 |
| TS | ts | module | Function types and this | 1 | 0 | 0 |
| TS | ts | module | Variance and qualified names | 1 | 0 | 0 |
| TS | ts | module | Literal, query, import and template types | 1 | 0 | 0 |
| TS | ts | module | As, satisfies and non-null | 1 | 0 | 0 |
| TS | ts | module | Assertions and generic arrows | 1 | 1 | 0 |
| TS | ts | module | Type arguments, instantiation and shifts | 1 | 0 | 0 |
| TS | ts | module | Overload declarations | 1 | 0 | 0 |
| TS | ts | module | Abstract members and parameter properties | 1 | 0 | 0 |
| TS | ts | module | Decorated class and members | 1 | 0 | 0 |
| TS | ts | module | Ambient declarations | 1 | 0 | 1 |
| TS | ts | module | Enums and namespaces | 1 | 0 | 0 |
| TS | ts | module | Nested import aliases | 1 | 0 | 0 |
| TS | ts | module | Export assignment | 1 | 0 | 0 |
| TS | ts | module | Type-only modules | 1 | 0 | 0 |
| TS | ts | module | Type-only resolution mode | 1 | 0 | 1 |
| TS | ts | module | Checked boundaries | 1 | 0 | 2 |
| TS | ts | module | Type checking is external | 1 | 0 | 0 |
| Declarations | dts | module | Top-level declarations | 1 | 0 | 2 |
| Declarations | dts | module | Global augmentation | 1 | 0 | 0 |
| Declarations | dts | module | Ambient external modules | 1 | 0 | 0 |
| Declarations | dts | module | Namespace export | 1 | 0 | 0 |
| Declarations | dts | module | Reference directives | 1 | 0 | 0 |
| JSX | jsx | module | Fragments and nested elements | 1 | 2 | 0 |
| JSX | jsx | module | Member and qualified names | 1 | 0 | 0 |
| JSX | jsx | module | Entities, multiline text and empty expressions | 1 | 0 | 0 |
| JSX | jsx | module | Spread and nested values | 1 | 2 | 0 |
| JSX | jsx | module | Expression disambiguation | 1 | 1 | 0 |
| TSX | tsx | module | Generic arrow disambiguation | 1 | 1 | 0 |
| TSX | tsx | module | JSX type arguments | 1 | 0 | 0 |
| TSX | tsx | module | Arrow return annotations | 1 | 0 | 0 |
| TSX | tsx | module | Assertions use as in TSX | 1 | 1 | 0 |
| Outside grammar | js | module | Unimplemented extensions | 0 | 5 | 0 |
| Outside grammar | js | module | Incomplete input | 0 | 5 | 0 |
| **Total** | | | | 71 | 60 | 19 |
