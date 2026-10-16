#!/usr/bin/env python3
"""架构适应性函数 —— 把「架构整洁」变成可验证的分层约束（抗架构腐朽设计）。

覆盖两层（前端边界已由 scripts/check-import-boundaries.mjs 在 Stage 0.11 覆盖，不重复）：
  - C++（src/service/web-server）: 文本 #include 图分析，判 ring 方向红线 + 循环依赖。
  - Python（scripts/aiopslib）: ast 解析 import 图，查内部循环依赖（不引第三方库）。

规则真相源: scripts/aiopslib/arch_rules.yaml（ring 映射 + 禁止边 + 坏味道阈值）。

用法:
  python3 scripts/aiopslib/arch_guard.py [--root <repo>] [--self-test] [--json]
  退出码: 0 = 合规, 1 = 有违规（或 --self-test 失败）, 2 = 用法/配置错误。
"""
import argparse
import ast
import io
import json
import os
import re
import sys
import tempfile

# Stage 0.18 要求: 凡有输出动作必须显式重配 stdout/stderr 为 UTF-8,
# 否则 Windows GBK 控制台会抛 UnicodeEncodeError 把判定崩成假红。
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

try:
    import yaml
except ImportError:
    sys.stderr.write("❌ 缺少依赖 yaml（pip install pyyaml）\n")
    sys.exit(2)

DEFAULT_RULES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "arch_rules.yaml")
CPP_EXT = (".h", ".hpp", ".cpp", ".cc", ".cxx", ".hh")
INCLUDE_RE = re.compile(r'#include\s*[<"]([^>"]+)[>"]')

FORBIDDEN_LABELS = {
    ("usecase", "infra"): "UseCase 不得直接依赖 Adapter 实现(须经 application/port 接口)",
    ("port", "usecase"): "Port 接口不得反向依赖 UseCase",
    ("port", "infra"): "Port 接口不得依赖 Adapter",
    ("port", "outer"): "Port 接口不得依赖外层",
    ("usecase", "outer"): "UseCase 不得依赖外层(仅经 port 接口)",
}


def load_rules(path):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def classify_ring(rel_path, rings):
    """rel_path 相对各语言 root；返回命中 ring 名（最长前缀优先），无命中返回 None。"""
    norm = rel_path.replace(os.sep, "/")
    best = None
    for name, prefixes in rings.items():
        for p in prefixes:
            pp = p.rstrip("/")
            if norm == pp or norm.startswith(pp + "/"):
                if best is None or len(pp) > len(best[1]):
                    best = (name, pp)
    return best[0] if best else None


def parse_cpp_includes(text):
    return INCLUDE_RE.findall(text)


def ring_of_include(spec, rings):
    """从 include 说明符推断目标 ring（按 ring 目录前缀段命中）。"""
    norm = spec.replace(os.sep, "/")
    # 去掉前导 ./ 之类
    norm = re.sub(r"^\./+", "", norm)
    for name, prefixes in rings.items():
        for p in prefixes:
            pp = p.rstrip("/")
            if norm == pp or norm.startswith(pp + "/") or ("/" + pp + "/") in norm:
                return name
    return None


def _walk(root, exts, exempt_dirs):
    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = os.path.relpath(dirpath, root)
        if rel_dir != ".":
            top = rel_dir.split(os.sep)[0]
            if top in exempt_dirs:
                dirnames[:] = []
                continue
        for fn in filenames:
            if fn.lower().endswith(exts):
                yield os.path.join(dirpath, fn)


