// SPDX-License-Identifier: GPL-2.0-or-later
// Ordinary unconditional domain permissions only. Never modify policy.
#include <stdio.h>
#include <string.h>
#include <sepol/policydb/policydb.h>

static policydb_t policy;
static uint32_t source, target, cls, granted;

static int inspect(avtab_key_t *key, avtab_datum_t *data, void *unused)
{
    (void)unused;
    if (key->specified != AVTAB_ALLOWED || key->target_class != cls)
        return 0;
    if (!key->source_type || key->source_type > policy.p_types.nprim ||
        !key->target_type || key->target_type > policy.p_types.nprim)
        return -1;
    if (ebitmap_get_bit(&policy.type_attr_map[source-1], key->source_type-1) &&
        ebitmap_get_bit(&policy.type_attr_map[target-1], key->target_type-1))
        granted |= data->data;
    return 0;
}

int main(int argc, char **argv)
{
    policy_file_t file;
    policy_file_init(&file);
    file.type = PF_USE_STDIO;
    if (argc < 5 || !(file.fp = fopen(argv[1], "rb")) ||
        policydb_init(&policy) || policydb_read(&policy, &file, 0))
        return 1;
    fclose(file.fp);
    const char *domain = "system_server";
    if (!strcmp(argv[2], "--heatmap")) {
        domain = "heatmap_default";
        if (argc < 6)
            return 1;
        argc--;
        argv++;
    }
    type_datum_t *s = hashtab_search(policy.p_types.table, domain);
    type_datum_t *t = hashtab_search(policy.p_types.table, argv[2]);
    class_datum_t *c = hashtab_search(policy.p_classes.table, argv[3]);
    if (!s || !t || !c || s->flavor != TYPE_TYPE || t->flavor != TYPE_TYPE ||
        !policy.type_attr_map)
        return 1;
    source = s->s.value;
    target = t->s.value;
    cls = c->s.value;
    if (avtab_map(&policy.te_avtab, inspect, NULL))
        return 1;
    for (int i = 4; i < argc; i++) {
        perm_datum_t *p = hashtab_search(c->permissions.table, argv[i]);
        if (!p && c->comdatum)
            p = hashtab_search(c->comdatum->permissions.table, argv[i]);
        if (!p || !p->s.value || p->s.value > 32)
            return 1;
        if (!(granted & (1U << (p->s.value-1))))
            puts(argv[i]);
    }
    policydb_destroy(&policy);
    return fflush(stdout) || ferror(stdout);
}
