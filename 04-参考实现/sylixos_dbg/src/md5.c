/* md5.c — 自包含 MD5（RFC 1321），输出 md5sum 同款 "<hex>  <path>"。纯 POSIX，零 fork。
 * 用途：设备端部署完整性校验（devlib.deploy_component）与现场取证。
 * 设计 doc/03-设计/2026-10-16-工具链升级-验收通用化与设备端工具-设计.md §6。
 * Copyright 2026 ACOINFO. */
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

#include "common.h"

typedef struct { uint32_t a, b, c, d; uint64_t len; unsigned char buf[64]; } md5_ctx;

static void wr(const char* s, size_t n) {
    while (n > 0) { ssize_t w = write(1, s, n); if (w <= 0) break; s += w; n -= (size_t)w; }
}

/* 错误信息走 stderr（md5sum 惯例：脚本以 2>/dev/null 静默错误、只看退出码） */
static void wr_err(const char* s, size_t n) {
    while (n > 0) { ssize_t w = write(2, s, n); if (w <= 0) break; s += w; n -= (size_t)w; }
}

static const uint32_t K[64] = {
    0xd76aa478,0xe8c7b756,0x242070db,0xc1bdceee,0xf57c0faf,0x4787c62a,0xa8304613,0xfd469501,
    0x698098d8,0x8b44f7af,0xffff5bb1,0x895cd7be,0x6b901122,0xfd987193,0xa679438e,0x49b40821,
    0xf61e2562,0xc040b340,0x265e5a51,0xe9b6c7aa,0xd62f105d,0x02441453,0xd8a1e681,0xe7d3fbc8,
    0x21e1cde6,0xc33707d6,0xf4d50d87,0x455a14ed,0xa9e3e905,0xfcefa3f8,0x676f02d9,0x8d2a4c8a,
    0xfffa3942,0x8771f681,0x6d9d6122,0xfde5380c,0xa4beea44,0x4bdecfa9,0xf6bb4b60,0xbebfbc70,
    0x289b7ec6,0xeaa127fa,0xd4ef3085,0x04881d05,0xd9d4d039,0xe6db99e5,0x1fa27cf8,0xc4ac5665,
    0xf4292244,0x432aff97,0xab9423a7,0xfc93a039,0x655b59c3,0x8f0ccc92,0xffeff47d,0x85845dd1,
    0x6fa87e4f,0xfe2ce6e0,0xa3014314,0x4e0811a1,0xf7537e82,0xbd3af235,0x2ad7d2bb,0xeb86d391};

static const unsigned char S[64] = {
    7,12,17,22, 7,12,17,22, 7,12,17,22, 7,12,17,22,
    5, 9,14,20, 5, 9,14,20, 5, 9,14,20, 5, 9,14,20,
    4,11,16,23, 4,11,16,23, 4,11,16,23, 4,11,16,23,
    6,10,15,21, 6,10,15,21, 6,10,15,21, 6,10,15,21};

static uint32_t rotl(uint32_t x, int c) { return (x << c) | (x >> (32 - c)); }

static void md5_init(md5_ctx* c) {
    c->a = 0x67452301; c->b = 0xefcdab89; c->c = 0x98badcfe; c->d = 0x10325476; c->len = 0;
}

static void md5_block(md5_ctx* ctx, const unsigned char* p) {
    uint32_t m[16];
    for (int i = 0; i < 16; i++)
        m[i] = (uint32_t)p[4*i] | ((uint32_t)p[4*i+1] << 8) |
               ((uint32_t)p[4*i+2] << 16) | ((uint32_t)p[4*i+3] << 24);
    uint32_t a = ctx->a, b = ctx->b, c = ctx->c, d = ctx->d;
    for (int i = 0; i < 64; i++) {
        uint32_t f; int g;
        if (i < 16)      { f = (b & c) | (~b & d); g = i; }
        else if (i < 32) { f = (d & b) | (~d & c); g = (5*i + 1) & 15; }
        else if (i < 48) { f = b ^ c ^ d;          g = (3*i + 5) & 15; }
        else             { f = c ^ (b | ~d);       g = (7*i) & 15; }
        uint32_t tmp = d; d = c; c = b;
        b = b + rotl(a + f + K[i] + m[g], S[i]); a = tmp;
    }
    ctx->a += a; ctx->b += b; ctx->c += c; ctx->d += d;
}

static void md5_update(md5_ctx* ctx, const unsigned char* data, size_t n) {
    size_t idx = (size_t)(ctx->len & 63);
    ctx->len += n;
    for (size_t i = 0; i < n; i++) {
        ctx->buf[idx++] = data[i];
        if (idx == 64) { md5_block(ctx, ctx->buf); idx = 0; }
    }
}

static void md5_final(md5_ctx* ctx, unsigned char out[16]) {
    uint64_t bits = ctx->len << 3;            /* 先存原始长度（padding 会改 ctx->len） */
    unsigned char pad = 0x80, zero = 0;
    md5_update(ctx, &pad, 1);
    while ((ctx->len & 63) != 56) md5_update(ctx, &zero, 1);
    unsigned char lb[8];
    for (int i = 0; i < 8; i++) lb[i] = (unsigned char)(bits >> (8 * i));
    md5_update(ctx, lb, 8);
    uint32_t w[4] = {ctx->a, ctx->b, ctx->c, ctx->d};
    for (int i = 0; i < 4; i++)
        for (int j = 0; j < 4; j++) out[4*i + j] = (unsigned char)(w[i] >> (8 * j));
}

static int md5_file(const char* path, char hex[33]) {
    int fd = open(path, O_RDONLY);
    if (fd < 0) return -1;
    md5_ctx ctx; md5_init(&ctx);
    unsigned char buf[4096]; ssize_t r;
    while ((r = read(fd, buf, sizeof buf)) > 0) md5_update(&ctx, buf, (size_t)r);
    close(fd);
    if (r < 0) return -1;
    unsigned char d[16]; md5_final(&ctx, d);
    static const char* hx = "0123456789abcdef";
    for (int i = 0; i < 16; i++) { hex[2*i] = hx[d[i] >> 4]; hex[2*i + 1] = hx[d[i] & 15]; }
    hex[32] = '\0';
    return 0;
}

int main(int argc, char** argv) {
    if (dbg_common_option(argc, argv, "md5", "<file>...")) return 0;
    if (argc < 2) { dbg_usage("md5", "<file>..."); return 2; }
    int rc = 0;
    for (int i = 1; i < argc; i++) {
        char hex[33];
        if (md5_file(argv[i], hex) < 0) {
            wr_err("md5: cannot open ", 18);
            wr_err(argv[i], strlen(argv[i]));
            wr_err("\n", 1);
            rc = 1;
            continue;
        }
        wr(hex, 32); wr("  ", 2); wr(argv[i], strlen(argv[i])); wr("\n", 1);
    }
    return rc;
}
