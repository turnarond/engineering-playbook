/* du.c — 目录/文件总字节（递归）。纯 POSIX。Copyright 2026 ACOINFO. */
#include <dirent.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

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
    char full[2048];
    while ((e = readdir(d))) {
        if (e->d_name[0] == '.') continue;
        snprintf(full, sizeof full, "%s/%s", path, e->d_name);
        walk(full);
    }
    closedir(d);
}
int main(int argc, char** argv) {
    const char* p = argc > 1 ? argv[1] : ".";
    walk(p);
    char out[32];
    int l = snprintf(out, sizeof out, "%lld\n", total);
    wr(out, (size_t)l);
    return 0;
}
