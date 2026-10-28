/* grep.c — 子串 + * / ? 简单通配匹配。纯 POSIX，零 fork。
 * 设计决策：SylixOS libc 未见 regex.h——正则二期（见设计 §3）。Copyright 2026 ACOINFO. */
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static void wr(const char* s, size_t n) {
    while (n > 0) { ssize_t w = write(1, s, n); if (w <= 0) break; s += w; n -= (size_t)w; }
}
/* 通配匹配: '*' 任意串(含空) '?' 单字符；其余字面比较 */
static int wmatch(const char* pat, const char* s) {
    for (;;) {
        if (*pat == '*') {
            while (*pat == '*') pat++;
            if (!*pat) return 1;
            for (const char* p = s;; p++) {
                if (wmatch(pat, p)) return 1;
                if (!*p) return 0;
            }
        }
        if (*pat == '?') { if (!*s) return 0; pat++; s++; continue; }
        if (*pat != *s) return 0;
        if (!*pat) return 1;
        pat++; s++;
    }
}
static int has_wild(const char* p) { return strchr(p, '*') || strchr(p, '?'); }

int main(int argc, char** argv) {
    int num = 0, inv = 0, cnt = 0;
    const char *pat = NULL, *file = NULL;
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "-n") == 0) num = 1;
        else if (strcmp(argv[i], "-v") == 0) inv = 1;
        else if (strcmp(argv[i], "-c") == 0) cnt = 1;
        else if (!pat) pat = argv[i];
        else if (!file) file = argv[i];
    }
    if (!pat || !file) { wr("usage: grep [-n] [-v] [-c] <PAT> <file>\n", 40); return 1; }
    int fd = open(file, O_RDONLY);
    if (fd < 0) { wr("grep: cannot open\n", 18); return 1; }
    char buf[4096];
    char line[4096];
    size_t ll = 0;
    ssize_t r;
    int lineno = 0, matches = 0;
    int wild = has_wild(pat);
    while ((r = read(fd, buf, sizeof buf)) > 0) {
        for (ssize_t i = 0; i < r; i++) {
            if (buf[i] == '\n' || ll >= sizeof line - 1) {
                line[ll] = '\0'; ll = 0; lineno++;
                int hit = wild ? wmatch(pat, line) : (strstr(line, pat) != NULL);
                if (inv) hit = !hit;
                if (hit) {
                    matches++;
                    if (!cnt) {
                        char out[4200];
                        int o = 0;
                        if (num) o += snprintf(out + o, sizeof out - (size_t)o, "%d:", lineno);
                        if (o < (int)sizeof out - (int)strlen(line) - 1) {
                            memcpy(out + o, line, strlen(line)); o += (int)strlen(line);
                            out[o++] = '\n';
                        }
                        wr(out, (size_t)o);
                    }
                }
            } else line[ll++] = buf[i];
        }
    }
    if (ll > 0) { /* 无尾换行的最后一行 */ line[ll] = '\0';
        int hit = wild ? wmatch(pat, line) : (strstr(line, pat) != NULL);
        if (inv) hit = !hit;
        if (hit) { matches++; if (!cnt) { char out[4200]; int o = 0;
            if (num) o += snprintf(out + o, sizeof out - (size_t)o, "%d:", lineno + 1);
            memcpy(out + o, line, strlen(line)); o += (int)strlen(line); out[o++] = '\n';
            wr(out, (size_t)o); } }
    }
    close(fd);
    if (cnt) { char c[16]; int l = snprintf(c, sizeof c, "%d\n", matches); wr(c, (size_t)l); }
    return matches > 0 ? 0 : 1;
}
