/* Build with -Iinclude and libglobin.a. The visitor borrows this whole view. */
#include "globin.h"
#include <inttypes.h>
#include <stdio.h>
static uint32_t show(void *user, size_t file, const globin_View *t) {
    (void)user;
    for (size_t i = 0; i < t->error_count; ++i) {
        const globin_Diagnostic d = t->errors[i];
        fprintf(stderr,"%zu at %" PRIu32 " %s\n",file,d.start,globin_message(d.code));
    }
    for (uint32_t i = 0; i < t->node_count; ++i) {
        const globin_Node n = t->nodes[i];
        const globin_Value v = globin_value_at(t,i);
        printf("%" PRIu32 " %s [%u,%u)",i,globin_kind_name(globin_kind(n)),n.start,n.end);
        if (v.kind == GLOBIN_TEXT || v.kind == GLOBIN_PATTERN) {
            printf(" %zu bytes ",v.size);
            if (v.size) fwrite(v.text,1,v.size,stdout);
        } else if (v.kind == GLOBIN_NUMBER) {
            printf(" 0x%016" PRIx64,v.bits);
        }
        putchar('\n');
    }
    return 0;
}
int main(void) {
    static const uint8_t data[] = "const name: string = 'a\\u03b2'; const n = 1.25;";
    const globin_Request input = {0,sizeof(data)-1,GLOBIN_TS|GLOBIN_ATTACH};
    return globin_visit_values(data,sizeof(data)-1,&input,1,show,NULL) == GLOBIN_OK ? 0 : 1;
}
