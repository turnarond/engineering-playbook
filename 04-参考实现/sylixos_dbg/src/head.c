/* head.c — 输出文件前 N 行。纯 POSIX，零 fork。Copyright (c) 2026 ACOINFO. */
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include "common.h"

static void wr(const char* s, size_t n) {
    while (n > 0) { ssize_t w = write(1, s, n); if (w <= 0) break; s += w; n -= (size_t)w; }
}
int main(int argc, char** argv) {
    if (dbg_common_option(argc, argv, "head", "[-n N] <file>")) return 0;
    int n = 10;
    const char* file = NULL;
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "-n") == 0 && i + 1 < argc) n = atoi(argv[++i]);
        else if (argv[i][0] != '-') file = argv[i];
    }
    if (!file) { dbg_usage("head", "[-n N] <file>"); return 2; }
    int fd = open(file, O_RDONLY);
    if (fd < 0) { dbg_err("head: cannot open\n"); return 1; }
    char buf[4096];
    int lines = 0;
    ssize_t r;
    while ((r = read(fd, buf, sizeof buf)) > 0 && lines < n) {
        for (ssize_t i = 0; i < r; i++) {
            if (lines >= n) break;
            wr(buf + i, 1);
            if (buf[i] == '\n') lines++;
        }
    }
    close(fd);
    return 0;
}