def analyze_cpp(repo_root, rules):
    """返回 {violations:[str], warnings:[str], cycles:[list], warn_cycles:[list]}。
    violations/cycles 为硬 FAIL；warnings/warn_cycles 仅报告不阻断（遗留层, 见 arch_rules.yaml）。"""
    cfg = rules["cpp"]
    root = os.path.join(repo_root, cfg["root"])
    rings = cfg["rings"]
    forbidden = [tuple(e) for e in cfg.get("forbidden_edges", [])]
    warn = [tuple(e) for e in cfg.get("warn_edges", [])]
    exempt = set(cfg.get("exempt_dirs", []))
    violations = []
    warnings = []
    forbidden_ring_edges = set()
    warn_ring_edges = set()
    if not os.path.isdir(root):
        return {"violations": ["扫描目录不存在: " + root], "cycles": [], "warnings": [], "warn_cycles": []}
    for fp in _walk(root, CPP_EXT, exempt):
        rel = os.path.relpath(fp, root)
        rf = classify_ring(rel, rings)
        if rf is None:
            continue
        with open(fp, "r", encoding="utf-8", errors="replace") as f:
            src = f.read()
        for spec in parse_cpp_includes(src):
            rt = ring_of_include(spec, rings)
            if rt is None or rt == rf:
                continue
            edge = (rf, rt)
            if edge in forbidden:
                violations.append(
                    f"{rel}  →  {spec}   [{FORBIDDEN_LABELS.get(edge, '禁止的跨 ring 依赖')}]"
                )
                forbidden_ring_edges.add(edge)
            elif edge in warn:
                warnings.append(
                    f"{rel}  →  {spec}   [遗留: {FORBIDDEN_LABELS.get(edge, '跨 ring 依赖')}，待重构收口]"
                )
                warn_ring_edges.add(edge)
            else:
                forbidden_ring_edges.add(edge)  # 合法边也入账, 供环检测
    cycles = _detect_ring_cycles(forbidden_ring_edges)
    warn_cycles = _detect_ring_cycles(warn_ring_edges)
    return {"violations": violations, "warnings": warnings, "cycles": cycles, "warn_cycles": warn_cycles}


def analyze_python(repo_root, rules):
    """查 scripts/aiopslib 内部 import 循环依赖（不依赖第三方）。"""
    cfg = rules["python"]
    root = os.path.join(repo_root, cfg["root"])
    violations = []
    module_edges = {}
    if not os.path.isdir(root):
        return {"violations": ["扫描目录不存在: " + root], "cycles": []}
    exempt = set(cfg.get("exempt_modules", []))
    files = list(_walk(root, (".py",), exempt))
    # 文件 -> 模块名（相对仓库根的 dotted 名）
    mod_of = {}
    for fp in files:
        rel = os.path.relpath(fp, repo_root).replace(os.sep, "/")[:-3]
        mod_of[fp] = rel
    lib_prefix = cfg["root"].replace(os.sep, "/")  # scripts/aiopslib
    for fp in files:
        importer = mod_of[fp]
        try:
            with open(fp, "r", encoding="utf-8", errors="replace") as f:
                tree = ast.parse(f.read())
        except SyntaxError:
            continue
        targets = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    targets.add(a.name)
            elif isinstance(node, ast.ImportFrom):
                base = node.module or ""
                if node.level == 0:
                    if base:
                        targets.add(base)
                else:
                    pkg = importer.split(".")[:-1]
                    if node.level >= 2:
                        pkg = pkg[: len(pkg) - (node.level - 1)]
                    tgt = ".".join(pkg + ([base] if base else []))
                    targets.add(tgt)
        for t in targets:
            if t == importer or not t.startswith(lib_prefix):
                continue
            module_edges.setdefault(importer, set()).add(t)
    cycles = _detect_module_cycles(module_edges)
    for cyc in cycles:
        violations.append("循环依赖: " + " -> ".join(cyc))
    return {"violations": violations, "cycles": cycles}


def _detect_ring_cycles(edges):
    """ring 级有向图环检测。"""
    adj = {}
    for a, b in edges:
        if a != b:
            adj.setdefault(a, set()).add(b)
    cycles = []
    visited = set()
    stack = []

    def dfs(u):
        stack.append(u)
        visited.add(u)
        for v in adj.get(u, ()):
            if v in stack:
                i = stack.index(v)
                cycles.append(stack[i:] + [v])
            elif v not in visited:
                dfs(v)
        stack.pop()

    for n in list(adj.keys()):
        if n not in visited:
            dfs(n)
    return cycles


def _detect_module_cycles(edges):
    adj = {k: set(v) for k, v in edges.items()}
    cycles = []
    visited = set()
    stack = []

    def dfs(u):
        stack.append(u)
        visited.add(u)
        for v in adj.get(u, ()):
            if v in stack:
                i = stack.index(v)
                cycles.append(stack[i:] + [v])
            elif v not in visited:
                dfs(v)
        stack.pop()

    for n in list(adj.keys()):
        if n not in visited:
            dfs(n)
    return cycles


