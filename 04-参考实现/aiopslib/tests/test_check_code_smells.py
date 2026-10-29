"""check_code_smells.py 单元测试（规则 7 TDD：红-绿-重构）。

运行: cd 04-参考实现/aiopslib && python3 -m pytest tests/test_check_code_smells.py -q
无 pytest 时: python3 tests/test_check_code_smells.py（__main__ 入口）
"""
import os
import sys
import tempfile
import shutil

# pytest 收集期会用自己的 capture 替换 stdout/stderr——对其 reconfigure 会
# 触发 "I/O operation on closed file"（CI 曾因此失败）。仅在非 pytest 环境重配。
if "pytest" not in sys.modules:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import check_code_smells as cs  # noqa: E402

THR = {
    "cyclomatic_warn": 10, "cyclomatic_fail": 15,
    "func_lines_warn": 60, "func_lines_fail": 100,
    "file_lines_warn": 400, "file_lines_fail": 600,
    "dup_lines_warn": 30, "dup_sim_warn": 70,
    "dup_lines_fail": 50, "dup_sim_fail": 80,
}


def _write(tmp: str, name: str, content: str) -> str:
    p = os.path.join(tmp, name)
    os.makedirs(os.path.dirname(p), exist_ok=True) if os.path.dirname(p) else None
    with open(p, "w", encoding="utf-8") as f:
        f.write(content)
    return p


def test_file_metrics_counts_nonempty_lines():
    tmp = tempfile.mkdtemp()
    try:
        p = _write(tmp, "a.cpp", "int main() {\n  return 0;\n}\n\n\n// 注释\n")
        m = cs.file_metrics(p, "cpp")
        # 度量语义：注释行「非空」但「非空白」⇒ 计入 lines（仅空行不计）。
        assert m["lines"] == 4, f"非空行应为 4（含注释行），实际 {m['lines']}"
        assert len(m["funcs"]) >= 1, "应识别出 1 个函数体"
    finally:
        shutil.rmtree(tmp)


def test_evaluate_flags_file_too_large():
    metrics = [{"path": "big.cpp", "lines": 700, "funcs": []}]
    viol, warn = cs.evaluate(metrics, [], THR)
    assert any("big.cpp" in v and "600" in v for v in viol), f"700 行应 FAIL: {viol}"


def test_evaluate_warns_file_mid_range():
    metrics = [{"path": "mid.cpp", "lines": 450, "funcs": []}]
    viol, warn = cs.evaluate(metrics, [], THR)
    assert not viol, f"450 行不应 FAIL: {viol}"
    assert any("mid.cpp" in w and "400" in w for w in warn), f"450 行应 WARN: {warn}"


def test_evaluate_flags_high_cyclomatic():
    metrics = [{"path": "fn.cpp", "lines": 10, "funcs": [{"lines": 10, "cc": 20}]}]
    viol, _ = cs.evaluate(metrics, [], THR)
    assert any("圈复杂度 20" in v for v in viol), f"CC20 应 FAIL: {viol}"


def test_find_dups_detects_cross_file_repeat():
    tmp = tempfile.mkdtemp()
    try:
        block = "\n".join(f"  int v{i} = {i};" for i in range(8)) + "\n"
        _write(tmp, "b.cpp", block)
        _write(tmp, "c.cpp", block)
        files = [os.path.join(tmp, "b.cpp"), os.path.join(tmp, "c.cpp")]
        dups = cs.find_dups(files, block=6)
        assert dups, "两文件相同 6+ 行块应检出重复"
        assert len(dups[0]["files"]) == 2, f"应跨 2 文件: {dups[0]['files']}"
    finally:
        shutil.rmtree(tmp)


def test_self_test_entry_pass():
    """守卫自带 --self-test 逻辑应通过（防止度量函数本身回归）。"""
    import io
    from contextlib import redirect_stdout

    buf = io.StringIO()
    with redirect_stdout(buf):
        cs.self_test()
    assert "自测通过" in buf.getvalue(), buf.getvalue()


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
