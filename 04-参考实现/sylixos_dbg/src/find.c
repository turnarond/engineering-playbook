/* find.c — 递归按名查找：find <dir> [-name PAT]（* ? 通配）。纯 POSIX，零 fork。
 * 匹配规则与 grep.c 同款（单文件约定：小函数复制）。Copyright 2026 ACOINFO. */
#include <dirent.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include "common.h"

static void wr(const char* s, size_t n) {
    while (n > 0) { ssize_t w = write(1, s, n); if (w <= 0) break; s += w; n -= (size_t)w; }
}

/* 通配匹配: '*' 任意串(含空) '?' 单字符；其余字面比较。
 * 双指针回溯，避免多 '*' 模式在长文件名上指数级递归。 */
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

static void walk(const char* path, const char* pat, int use_wild) {
    DIR* d = opendir(path);
    if (!d) return;                        /* 非目录/无权限：静默跳过（find 惯例） */
    struct dirent* e;
    while ((e = readdir(d))) {
        if (!strcmp(e->d_name, ".") || !strcmp(e->d_name, "..")) continue;
        size_t pl = strlen(path);
        size_t nl = strlen(e->d_name);
        int slash = !(pl && path[pl-1] == '/');
        char* child = malloc(pl + (size_t)slash + nl + 1);
        if (!child) { closedir(d); return; }
        memcpy(child, path, pl);
        size_t at = pl;
        if (slash) child[at++] = '/';
        memcpy(child + at, e->d_name, nl);
        child[at + nl] = '\0';
        int hit = use_wild ? wmatch(pat, e->d_name) : (strstr(e->d_name, pat) != NULL);
        if (hit) { wr(child, strlen(child)); wr("\n", 1); }
        walk(child, pat, use_wild);
        free(child);
    }
    closedir(d);
}

int main(int argc, char** argv) {
    if (dbg_common_option(argc, argv, "find", "<dir> [-name PAT]")) return 0;
    const char *dir = NULL, *pat = "*";
    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "-name") && i + 1 < argc) pat = argv[++i];
        else if (!dir) dir = argv[i];
    }
    if (!dir) { dbg_usage("find", "<dir> [-name PAT]"); return 2; }
    DIR* d0 = opendir(dir);
    if (!d0) { dbg_err("find: cannot open dir\n"); return 1; }
    closedir(d0);
    int use_wild = strchr(pat, '*') || strchr(pat, '?');
    walk(dir, pat, use_wild);
    return 0;
}
