#include "globin.h"
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    static const uint8_t source[] = "const view = (n: number) => <b>{n+1}</b>; // TSX\n";
    const size_t bytes = sizeof source - 1;
    const uint32_t flags = GLOBIN_TSX | GLOBIN_CHECK | GLOBIN_ATTACH;
    uint32_t info[GLOBIN_INFO_LENGTH];
    uint32_t status = globin_parse_into(source, bytes, flags, info, GLOBIN_INFO_LENGTH,
                                      NULL,0, NULL,0, NULL,0);
    if(status != GLOBIN_NEED_SPACE) return 2;
    globin_Node *nodes = (globin_Node*)calloc(info[GLOBIN_NODES], sizeof *nodes);
    globin_Comment *comments = (globin_Comment*)calloc(info[GLOBIN_COMMENTS], sizeof *comments);
    globin_Diagnostic *errors = (globin_Diagnostic*)calloc(info[GLOBIN_ERRORS], sizeof *errors);
    if(!nodes || (!comments && info[GLOBIN_COMMENTS]) || (!errors && info[GLOBIN_ERRORS])) return 2;
    status = globin_parse_into(source,bytes,flags,info,GLOBIN_INFO_LENGTH,nodes,info[GLOBIN_NODES],
                             comments,info[GLOBIN_COMMENTS],errors,info[GLOBIN_ERRORS]);
    if(status == GLOBIN_OK) {
        printf("%u statements, %u nodes, %u comments, %u diagnostics\n",
               info[GLOBIN_STATEMENTS],info[GLOBIN_NODES],info[GLOBIN_COMMENTS],info[GLOBIN_ERRORS]);
        for(uint32_t i=0;i<info[GLOBIN_NODES];++i) {
            const globin_Node n = nodes[i];
            if(globin_kind(n)==GLOBIN_N_BINDING)
                printf("binding %.*s\n",(int)(n.end-n.start),(const char*)source+n.start);
        }
    }
    free(nodes); free(comments); free(errors);
    return status == GLOBIN_OK && !info[GLOBIN_ERRORS] ? 0 : 1;
}
