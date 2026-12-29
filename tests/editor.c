#include "globin.h"
#include <assert.h>
#include <pthread.h>
#include <stdlib.h>
#include <string.h>

#define B(s) ((const uint8_t *)(s))
#define OPTIONS (GLOBIN_CHECK | GLOBIN_ATTACH | GLOBIN_TSX)
#define PREFIX "function f(){\n  /*π*/ x();\n  let v = "
#define PAD " /*tail*/ f(1); f(2); f(3); f(4); f(5); f(6); f(7); f(8);\n"
#define TAIL ";\n  return <b>{v}</b>;\n}\n" PAD PAD PAD PAD PAD PAD PAD PAD PAD PAD PAD PAD PAD PAD PAD PAD
#define BEFORE "1"
#define AFTER "/*added*/ [1,2,3]"
#define A PREFIX BEFORE TAIL
#define Z PREFIX AFTER TAIL
#define M PREFIX TAIL

static const size_t pos=sizeof(PREFIX)-1;
typedef struct State { uint32_t calls, action; const uint8_t *deep; size_t bytes; } State;

/* Re-enter the exported parser on the same thread and check every field. */
static void compare(const globin_Revision *v,const uint8_t *expected,size_t len) {
    assert(v->bytes==len && (!len || !memcmp(v->source,expected,len)));
    size_t n=v->node_count, c=v->comment_count, e=v->error_count;
    globin_Node *ns=(globin_Node *)malloc((n+1)*sizeof(*ns));
    globin_Comment *cs=(globin_Comment *)malloc((c+1)*sizeof(*cs));
    globin_Diagnostic *ds=(globin_Diagnostic *)malloc((e+1)*sizeof(*ds));
    assert(ns && cs && ds);
    uint32_t info[GLOBIN_INFO_LENGTH];
    assert(globin_parse_into(expected,len,OPTIONS,info,6,ns,n,cs,c,ds,e)==GLOBIN_OK);
    assert(info[0]==n && info[1]==c && info[2]==e && info[3]==v->statements);
    assert(info[4]==v->used_heap && info[5]==v->stopped && !info[5]);
    assert(n && !memcmp(v->nodes,ns,n*sizeof(*ns)));
    assert(!c || !memcmp(v->comments,cs,c*sizeof(*cs)));
    assert(!e || !memcmp(v->errors,ds,e*sizeof(*ds)));
    free(ns);free(cs);free(ds);
}

static uint32_t stop(void *user,const globin_Revision *v,globin_Change *next) {
    State *s=(State *)user;
    assert(!v->revision && v->update.kind==GLOBIN_INITIAL && !s->calls++);
    assert(!next->text && !next->bytes && !next->start && !next->before && !next->after);
    if (s->action==1) next->start=next->before=1; /* split scalar */
    if (s->action==2) next->before=UINT32_MAX;
    if (s->action==3) next->bytes=1;
    if (s->action==4) {next->bytes=SIZE_MAX; next->text=B("x");}
    if (s->action==5) {next->bytes=1; next->text=B("\xff");}
    if (s->action==6) {next->start=2;next->before=0;}
    if (s->action==7) return UINT32_MAX;
    if (s->action==8) return GLOBIN_ABORT;
    return s->action ? GLOBIN_REPLACE : GLOBIN_END;
}

