/* Public C11/C++ interface for the optional Blood static library. */
#ifndef GLOBIN_H
#define GLOBIN_H
#include "globin_abi.h"
#include "globin_tags.h"

/* OR one language, one goal and any optional features. */
enum globin_flags {
    GLOBIN_JS=0, GLOBIN_TS=1, GLOBIN_JSX=2, GLOBIN_TSX=3, GLOBIN_DTS=4,
    GLOBIN_MODULE=0, GLOBIN_SCRIPT=8, GLOBIN_COMMONJS=16, GLOBIN_CHECK=32, GLOBIN_ATTACH=64
};

/* A successful parse call can return syntax diagnostics. Check info[2].
   If buffers are short, only info (or size) is written. Retry with capacity
   for at least that many records. A capacity of zero permits a null pointer.
   Runtime trap details are available on the calling thread immediately
   after a zero result via blood_last_trap_code() and blood_last_trap_msg(). */
enum globin_status { GLOBIN_TRAP=0, GLOBIN_OK=1, GLOBIN_NEED_SPACE=2, GLOBIN_BAD_ARGUMENT=3, GLOBIN_CANCELLED=4 };
enum globin_info_index {
    GLOBIN_NODES=0, GLOBIN_COMMENTS=1, GLOBIN_ERRORS=2, GLOBIN_STATEMENTS=3,
    GLOBIN_USED_HEAP=4, GLOBIN_STOPPED=5, GLOBIN_INFO_LENGTH=6
};

/* A node spans source[start..end). Its children occupy nodes[first..id).
   Supply the same unmodified source and node fields to globin_value_into.
   info[0] is a value kind. info[1] is a byte count for TEXT and PATTERN,
   IEEE-754 binary64 bits for NUMBER, or a 0/1 value for BOOLEAN.
   TEXT is WTF-8, allowing lone UTF-16 surrogates. PATTERN is the raw body.
   Text and JSON buffers are length-delimited and have no terminating NUL. */
enum globin_value_kind {
    GLOBIN_NO_VALUE=0, GLOBIN_TEXT=1, GLOBIN_NUMBER=2, GLOBIN_PATTERN=3, GLOBIN_BOOLEAN=4, GLOBIN_NULL=5
};
/* Visit multiple source ranges with one reused parser allocation. Each
   Request is [start,end) within data. All offsets delivered to visit are
   relative to that range. All pointers, including the node arrays, are
   immutable and valid only during that visit. Return zero to continue,
   nonzero to stop. Never throw or longjmp across the Blood frame.
   The first parameter contains (uintptr_t)user. The wrapper covers the
   64-bit native ABI where function pointers fit in a uint64_t. */
typedef uint32_t (*globin_visitor)(
    uint64_t context, uint64_t index, const uint8_t *source, size_t bytes,
    const globin_Node *nodes, size_t node_count,
    const globin_Comment *comments, size_t comment_count,
    const globin_Diagnostic *errors, size_t error_count,
    uint32_t statements, uint32_t stopped, uint32_t used_heap);
static inline uint32_t globin_visit(const uint8_t *data, size_t bytes,
                                  const globin_Request *req, size_t count,
                                  globin_visitor visit, void *user) {
    if (!visit) return GLOBIN_BAD_ARGUMENT;
    return globin_visit_raw(data, bytes, req, count, (uint64_t)(uintptr_t)visit,
                          (uint64_t)(uintptr_t)user);
}
static inline uint32_t globin_kind(globin_Node n) { return n.tag & 255u; }
static inline uint32_t globin_op(globin_Node n) { return (n.tag>>8)&255u; }
#include "globin_values.h"
#include "globin_edit.h"
#endif
