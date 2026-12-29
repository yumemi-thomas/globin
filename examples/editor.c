#include "globin.h"
#include <stdio.h>

static uint32_t edit(void *user, const globin_Revision *doc, globin_Change *next) {
    (void)user;
    printf("revision %llu, %zu errors, %zu nodes\n",
        (unsigned long long)doc->revision, doc->error_count, doc->node_count);
    if (doc->revision == 0) {
        next->start = 8;
        next->before = 9;
        next->text = (const uint8_t *)"42";
        next->bytes = 2;
        return GLOBIN_REPLACE;
    }
    return GLOBIN_END;
}

int main(void) {
    static const uint8_t initial[] = "let x = 1;";
    return globin_editor(initial, sizeof(initial)-1, GLOBIN_CHECK, edit, NULL)==GLOBIN_OK ? 0 : 1;
}
