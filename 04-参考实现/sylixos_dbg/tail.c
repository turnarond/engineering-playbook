/* tail.c — SylixOS/通用调试工具：输出文件末尾 N 行；-f 轮询增量。
 * 纯 POSIX（open/read/lseek/write），零 fork。Copyright (c) 2026 ACOINFO. */
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static void wr(const char* s, size_t n) {
    while (n > 0) { ssize_t w = write(1, s, n); if (w <= 0) break; s += w; n -= (size_t)w; }
}
static void wrstr(const char* s) { wr(s, strlen(s)); }

int main(int argc, char** argv) {
    int n = 10, follow = 0;
    const char* file = NULL;
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "-n") == 0 && i + 1 < argc) { n = atoi(argv[++i]); }
        else if (strcmp(argv[i], "-f") == 0) { follow = 1; }
        else if (argv[i][0] != '-' || strcmp(argv[i], "-") == 0) { file = argv[i]; }
    }
    if (!file) { wrstr("usage: tail [-n N] [-f] <file>\n"); return 1; }
    if (n < 0) n = 0;
    int fd = open(file, O_RDONLY);
    if (fd < 0) { wrstr("tail: cannot open "); wrstr(file); wrstr("\n"); return 1; }
    char* buf = malloc(65536);
    if (!buf) return 1;
    /* 行收集: 从尾部回读，按行边界取末 n 行 */
    long long total = lseek(fd, 0, SEEK_END);
    long long pos = total;
    int lines = 0, need = n;
    long long start = 0;
    /* 若 n==0 直接输出空（见下——need>0 才转储） */
    if (need > 0 && total > 0) {
        /* 从尾向前按块读，统计换行数；EOF 前无尾换行视为一行边界（评审 I-2） */
        char last = 0;
        if (lseek(fd, total - 1, SEEK_SET) >= 0 && read(fd, &last, 1) == 1 && last != '\n') lines = 1;
        long long chunk = 4096;
        while (pos > 0 && lines <= need) {
            long long rd = pos > chunk ? chunk : pos;
            pos -= rd;
            if (lseek(fd, pos, SEEK_SET) < 0) break;
            ssize_t got = read(fd, buf, (size_t)rd);
            if (got <= 0) break;
            for (ssize_t i = got - 1; i >= 0; i--) {
                if (buf[i] == '\n') {
                    lines++;
                    if (lines > need) { start = pos + i + 1; pos = -1; break; }
                }
            }
        }
        if (pos >= 0) start = 0; /* 全文件不足 n 行 */
    }
    /* -n 0: 跳过转储，输出空直达 -f 轮询/退出（评审 I-1） */
    ssize_t r;
    if (need > 0) {
        if (lseek(fd, start, SEEK_SET) < 0) return 1;
        while ((r = read(fd, buf, 65536)) > 0) wr(buf, (size_t)r);
    }
    if (!follow) { free(buf); close(fd); return 0; }
    /* -f: 轮询增量（文件可能被轮转——按名重开容忍 ENOENT）。
     * buf 在轮询循环内持续使用，随进程退出由内核回收——不在循环后 free。 */
    for (;;) {
        long long cur = lseek(fd, 0, SEEK_CUR);
        long long end = lseek(fd, 0, SEEK_END);
        if (end < cur) { close(fd); fd = open(file, O_RDONLY); if (fd < 0) { sleep(1); continue; } cur = 0; end = lseek(fd, 0, SEEK_END); }
        if (end > cur) {
            if (lseek(fd, cur, SEEK_SET) < 0) break;
            while ((r = read(fd, buf, 65536)) > 0) wr(buf, (size_t)r);
        }
        sleep(1);
    }
}
