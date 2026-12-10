/* wc.c — 行/词/字节计数：wc [-l] [-c] [-w] <file>...（无选项=三列全出）。纯 POSIX，零 fork。
 * Copyright 2026 ACOINFO. */
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

#include "common.h"

static void wr(const char* s, size_t n) {
    while (n > 0) { ssize_t w = write(1, s, n); if (w <= 0) break; s += w; n -= (size_t)w; }
}

/* 错误信息走 stderr（与 md5 同口径；POSIX wc 惯例） */
static void wr_err(const char* s, size_t n) {
    while (n > 0) { ssize_t w = write(2, s, n); if (w <= 0) break; s += w; n -= (size_t)w; }
}

static int count_file(const char* path, long* lines, long* words, long* bytes) {
    int fd = open(path, O_RDONLY);
    if (fd < 0) return -1;
    *lines = *words = *bytes = 0;
    char buf[4096]; ssize_t r; int in_word = 0;
    while ((r = read(fd, buf, sizeof buf)) > 0) {
        *bytes += r;
        for (ssize_t i = 0; i < r; i++) {
            char c = buf[i];
            if (c == '\n') (*lines)++;
            int ws = (c == ' ' || c == '\t' || c == '\n' || c == '\r' ||
                      c == '\v' || c == '\f');
            if (!ws && !in_word) { (*words)++; in_word = 1; }
            else if (ws) in_word = 0;
        }
    }
    close(fd);
    return r < 0 ? -1 : 0;
}

static int is_opt(const char* s) {
    return !strcmp(s, "-l") || !strcmp(s, "-w") || !strcmp(s, "-c");
}

static void emit(long l, long w, long b, int show_l, int show_w, int show_b, const char* tail) {
    char out[128]; int o = 0;
    int n;
    if (show_l) { n = snprintf(out + o, sizeof out - (size_t)o, "%ld ", l); if (n > 0) o += n; }
    if (show_w) { n = snprintf(out + o, sizeof out - (size_t)o, "%ld ", w); if (n > 0) o += n; }
    if (show_b) { n = snprintf(out + o, sizeof out - (size_t)o, "%ld ", b); if (n > 0) o += n; }
    if (o >= (int)sizeof out) o = (int)sizeof out - 1;
    if (o > 0) wr(out, (size_t)o);
    /* 文件名单独写，超长路径不经过固定小缓冲 */
    wr(tail, strlen(tail));
    wr("\n", 1);
}

int main(int argc, char** argv) {
    if (dbg_common_option(argc, argv, "wc", "[-l] [-c] [-w] <file>...")) return 0;
    int show_l = 0, show_w = 0, show_b = 0, any = 0;
    int nfiles = 0;
    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "-l")) { show_l = any = 1; }
        else if (!strcmp(argv[i], "-w")) { show_w = any = 1; }
        else if (!strcmp(argv[i], "-c")) { show_b = any = 1; }
        else nfiles++;
    }
    if (!any) show_l = show_w = show_b = 1;
    if (nfiles == 0) { dbg_usage("wc", "[-l] [-c] [-w] <file>..."); return 2; }
    long tl = 0, tw = 0, tb = 0; int rc = 0;
    for (int i = 1; i < argc; i++) {
        if (is_opt(argv[i])) continue;
        long l, w, b;
        if (count_file(argv[i], &l, &w, &b) < 0) {
            wr_err("wc: cannot open ", 17);
            wr_err(argv[i], strlen(argv[i]));
            wr_err("\n", 1);
            rc = 1;
            continue;
        }
        emit(l, w, b, show_l, show_w, show_b, argv[i]);
        tl += l; tw += w; tb += b;
    }
    if (nfiles > 1) emit(tl, tw, tb, show_l, show_w, show_b, "total");
    return rc;
}
