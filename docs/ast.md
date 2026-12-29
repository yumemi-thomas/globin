# Reading the AST

Use [the API guide](api.md) for calls, ownership, diagnostics and traversal.
[Node examples](nodes.md) give the kind IDs and one tested child list per
emitted syntax kind. [The JSON companion](examples.json) contains the full
sources, expected byte ranges, tags and child indices for those examples.
[The schema](schema.json) is the machine-readable token and node dictionary.

## A complete example

For `const y = a + b * 2;`, these records occur in memory order.

| ID | Kind | Byte interval | First | Direct child IDs | Payload |
|---:|---|---|---:|---|---|
| 0 | Binding | [6,7) | 0 | — | `y` |
| 1 | Identifier | [10,11) | 1 | — | `a` |
| 2 | Identifier | [14,15) | 2 | — | `b` |
| 3 | Number | [18,19) | 3 | — | 2 |
| 4 | Binary | [14,19) | 2 | 2, 3 | `*` |
| 5 | Binary | [10,19) | 1 | 1, 4 | `+` |
| 6 | VariableItem | [6,19) | 0 | 0, 5 | initializer |
| 7 | Variable | [0,20) | 0 | 6 | `const` |
| 8 | Program | [0,20) | 0 | 7 | |

For ID 5, the right operand is ID 4. Its subtree starts at 2, so the previous
sibling is ID 1. The node range includes both operands and the gap between
them. The leading and trailing trivia outside a production generally belong
to a containing interval. The Program spans the whole source on successful
input, including comments and the byte order mark.

## Child conventions

The physical format is uniform. Decode a record using the parent kind,
the child kinds and the flags. Optional syntax usually means an absent child.
Delimiters, operators and most fixed keywords do not need their own records.
The source intervals preserve their spelling. This is a native syntax tree.
No ESTree conversion or compiler symbol table is required to traverse it.

* Identifier is a value reference. Binding is a binding occurrence. Name
  records an identifier used as a key or selected property. PrivateName
  includes `#` in its source interval. Labels and type names have their own
  kinds. Resolve shorthand through the parent and its shorthand flag.
* Unary, Update, Await, Yield and Spread have an operand when present.
  Binary, Logical and Assignment order their operands left then right.
  Conditional has test, consequent and alternate. Sequence lists items
  directly. Parentheses and ParenthesizedType each contain the inner tree.
* Member selects a property by name. Index has a value and an index
  expression. Chain wraps the sequence participating in optional chaining.
  A particular optional hop carries `F_OPTIONAL`. Call and New have a callee,
  optional type arguments and argument children. A tagged template has
  its tag and template. Template parts alternate with interpolations,
  including empty parts. The raw chunk interval excludes delimiters.
* Array and ArrayPattern contain elements and holes. Object and
  ObjectPattern contain properties, methods or spread/rest children.
  A computed key encloses the key expression. A DefaultPattern joins the
  binding target and initializer. A destructuring assignment can reclassify
  a cover expression after the left side was read.
* A function has its optional name, type headers, parameters, optional
  return annotation and body where present. A parameter can have decorators,
  qualifiers, a pattern, an annotation and a default. Method holds its own
  parameters and body. No extra Function encloses them. An Arrow can have
  a block or an expression body. ClassBody holds the members. Look for
  decorators before or after an export on the corresponding outer or inner
  declaration. A Decorator holds its expression.
* Program, Block and ModuleBlock are statement lists. An If contains the
  test, then branch and optional else branch. A conventional For has an
  explicit Omitted at each missing header position. ForIn and ForOf have
  left, right and body. A Switch contains the discriminant and cases.
  Try holds its block and any Catch and Finally. Variable contains a
  VariableItem per declarator. A directive is distinct from an ordinary
  expression statement.
* Import and export forms have dedicated default, namespace and named
  specifiers, source strings and optional Attributes. ImportCall is an
  expression. ImportType belongs to the type grammar. As and Satisfies
  put the value before the type. An angle Assertion writes its type first.
  NonNull and Instantiation preserve their underlying value.
