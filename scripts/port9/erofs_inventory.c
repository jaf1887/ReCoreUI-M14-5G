// SPDX-License-Identifier: GPL-2.0-or-later
// Read EROFS directly. Paths, attribute names and binary values use hex.
#include <stdio.h>
#include <openssl/evp.h>
#include "erofs/io.h"
#include "erofs/dir.h"
#include "erofs/print.h"

static char path[4096], names[65536], value[65536], buf[1 << 20];
static int walk(erofs_nid_t parent, erofs_nid_t nid, int depth);

struct cursor {
    struct erofs_dir_context ctx;
    int depth;
};

static void hex(const void *data, size_t len)
{
    const unsigned char *p = data;
    while (len--)
        printf("%02x", *p++);
}

static int visit(struct erofs_dir_context *ctx)
{
    size_t n = strlen(path);
    if (ctx->dot_dotdot)
        return 0;
    if (!ctx->de_namelen || n + ctx->de_namelen + 2 > sizeof(path) ||
        memchr(ctx->dname, '/', ctx->de_namelen) ||
        memchr(ctx->dname, 0, ctx->de_namelen))
        return -EINVAL;
    path[n] = '/';
    memcpy(path+n+1, ctx->dname, ctx->de_namelen);
    path[n+1+ctx->de_namelen] = 0;
    int ret = walk(ctx->dir->nid, ctx->de_nid, ((struct cursor *)ctx)->depth+1);
    path[n] = 0;
    return ret;
}

static int walk(erofs_nid_t parent, erofs_nid_t nid, int depth)
{
    struct erofs_inode i = {.nid=nid, .sbi=&sbi};
    if (depth > 128 || erofs_read_inode_from_disk(&i))
        return -EINVAL;
    int len = erofs_listxattr(&i, names, sizeof(names));
    if (len < 0 || len > sizeof(names))
        return -EIO;
    hex(path, strlen(path));
    printf("\t%llu\t%u\t%u\t%u\t%llu\t%u\t%u\t",
           (unsigned long long)nid, i.i_mode, i.i_uid, i.i_gid,
           (unsigned long long)i.i_mtime, i.i_mtime_nsec, i.i_nlink);
    for (int off=0; off<len;) {
        char *key = names+off;
        size_t n = strnlen(key, len-off);
        if (!n || n == len-off)
            return -EINVAL;
        int bytes = erofs_getxattr(&i, key, value, sizeof(value));
        if (bytes < 0 || bytes > sizeof(value))
            return -EIO;
        hex(key, n);
        putchar('=');
        hex(value, bytes);
        putchar(',');
        off += n+1;
    }
    putchar('\t');
    if (S_ISREG(i.i_mode) || S_ISLNK(i.i_mode)) {
        unsigned char digest[32];
        EVP_MD_CTX *md = EVP_MD_CTX_new();
        if (!md || EVP_DigestInit_ex(md, EVP_sha256(), NULL) != 1)
            return -EIO;
        for (u64 off=0; off<i.i_size;) {
            size_t n = i.i_size-off > sizeof(buf) ? sizeof(buf) : i.i_size-off;
            if (erofs_pread(&i, buf, n, off) || EVP_DigestUpdate(md, buf, n) != 1)
                return -EIO;
            off += n;
        }
        if (EVP_DigestFinal_ex(md, digest, NULL) != 1)
            return -EIO;
        EVP_MD_CTX_free(md);
        hex(digest, sizeof(digest));
    } else if (!S_ISDIR(i.i_mode))
        return -EINVAL;
    putchar('\n');
    if (S_ISDIR(i.i_mode)) {
        struct cursor c = {.ctx={.flags=EROFS_READDIR_VALID_PNID, .pnid=parent,
                                .dir=&i, .cb=visit}, .depth=depth};
        return erofs_iterate_dir(&c.ctx, true);
    }
    return 0;
}

int main(int argc, char **argv)
{
    erofs_init_configure();
    if (argc != 2 || dev_open_ro(&sbi, argv[1]) || erofs_read_superblock(&sbi) ||
        walk(sbi.root_nid, sbi.root_nid, 0) || fflush(stdout) || ferror(stdout)) {
        fprintf(stderr, "Inventory failed at %s\n", path);
        return 1;
    }
    return 0;
}
