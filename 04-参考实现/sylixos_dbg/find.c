/* find.c — 递归按名查找：find <dir> [-name PAT]（* ? 通配）。纯 POSIX，零 fork。
 * 匹配规则与 grep.c 同款（单文件约定：小函数复制）。Copyright 2026 ACOINFO. */
#include <dirent.h>
#include <stdio.h>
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

static void walk(const char* path, const char* pat, int use_wild) {
    DIR* d = opendir(path);
    if (!d) return;                        /* 非目录/无权限：静默跳过（find 惯例） */
    struct dirent* e;
    while ((e = readdir(d))) {
        if (!strcmp(e->d_name, ".") || !strcmp(e->d_name, "..")) continue;
        char child[4096];
        size_t pl = strlen(path);
        int n = snprintf(child, sizeof child, "%s%s%s", path,
                         (pl && path[pl-1] == '/') ? "" : "/", e->d_name);
        if (n <= 0 || n >= (int)sizeof child) continue;   /* 路径超长：跳过单条 */
        int hit = use_wild ? wmatch(pat, e->d_name) : (strstr(e->d_name, pat) != NULL);
        if (hit) { wr(child, strlen(child)); wr("\n", 1); }
        walk(child, pat, use_wild);
    }
    closedir(d);
}

int main(int argc, char** argv) {
    const char *dir = NULL, *pat = "*";
    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "-name") && i + 1 < argc) pat = argv[++i];
        else if (!dir) dir = argv[i];
    }
    if (!dir) { wr("usage: find <dir> [-name PAT]\n", 27); return 1; }
    DIR* d0 = opendir(dir);
    if (!d0) { wr("find: cannot open dir\n", 22); return 1; }
    closedir(d0);
    int use_wild = strchr(pat, '*') || strchr(pat, '?');
    walk(dir, pat, use_wild);
    return 0;
}
