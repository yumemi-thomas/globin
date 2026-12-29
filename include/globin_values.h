/* Included by globin.h. Cooked bytes and the sparse rank index belong to Blood. */
#ifndef GLOBIN_VALUES_H
#define GLOBIN_VALUES_H
#ifndef GLOBIN_H
#include "globin.h"
#endif

/* Mirrors the two @repr(C) words in src/materialize.blood. */
typedef struct globin_ValueGroup { uint64_t mask, offset; } globin_ValueGroup;

typedef struct globin_View {
    const uint8_t *source;
    size_t bytes;
    const globin_Node *nodes;
    size_t node_count;
    const globin_Comment *comments;
    size_t comment_count;
    const globin_Diagnostic *errors;
    size_t error_count;
    uint32_t statements, stopped, used_heap;
    const globin_ValueGroup *groups;
    size_t group_count;
    const uint64_t *slots;
    size_t slot_count;
    const uint8_t *cooked;
    size_t cooked_size;
} globin_View;

typedef struct globin_Value {
    uint32_t kind;
    const uint8_t *text;
    size_t size;
    uint64_t bits;
} globin_Value;

/* Borrow a cooked identifier from a successful parse of this exact source.
   GLOBIN_NO_VALUE means an escaped name (use globin_value_into), an
   invalid span, or a different node kind. No values index is required. */
static inline globin_Value globin_borrowed_name(const uint8_t *source, size_t bytes, globin_Node n) {
    globin_Value result = {GLOBIN_NO_VALUE,NULL,0,0};
    if (!source || (n.tag & (GLOBIN_F_ESCAPED | GLOBIN_F_INVALID)) ||
        n.end <= n.start || n.end > bytes) return result;
    const uint32_t k = globin_kind(n);
    switch (k) {
        case GLOBIN_N_PRIVATENAME:
            if (n.end-n.start < 2 || source[n.start] != '#') return result;
            ++n.start;
            break;
        case GLOBIN_N_IDENTIFIER: case GLOBIN_N_BINDING: case GLOBIN_N_NAME:
        case GLOBIN_N_LABEL: case GLOBIN_N_JSXNAME: case GLOBIN_N_TYPENAME:
        case GLOBIN_N_TYPEPREDICATENAME: break;
        default: return result;
    }
    result.kind = GLOBIN_TEXT;
    result.text = source+n.start;
    result.size = n.end-n.start;
    return result;
}

typedef uint32_t (*globin_values_visitor)(void *user, size_t index, const globin_View *view);

typedef struct globin_ValuesContext {
    globin_values_visitor visit;
    void *user;
} globin_ValuesContext;

/* Synchronous adapter. Only the function pointer and one stack address cross
   the raw entry point. Each nested invocation has its own context. */
static inline uint32_t globin_values_callback(
    uint64_t token, uint64_t index, const uint8_t *source, size_t bytes,
    const globin_Node *nodes, size_t node_count,
    const globin_Comment *comments, size_t comment_count,
    const globin_Diagnostic *errors, size_t error_count,
    uint32_t statements, uint32_t stopped, uint32_t used_heap,
    const globin_ValueGroup *groups, size_t group_count,
    const uint64_t *slots, size_t slot_count,
    const uint8_t *cooked, size_t cooked_size) {
    const globin_ValuesContext *ctx = (const globin_ValuesContext *)(uintptr_t)token;
    const globin_View v = {source,bytes,nodes,node_count,comments,comment_count,
        errors,error_count,statements,stopped,used_heap,groups,group_count,
        slots,slot_count,cooked,cooked_size};
    return ctx->visit(ctx->user,(size_t)index,&v);
}

/* Decode changed payloads once per file, and access them with globin_value_at.
   Same batch, borrowing and cancellation rules as globin_visit. */
