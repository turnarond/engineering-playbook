/* common.h — SylixOS 通用调试工具公共声明与小型内联实现。
 * 约定：正常数据写 stdout，错误写 stderr；成功 0、运行时错误 1、用法错误 2。
 * 版本号由 Makefile 从 VERSION 注入 -DSYLIXOS_DBG_VERSION="x.y.z"。
 * Copyright (c) 2026 ACOINFO. */
#ifndef SYLIXOS_DBG_COMMON_H
#define SYLIXOS_DBG_COMMON_H

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#ifndef SYLIXOS_DBG_VERSION
#define SYLIXOS_DBG_VERSION "0.0.0-dev"
#endif

/* 向 fd 全量写入 n 字节；返回实际写入的字节数（失败时小于 n）。 */
static inline size_t dbg_wr(int fd, const char *s, size_t n) {
    size_t done = 0;
    while (done < n) {
        ssize_t w = write(fd, s + done, n - done);
        if (w <= 0) break;
        done += (size_t)w;
    }
    return done;
}

/* 向 stderr 输出字符串；返回实际写入的字节数。 */
static inline size_t dbg_err(const char *s) {
    return dbg_wr(2, s, strlen(s));
}

/* 向指定 fd 输出 "<name> <usage>" 用法行（前导 "usage: "）。 */
static inline void dbg_usage_fd(int fd, const char *name, const char *usage) {
    char line[512];
    int n = snprintf(line, sizeof line, "usage: %s %s\n", name, usage ? usage : "");
    if (n > 0) {
        size_t len = (size_t)n < sizeof line ? (size_t)n : sizeof line - 1;
        dbg_wr(fd, line, len);
    }
}

/* 用法错误：输出到 stderr。 */
static inline void dbg_usage(const char *name, const char *usage) {
    dbg_usage_fd(2, name, usage);
}

/* 返回 "sylixos-dbg <版本>"（不含换行）。 */
static inline const char *dbg_version(void) {
    return "sylixos-dbg " SYLIXOS_DBG_VERSION;
}

static inline int dbg_is_help(const char *arg) {
    return strcmp(arg, "-h") == 0 || strcmp(arg, "--help") == 0;
}

static inline int dbg_is_version(const char *arg) {
    return strcmp(arg, "--version") == 0;
}

/* 动态拼接目录与文件名（自动补 '/'）；失败返回 NULL，调用方负责 free。 */
static inline char *dbg_join_path(const char *dir, const char *name) {
    size_t dl = strlen(dir);
    size_t nl = strlen(name);
    int slash = !(dl > 0 && dir[dl - 1] == '/');
    char *out = malloc(dl + (size_t)slash + nl + 1);
    if (!out) return NULL;
    memcpy(out, dir, dl);
    size_t at = dl;
    if (slash) out[at++] = '/';
    memcpy(out + at, name, nl);
    out[at + nl] = '\0';
    return out;
}

/* 处理所有工具共用的 -h/--help 与 --version。
 * 命中时向 stdout 打印并返回 1（调用方应 return 0）；未命中返回 0。 */
static inline int dbg_common_option(int argc, char **argv,
                                    const char *name, const char *usage) {
    for (int i = 1; i < argc; i++) {
        if (dbg_is_help(argv[i])) {
            dbg_usage_fd(1, name, usage);
            return 1;
        }
        if (dbg_is_version(argv[i])) {
            const char *v = dbg_version();
            dbg_wr(1, v, strlen(v));
            dbg_wr(1, "\n", 1);
            return 1;
        }
    }
    return 0;
}

#endif /* SYLIXOS_DBG_COMMON_H */
