/* grep.c — 子串 + * / ? 简单通配匹配。纯 POSIX，零 fork。
 * 设计决策：SylixOS libc 未见 regex.h——正则二期（见设计 §3）。Copyright 2026 ACOINFO. */
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include "common.h"

static void wr(const char* s, size_t n) {
    while (n > 0) { ssize_t w = write(1, s, n); if (w <= 0) break; s += w; n -= (size_t)w; }
}
/* 通配匹配: '*' 任意串(含空) '?' 单字符；其余字面比较。
 * 双指针回溯，避免多 '*' 模式在长行上指数级递归。 */
static int wmatch(const char* pat, const char* s) {
    const char* star = NULL;
    const char* retry = NULL;
    while (*s) {
        if (*pat == '?' || *pat == *s) { pat++; s++; }
        else if (*pat == '*') { star = pat++; retry = s; }
        else if (star) { pat = star + 1; s = ++retry; }
        else return 0;
    }
    while (*pat == '*') pat++;
    return *pat == '\0';
}
static int has_wild(const char* p) { return strchr(p, '*') || strchr(p, '?'); }

/* 判定并输出一行；line 必须以 NUL 结尾，len 不含结尾 NUL。 */
static void emit_match(const char* line, size_t len, int lineno,
                       const char* pat, int wild, int num, int inv, int cnt,
                       int* matches) {
    int hit = wild ? wmatch(pat, line) : (strstr(line, pat) != NULL);
    if (inv) hit = !hit;
    if (!hit) return;
    (*matches)++;
    if (cnt) return;
    if (num) {
        char prefix[32];
        int n = snprintf(prefix, sizeof prefix, "%d:", lineno);
        if (n > 0) wr(prefix, (size_t)n < sizeof prefix ? (size_t)n : sizeof prefix - 1);
    }
    wr(line, len);
    wr("\n", 1);
}

int main(int argc, char** argv) {
    if (dbg_common_option(argc, argv, "grep", "[-n] [-v] [-c] <PAT> <file>")) return 0;
    int num = 0, inv = 0, cnt = 0;
    const char *pat = NULL, *file = NULL;
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "-n") == 0) num = 1;
        else if (strcmp(argv[i], "-v") == 0) inv = 1;
        else if (strcmp(argv[i], "-c") == 0) cnt = 1;
        else if (!pat) pat = argv[i];
        else if (!file) file = argv[i];
    }
    if (!pat || !file) { dbg_usage("grep", "[-n] [-v] [-c] <PAT> <file>"); return 2; }
    int fd = open(file, O_RDONLY);
    if (fd < 0) { dbg_err("grep: cannot open\n"); return 1; }
    char buf[4096];
    size_t cap = 4096, ll = 0;
    char* line = malloc(cap);
    if (!line) { close(fd); return 1; }
    ssize_t r;
    int lineno = 0, matches = 0;
    int wild = has_wild(pat);
    while ((r = read(fd, buf, sizeof buf)) > 0) {
        for (ssize_t i = 0; i < r; i++) {
            if (buf[i] == '\n') {
                line[ll] = '\0';
                emit_match(line, ll, ++lineno, pat, wild, num, inv, cnt, &matches);
                ll = 0;
                continue;
            }
            if (ll + 1 >= cap) {
                if (cap > (size_t)-1 / 2) { free(line); close(fd); return 1; }
                char* grown = realloc(line, cap * 2);
                if (!grown) { free(line); close(fd); return 1; }
                line = grown;
                cap *= 2;
            }
            line[ll++] = buf[i];
        }
    }
    if (ll > 0) { /* 无尾换行的最后一行 */
        line[ll] = '\0';
        emit_match(line, ll, lineno + 1, pat, wild, num, inv, cnt, &matches);
    }
    free(line);
    close(fd);
    if (cnt) { char c[16]; int l = snprintf(c, sizeof c, "%d\n", matches); wr(c, (size_t)l); }
    return matches > 0 ? 0 : 1;
}
