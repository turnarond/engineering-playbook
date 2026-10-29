#!/usr/bin/env python3
"""度量报告生成器（规则 13.5 架构腐朽评估的常态化工具）。

对任意服务/仓库目录生成结构化度量报告（Markdown），并可保存 JSON 快照用于**趋势对比**：
  - 文件规模（行数 Top）、函数规模与圈复杂度（Top）、跨文件重复块；
  - 违规/告警（阈值以 aiopslib/arch_rules.yaml 为唯一真相）；
  - `--baseline` 传入上次的 JSON 快照 ⇒ 输出每项指标的 delta。

用法：
  python3 scripts/metrics_report.py --root src/services/xxx
  python3 scripts/metrics_report.py --root . --json-out /tmp/xxx-20261029.json
  python3 scripts/metrics_report.py --root . --baseline /tmp/xxx-20261001.json

退出码：0 = 报告生成成功（度量不阻断——是否阻断由门禁的 --strict 决定）；2 = 参数/环境错误。
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
AIOPS_CANDIDATES = (
    os.path.join(ROOT, "04-参考实现", "aiopslib"),
    os.path.join(ROOT, "scripts", "aiopslib"),
)

EXCLUDE_DIRS = {
    "build", "build_sylixos", "build-host", "build-sylixos-arm64", "sylixos_build",
    "test", "tests", "thirdparty", ".omc", "ext", "node_modules", "__pycache__",
}
SRC_EXT = (".cpp", ".cc", ".c", ".h", ".hpp", ".py")


def _load_aiops():
    for cand in AIOPS_CANDIDATES:
        if os.path.isdir(cand) and os.path.isfile(os.path.join(cand, "check_code_smells.py")):
            sys.path.insert(0, cand)
            import check_code_smells  # noqa: PLC0415

            return check_code_smells, os.path.join(cand, "arch_rules.yaml")
    raise SystemExit("未找到 aiopslib（候选: %s）" % (AIOPS_CANDIDATES,))


def _scan(root: str) -> list[str]:
    files = []
    for dp, dn, fns in os.walk(root):
        dn[:] = [d for d in dn if d not in EXCLUDE_DIRS]
        for fn in fns:
            if fn.endswith(SRC_EXT):
                files.append(os.path.join(dp, fn))
    return sorted(files)


def build_snapshot(root: str) -> dict:
    import yaml

    cs, rules_path = _load_aiops()
    thr = yaml.safe_load(open(rules_path, encoding="utf-8"))["thresholds"]
    files = _scan(root)
    metrics = [cs.file_metrics(p, "cpp") for p in files]
    dups = cs.find_dups(files, block=6)
    viol, warn = cs.evaluate(metrics, dups, thr)

    rel = lambda p: os.path.relpath(p, root)  # noqa: E731
    funcs = [
        {"file": rel(m["path"]), "lines": fn["lines"], "cc": fn["cc"]}
        for m in metrics for fn in m["funcs"]
    ]
    top_files = sorted(
        ({"file": rel(m["path"]), "lines": m["lines"]} for m in metrics),
        key=lambda x: -x["lines"],
    )[:10]
    top_funcs = sorted(funcs, key=lambda x: -x["lines"])[:10]
    top_cc = sorted(funcs, key=lambda x: -x["cc"])[:10]
    dup_list = sorted(
        (
            {"lines": d["lines"], "occurrences": d["occurrences"],
             "files": [rel(f) for f in d["files"]][:5]}
            for d in dups
        ),
        key=lambda x: -x["occurrences"],
    )[:10]
    return {
        "root": os.path.abspath(root),
        "files": len(files),
        "lines": sum(m["lines"] for m in metrics),
        "fail": len(viol),
        "warn": len(warn),
        "violations": viol[:30],
        "warnings_sample": warn[:10],
        "top_files": top_files,
        "top_funcs": top_funcs,
        "top_cc": top_cc,
        "dups": dup_list,
    }


def render(snap: dict, baseline: dict | None) -> str:
    out = [f"# 度量报告：{snap['root']}", ""]
    out.append(f"- 文件数：**{snap['files']}**；非空行合计：**{snap['lines']}**")
    out.append(f"- 违规(FAIL)：**{snap['fail']}**；告警(WARN)：**{snap['warn']}**")
    if baseline:
        d_files = snap["files"] - baseline.get("files", 0)
        d_lines = snap["lines"] - baseline.get("lines", 0)
        d_fail = snap["fail"] - baseline.get("fail", 0)
        d_warn = snap["warn"] - baseline.get("warn", 0)
        out.append(
            f"- 对比基线（{baseline.get('root', '?')}）：文件 {d_files:+d} · "
            f"行数 {d_lines:+d} · FAIL {d_fail:+d} · WARN {d_warn:+d}"
        )
    out += ["", "## 文件行数 Top10", ""]
    out += [f"| {f['lines']} | `{f['file']}` |" for f in snap["top_files"]][:10]
    out += ["", "## 函数行数 Top10", ""]
    out += [f"| {f['lines']} 行 | CC={f['cc']} | `{f['file']}` |" for f in snap["top_funcs"]]
    out += ["", "## 圈复杂度 Top10", ""]
    out += [f"| CC={f['cc']} | {f['lines']} 行 | `{f['file']}` |" for f in snap["top_cc"]]
    out += ["", "## 跨文件重复块 Top10", ""]
    out += [
        f"| x{d['occurrences']} | {d['lines']} 行 | `{', '.join(d['files'][:3])}` |"
        for d in snap["dups"]
    ]
    if snap["violations"]:
        out += ["", "## 违规明细（前 30）", ""]
        out += [f"- `{v}`" for v in snap["violations"]]
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description="度量报告生成器（规则 13.5）")
    ap.add_argument("--root", required=True, help="要度量的目录（服务或仓库根）")
    ap.add_argument("--baseline", help="上次的 JSON 快照（用于趋势对比）")
    ap.add_argument("--json-out", help="本次快照输出路径（供下次 --baseline）")
    args = ap.parse_args()

    if not os.path.isdir(args.root):
        print(f"目录不存在: {args.root}", file=sys.stderr)
        return 2
    snap = build_snapshot(args.root)
    baseline = json.load(open(args.baseline, encoding="utf-8")) if args.baseline else None
    print(render(snap, baseline))
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as f:
            json.dump(snap, f, ensure_ascii=False, indent=1)
        print(f"\n（快照已写入 {args.json_out}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
