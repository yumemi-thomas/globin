#include "globin.h"
#include <assert.h>
#include <string.h>

static unsigned roles, escapes;
static uint32_t check(uint64_t ctx, uint64_t idx, const uint8_t *s, size_t len,
    const globin_Node *nodes, size_t count, const globin_Comment *comments, size_t nc,
    const globin_Diagnostic *errors, size_t ne, uint32_t stmts, uint32_t stopped, uint32_t heap) {
    (void)ctx; (void)idx; (void)comments; (void)nc; (void)errors; (void)stmts; (void)heap;
    assert(!ne && !stopped);
    for (size_t i=0; i<count; ++i) {
        const globin_Node n=nodes[i];
        const globin_Value v=globin_borrowed_name(s,len,n);
        unsigned bit;
        switch (globin_kind(n)) {
            case GLOBIN_N_IDENTIFIER: bit=1; break;
            case GLOBIN_N_BINDING: bit=2; break;
            case GLOBIN_N_NAME: bit=4; break;
            case GLOBIN_N_PRIVATENAME: bit=8; break;
            case GLOBIN_N_LABEL: bit=16; break;
            case GLOBIN_N_TYPENAME: bit=32; break;
            case GLOBIN_N_TYPEPREDICATENAME: bit=64; break;
            case GLOBIN_N_JSXNAME: bit=128; break;
            default: assert(v.kind==GLOBIN_NO_VALUE); continue;
        }
        roles |= bit;
        const int slash=memchr(s+n.start,92,n.end-n.start)!=NULL;
        assert(slash==!!(n.tag & GLOBIN_F_ESCAPED));
        uint64_t info[2]; uint8_t buf[128];
        assert(globin_value_into(s,len,n.start,n.end,n.tag,info,2,buf,sizeof(buf))==GLOBIN_OK);
        assert(info[0]==GLOBIN_TEXT);
        if (slash) {
            escapes |= bit;
            assert(v.kind==GLOBIN_NO_VALUE && !v.text);
            assert((info[1]==1 && buf[0]=='a') || (info[1]==4 && !memcmp(buf,"𐐀",4)));
        } else {
            assert(v.kind==GLOBIN_TEXT && v.size==info[1] && !memcmp(v.text,buf,v.size));
            assert(v.text==s+n.start+(bit==8));
        }
    }
    return 0;
}
int main(void) {
    const char *src=
        "import { \\u0061 } from 'm'; const π = \\u{10400}; const café = π.\\u0061;"
        "class C { #\\u0061; #名; f(){return this.#\\u0061} }"
        "\\u0061: while (true) break \\u0061;"
        "type T = \\u0061; function isA(a: unknown): \\u0061 is T {return true}"
        "const obj={\\u0061}; const f = \\u0061 => \\u0061;"
        "const el=<名.Widget data-id={π} x:y='ok'/>;";
    const globin_Request r={0,strlen(src),GLOBIN_TSX};
    assert(sizeof(globin_Node)==16);
    assert(globin_visit((const uint8_t*)src,r.end,&r,1,check,NULL)==GLOBIN_OK);
    assert(roles==255 && escapes==127);
    globin_Node bad={0,1,0,GLOBIN_N_IDENTIFIER|GLOBIN_F_INVALID};
    assert(!globin_borrowed_name((const uint8_t*)src,r.end,bad).kind);
    bad.tag=GLOBIN_N_IDENTIFIER;
    assert(!globin_borrowed_name(NULL,1,bad).kind);
    assert(!globin_borrowed_name((const uint8_t*)src,0,bad).kind);
    bad.start=1;
    assert(!globin_borrowed_name((const uint8_t*)src,r.end,bad).kind);
}
