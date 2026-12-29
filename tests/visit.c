#include "globin.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <pthread.h>
#include <stdlib.h>

struct state {
    size_t calls, cancel;
    const uint8_t *data;
    const globin_Request *req;
};

static uint32_t inspect(uint64_t context, uint64_t index,
                        const uint8_t *source, size_t bytes,
                        const globin_Node *nodes, size_t count,
                        const globin_Comment *comments, size_t nc,
                        const globin_Diagnostic *errors, size_t ne,
                        uint32_t statements, uint32_t stopped, uint32_t heap) {
    struct state *s = (struct state *)(uintptr_t)context;
    assert(index == s->calls && count != 0);
    ++s->calls;
    globin_Request r = s->req[index];
    assert(bytes == r.end - r.start && (!bytes || source == s->data+r.start));
    assert(globin_kind(nodes[count-1]) == GLOBIN_N_PROGRAM);
    assert(nc < 8 && ne < 65);
    globin_Comment cs[8];
    globin_Diagnostic ds[65];
    uint32_t stats[6];
    globin_Node *ns = (globin_Node *)malloc(count*sizeof(*nodes));
    assert(ns);
    assert(globin_parse_into(source, bytes, (uint32_t)r.flags, stats, 6, ns, count,
                           cs, 8, ds, 65) == GLOBIN_OK);
    assert(count == stats[0] && nc == stats[1] && ne == stats[2]);
    assert(statements == stats[3] && heap == stats[4] && stopped == stats[5]);
    assert(!memcmp(nodes, ns, sizeof(*nodes)*count));
    assert(!nc || !memcmp(comments, cs, nc*sizeof(*cs)));
    assert(!ne || !memcmp(errors, ds, ne*sizeof(*ds)));
    free(ns);
    if (!ne) for (size_t i=0; i<count; ++i) {
        uint8_t buf[32]; uint64_t info[2];
        const globin_Node n = nodes[i];
        if (globin_kind(n) == GLOBIN_N_STRING) {
            assert(globin_value_into(source, bytes, n.start, n.end, n.tag, info, 2,
                                   buf, sizeof(buf)) == GLOBIN_OK);
            assert(info[0] == GLOBIN_TEXT && info[1] == 2 && !memcmp(buf, "x\n", 2));
        }
    }
    return s->cancel == s->calls;
}
static void check(void) {
    #define ONE "/* head */ const text: string = 'x\\n'; //end"
    #define TWO "let x = ;"
    #define THREE "const el = <span>{π}</span>;"
    uint8_t bytes[5000] = ONE TWO THREE;
    const size_t a = sizeof(ONE)-1, b = a+sizeof(TWO)-1, c = b+sizeof(THREE)-1;
    bytes[c] = 0xff;
    memset(bytes+c+1, '(', 1500);
    bytes[c+1501] = '1';
    memset(bytes+c+1502, ')', 1500);
    const globin_Request req[] = {
        {0,a,GLOBIN_TS|GLOBIN_ATTACH|GLOBIN_CHECK}, {a,b,GLOBIN_JS},
        {b,c,GLOBIN_TSX}, {c,c+1,0}, {c+1,c+3002,GLOBIN_JS|GLOBIN_CHECK}, {a,a,GLOBIN_DTS}
    };
    const size_t n=sizeof(req)/sizeof(*req);
    struct state s = {0,0,bytes,req};
    assert(globin_visit(bytes,sizeof(bytes),req,n,inspect,&s)==GLOBIN_OK && s.calls==n);
    s.calls=0; s.cancel=3;
    assert(globin_visit(bytes,sizeof(bytes),req,n,inspect,&s)==GLOBIN_CANCELLED && s.calls==3);
    s.calls=0;
    globin_Request bad[] = {req[0],{0,2,7}};
    assert(globin_visit(bytes,sizeof(bytes),bad,2,inspect,&s)==GLOBIN_BAD_ARGUMENT);
    bad[1].flags=0; bad[1].start=3;
    assert(globin_visit(bytes,sizeof(bytes),bad,2,inspect,&s)==GLOBIN_BAD_ARGUMENT);
    bad[1].end=sizeof(bytes)+1;
    assert(globin_visit(bytes,sizeof(bytes),bad,2,inspect,&s)==GLOBIN_BAD_ARGUMENT);
    assert(globin_visit(bytes,sizeof(bytes),req,n,NULL,&s)==GLOBIN_BAD_ARGUMENT);
    assert(globin_visit(NULL,0,NULL,0,inspect,&s)==GLOBIN_OK && s.calls==0);
    assert(!blood_last_trap_code());
}
static void* worker(void *arg) {
    (void)arg;
    for(int i=0;i<20;i++) check();
    blood_thread_leave();
    return NULL;
}
int main(void) {
    check();
    pthread_t t[3];
    for(unsigned i=0;i<3;i++) assert(!pthread_create(&t[i],NULL,worker,NULL));
    for(unsigned i=0;i<3;i++) assert(!pthread_join(t[i],NULL));
    puts("batch visitor, deep, error, nested, cancellation and thread tests OK");
    return 0;
}
