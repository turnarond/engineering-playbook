/* du.c — 目录/文件总字节（递归）。纯 POSIX。Copyright 2026 ACOINFO. */
#include <dirent.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#include "common.h"

static void wr(const char* s, size_t n) {
    while (n > 0) { ssize_t w = write(1, s, n); if (w <= 0) break; s += w; n -= (size_t)w; }
}
static long long total = 0;
static void walk(const char* path) {
    struct stat st;
    if (stat(path, &st) != 0) return;
    if (S_ISREG(st.st_mode)) { total += st.st_size; return; }
    if (!S_ISDIR(st.st_mode)) return;
    DIR* d = opendir(path);
    if (!d) return;
    struct dirent* e;
    while ((e = readdir(d))) {
        if (e->d_name[0] == '.') continue;
        char* full = dbg_join_path(path, e->d_name);
        if (!full) { closedir(d); return; }
        walk(full);
        free(full);
    }
    closedir(d);
}
int main(int argc, char** argv) {
    if (dbg_common_option(argc, argv, "du", "[path]")) return 0;
    const char* p = argc > 1 ? argv[1] : ".";
    walk(p);
    char out[32];
    int l = snprintf(out, sizeof out, "%lld\n", total);
    wr(out, (size_t)l);
    return 0;
}
