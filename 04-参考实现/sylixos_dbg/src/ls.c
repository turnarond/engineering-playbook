/* ls.c — 目录/文件列表；-l 长格式。纯 POSIX（opendir/readdir/stat）。Copyright 2026 ACOINFO. */
#include <dirent.h>
#include <fcntl.h>
#include <grp.h>
#include <pwd.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

#include "common.h"

static void wr(const char* s, size_t n) {
    while (n > 0) { ssize_t w = write(1, s, n); if (w <= 0) break; s += w; n -= (size_t)w; }
}
static char mode_str(mode_t m, char* out) { /* drwxr-xr-x */
    out[0] = S_ISDIR(m) ? 'd' : S_ISREG(m) ? '-' : S_ISLNK(m) ? 'l' : '?';
    out[1] = (m & S_IRUSR) ? 'r' : '-'; out[2] = (m & S_IWUSR) ? 'w' : '-';
    out[3] = (m & S_IXUSR) ? 'x' : '-'; out[4] = (m & S_IRGRP) ? 'r' : '-';
    out[5] = (m & S_IWGRP) ? 'w' : '-'; out[6] = (m & S_IXGRP) ? 'x' : '-';
    out[7] = (m & S_IROTH) ? 'r' : '-'; out[8] = (m & S_IWOTH) ? 'w' : '-';
    out[9] = (m & S_IXOTH) ? 'x' : '-'; out[10] = '\0';
    return out[0];
}
static void fmt_time(time_t t, char* out, size_t n) { /* YYYY-MM-DD HH:MM */
    struct tm* tm = localtime(&t);
    if (!tm || strftime(out, n, "%Y-%m-%d %H:%M", tm) == 0)
        snprintf(out, n, "1970-01-01 00:00");
}
/* 动态生成 -l 行，避免长路径被固定缓冲截断。
 * with_uid=1: 文件行 mode nlink uid size time path
 * with_uid=0: 目录行 mode nlink size time name */
static void emit_long(int with_uid, const char* m, long nlink, long uid,
                     long size, const char* ts, const char* name) {
    size_t cap = 256;
    char* line = malloc(cap);
    if (!line) return;
    int n = with_uid
        ? snprintf(line, cap, "%s %ld %ld %ld %s %s\n", m, nlink, uid, size, ts, name)
        : snprintf(line, cap, "%s %ld %ld %s %s\n", m, nlink, size, ts, name);
    if (n < 0) { free(line); return; }
    if ((size_t)n >= cap) {                 /* 超长行：按需扩容后重写 */
        size_t need = (size_t)n + 1;
        char* grown = realloc(line, need);
        if (!grown) { free(line); return; }
        line = grown;
        if (with_uid)
            snprintf(line, need, "%s %ld %ld %ld %s %s\n",
                     m, nlink, uid, size, ts, name);
        else
            snprintf(line, need, "%s %ld %ld %s %s\n",
                     m, nlink, size, ts, name);
    }
    wr(line, strlen(line));
    free(line);
}
int main(int argc, char** argv) {
    if (dbg_common_option(argc, argv, "ls", "[-l] [path]")) return 0;
    int lng = 0;
    const char* path = ".";
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "-l") == 0) lng = 1;
        else path = argv[i];
    }
    struct stat st;
    if (stat(path, &st) == 0 && !S_ISDIR(st.st_mode)) {
        if (lng) { char m[16]; mode_str(st.st_mode, m);
            char ts[32]; fmt_time(st.st_mtime, ts, sizeof ts);
            emit_long(1, m, (long)st.st_nlink, (long)st.st_uid,
                      (long)st.st_size, ts, path); }
        else { wr(path, strlen(path)); wr("\n", 1); }
        return 0;
    }
    DIR* d = opendir(path);
    if (!d) { dbg_err("ls: cannot open\n"); return 1; }
    struct dirent* e;
    while ((e = readdir(d))) {
        if (e->d_name[0] == '.') continue;
        if (!lng) { wr(e->d_name, strlen(e->d_name)); wr("\n", 1); continue; }
        char* full = dbg_join_path(path, e->d_name);
        if (!full) { closedir(d); return 1; }
        if (stat(full, &st) == 0) {
            char m[16]; mode_str(st.st_mode, m);
            char ts[32]; fmt_time(st.st_mtime, ts, sizeof ts);
            emit_long(0, m, (long)st.st_nlink, 0,
                      (long)st.st_size, ts, e->d_name);
        }
        free(full);
    }
    closedir(d);
    return 0;
}
