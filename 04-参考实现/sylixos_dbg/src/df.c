/* df.c — statvfs 磁盘用量。纯 POSIX。Copyright 2026 ACOINFO. */
#include <stdio.h>
#include <sys/statvfs.h>
#include <unistd.h>

#include "common.h"

static void wr(const char* s, size_t n) {
    while (n > 0) { ssize_t w = write(1, s, n); if (w <= 0) break; s += w; n -= (size_t)w; }
}
int main(int argc, char** argv) {
    if (dbg_common_option(argc, argv, "df", "[path]")) return 0;
    const char* p = argc > 1 ? argv[1] : "/";
    struct statvfs v;
    if (statvfs(p, &v) != 0) { dbg_err("df: statvfs failed\n"); return 1; }
    unsigned long long total = (unsigned long long)v.f_blocks * v.f_frsize;
    unsigned long long avail = (unsigned long long)v.f_bavail * v.f_frsize;
    char out[64];
    int l = snprintf(out, sizeof out, "%llu\n%llu\n", total, avail);
    wr(out, (size_t)l);
    return 0;
}
