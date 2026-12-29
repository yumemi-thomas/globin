# Limits and recovery

Globin never evaluates the source. Callers can inspect errors, partial nodes
and comment ranges even after a syntax error. A nonzero diagnostic count
makes a tree invalid. A stopped tree may contain only the recovered prefix.
Check both fields before using it as a complete parse.

| Resource | Default or bound | Behavior |
|---|---:|---|
| One input | 268,435,455 bytes | Over-size source is rejected before scanning |
| Encoding | UTF-8 | The byte entry point rejects malformed input with diagnostic 18 |
| Errors | 64, at most 1,024 | Stop at the configured budget unless bounded syntax recovery succeeds |
| Counted grammar nesting | 65,536 | Lower `Options.max_depth` to request a smaller limit |
| Native recursion threshold | 144 | Restart with heap storage unless the requested budget already ran out |
| Live suspended grammar calls | 262,144 | Stop with a work diagnostic |
| Heap dispatches per pass | 128 × bytes + 32,768 | Stop on exhaustion |
| Lookahead role storage | One byte per source byte plus a sentinel, for inputs up to 32 MiB | A conservative optimization for ambiguous and deep input |
| Speculative rewind distance | 12 × bytes + 8,192 per pass | One discovery retry is possible before a final work diagnostic |

These are limits on grammar work. One AST node does not always correspond
to one level. For example, an arbitrarily long chain of left-associative
operators can create a deep tree without deep grammar recursion.
The independent assignment-target walk and regular-expression stacks have
their own 65,536-level guards. The normal path switches to heap execution
when cumulative backtracking exceeds twice the input length plus 512
bytes or native nesting reaches its threshold. A second heap pass may
reuse disambiguation information. The parser signals a successful switch
with `tree.heap`. There is no external or foreign fallback parser.

When `max_errors` is at least 64 and the input is at most 262,144 bytes,
a syntax cascade can trigger up to two trial corrections. One trigger is
a stop exactly at the configured error count. The other requires a heap
parse with at least two diagnostics and enough unfinished JSX elements at EOF
that the error count plus twice the number of those elements reaches half
the configured budget, rounded down. A depth, work or encoding failure
never takes this path. Explicit smaller diagnostic budgets keep their stop.

Each trial makes a private byte copy, preserves UTF-8 boundaries and line
breaks, and deletes at most two ASCII punctuation bytes by blanking them,
replaces one or two with a missing-operand marker or inserts one such marker.
The ordinary heap grammar parses the trial with a one-error budget and
the requested depth limit. A trial can use the discovery pass. It cannot
request any more corrections. Only a syntax-clean candidate with no token
or comment payload overlapping the changed span can replace the stopped
or damaged tree. The marker, if present, becomes an error leaf. The first
diagnostic survives, the correction has its own diagnostic, and all offsets
are mapped back to the original bytes. The inferred correction can be wrong.
When neither trial works, the original diagnostic list and stop state remain.

The parser reuses output capacity after a restart. The direct and heap
paths use the same handwritten grammar. The generator derives the explicit
return program and stores only values needed after each child returns.
Each activated grammar level holds integers, flags or record fields in
the heap vector. Walking an existing tree requires no recursive descent.

Bounds do not reserve memory in advance. The machine must still have room
for the input, all output records, temporary buffers, the selected value
representation and any caller-owned copies. A tree can be much larger than
the input. A 16-byte record can represent a single byte of syntax. Process
supervision is appropriate for untrusted, memory-constrained workloads.
These guards are not a general CPU deadline, memory quota or guarantee of
error-free parsing of arbitrary inputs below the byte limit.

The depth tests used 512 KiB thread stacks on
macOS arm64. This is a tested configuration. Other compiler, architecture,
debugging and instrumentation choices can change stack requirements.
Never rely on modifying the caller's stack limit to recover a partial tree.