static inline uint32_t globin_visit_values(const uint8_t *data, size_t bytes,
                                         const globin_Request *requests, size_t count,
                                         globin_values_visitor visit, void *user) {
    if (!visit) return GLOBIN_BAD_ARGUMENT;
    globin_ValuesContext ctx = {visit,user};
    return globin_visit_values_raw(data,bytes,requests,count,
        (uint64_t)(uintptr_t)globin_values_callback,(uint64_t)(uintptr_t)&ctx);
}

static inline unsigned globin_rank(uint64_t x) {
#if defined(__GNUC__) || defined(__clang__)
    return (unsigned)__builtin_popcountll(x);
#else
    unsigned n = 0;
    while (x) { ++n; x &= x-1; }
    return n;
#endif
}

/* Look up one node in a live view. The result borrows from that same view.
   For numbers, bits contains the binary64 bit pattern. For Boolean nodes it
   is 0 or 1. All other payloads use text and size or have no value bytes. */
static inline globin_Value globin_value_at(const globin_View *v, uint32_t id) {
    globin_Value result = {GLOBIN_NO_VALUE,NULL,0,0};
    if (!v || id >= v->node_count) return result;
    const globin_Node n = v->nodes[id];
    const uint32_t k = globin_kind(n);
    if ((n.tag & GLOBIN_F_INVALID) || n.end < n.start || n.end > v->bytes) return result;
    if (k == GLOBIN_N_BOOLEAN) {
        result.kind = GLOBIN_BOOLEAN;
        result.bits = globin_op(n) == GLOBIN_T_TRUE;
        return result;
    }
    if (k == GLOBIN_N_NULL) { result.kind = GLOBIN_NULL; return result; }
    if (k == GLOBIN_N_REGEXP) {
        const size_t flags = globin_rank(globin_op(n));
        if (n.end-n.start >= 2+flags) {
            result.kind = GLOBIN_PATTERN;
            result.text = v->source+n.start+1;
            result.size = n.end-n.start-2-flags;
        }
        return result;
    }
    if (k == GLOBIN_N_NUMBER || k == GLOBIN_N_BIGINT || (n.tag & GLOBIN_F_ESCAPED)) {
        if ((id>>6) >= v->group_count) return result;
        const globin_ValueGroup g = v->groups[id>>6];
        const uint64_t bit = UINT64_C(1) << (id&63);
        if (!(g.mask & bit)) return result;
        const uint64_t slot = g.offset + globin_rank(g.mask & (bit-1));
        if (slot >= v->slot_count) return result;
        const uint64_t payload = v->slots[slot];
        if (k == GLOBIN_N_NUMBER) {
            result.kind = GLOBIN_NUMBER;
            result.bits = payload;
        } else {
            const uint32_t a = (uint32_t)(payload>>32), b = (uint32_t)payload;
            if (a > b || b > v->cooked_size) return result;
            result.kind = GLOBIN_TEXT;
            result.text = v->cooked ? v->cooked+a : NULL;
            result.size = b-a;
        }
        return result;
    }
    size_t a = n.start, b = n.end;
    switch (k) {
        case GLOBIN_N_STRING: case GLOBIN_N_JSXSTRING:
            if (b-a >= 2 && v->source[a] == v->source[b-1]) { ++a; --b; }
            break;
        case GLOBIN_N_PRIVATENAME:
            if (b > a) ++a;
            break;
        case GLOBIN_N_IDENTIFIER: case GLOBIN_N_BINDING: case GLOBIN_N_NAME: case GLOBIN_N_LABEL:
        case GLOBIN_N_TEMPLATEPART: case GLOBIN_N_JSXNAME: case GLOBIN_N_JSXTEXT:
        case GLOBIN_N_TYPENAME: case GLOBIN_N_TYPEPREDICATENAME:
            break;
        default: return result;
    }
    result.kind = GLOBIN_TEXT;
    result.text = v->source ? v->source+a : NULL;
    result.size = b-a;
    return result;
}
#endif