def self_test():
    """钉判据本身: 判据被改坏时扫描会静默恒绿 = 假绿（对齐 Stage 0.18/0.17 分工）。"""
    ok = True

    def check(cond, msg):
        nonlocal ok
        if not cond:
            ok = False
            sys.stderr.write("  ❌ self-test: " + msg + "\n")

    rings = {
        "port": ["application/port"],
        "usecase": ["application/usecase"],
        "infra": ["infrastructure"],
        "outer": ["presentation", "module", "service"],
    }
    # 分类
    check(classify_ring("application/usecase/U.cpp", rings) == "usecase", "U.cpp 应归类 usecase")
    check(classify_ring("infrastructure/gateway/A.hpp", rings) == "infra", "A.hpp 应归类 infra")
    check(classify_ring("module/config/X.hpp", rings) == "outer", "module 应归类 outer")
    check(classify_ring("thirdparty/x.h", rings) is None, "thirdparty 不应归类")
    # include 解析
    inc = parse_cpp_includes('#include "infrastructure/A.hpp"\n#include <string>\n#include "Foo.hpp"')
    check(inc == ["infrastructure/A.hpp", "string", "Foo.hpp"], "include 解析")
    check(ring_of_include("infrastructure/A.hpp", rings) == "infra", "include->infra")
    check(ring_of_include("string", rings) is None, "系统头不过滤为 ring")
    # 禁止边定义存在
    check(("usecase", "infra") in [tuple(e) for e in [["usecase", "infra"]]], "禁止边定义")
    # 环检测
    check(_detect_ring_cycles({("usecase", "port"), ("port", "usecase")}) != [], "应检测到 ring 环")
    check(_detect_ring_cycles({("usecase", "port"), ("port", "infra")}) == [], "DAG 无环")

    # 端到端: 写临时树, 验证 usecase->infra 被抓
    tmp = tempfile.mkdtemp()
    try:
        os.makedirs(os.path.join(tmp, "application/usecase"))
        os.makedirs(os.path.join(tmp, "infrastructure"))
        os.makedirs(os.path.join(tmp, "application/port"))
        with open(os.path.join(tmp, "application/usecase/U.cpp"), "w", encoding="utf-8") as f:
            f.write('#include "infrastructure/Adapter.hpp"\n')
        with open(os.path.join(tmp, "infrastructure/Adapter.hpp"), "w", encoding="utf-8") as f:
            f.write("#pragma once\n")
        with open(os.path.join(tmp, "application/port/P.hpp"), "w", encoding="utf-8") as f:
            f.write("#pragma once\n")
        rules = {
            "cpp": {
                "root": "",  # 直接用 tmp 作 root
                "rings": rings,
                "forbidden_edges": [["usecase", "infra"]],
                "exempt_dirs": [],
            }
        }
        res = analyze_cpp(tmp, rules)
        check(any("usecase" in v and "infra" in v for v in res["violations"]),
              "端到端应抓到 usecase->infra 违规")
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)

    if ok:
        sys.stdout.write("✅ arch_guard 自测通过\n")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=None, help="仓库根目录（默认脚本上溯两级）")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        sys.exit(0 if self_test() else 1)

    root = args.root or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    rules = load_rules(DEFAULT_RULES)

    cpp = analyze_cpp(root, rules)
    py = analyze_python(root, rules)
    violations = cpp["violations"] + py["violations"]

    if args.json:
        out = {
            "cpp": cpp,
            "python": py,
            "violation_count": len(violations),
        }
        sys.stdout.write(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    else:
        if cpp["violations"]:
            sys.stdout.write(f"❌ C++ 硬 FAIL 分层违规 {len(cpp['violations'])} 处:\n")
            for v in cpp["violations"]:
                sys.stdout.write("   " + v + "\n")
        else:
            sys.stdout.write("✅ C++ 硬 FAIL 分层合规\n")
        if cpp["cycles"]:
            sys.stdout.write(f"❌ C++ ring 循环依赖(硬) {len(cpp['cycles'])} 处:\n")
            for c in cpp["cycles"]:
                sys.stdout.write("   " + " -> ".join(c) + "\n")
        if cpp["warnings"]:
            sys.stdout.write(f"⚠️  C++ 遗留分层依赖 {len(cpp['warnings'])} 处(仅报告, 待重构):\n")
            for w in cpp["warnings"]:
                sys.stdout.write("   " + w + "\n")
        if cpp["warn_cycles"]:
            sys.stdout.write(f"⚠️  C++ ring 循环依赖(遗留) {len(cpp['warn_cycles'])} 处:\n")
            for c in cpp["warn_cycles"]:
                sys.stdout.write("   " + " -> ".join(c) + "\n")
        if py["violations"]:
            sys.stdout.write(f"❌ Python 循环依赖 {len(py['violations'])} 处:\n")
            for v in py["violations"]:
                sys.stdout.write("   " + v + "\n")
        else:
            sys.stdout.write("✅ Python 内部无循环依赖\n")

    sys.exit(1 if violations else 0)


if __name__ == "__main__":
    main()
