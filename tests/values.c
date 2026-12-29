#include "globin.h"
#include <assert.h>
#include <pthread.h>
#include <stdlib.h>
#include <string.h>
typedef struct Run { unsigned calls, seen, stop, nested; } Run;

static uint32_t audit(void *user, size_t index, const globin_View *v) {
    Run *run = (Run *)user;
    assert(index == run->calls++);
    assert(v->node_count && globin_kind(v->nodes[v->node_count-1]) == GLOBIN_N_PROGRAM);
    assert(v->group_count == (v->node_count+63)/64);
    assert(globin_value_at(v,(uint32_t)v->node_count).kind == GLOBIN_NO_VALUE);
    if (index == 0 && !run->nested) {
        Run inner = {0,0,0,1};
        const globin_Request r = {0,v->bytes,GLOBIN_TSX};
        assert(globin_visit_values(v->source,v->bytes,&r,1,audit,&inner) == GLOBIN_OK);
        assert(inner.calls == 1);
    }
    for (size_t j=0; j<v->node_count; ++j) {
        const uint32_t i = (uint32_t)(v->node_count-1-j);
        const globin_Node n = v->nodes[i];
        const globin_Value value = globin_value_at(v,i);
        uint8_t buf[64];
        uint64_t info[2];
        assert(globin_value_into(v->source,v->bytes,n.start,n.end,n.tag,
                               info,2,buf,sizeof(buf)) == GLOBIN_OK);
        assert(value.kind == info[0] && value.kind <= GLOBIN_NULL);
        run->seen |= 1u<<value.kind;
        if (value.kind == GLOBIN_TEXT || value.kind == GLOBIN_PATTERN) {
            assert(info[1] == value.size);
            assert(!value.size || memcmp(buf,value.text,value.size) == 0);
        } else {
            assert(!value.text && !value.size && value.bits == info[1]);
        }
        assert(strcmp(globin_kind_name(globin_kind(n)),"Unknown"));
    }
    return run->stop == run->calls;
}
static void check_values(void) {
    /* More than one full rank word with slots on both sides of a boundary. */
    #define STEPS "1,'r\\n','q',true,null,0x1_2n,/a[b/]/gi,"
    #define TABLE STEPS STEPS STEPS STEPS STEPS STEPS STEPS STEPS
    #define ONE "let l = [" TABLE TABLE "]; const a = <span p='a&amp;b'>hello\r\nΩ</span>;"
    #define TWO "class C {#\\u0078 = '\\uD800'; f(){return this.#x;}}"
    #define THREE "const z = '\\\r\n'; const wrong = ;"
    static const uint8_t bytes[] = ONE TWO THREE "\xff";
    size_t a = sizeof(ONE)-1, b = a+sizeof(TWO)-1, c = b+sizeof(THREE)-1;
    const globin_Request req[] = {{0,a,GLOBIN_TSX|GLOBIN_CHECK},{a,b,GLOBIN_TS},{b,c,GLOBIN_JS},{c,c+1,GLOBIN_JS},{c,c,0}};
    Run run = {0,0,0,0};
    assert(globin_visit_values(bytes,c+1,req,5,audit,&run)==GLOBIN_OK);
    assert(run.calls==5 && run.seen==63);
    Run stop = {0,0,2,0};
    assert(globin_visit_values(bytes,c+1,req,5,audit,&stop)==GLOBIN_CANCELLED && stop.calls==2);
    Run zero = {0,0,0,0};
    assert(globin_visit_values(NULL,0,NULL,0,audit,&zero)==GLOBIN_OK);
    assert(globin_visit_values(bytes,c+1,req,1,NULL,&zero)==GLOBIN_BAD_ARGUMENT);
    assert(globin_visit_values(bytes,c-1,req,4,audit,&zero)==GLOBIN_BAD_ARGUMENT && zero.calls==0);
    assert(globin_value_at(NULL,0).kind==GLOBIN_NO_VALUE);
    assert(!strcmp(globin_kind_name(GLOBIN_N_TYPEALIAS),"TypeAlias"));
    assert(!strcmp(globin_message(GLOBIN_D_DEPTH),"Parser nesting limit reached"));
    assert(!strcmp(globin_token_name(GLOBIN_T_EOF),"end of input"));
    assert(!globin_operator_name(0)[0]);
    assert(!strcmp(globin_operator_name(GLOBIN_T_COALASSIGN),"?""?="));
}
static void *worker(void *data) {
    (void)data;
    check_values();
    return NULL;
}
int main(void) {
    pthread_t other;
    assert(!pthread_create(&other,NULL,worker,NULL));
    check_values();
    assert(!pthread_join(other,NULL));
    return 0;
}
