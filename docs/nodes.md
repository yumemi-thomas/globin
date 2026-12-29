# Node examples

The [machine-readable examples](examples.json) include a complete source, language, goal, focused postorder ID, exact tag, interval and direct children for each row. All positions count UTF-8 bytes from zero. The table shows the focused text with line endings escaped. Empty intervals use ∅. The examples illustrate one form per kind. Optional children vary with the production.

[The printer](../scripts/ast_examples.py) selects from 10,279 independently constructed trees and checks the examples against the CLI. Error is a recovery placeholder. OptionalType and RestType are reserved. TupleItem uses flags for those roles. See [the AST guide](ast.md) for interpretation.

| ID | Kind | Example | Direct children in source order |
|---:|---|---|---|
| 1 | Program | <code>i++;</code> | ExpressionStatement |
| 2 | Identifier | <code>i</code> | — |
| 3 | Binding | <code>F</code> | — |
| 4 | Name | <code>x</code> | — |
| 5 | PrivateName | <code>#k</code> | — |
| 6 | Label | <code>top</code> | — |
| 7 | This | <code>this</code> | — |
| 8 | Super | <code>super</code> | — |
| 9 | Null | <code>null</code> | — |
| 10 | Boolean | <code>true</code> | — |
| 11 | Number | <code>1</code> | — |
| 12 | BigInt | <code>123_456_789_098_765_432_101n</code> | — |
| 13 | String | <code>&#x27;X&#x27;</code> | — |
| 14 | RegExp | <code>/a\/[b]/im</code> | — |
| 15 | Template | <code>&#96;end&#96;</code> | TemplatePart |
| 16 | TemplatePart | <code>\n</code> | — |
| 17 | TaggedTemplate | <code>tag&#96;${$_0}&#96;</code> | Identifier, Template |
| 18 | MetaProperty | <code>import.meta</code> | Name |
| 19 | Array | <code>[,(this),...rest,]</code> | Hole, Parentheses, Spread |
| 20 | Hole | <code>,</code> | — |
| 21 | Object | <code>{[k]:(αβ)}</code> | Property |
| 22 | Property | <code>item</code> | Identifier |
| 23 | Method | <code>m() { return super.x; }</code> | Name, Parameters, Block |
| 24 | Spread | <code>...rest</code> | Identifier |
| 25 | Rest | <code>...r</code> | Binding |
| 26 | Unary | <code>+ ($_0)</code> | Parentheses |
| 27 | Update | <code>i++</code> | Identifier |
| 28 | Binary | <code>(1.) == (Y)</code> | Parentheses, Parentheses |
| 29 | Logical | <code>(Y) ?? (.25)</code> | Parentheses, Parentheses |
| 30 | Assignment | <code>x ??= (null)</code> | Identifier, Parentheses |
| 31 | Conditional | <code>(&#96;end&#96;) ? (&#96;end&#96;) : (true)</code> | Parentheses, Parentheses, Parentheses |
| 32 | Sequence | <code>(αβ), (紙)</code> | Parentheses, Parentheses |
| 33 | Parentheses | <code>(Y)</code> | Identifier |
| 34 | Member | <code>super.x</code> | Super, Name |
| 35 | Index | <code>(Y)[0o754]</code> | Parentheses, Number |
| 36 | Call | <code>($_0)(...(&quot;\\\&quot;&quot;),)</code> | Parentheses, Spread |
| 37 | New | <code>new (null)((1.))</code> | Parentheses, Parentheses |
| 38 | ImportCall | <code>import(&#x27;m&#x27;)</code> | String |
| 39 | Arrow | <code>(q) =&gt; (true)</code> | Parameters, Parentheses |
| 40 | Function | <code>function (v) { return (x); }</code> | Parameters, Block |
| 41 | FunctionDeclaration | <code>function* g() { yield* xs; }</code> | Binding, Parameters, Block |
| 42 | Parameter | <code>t: T</code> | Binding, TypeAnnotation |
| 43 | Parameters | <code>(t: T)</code> | Parameter |
| 44 | Class | <code>class extends Base { static {} m() { return super.x; } }</code> | Heritage, ClassBody |
| 45 | ClassDeclaration | <code>class C { static z = 2; }</code> | Binding, ClassBody |
| 46 | ClassBody | <code>{ static z = 2; }</code> | Field |
| 47 | Field | <code>static z = 2;</code> | Qualifier, Name, Number |
| 48 | StaticBlock | <code>static {}</code> | Block |
| 49 | Decorator | <code>@wrap</code> | Identifier |
| 50 | ComputedKey | <code>[k]</code> | Identifier |
| 51 | ArrayPattern | <code>[x = 4, ...r]</code> | DefaultPattern, Rest |
| 52 | ObjectPattern | <code>{p: [x = 4, ...r]}</code> | BindingProperty |
| 53 | BindingProperty | <code>p: [x = 4, ...r]</code> | Name, ArrayPattern |
| 54 | DefaultPattern | <code>x = 4</code> | Binding, Number |
| 55 | Directive | <code>&#x27;use strict&#x27;;</code> | String |
| 56 | EmptyStatement | <code>;</code> | — |
| 57 | ExpressionStatement | <code>i++;</code> | Update |
| 58 | Block | <code>{ debugger; }</code> | Debugger |
| 59 | Return | <code>return super.x;</code> | Member |
| 60 | Throw | <code>throw err;</code> | Identifier |
| 61 | Break | <code>break;</code> | — |
| 62 | Continue | <code>continue top;</code> | Label |
| 63 | Debugger | <code>debugger;</code> | — |
| 64 | Labelled | <code>top: while (ok) { if (yes) continue top;break; }</code> | Label, While |
| 65 | With | <code>with (scope) {}</code> | Identifier, Block |
| 66 | If | <code>if (yes) continue top;</code> | Identifier, Continue |
| 67 | Switch | <code>switch (x) {case 1: break; default: ;}</code> | Identifier, Case, Case |
| 68 | Case | <code>default: ;</code> | EmptyStatement |
| 69 | While | <code>while (ok) { if (yes) continue top;break; }</code> | Identifier, Block |
| 70 | DoWhile | <code>do { debugger; } while (ok);</code> | Block, Identifier |
| 71 | For | <code>for (;;) ;</code> | Omitted, Omitted, Omitted, EmptyStatement |
| 72 | ForIn | <code>for (x in items) {}</code> | Identifier, Identifier, Block |
| 73 | ForOf | <code>for (x of items) {}</code> | Identifier, Identifier, Block |
| 74 | Try | <code>try {} catch (err) {} finally {}</code> | Block, Catch, Finally |
| 75 | Catch | <code>catch (err) {}</code> | Binding, Block |
| 76 | Finally | <code>finally {}</code> | Block |
| 77 | Variable | <code>const t = &lt;T&gt;x;</code> | VariableItem |
| 78 | VariableItem | <code>t = &lt;T&gt;x</code> | Binding, Assertion |
| 79 | Import | <code>import {x as y} from &#x27;m&#x27;;</code> | ImportSpecifier, String |
| 80 | ImportDefault | <code>main</code> | Binding |
| 81 | ImportNamespace | <code>* as all</code> | Binding |
| 82 | ImportSpecifier | <code>x as y</code> | Name, Binding |
| 83 | Attributes | <code>with { type: &#x27;json&#x27; }</code> | Attribute |
| 84 | Attribute | <code>type: &#x27;json&#x27;</code> | Name, String |
| 85 | Export | <code>export const itemX = (tag&#96;${+ ($_0)}&#96;);</code> | Variable |
| 86 | ExportDefault | <code>export default 1;</code> | Number |
| 87 | ExportList | <code>export { x as y } from &#x27;m&#x27;;</code> | ExportSpecifier, String |
| 88 | ExportSpecifier | <code>x as y</code> | Name, Name |
| 89 | ExportAll | <code>export * from &#x27;m&#x27;;</code> | String |
| 90 | JsxElement | <code>&lt;C title=&quot;β&amp;amp;&amp;#x61;&quot; {...props}/&gt;</code> | JsxOpen |
| 91 | JsxFragment | <code>&lt;&gt;{true}&lt;/&gt;</code> | JsxOpen, JsxExpression, JsxClose |
| 92 | JsxOpen | <code>&lt;C title=&quot;β&amp;amp;&amp;#x61;&quot; {...props}/&gt;</code> | JsxName, JsxAttribute, JsxSpread |
| 93 | JsxClose | <code>&lt;/C&gt;</code> | JsxName |
| 94 | JsxName | <code>C</code> | — |
| 95 | JsxAttribute | <code>title=&quot;β&amp;amp;&amp;#x61;&quot;</code> | JsxName, JsxString |
| 96 | JsxSpread | <code>{...props}</code> | Identifier |
| 97 | JsxExpression | <code>{true}</code> | Boolean |
| 98 | JsxText | <code>&amp;#x1f630;\r\n&amp;copy;</code> | — |
| 99 | JsxString | <code>&quot;β&amp;amp;&amp;#x61;&quot;</code> | — |
| 100 | TypeAnnotation | <code>: T</code> | TypeReference |
| 101 | TypeParameter | <code>T</code> | Binding |
| 102 | TypeParameters | <code>&lt;T&gt;</code> | TypeParameter |
| 103 | TypeArguments | <code>&lt;T&gt;</code> | TypeReference |
| 104 | TypeReference | <code>T</code> | TypeName |
| 105 | TypeName | <code>T</code> | — |
| 106 | KeywordType | <code>string</code> | — |
| 107 | LiteralType | <code>&#x27;X&#x27;</code> | String |
| 108 | Union | <code>(U) &#124; (U)</code> | ParenthesizedType, ParenthesizedType |
| 109 | Intersection | <code>(U) &amp; (U)</code> | ParenthesizedType, ParenthesizedType |
| 110 | Tuple | <code>[V, ...T[]]</code> | TupleItem, TupleItem |
| 111 | TupleItem | <code>V</code> | TypeReference |
| 112 | ArrayType | <code>T[]</code> | TypeReference |
| 113 | IndexedType | <code>T[K]</code> | TypeReference, TypeReference |
| 114 | ParenthesizedType | <code>(U)</code> | TypeReference |
| 117 | ObjectType | <code>{ value?: U; }</code> | PropertySignature |
| 118 | MappedType | <code>{ readonly [K in keyof T]?: T[K]; }</code> | Binding, OperatorType, TypeAnnotation |
| 119 | ConditionalType | <code>X extends infer A ? A : B</code> | TypeReference, InferType, TypeReference, TypeReference |
| 120 | FunctionType | <code>(this: T, x: U) =&gt; x is A</code> | Parameters, PredicateType |
| 121 | ConstructorType | <code>new (t: T) =&gt; Box</code> | Parameters, TypeReference |
| 122 | OperatorType | <code>keyof T</code> | TypeReference |
| 123 | InferType | <code>infer A</code> | Binding |
| 124 | QueryType | <code>typeof obj.default</code> | TypeName, TypeName |
| 125 | ImportType | <code>import(&#x27;m&#x27;).T</code> | String, TypeName |
| 126 | TemplateType | <code>&#96;x${V}y&#96;</code> | TemplatePart, TypeReference, TemplatePart |
| 127 | PredicateType | <code>x is A</code> | TypePredicateName, TypeReference |
| 128 | CallSignature | <code>(): T;</code> | Parameters, TypeAnnotation |
| 129 | ConstructSignature | <code>new (): T;</code> | Parameters, TypeAnnotation |
| 130 | MethodSignature | <code>g(): T;</code> | Name, Parameters, TypeAnnotation |
| 131 | PropertySignature | <code>value?: U;</code> | Name, TypeAnnotation |
| 132 | IndexSignature | <code>[k: string]: T;</code> | Binding, TypeAnnotation, TypeAnnotation |
| 133 | Interface | <code>interface Scope { z: ((U)[])[]; }</code> | Binding, ObjectType |
| 134 | TypeAlias | <code>type F = &#x27;X&#x27;;</code> | Binding, LiteralType |
| 135 | Heritage | <code>extends Base</code> | Identifier |
| 136 | Enum | <code>enum Color { Red = 42 }</code> | Binding, EnumMember |
| 137 | EnumMember | <code>Red = 42</code> | Name, Number |
| 138 | Namespace | <code>namespace N { const c = 0; }</code> | Binding, ModuleBlock |
| 139 | ModuleBlock | <code>{ const c = 0; }</code> | Variable |
| 140 | ImportEquals | <code>import X = require(&#x27;m&#x27;);</code> | Binding, ExternalModule |
| 141 | ExportEquals | <code>export = v;</code> | Identifier |
| 142 | NamespaceExport | <code>export as namespace Lib;</code> | Name |
| 143 | As | <code>(café) as (((V)[W])[])</code> | Parentheses, ParenthesizedType |
| 144 | Satisfies | <code>(true) satisfies (&#96;x${(T)[V]}y&#96;)</code> | Parentheses, ParenthesizedType |
| 145 | Assertion | <code>&lt;T&gt;x</code> | TypeReference, Identifier |
| 146 | NonNull | <code>(Y)!</code> | Parentheses |
| 147 | Instantiation | <code>id&lt;T&gt;</code> | Identifier, TypeArguments |
| 148 | ThisParameter | <code>this: T</code> | This, TypeAnnotation |
| 149 | Yield | <code>yield* xs</code> | Identifier |
| 150 | Await | <code>await import(&#x27;m&#x27;)</code> | ImportCall |
| 151 | Chain | <code>(Y)?.[k]</code> | Index |
| 152 | Accessor | <code>accessor val: T;</code> | Qualifier, Name, TypeAnnotation |
| 153 | Qualifier | <code>static</code> | — |
| 154 | Omitted | ∅ | — |
| 155 | Implements | <code>implements I</code> | ImplementsItem |
| 156 | ImplementsItem | <code>I</code> | TypeName |
| 157 | TypePredicateName | <code>x</code> | — |
| 158 | ExternalModule | <code>require(&#x27;m&#x27;)</code> | String |
| 159 | JsxMemberExpression | <code>A.B</code> | JsxName, JsxName |
| 160 | JsxNamespacedName | <code>m:bar</code> | JsxName, JsxName |
