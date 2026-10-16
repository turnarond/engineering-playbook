#!/usr/bin/env python3
"""分支卫生守卫 —— 抗架构腐朽设计（短分支纪律）。

检查当前工作分支相对版本基线的「寿命」与「偏离」:
  - 寿命: 自分支点起的天数（默认 > 3 天告警）
  - 偏离: 领先基线的 commit 数（默认 > 5 告警）

默认仅报告（退出码 0），不阻断门禁；`--strict` 用于 pre-push / CI 定时, 超阈退出 1。
基线自动选取: 当前 HEAD 祖先中版本号最大的 release/v* 分支；可用 --base 覆盖。

用法:
  python3 scripts/aiopslib/branch_hygiene.py [--root <repo>] [--base <branch>] \
      [--max-age-days 3] [--max-ahead 5] [--strict] [--self-test]
  退出码: 0 = 合规/仅报告, 1 = (--strict 下)超阈 或 --self-test 失败, 2 = 用法/环境错误。
"""
import argparse
import io
import os
import re
import subprocess
import sys

# Stage 0.18 要求: 输出必须显式 UTF-8 重配
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

DEFAULT_MAX_AGE = 3
DEFAULT_MAX_AHEAD = 5


def evaluate(age_days, ahead, max_age, max_ahead):
    """纯函数: 返回告警消息列表（空=合规）。便于单测, 不依赖 git。"""
    warns = []
    if age_days > max_age:
        warns.append(f"分支寿命 {age_days:.1f} 天 > {max_age} 天上限, 应合入或 rebase 到基线")
    if ahead > max_ahead:
        warns.append(f"偏离基线 {ahead} 个 commit > {max_ahead} 上限, 应 rebase 到最新基线")
    return warns


def _git(repo, *args):
    r = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("git " + " ".join(args) + " 失败: " + r.stderr.strip())
    return r.stdout.strip()


def current_branch(repo):
    return _git(repo, "rev-parse", "--abbrev-ref", "HEAD")


def find_base(repo):
    """选取 HEAD 祖先中版本号最大的 release/v* 分支（用完整 refname）；无则 None。"""
    refs = _git(repo, "for-each-ref", "--format=%(refname)",
                "refs/heads/release/v*", "refs/remotes/*/release/v*")
    best = None
    best_ver = None
    for ref in refs.splitlines():
        # 仅保留 release/vX.Y.Z 形态
        m = re.search(r"release/v(\d+)\.(\d+)\.(\d+)", ref)
        if not m:
            continue
        try:
            _git(repo, "merge-base", "--is-ancestor", ref, "HEAD")
        except RuntimeError:
            continue  # 非祖先, 跳过
        ver = tuple(int(x) for x in m.groups())
        if best_ver is None or ver > best_ver:
            best_ver, best = ver, ref  # 用完整 refname (如 refs/heads/release/v1.9.0)
    return best


def branch_age_days(repo, base):
    mb = _git(repo, "merge-base", "HEAD", base)
    out = _git(repo, "log", "--reverse", "--format=%ct", f"{mb}..HEAD")
    if not out:
        return 0.0
    first_ts = int(out.splitlines()[0])
    now = int(subprocess.run(["date", "+%s"], capture_output=True, text=True).stdout.strip())
    return (now - first_ts) / 86400.0


def ahead_count(repo, base):
    return int(_git(repo, "rev-list", "--count", "HEAD", f"^{base}"))


def self_test():
    ok = True

    def check(cond, msg):
        nonlocal ok
        if not cond:
            ok = False
            sys.stderr.write("  ❌ self-test: " + msg + "\n")

    # 寿命
    check(evaluate(1, 2, 3, 5) == [], "合规分支应无告警")
    check(any("寿命" in w for w in evaluate(5, 2, 3, 5)), "超寿命应告警")
    # 偏离
    check(any("偏离" in w for w in evaluate(1, 9, 3, 5)), "超偏离应告警")
    check(evaluate(0, 0, 3, 5) == [], "0/0 应合规")
    # 边界: 等于上限不告警
    check(evaluate(3, 5, 3, 5) == [], "恰好等于上限不告警")
    if ok:
        sys.stdout.write("✅ branch_hygiene 自测通过\n")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=None)
    ap.add_argument("--base", default=None)
    ap.add_argument("--max-age-days", type=int, default=DEFAULT_MAX_AGE)
    ap.add_argument("--max-ahead", type=int, default=DEFAULT_MAX_AHEAD)
    ap.add_argument("--strict", action="store_true", help="超阈退出 1（pre-push / CI 用）")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        sys.exit(0 if self_test() else 1)

    repo = args.root or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    try:
        branch = current_branch(repo)
        base = args.base or find_base(repo)
        if base is None:
            sys.stdout.write("⚠️  未找到 release/v* 基线祖先, 跳过分支卫生检查\n")
            sys.exit(0)
        age = branch_age_days(repo, base)
        ahead = ahead_count(repo, base)
    except RuntimeError as e:
        sys.stderr.write("❌ " + str(e) + "\n")
        sys.exit(2)

    warns = evaluate(age, ahead, args.max_age_days, args.max_ahead)
    sys.stdout.write(f"分支 {branch} (基线 {base}): 寿命 {age:.1f} 天, 偏离 {ahead} commit\n")
    for w in warns:
        sys.stdout.write("⚠️  " + w + "\n")
    if not warns:
        sys.stdout.write("✅ 分支卫生合规\n")
    sys.exit(1 if (args.strict and warns) else 0)


if __name__ == "__main__":
    main()
