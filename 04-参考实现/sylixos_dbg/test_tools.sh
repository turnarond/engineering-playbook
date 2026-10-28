#!/usr/bin/env bash
# 工具共享断言: host 编译产物在 build_tools/（Makefile 输出）
set -u
B=build_tools
PASS=0; FAIL=0
assert_eq() { # 描述 期望 实际
  if [ "$2" = "$3" ]; then PASS=$((PASS+1)); else FAIL=$((FAIL+1)); echo "FAIL: $1"; echo "  expect: $2"; echo "  actual: $3"; fi
}
# ── tail ──
# 注：连接原语用 awk 实现 '..' 连接（tr 为 1:1 字符翻译，'..' 语义需按行追加）
seq 1 20 > /tmp/t_f.txt
assert_eq "tail 默认 10 行" "11..12..13..14..15..16..17..18..19..20" "$($B/tail /tmp/t_f.txt | awk '{printf "%s..", $0}' | sed 's/\.\.$//')"
assert_eq "tail -n 3" "18..19..20" "$($B/tail -n 3 /tmp/t_f.txt | awk '{printf "%s..", $0}' | sed 's/\.\.$//')"
: > /tmp/t_empty.txt
assert_eq "tail 空文件" "" "$($B/tail /tmp/t_empty.txt 2>/dev/null; echo x | head -c0)"
assert_eq "tail 空文件2" "" "$($B/tail /tmp/t_empty.txt)"
assert_eq "tail 不存在文件退出码" "1" "$($B/tail /tmp/t_nope.txt >/dev/null 2>&1; echo $?)"
# ── head ──
assert_eq "head 默认 10 行" "1..2..3..4..5..6..7..8..9..10" "$($B/head /tmp/t_f.txt | awk '{printf "%s..", $0}' | sed 's/\.\.$//')"
assert_eq "head -n 3" "1..2..3" "$($B/head -n 3 /tmp/t_f.txt | awk '{printf "%s..", $0}' | sed 's/\.\.$//')"
assert_eq "head 不存在文件退出码" "1" "$($B/head /tmp/t_nope.txt >/dev/null 2>&1; echo $?)"
# ── grep（子串/通配）──
printf 'apple\napricot\nbanana\ncherry\n' > /tmp/t_g.txt
assert_eq "grep 子串" "banana" "$($B/grep ana /tmp/t_g.txt)"
assert_eq "grep -n 行号" "3:banana" "$($B/grep -n ana /tmp/t_g.txt)"
assert_eq "grep -v 反转" "apple..apricot..cherry" "$($B/grep -v ana /tmp/t_g.txt | awk '{printf "%s..", $0}' | sed 's/\.\.$//')"
assert_eq "grep 通配 *" "apple..apricot" "$($B/grep 'ap*' /tmp/t_g.txt | awk '{printf "%s..", $0}' | sed 's/\.\.$//')"
assert_eq "grep -c 计数" "1" "$($B/grep -c ana /tmp/t_g.txt)"
assert_eq "grep 无命中退出码" "1" "$($B/grep zzz /tmp/t_g.txt >/dev/null 2>&1; echo $?)"
# ── ls ──
mkdir -p /tmp/t_ls && touch /tmp/t_ls/a.txt && echo hi > /tmp/t_ls/b.log
assert_eq "ls 无参列名" "a.txt..b.log" "$($B/ls /tmp/t_ls | sort | awk '{printf "%s..", $0}' | sed 's/\.\.$//')"
out=$($B/ls -l /tmp/t_ls/b.log)
assert_eq "ls -l 含文件名" "b.log" "$(echo "$out" | grep -o b.log)"
assert_eq "ls -l 含大小列" "3" "$(echo "$out" | awk '{print $4}')"
# ── du ──
mkdir -p /tmp/t_du/sub && dd if=/dev/zero of=/tmp/t_du/f.bin bs=1024 count=4 2>/dev/null
assert_eq "du 递归含子目录(>=4096)" "1" "$([ "$($B/du /tmp/t_du)" -ge 4096 ] && echo 1)"
# ── df ──
out=$($B/df /tmp)
assert_eq "df 输出两行" "2" "$(echo "$out" | wc -l)"
assert_eq "df total>avail>=0" "1" "$(echo "$out" | awk 'NR==1{t=$1} NR==2{a=$1} END{print (t>0 && a>=0 && a<=t)?1:0}')"
# ── tail 边界（评审 I-1/I-2）──
assert_eq "tail -n 0 输出空" "" "$($B/tail -n 0 /tmp/t_f.txt)"
printf '1\n2\n3\n4\n5' > /tmp/t_nonewline.txt
assert_eq "tail 无尾换行 -n 2 末两行" "4..5" "$($B/tail -n 2 /tmp/t_nonewline.txt | awk '{printf "%s..", $0}' | sed 's/\.\.$//')"
# ── md5（RFC 1321；与 host md5sum 对照为权威判据）──
printf 'abc' > /tmp/t_md5a.txt
assert_eq "md5 RFC 向量 abc" "900150983cd24fb0d6963f7d28e17f72  /tmp/t_md5a.txt" "$($B/md5 /tmp/t_md5a.txt)"
: > /tmp/t_md5e.txt
assert_eq "md5 空文件" "d41d8cd98f00b204e9800998ecf8427e  /tmp/t_md5e.txt" "$($B/md5 /tmp/t_md5e.txt)"
assert_eq "md5 与 md5sum 一致(文本)" "$(md5sum /tmp/t_g.txt)" "$($B/md5 /tmp/t_g.txt)"
dd if=/dev/urandom of=/tmp/t_md5r.bin bs=1024 count=64 2>/dev/null
assert_eq "md5 与 md5sum 一致(随机 64K)" "$(md5sum /tmp/t_md5r.bin)" "$($B/md5 /tmp/t_md5r.bin)"
assert_eq "md5 多文件两行" "2" "$($B/md5 /tmp/t_md5e.txt /tmp/t_md5a.txt | wc -l)"
assert_eq "md5 不存在文件退出码" "1" "$($B/md5 /tmp/t_md5nope 2>/dev/null; echo $?)"
# ── find ──
rm -rf /tmp/t_find && mkdir -p /tmp/t_find/sub/deep
touch /tmp/t_find/a.log /tmp/t_find/bb.log /tmp/t_find/sub/deep/c.txt
assert_eq "find *.log 递归 2 个" "2" "$($B/find /tmp/t_find -name '*.log' | wc -l)"
assert_eq "find 深路径含子目录" "1" "$($B/find /tmp/t_find -name c.txt | grep -c 'sub/deep/c.txt')"
assert_eq "find 默认全列 5 项" "5" "$($B/find /tmp/t_find | wc -l)"
assert_eq "find ? 单字符" "1" "$($B/find /tmp/t_find -name '?.log' | wc -l)"
assert_eq "find 根不存在退出码" "1" "$($B/find /tmp/t_find_nope >/dev/null 2>&1; echo $?)"
# ── wc ──
printf 'hello world
foo bar baz
' > /tmp/t_wc.txt
assert_eq "wc 三列" "2 5 24 /tmp/t_wc.txt" "$($B/wc /tmp/t_wc.txt)"
assert_eq "wc -l" "2 /tmp/t_wc.txt" "$($B/wc -l /tmp/t_wc.txt)"
assert_eq "wc -w" "5 /tmp/t_wc.txt" "$($B/wc -w /tmp/t_wc.txt)"
assert_eq "wc -c" "24 /tmp/t_wc.txt" "$($B/wc -c /tmp/t_wc.txt)"
: > /tmp/t_wc_e.txt
assert_eq "wc 空文件" "0 0 0 /tmp/t_wc_e.txt" "$($B/wc /tmp/t_wc_e.txt)"
assert_eq "wc 多文件 total" "1" "$($B/wc /tmp/t_wc.txt /tmp/t_wc_e.txt | grep -c total)"
assert_eq "wc 不存在文件退出码" "1" "$($B/wc /tmp/t_wc_nope 2>/dev/null; echo $?)"
# ── wc 超长路径（防越界读——2026-10-16 终审 Important#1）──
p=/tmp/t_wcdeep; rm -rf "$p"; mkdir -p "$p"
while [ ${#p} -lt 280 ]; do p="$p/d"; mkdir "$p"; done
: > "$p/f"
assert_eq "wc 超长路径无 NUL 垃圾" "0" "$($B/wc -l "$p/f" | tr -cd '\000' | wc -c)"
echo "== PASS=$PASS FAIL=$FAIL =="; [ $FAIL -eq 0 ]
