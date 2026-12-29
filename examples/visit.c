#include "globin.h"
#include <stdio.h>

static uint32_t inspect(uint64_t context, uint64_t index,
                        const uint8_t *source, size_t bytes,
                        const globin_Node *nodes, size_t node_count,
                        const globin_Comment *comments, size_t comment_count,
                        const globin_Diagnostic *errors, size_t error_count,
                        uint32_t statements, uint32_t stopped, uint32_t used_heap) {
    (void)bytes; (void)comments; (void)comment_count; (void)errors;
    (void)statements; (void)used_heap;
    if (error_count || stopped) return 1;
    for (size_t i = 0; i < node_count; ++i) {
        const globin_Node n = nodes[i];
        if (globin_kind(n) == GLOBIN_N_BINDING) {
            printf("file %zu binds %.*s\n", (size_t)index, (int)(n.end-n.start),
                   (const char *)source+n.start);
            ++*(size_t *)(uintptr_t)context;
        }
    }
    return 0;
}

int main(void) {
    #define FIRST_FILE "const a = 1;"
    static const uint8_t data[] = FIRST_FILE "export const b: JSX.Element = <div/>;";
    const globin_Request files[] = {
        {0, sizeof(FIRST_FILE)-1, GLOBIN_JS},
        {sizeof(FIRST_FILE)-1, sizeof(data)-1, GLOBIN_TSX | GLOBIN_CHECK}
    };
    size_t bindings = 0;
    uint32_t rc = globin_visit(data, sizeof(data)-1, files, 2, inspect, &bindings);
    return rc == GLOBIN_OK && bindings == 2 ? 0 : 1;
}