* A type declaration contains its binding and any type parameters,
  heritage and definition. TypeAnnotation wraps the annotation and
  includes the colon. TypeReference keeps qualified names and optional
  type arguments. Union and Intersection hold their ordered types.
  ConditionalType orders the tested type, constraint, true and false
  branches. Each tuple slot is a TupleItem. A labeled slot has a Name
  followed by its type. `OptionalType` and `RestType` are reserved.
* JsxElement and JsxFragment use JsxOpen and optional JsxClose records.
  A self-closing element has no closing child. JsxMemberExpression and
  JsxNamespacedName retain the parts of the name. Attribute children
  distinguish quoted markup, expression containers and nested elements.
  JsxText keeps all raw whitespace. An empty expression container may
  own a comment.

## Tag reference

`tag & 255` indexes the kind dictionary. `(tag >> 8) & 255` normally
contains zero or a token ID. Examples include the operator of a Binary,
`let` or `const` on Variable, `get` or `set` on a method, and `true` or
`false` on Boolean. For RegExp this byte is a mask. Flags in low-to-high
order are `g i m s y d u v`. The raw interval preserves the order in which
the flags were written.

Use the [actual constants](../src/tree.blood) or the generated
[C enum names](../include/globin_tags.h). Higher bits are overloaded only
where the enclosing kind disambiguates them.

| Bit | Blood name | Uses |
|---:|---|---|
| 16 | `F_COMPUTED` | Computed member, property or key |
| 17 | `F_OPTIONAL` | Optional access, optional parameter, field or tuple slot, mapped modifier |
| 18 | `F_ASYNC` | Asynchronous function or method, `for await`, `await using` |
| 19 | `F_GENERATOR` | Generator or delegated yield, rest Parameter or TupleItem |
| 20 | `F_PREFIX` | Prefix unary/update, legacy octal conversion, const enum |
| 20 | `F_CTOR`, `F_INITIALIZER`, `F_DECORATED` | Constructor Method, initializer on a declarator, field or parameter, decorated parameter list |
| 21 | `F_SHORTHAND` | Property or import/export shorthand |
| 22 | `F_STATIC` | Static class member |
| 23 | `F_TYPEONLY` | Type-only import/export or erasable namespace body |
| 24 | `F_DECLARE` | Explicit ambient declaration |
| 25 | `F_DEFINITE`, `F_LEGACY` | Definite assignment or legacy number/string spelling |
| 26 | `F_ESCAPED` | Text needs decoding, including JSX entities or template line normalization |
| 27 | `F_INVALID` | Malformed value, absent cooked tagged-template chunk, damaged parameter list, arrow, JSX element or fragment |
| 28 | `F_TRAILING` | Trailing comma on a list that tracks it |
| 29 | `F_SELF`, `F_TARGET`, `F_ANNEX` | Self-closing JSX, auto-accessor, parentheses around assignment targets, statement-position function |
| 30 | `F_READONLY` | Read-only declaration or type member |
| 31 | `F_ABSTRACT` | Abstract declaration or member |

The format is versioned with the source. Avoid persisting numeric tags
without the matching schema. The reader examples exercise this release.

## Errors and partial trees

Recovery can insert an Error or a zero-width missing item, trim a broken
span, synchronize at delimiters or abandon a partial statement. Advancing
over contiguous bad control bytes and suppressing dependent errors prevents
diagnostic cascades. A resource stop takes precedence over ordinary errors.
Inspect `Tree.ok()` before assuming valid child roles.

| Codes | Meaning |
|---|---|
| 1–3 | Unexpected token, expected token, invalid identifier |
| 4–7 | Escape, unterminated string, unterminated comment, number |
| 8–10 | Regular expression, template, statement terminator |
| 11–15 | Context, assignment target, parameter, JSX, TypeScript |
| 16–18 | Depth limit, resource limit, invalid UTF-8 |
| 19–23 | Strict mode, declaration, operator combination, comment, binding pattern |
| 24–26 | Module position, control transfer, duplicate declaration |
| 27–30 | Private name, undeclared export, modifier or initializer, TypeScript private chain |
| 31–32 | Invalid TypeScript reference directive or resolution-mode attribute |
| 33–34 | Punctuation skipped during recovery or damaged or missing operand |

Use `message` or `globin_message` to render the version's text. An expected
token has a separate field. On invalid UTF-8 the diagnostic covers the
beginning of the input. The parser does not attempt replacement decoding.
