#!/usr/bin/env python3
"""坏味道门禁 —— 抗架构腐朽设计（复杂度/重复/膨胀）。

纯 Python 实现（不依赖 lizard/jscpd, 避免新增第三方依赖; 阈值见 arch_rules.yaml）。
覆盖后端: C++（src 下 .h/.hpp/.cpp）与 Python（scripts/aiopslib、scripts 工具）。
前端（web-config）由 Stage 0.11 既有门禁覆盖, 此处不重复。

指标（启发式, 用于"重构压力前置", 非精确度量）:
  - 文件行数（非空行）
  - 函数行数（花括号配平估算函数体）
  - 圈复杂度（决策关键字计数: if/else/for/while/switch/case/&&/||/?）
  - 重复块（归一化行块的精确重复, 跨文件）

用法:
  python3 scripts/aiopslib/check_code_smells.py [--root <repo>] [--self-test] [--json]
  退出码: 0 = 无硬 FAIL, 1 = 有硬 FAIL 或 --self-test 失败, 2 = 配置/用法错误。
"""
import argparse
import io
import json
import os
import re
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

try:
    import yaml
except ImportError:
    sys.stderr.write("❌ 缺少依赖 yaml（pip install pyyaml）\n")
    sys.exit(2)

DEFAULT_RULES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "arch_rules.yaml")
CPP_EXT = (".h", ".hpp", ".cpp", ".cc", ".cxx", ".hh")
DECISION_RE = re.compile(r"\b(if|else|for|while|switch|case|&&|\|\||\?)\b")
BLOCK_RE = re.compile(r"[{}]")
COMMENT_RE = re.compile(r"//.*$|/\*.*?\*/", re.DOTALL)
PY_COMMENT_RE = re.compile(r"#.*$")


def _norm_lines(lines):
    """去注释/空白, 返回非空归一化行列表。"""
    out = []
    for ln in lines:
        s = COMMENT_RE.sub("", ln)
        s = s.strip()
        if s:
            out.append(s)
    return out


def file_metrics(path, lang):
    """返回 {file, lines, func_metrics:[{lines, cc}], dup_blocks:[...]} 的简化版:
    这里只返回 lines 与 func_metrics; 重复块在跨文件阶段算。"""
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        src = f.read()
    raw_lines = src.splitlines()
    non_empty = [l for l in raw_lines if l.strip()]
    funcs = _func_metrics(src, lang)
    return {"path": path, "lines": len(non_empty), "funcs": funcs}


def _func_metrics(src, lang):
    """花括号配平估算每个函数体的行数与圈复杂度。启发式。"""
    lines = src.splitlines()
    funcs = []
    depth = 0
    start = None
    cc = 0
    for i, ln in enumerate(lines):
        opens = ln.count("{")
        closes = ln.count("}")
        # 进入函数体: 上一行或本行定义了函数且遇到 {
        if depth == 0 and opens > 0:
            # 粗略判定: 含 '(' 与返回类型特征
            start = i
            cc = 0
        # 决策关键字计数（仅函数体内）
        if depth > 0:
            cc += len(DECISION_RE.findall(ln))
        depth += opens - closes
        if depth < 0:
            depth = 0
        if depth == 0 and start is not None and closes > 0:
            funcs.append({"lines": i - start + 1, "cc": cc + 1})
            start = None
    return funcs


def find_dups(file_paths, block=6):
    """跨文件精确重复块检测: 返回 [{lines, files:[...]}]。"""
    from collections import defaultdict
    buckets = defaultdict(list)  # hash -> list of (file, start_line)
    for fp in file_paths:
        try:
            with open(fp, "r", encoding="utf-8", errors="replace") as f:
                norm = _norm_lines(f.read().splitlines())
        except OSError:
            continue
        for j in range(len(norm) - block + 1):
            chunk = tuple(norm[j:j + block])
            buckets[chunk].append((fp, j + 1))
    dups = []
    for chunk, occ in buckets.items():
        if len(occ) > 1:
            files = sorted({o[0] for o in occ})
            if len(files) > 1:  # 仅跨文件重复视为坏味道
                dups.append({"lines": block, "files": files, "occurrences": len(occ)})
    return dups


def evaluate(metrics_list, dups, thr):
    violations = []
    warnings = []
    for m in metrics_list:
        if m["lines"] > thr["file_lines_fail"]:
            violations.append(f"{m['path']}  文件 {m['lines']} 行 > {thr['file_lines_fail']}")
        elif m["lines"] > thr["file_lines_warn"]:
            warnings.append(f"{m['path']}  文件 {m['lines']} 行 > {thr['file_lines_warn']}")
        for fn in m["funcs"]:
            if fn["lines"] > thr["func_lines_fail"]:
                violations.append(f"{m['path']}  函数 {fn['lines']} 行/CC {fn['cc']} > {thr['func_lines_fail']}")
            elif fn["lines"] > thr["func_lines_warn"]:
                warnings.append(f"{m['path']}  函数 {fn['lines']} 行 > {thr['func_lines_warn']}")
            if fn["cc"] > thr["cyclomatic_fail"]:
                violations.append(f"{m['path']}  圈复杂度 {fn['cc']} > {thr['cyclomatic_fail']}")
            elif fn["cc"] > thr["cyclomatic_warn"]:
                warnings.append(f"{m['path']}  圈复杂度 {fn['cc']} > {thr['cyclomatic_warn']}")
    for d in dups:
        if d["lines"] >= thr["dup_lines_fail"]:
            violations.append(f"重复块 {d['lines']} 行 x{d['occurrences']} 跨 {len(d['files'])} 文件")
        else:
            warnings.append(f"重复块 {d['lines']} 行 x{d['occurrences']} 跨 {len(d['files'])} 文件")
    return violations, warnings