static uint32_t edits(void *user,const globin_Revision *v,globin_Change *next) {
    State *s=(State *)user;
    assert(v->revision==s->calls++);
    assert(!next->text && !next->bytes && !next->start && !next->before && !next->after);
    switch (v->revision) {
    case 0: {
        compare(v,B(A),sizeof(A)-1);
        assert(!v->error_count && v->update.kind==GLOBIN_INITIAL);
        State nested={0,0,NULL,0};
        assert(globin_editor(NULL,0,OPTIONS,stop,&nested)==GLOBIN_OK && nested.calls==1);
        next->text=B(AFTER);next->bytes=sizeof(AFTER)-1;
        next->start=(uint32_t)pos; next->before=next->start+1;
        return GLOBIN_REPLACE;
    }
    case 1:
        compare(v,B(Z),sizeof(Z)-1);
        assert(v->update.kind==GLOBIN_SPLICE && v->update.repaired);
        assert(v->update.removed<v->update.inserted && v->update.start<pos && v->update.end>pos);
        next->text=B(Z);next->bytes=sizeof(Z)-1;
        return GLOBIN_REPARSE;
    case 2:
        compare(v,B(Z),sizeof(Z)-1);
        assert(v->update.kind==GLOBIN_SAME);
        next->text=B(A);next->bytes=sizeof(A)-1;
        next->start=(uint32_t)pos;next->before=(uint32_t)pos+sizeof(AFTER)-1;
        next->after=(uint32_t)pos+1;
        return GLOBIN_APPLY;
    case 3:
        compare(v,B(A),sizeof(A)-1);
        assert(v->update.kind==GLOBIN_SPLICE && v->update.removed>v->update.inserted);
        next->start=(uint32_t)pos;next->before=(uint32_t)pos+1;
        return GLOBIN_REPLACE;
    case 4:
        compare(v,B(M),sizeof(M)-1);
        assert(v->error_count);
        next->text=B(A);next->bytes=sizeof(A)-1;
        return GLOBIN_REPARSE;
    case 5:
        compare(v,B(A),sizeof(A)-1);
        assert(v->update.kind==GLOBIN_PRIOR_ERRORS && !v->error_count);
        next->text=B(Z);next->bytes=sizeof(Z)-1;
        return GLOBIN_APPLY; /* stale offsets */
    case 6:
        compare(v,B(Z),sizeof(Z)-1);
        assert(v->update.kind==GLOBIN_INVALID_RANGE);
        next->text=s->deep;next->bytes=s->bytes;
        return GLOBIN_REPARSE;
    case 7:
        compare(v,s->deep,s->bytes);
        assert(v->used_heap && !v->error_count);
        return GLOBIN_REPARSE; /* empty text */
    case 8:
        compare(v,NULL,0);
        assert(v->update.kind==GLOBIN_HEAP);
        next->text=B("42");next->bytes=2;
        return GLOBIN_REPLACE;
    default:
        assert(v->revision==9);
        compare(v,B("42"),2);
        assert(v->update.kind==GLOBIN_SMALL);
        return GLOBIN_END;
    }
}
static void *worker(void *unused) {
    (void)unused;
    uint8_t deep[4097];
    memset(deep,'(',2048); deep[2048]='x'; memset(deep+2049,')',2048);
    State s={0,0,deep,sizeof(deep)};
    assert(globin_editor(NULL,0,OPTIONS,NULL,&s)==GLOBIN_BAD_ARGUMENT);
    assert(globin_editor(NULL,1,OPTIONS,edits,&s)==GLOBIN_BAD_ARGUMENT);
    assert(globin_editor(B("\xff"),1,OPTIONS,edits,&s)==GLOBIN_BAD_ARGUMENT);
    assert(globin_editor(B("1"),1,UINT32_MAX,edits,&s)==GLOBIN_BAD_ARGUMENT);
    assert(globin_editor(B("1"),SIZE_MAX,OPTIONS,edits,&s)==GLOBIN_BAD_ARGUMENT);
    assert(!s.calls && globin_editor(B(A),sizeof(A)-1,OPTIONS,edits,&s)==GLOBIN_OK && s.calls==10);
    for (unsigned i=1;i<=8;i++) {
        State invalid={0,i,NULL,0};
        assert(globin_editor(B("π"),2,OPTIONS,stop,&invalid)==(i==8?GLOBIN_CANCELLED:GLOBIN_BAD_ARGUMENT));
        assert(invalid.calls==1);
    }
    return NULL;
}
int main(void) {
    pthread_t thread;
    assert(!pthread_create(&thread,NULL,worker,NULL));
    worker(NULL);
    assert(!pthread_join(thread,NULL));
    return 0;
}
