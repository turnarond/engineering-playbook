/* tail.c — SylixOS/通用调试工具：输出文件末尾 N 行；-f 轮询增量。
 * 纯 POSIX（open/read/lseek/write），零 fork。Copyright (c) 2026 ACOINFO. */
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#include "common.h"

static void wr(const char* s, size_t n) {
    while (n > 0) { ssize_t w = write(1, s, n); if (w <= 0) break; s += w; n -= (size_t)w; }
}

int main(int argc, char** argv) {
    if (dbg_common_option(argc, argv, "tail", "[-n N] [-f] <file>")) return 0;
    int n = 10, follow = 0;
    const char* file = NULL;
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "-n") == 0 && i + 1 < argc) { n = atoi(argv[++i]); }
        else if (strcmp(argv[i], "-f") == 0) { follow = 1; }
        else if (argv[i][0] != '-' || strcmp(argv[i], "-") == 0) { file = argv[i]; }
    }
    if (!file) { dbg_usage("tail", "[-n N] [-f] <file>"); return 2; }
    if (n < 0) n = 0;
    int fd = open(file, O_RDONLY);
    if (fd < 0) { dbg_err("tail: cannot open "); dbg_err(file); dbg_err("\n"); return 1; }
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
    /* -f: 轮询增量。按 (st_dev, st_ino) 检测轮转：日志被 rename 后新建时，
     * 旧 fd 仍指向旧 inode，必须按名重开才能跟上新文件；打开失败则保持
     * fd=-1 并在下一轮重试（不可用失效 fd 继续 lseek）。
     * buf 随进程退出由内核回收——不在无限循环后 free。 */
    for (;;) {
        if (fd < 0) {
            fd = open(file, O_RDONLY);
            if (fd < 0) { sleep(1); continue; }
        } else {
            struct stat st_fd, st_path;
            if (fstat(fd, &st_fd) == 0 && stat(file, &st_path) == 0 &&
                (st_fd.st_dev != st_path.st_dev || st_fd.st_ino != st_path.st_ino)) {
                close(fd);
                fd = open(file, O_RDONLY);
                if (fd < 0) { sleep(1); continue; }
            }
        }
        long long cur = lseek(fd, 0, SEEK_CUR);
        long long end = lseek(fd, 0, SEEK_END);
        if (cur < 0 || end < 0) {
            close(fd); fd = -1; sleep(1); continue;
        }
        if (end < cur) {                       /* 同 inode 截断：从头读 */
            if (lseek(fd, 0, SEEK_SET) < 0) { close(fd); fd = -1; sleep(1); continue; }
            cur = 0;
        }
        if (end > cur) {
            if (lseek(fd, cur, SEEK_SET) < 0) { close(fd); fd = -1; sleep(1); continue; }
            while ((r = read(fd, buf, 65536)) > 0) wr(buf, (size_t)r);
        }
        sleep(1);
    }
}
