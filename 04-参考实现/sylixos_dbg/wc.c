/* wc.c — 行/词/字节计数：wc [-l] [-c] [-w] <file>...（无选项=三列全出）。纯 POSIX，零 fork。
 * Copyright 2026 ACOINFO. */
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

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

static void emit(long l, long w, long b, int show_l, int show_w, int show_b, const char* tail) {
    char out[256]; int o = 0;
    if (show_l) o += snprintf(out + o, sizeof out - (size_t)o, "%ld ", l);
    if (show_w) o += snprintf(out + o, sizeof out - (size_t)o, "%ld ", w);
    if (show_b) o += snprintf(out + o, sizeof out - (size_t)o, "%ld ", b);
    snprintf(out + o, sizeof out - (size_t)o, "%s\n", tail);
    /* snprintf 返回“应写长度”，截断时大于实写量——按 NUL 终止的实际内容收口，
     * 防越界读（2026-10-16 终审：超长路径实测栈垃圾外溢） */
    wr(out, strlen(out));
}

int main(int argc, char** argv) {
    int show_l = 0, show_w = 0, show_b = 0, any = 0;
    const char* files[64]; int nfiles = 0;
    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "-l")) { show_l = any = 1; }
        else if (!strcmp(argv[i], "-w")) { show_w = any = 1; }
        else if (!strcmp(argv[i], "-c")) { show_b = any = 1; }
        else if (nfiles < 64) files[nfiles++] = argv[i];
    }
    if (!any) show_l = show_w = show_b = 1;
    if (nfiles == 0) { wr("usage: wc [-l] [-c] [-w] <file>...\n", 31); return 1; }
    long tl = 0, tw = 0, tb = 0; int rc = 0;
    for (int i = 0; i < nfiles; i++) {
        long l, w, b;
        if (count_file(files[i], &l, &w, &b) < 0) {
            wr_err("wc: cannot open ", 17);
            wr_err(files[i], strlen(files[i]));
            wr_err("\n", 1);
            rc = 1;
            continue;
        }
        emit(l, w, b, show_l, show_w, show_b, files[i]);
        tl += l; tw += w; tb += b;
    }
    if (nfiles > 1) emit(tl, tw, tb, show_l, show_w, show_b, "total");
    return rc;
}