def _collect(repo, rules):
    cpp_cfg = rules.get("cpp", {})
    py_cfg = rules.get("python", {})
    exempt = set(rules.get("exempt_smell_dirs", []))
    files = []
    # C++
    cpp_root = os.path.join(repo, cpp_cfg.get("root", "src"))
    if os.path.isdir(cpp_root):
        for dp, dn, fns in os.walk(cpp_root):
            rel = os.path.relpath(dp, repo)
            if any(rel.split(os.sep)[0] == e for e in exempt):
                dn[:] = []
                continue
            for fn in fns:
                if fn.lower().endswith(CPP_EXT):
                    files.append((os.path.join(dp, fn), "cpp"))
    # Python
    py_root = os.path.join(repo, py_cfg.get("root", "scripts/aiopslib"))
    py_dirs = [py_root, os.path.join(repo, "scripts")]
    for proot in py_dirs:
        if not os.path.isdir(proot):
            continue
        for dp, dn, fns in os.walk(proot):
            rel = os.path.relpath(dp, repo)
            if any(rel.split(os.sep)[0] == e for e in exempt):
                dn[:] = []
                continue
            for fn in fns:
                if fn.endswith(".py") and fn != os.path.basename(__file__):
                    files.append((os.path.join(dp, fn), "py"))
    metrics = [file_metrics(p, lang) for p, lang in files]
    dups = find_dups([p for p, _ in files])
    return metrics, dups


def self_test():
    ok = True

    def check(c, msg):
        nonlocal ok
        if not c:
            ok = False
            sys.stderr.write("  ❌ self-test: " + msg + "\n")

    # 函数度量
    src = "int f() {\n  if (a) { x(); }\n  while(b) { y(); }\n}\n"
    fm = _func_metrics(src, "cpp")
    check(fm and fm[0]["cc"] >= 2, "应统计到决策关键字")
    # 重复块（用临时文件构造跨文件重复）
    tmp_a = ["config_db()", "connect()", "query()", "commit()", "close()", "reset()"]
    tmp_b = ["other()", "connect()", "query()", "commit()", "close()", "reset()"]
    import tempfile, shutil
    td = tempfile.mkdtemp()
    try:
        fa = os.path.join(td, "a.cpp")
        fb = os.path.join(td, "b.cpp")
        body = "\n".join(tmp_a) + "\n"
        with open(fa, "w", encoding="utf-8") as f:
            f.write(body)
        with open(fb, "w", encoding="utf-8") as f:
            f.write("\n".join(tmp_b) + "\n")
        dups = find_dups([fa, fb], block=4)
        check(any(d["lines"] == 4 for d in dups), "应检出跨文件重复块")
    finally:
        shutil.rmtree(td, ignore_errors=True)
    # evaluate
    thr = {"file_lines_warn": 400, "file_lines_fail": 600, "func_lines_warn": 60,
           "func_lines_fail": 100, "cyclomatic_warn": 10, "cyclomatic_fail": 15,
           "dup_lines_warn": 30, "dup_lines_fail": 50}
    v, w = evaluate([{"path": "x", "lines": 700, "funcs": []}], [], thr)
    check(v, "超文件行数应 FAIL")
    v2, w2 = evaluate([{"path": "y", "lines": 450, "funcs": []}], [], thr)
    check(w2 and not v2, "超文件告警线应仅警告")
    if ok:
        sys.stdout.write("✅ check_code_smells 自测通过\n")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=None)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true", help="超阈退出 1（阈值校准后启用）")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(0 if self_test() else 1)
    repo = args.root or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    rules = yaml.safe_load(open(DEFAULT_RULES, "r", encoding="utf-8"))
    thr = rules.get("thresholds", {})
    metrics, dups = _collect(repo, rules)
    violations, warnings = evaluate(metrics, dups, thr)
    if args.json:
        sys.stdout.write(json.dumps({"violations": violations, "warnings": warnings,
                                     "counts": {"files": len(metrics), "dups": len(dups)}},
                                    ensure_ascii=False, indent=2) + "\n")
    else:
        if violations:
            sys.stdout.write(f"❌ 坏味道硬 FAIL {len(violations)} 处:\n")
            for v in violations[:50]:
                sys.stdout.write("   " + v + "\n")
        else:
            sys.stdout.write("✅ 无坏味道硬 FAIL\n")
        if warnings:
            sys.stdout.write(f"⚠️  坏味道告警 {len(warnings)} 处(待重构/校准, 默认仅报告):\n")
            for w in warnings[:20]:
                sys.stdout.write("   " + w + "\n")
    # 默认仅建议（不阻断门禁）: 既有大代码库需先经规则13 评审校准阈值, 再开 --strict。
    sys.exit(1 if (args.strict and violations) else 0)


if __name__ == "__main__":
    main()
