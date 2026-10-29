"""branch_hygiene.py 单元测试（规则7 TDD）。

运行: cd scripts/aiopslib && python3 tests/test_branch_hygiene.py
"""
import os
import sys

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
import branch_hygiene  # noqa: E402


def test_compliant():
    assert branch_hygiene.evaluate(1, 2, 3, 5) == []


def test_over_age():
    assert any("寿命" in w for w in branch_hygiene.evaluate(5, 2, 3, 5))


def test_over_ahead():
    assert any("偏离" in w for w in branch_hygiene.evaluate(1, 9, 3, 5))


def test_boundary_equal():
    # 等于上限不告警
    assert branch_hygiene.evaluate(3, 5, 3, 5) == []


def test_zero():
    assert branch_hygiene.evaluate(0, 0, 3, 5) == []


if __name__ == "__main__":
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
