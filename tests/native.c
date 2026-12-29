#include "globin.h"
#include <assert.h>
#include <string.h>
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <pthread.h>
static void once(void) {
    static const uint8_t src[] =
        "/*intro*/ const n: number = 0x12; let s = '\\uD800'; let x = /a[/]b/giu; // end\n"
        "const other = [true, null, 'a\\0b', 1_000n];";
    const size_t len=sizeof(src)-1;
    const uint32_t f=GLOBIN_CHECK|GLOBIN_TS|GLOBIN_MODULE|GLOBIN_ATTACH;
    uint32_t info[6]={0};
    globin_Node ns[100]={{321,0,0,0}};
    globin_Comment cs[8];
    globin_Diagnostic ds[8];
    assert(globin_parse_into(src,len,f,info,6,ns,1,cs,8,ds,8)==GLOBIN_NEED_SPACE);
    assert(ns[0].start==321 && info[0]>10 && info[1]==2 && !info[2] && info[3]==4 && !info[4] && !info[5]);
    assert(globin_parse_into(src,len,f,info,6,ns,100,cs,8,ds,8)==GLOBIN_OK);
    assert(globin_kind(ns[info[0]-1])==GLOBIN_N_PROGRAM && ns[info[0]-1].end==len);
    assert(cs[0].kind==GLOBIN_C_BLOCK && cs[0].owner<info[0] && cs[1].kind==GLOBIN_C_LINE && cs[1].owner<info[0]);
    unsigned done=0;
    for(unsigned i=0;i<info[0];i++) {
        const globin_Node n=ns[i];
        assert(n.first<=i && n.start<=n.end && n.end<=len);
        uint64_t val[2]={0}; uint8_t dst[100];
        assert(globin_value_into(src,len,n.start,n.end,n.tag,val,2,dst,sizeof(dst))==GLOBIN_OK);
        if(globin_kind(n)==GLOBIN_N_STRING) {
            assert(val[0]==GLOBIN_TEXT && val[1]==3);
            if(dst[0]=='a') {assert(dst[1]==0 && dst[2]=='b');done|=1;}
            else {assert(!memcmp(dst,"\xed\xa0\x80",3));done|=2;}
            assert(globin_value_into(src,len,n.start,n.end,n.tag,val,2,NULL,0)==GLOBIN_NEED_SPACE && val[1]==3);
        } else if(val[0]==GLOBIN_NUMBER) {assert(val[1]==UINT64_C(0x4032000000000000));done|=4;}
        else if(val[0]==GLOBIN_PATTERN) {assert(val[1]==5 && !memcmp(dst,"a[/]b",5));done|=8;}
        else if(val[0]==GLOBIN_BOOLEAN) {assert(val[1]==1);done|=16;}
        else if(val[0]==GLOBIN_NULL) {done|=32;}
        else if(globin_kind(n)==GLOBIN_N_BIGINT) {assert(val[1]==4 && !memcmp(dst,"1000",4));done|=64;}
    }
    assert(done==127);
    uint64_t required=0;
    assert(globin_json_into(src,len,f,&required,1,NULL,0)==GLOBIN_NEED_SPACE);
    assert(required>len);
    uint8_t *json=(uint8_t*)malloc((size_t)required+1);
    assert(json && globin_json_into(src,len,f,&required,1,json,(size_t)required)==GLOBIN_OK);
    json[required]=0;
    assert(strstr((const char*)json,"\\ud800") && strstr((const char*)json,"Program"));
    free(json);
    const uint8_t invalid[]={0xff};
    assert(globin_parse_into(invalid,1,0,info,6,ns,100,cs,8,ds,8)==GLOBIN_OK);
    assert(info[2]==1 && info[5] && ds[0].code==GLOBIN_D_UTF8);
    assert(globin_parse_into(NULL,0,0,info,6,ns,100,cs,8,ds,8)==GLOBIN_OK && info[0]==1);
    assert(globin_parse_into(NULL,0,7,info,6,ns,100,cs,8,ds,8)==GLOBIN_BAD_ARGUMENT);
    assert(globin_parse_into(src,len,f,info,5,ns,100,cs,8,ds,8)==GLOBIN_BAD_ARGUMENT);
    assert(blood_last_trap_code()==0);
}
static void* worker(void *arg) {
    (void)arg;
    for(int i=0;i<150;i++)once();
    blood_thread_leave();
    return NULL;
}
int main(void) {
    once();
    pthread_t t[3];
    for(unsigned i=0;i<3;++i)assert(!pthread_create(&t[i],NULL,worker,NULL));
    for(unsigned i=0;i<3;++i)assert(!pthread_join(t[i],NULL));
    puts("native ABI, values, JSON, errors, concurrent callers OK");
    return 0;
}
