"""arch_guard.py 单元测试（规则7 TDD：红-绿-重构）。

运行: cd scripts/aiopslib && python3 -m pytest tests/test_arch_guard.py -q
"""
import os
import sys
import tempfile
import shutil

# Stage 0.18 要求: 本文件是入口脚本(直接 python3 运行/被 pytest 收集), 有输出动作
# 必须显式重配 stdout/stderr 为 UTF-8, 否则 Windows GBK 控制台抛 UnicodeEncodeError 崩成假红。
# pytest 收集期会用自己的 capture 替换 stdout/stderr——对其 reconfigure 会触发
# "I/O operation on closed file"（CI 曾因此失败）；仅在非 pytest 环境重配。
if "pytest" not in sys.modules:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import arch_guard  # noqa: E402

RINGS = {
    "port": ["application/port"],
    "usecase": ["application/usecase"],
    "infra": ["infrastructure"],
    "outer": ["presentation", "module", "service"],
}


def test_classify_ring():
    assert arch_guard.classify_ring("application/usecase/U.cpp", RINGS) == "usecase"
    assert arch_guard.classify_ring("infrastructure/gateway/A.hpp", RINGS) == "infra"
    assert arch_guard.classify_ring("module/config/X.hpp", RINGS) == "outer"
    assert arch_guard.classify_ring("thirdparty/x.h", RINGS) is None


def test_parse_cpp_includes():
    src = '#include "infrastructure/A.hpp"\n#include <string>\n#include "Foo.hpp"'
    assert arch_guard.parse_cpp_includes(src) == ["infrastructure/A.hpp", "string", "Foo.hpp"]


def test_ring_of_include():
    assert arch_guard.ring_of_include("infrastructure/A.hpp", RINGS) == "infra"
    assert arch_guard.ring_of_include("string", RINGS) is None
    assert arch_guard.ring_of_include("./Foo.hpp", RINGS) is None


def test_detect_ring_cycles():
    assert arch_guard._detect_ring_cycles({("usecase", "port"), ("port", "usecase")}) != []
    assert arch_guard._detect_ring_cycles({("usecase", "port"), ("port", "infra")}) == []


def test_analyze_cpp_finds_forbidden():
    tmp = tempfile.mkdtemp()
    try:
        os.makedirs(os.path.join(tmp, "application/usecase"))
        os.makedirs(os.path.join(tmp, "infrastructure"))
        with open(os.path.join(tmp, "application/usecase/U.cpp"), "w", encoding="utf-8") as f:
            f.write('#include "infrastructure/Adapter.hpp"\n')
        with open(os.path.join(tmp, "infrastructure/Adapter.hpp"), "w", encoding="utf-8") as f:
            f.write("#pragma once\n")
        rules = {
            "cpp": {
                "root": "",
                "rings": RINGS,
                "forbidden_edges": [["usecase", "infra"]],
                "exempt_dirs": [],
            }
        }
        res = arch_guard.analyze_cpp(tmp, rules)
        assert any("usecase" in v and "infra" in v for v in res["violations"])
        assert res["cycles"] == []
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_analyze_cpp_compliant_clean():
    tmp = tempfile.mkdtemp()
    try:
        os.makedirs(os.path.join(tmp, "application/usecase"))
        os.makedirs(os.path.join(tmp, "application/port"))
        with open(os.path.join(tmp, "application/usecase/U.cpp"), "w", encoding="utf-8") as f:
            f.write('#include "application/port/P.hpp"\n')
        with open(os.path.join(tmp, "application/port/P.hpp"), "w", encoding="utf-8") as f:
            f.write("#pragma once\n")
        rules = {
            "cpp": {
                "root": "",
                "rings": RINGS,
                "forbidden_edges": [["usecase", "infra"]],
                "exempt_dirs": [],
            }
        }
        res = arch_guard.analyze_cpp(tmp, rules)
        assert res["violations"] == []
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_analyze_python_no_false_cycle():
    """当前 aiopslib 应无内部循环依赖（端到端, 不依赖第三方）。

    路径自适应（playbook 仓库布局）：aiopslib 在 04-参考实现/aiopslib，而
    arch_rules.yaml 的 python.root 指 scripts/aiopslib（源工程布局）。
    这里按实际存在的候选目录择一，不依赖单一布局。
    """
    repo = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
    rules = arch_guard.load_rules(arch_guard.DEFAULT_RULES)
    for parent, root in (("04-参考实现", "aiopslib"), ("scripts", "aiopslib")):
        cand = os.path.join(repo, parent)
        if os.path.isdir(os.path.join(cand, root)):
            local = dict(rules)
            local["python"] = dict(rules.get("python", {}), root=root)
            res = arch_guard.analyze_python(cand, local)
            assert res["violations"] == [], "aiopslib 不应有循环依赖: " + str(res["violations"])
            return
    raise AssertionError(f"未找到 aiopslib 目录（repo={repo}）")


if __name__ == "__main__":
    # 无 pytest 环境下的直接运行入口（仓库门禁脚本均用 --self-test 范式）。
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"✅ {t.__name__}")
        except AssertionError as e:
            failed += 1
            print(f"❌ {t.__name__}: {e}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"💥 {t.__name__}: {e}")
    sys.exit(1 if failed else 0)
