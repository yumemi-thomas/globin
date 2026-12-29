/* A synchronous document session. Include globin.h in ordinary clients. */
#ifndef GLOBIN_EDIT_H
#define GLOBIN_EDIT_H
#ifndef GLOBIN_H
#include "globin.h"
#endif
#include <string.h>

enum globin_update_kind {
    GLOBIN_INITIAL=0, GLOBIN_SPLICE=1, GLOBIN_SAME=2, GLOBIN_SMALL=3,
    GLOBIN_INVALID_RANGE=4, GLOBIN_PRIOR_ERRORS=5, GLOBIN_HEAP=6,
    GLOBIN_CONTEXT=7, GLOBIN_BUDGET=8, GLOBIN_RESYNC=9, GLOBIN_DIAGNOSTICS=10
};
enum globin_next_action {
    GLOBIN_END=0, GLOBIN_REPLACE=1, GLOBIN_REPARSE=2, GLOBIN_APPLY=3, GLOBIN_ABORT=4
};
typedef struct globin_Update {
    uint32_t kind, start, end, removed, inserted, repaired;
} globin_Update;
typedef struct globin_Revision {
    uint64_t revision;
    const uint8_t *source;
    size_t bytes;
    const globin_Node *nodes;
    size_t node_count;
    const globin_Comment *comments;
    size_t comment_count;
    const globin_Diagnostic *errors;
    size_t error_count;
    uint32_t statements, stopped, used_heap;
    globin_Update update;
} globin_Revision;
typedef struct globin_Change {
    const uint8_t *text;
    size_t bytes;
    uint32_t start, before, after;
} globin_Change;

typedef uint32_t (*globin_editor_callback)(void *,const globin_Revision *,globin_Change *);

typedef struct globin_EditorContext {
    globin_editor_callback next;
    void *user;
    globin_Change change;
} globin_EditorContext;

static inline uint32_t globin_editor_step(
    uint64_t token,uint64_t revision,const uint8_t *source,size_t bytes,
    const globin_Node *nodes,size_t n,const globin_Comment *comments,size_t nc,
    const globin_Diagnostic *errors,size_t ne,const uint32_t *detail,size_t nd,
    uint64_t *reply,size_t nr) {
    globin_EditorContext *ctx=(globin_EditorContext *)(uintptr_t)token;
    if(nd!=9 || nr!=4) return UINT32_MAX;
    const globin_Revision view={revision,source,bytes,nodes,n,comments,nc,errors,ne,
        detail[0],detail[1],detail[2],
        {detail[3],detail[4],detail[5],detail[6],detail[7],detail[8]}};
    const globin_Change empty={NULL,0,0,0,0};
    ctx->change=empty;
    uint32_t action=ctx->next(ctx->user,&view,&ctx->change);
    reply[0]=ctx->change.bytes;
    reply[1]=ctx->change.start;
    reply[2]=ctx->change.before;
    reply[3]=ctx->change.after;
    if(action>=GLOBIN_REPLACE && action<=GLOBIN_APPLY && reply[0] && !ctx->change.text)
        return UINT32_MAX;
    return action;
}
static inline uint32_t globin_editor_copy(uint64_t token,uint8_t *target,size_t len) {
    const globin_EditorContext *ctx=(const globin_EditorContext *)(uintptr_t)token;
    if(len!=ctx->change.bytes || !ctx->change.text) return 0;
    memcpy(target,ctx->change.text,len);
    return 1;
}

/* Callback receives a borrowed revision and a zeroed change. Return GLOBIN_END
   to finish, GLOBIN_ABORT for GLOBIN_CANCELLED, or fill change and return
   GLOBIN_REPLACE  text replaces the old [start,before) byte interval
   GLOBIN_REPARSE  text is the next complete source, with automatic diff
   GLOBIN_APPLY    text is the next source, claiming [start,before) -> [start,after)
   The host owns change.text. Keep it readable until the next callback or
   return from globin_editor. Never return a pointer to a callback local.
   The revision and everything it points to expire when the callback returns.
   Input must be UTF-8. Edits do not mutate the host's initial byte buffer.
   Invalid REPLACE bounds return GLOBIN_BAD_ARGUMENT. An incorrect APPLY range
   causes a full parse with update.kind GLOBIN_INVALID_RANGE. */
static inline uint32_t globin_editor(const uint8_t *initial,size_t bytes,uint32_t flags,
                                    globin_editor_callback next,void *user) {
    if(!next || (!initial && bytes) || bytes > 268435455u) return GLOBIN_BAD_ARGUMENT;
    globin_EditorContext ctx={next,user,{NULL,0,0,0,0}};
    return globin_editor_raw(initial,bytes,flags,(uint64_t)(uintptr_t)globin_editor_step,
        (uint64_t)(uintptr_t)globin_editor_copy,(uint64_t)(uintptr_t)&ctx);
}
#endif
