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
int main(int argc, char** argv) {
    int lng = 0;
    const char* path = ".";
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "-l") == 0) lng = 1;
        else path = argv[i];
    }
    struct stat st;
    if (stat(path, &st) == 0 && !S_ISDIR(st.st_mode)) {
        if (lng) { char m[16]; mode_str(st.st_mode, m);
            char line[512]; struct tm* tm = localtime(&st.st_mtime);
            snprintf(line, sizeof line, "%s %ld %ld %ld %s\n", m, (long)st.st_nlink,
                     (long)st.st_uid, (long)st.st_size, path);
            (void)tm; wr(line, strlen(line)); }
        else { wr(path, strlen(path)); wr("\n", 1); }
        return 0;
    }
    DIR* d = opendir(path);
    if (!d) { wr("ls: cannot open\n", 16); return 1; }
    struct dirent* e;
    char full[1024];
    while ((e = readdir(d))) {
        if (e->d_name[0] == '.') continue;
        if (!lng) { wr(e->d_name, strlen(e->d_name)); wr("\n", 1); continue; }
        snprintf(full, sizeof full, "%s/%s", path, e->d_name);
        if (stat(full, &st) != 0) continue;
        char m[16]; mode_str(st.st_mode, m);
        char line[1024];
        snprintf(line, sizeof line, "%s %ld %ld %ld %s\n", m, (long)st.st_nlink,
                 (long)st.st_size, (long)st.st_mtime, e->d_name);
        wr(line, strlen(line));
    }
    closedir(d);
    return 0;
}
