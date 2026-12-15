// SPDX-License-Identifier: GPL-2.0-or-later
// Read-only CIL AST queries for libsepol 3.9. No binary policy is produced.
#include <string.h>
#include "cil_internal.h"

static int add(struct cil_db *db, const char *path)
{
    FILE *f = fopen(path, "rb");
    if (!f || fseek(f, 0, SEEK_END))
        return -1;
    long len = ftell(f);
    if (len < 0 || len > 128L * 1024 * 1024 || fseek(f, 0, SEEK_SET))
        return -1;
    char *data = calloc(len + 1, 1);
    if (!data || fread(data, 1, len, f) != (size_t)len || fclose(f))
        return -1;
    int rc = cil_add_file(db, path, data, len);
    free(data);
    return rc;
}

int main(int argc, char **argv)
{
    struct cil_db *db = NULL;
    cil_db_init(&db);
    cil_set_multiple_decls(db, 1);
    cil_set_mls(db, 1);
    cil_set_policy_version(db, 30);
    cil_set_attrs_expand_generated(db, 1);
    for (int i = 1; i < argc; ++i)
        if (add(db, argv[i]))
            return 1;
    if (argc < 2 || cil_compile(db))
        return 1;
    struct cil_root *root = db->ast->root->data;
    char name[1024];
    while (fgets(name, sizeof(name), stdin)) {
        struct cil_symtab_datum *d = NULL;
        if (!strchr(name, '\n'))
            return 1;
        name[strcspn(name, "\n")] = 0;
        if (cil_symtab_get_datum(&root->symtab[CIL_SYM_TYPES], name, &d)) {
            fprintf(stderr, "Missing CIL symbol %s\n", name);
            return 1;
        }
        printf("%s", name);
        if (FLAVOR(d) == CIL_TYPEALIAS)
            d = ((struct cil_alias *)d)->actual;
        if (!d)
            return 1;
        if (FLAVOR(d) == CIL_TYPE) {
            printf(" %s", d->name);
        } else if (FLAVOR(d) == CIL_TYPEATTRIBUTE) {
            ebitmap_t *types = ((struct cil_typeattribute *)d)->types;
            ebitmap_node_t *node;
            unsigned int bit;
            if (!types)
                return 1;
            ebitmap_for_each_positive_bit(types, node, bit) {
                if (bit >= (unsigned int)db->num_types)
                    return 1;
                printf(" %s", db->val_to_type[bit]->datum.name);
            }
        } else {
            return 1;
        }
        putchar('\n');
    }
    cil_db_destroy(&db);
    return ferror(stdin) || fflush(stdout) || ferror(stdout);
}
