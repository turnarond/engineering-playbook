#!/usr/bin/env python3
"""check_driver_skeleton.py — 驱动侧骨架守卫（判据 S1-S4 判红，I2 只 WARN）

规格: doc/05-专项设计/2026-10-15-驱动侧公共骨架与口径统一-设计.md §8/§11
形态照两个既有守卫：判据是"输入源码文本 → 命中列表"的纯函数（便于 --self-test 用
fixture 直接喂），存量豁免与清单双向自洽（多一条=新增违例，少一条=已收敛未清理）。

为什么 I2 首版只 WARN：静态判"首次解引用是否已在锁内"会把"加锁动作藏在 helper 里"
误判成违例；判据与整改同批才升档（需求方 2026-10-15 决策，规格 §13 议题 ②）。
"""

import argparse
import contextlib
import io
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

if sys.version_info < (3, 9):
    raise SystemExit("check_driver_skeleton 需要 Python 3.9+")

# 共享机坑 (issue #233 / #293 同族，Stage 0.18 判据)：GBK 控制台下打印中文判据行会抛
# UnicodeEncodeError，看起来像被测项失败。入口输出强制 UTF-8。
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from abi_surface import strip_comments as _strip_comments  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
DRIVERS_DIR = REPO_ROOT / "src" / "drivers"
RULES = ("S1", "S2", "S3", "S4")

#: 存量豁免：键 = "<驱动>/<判据>"，值 = 归属（修复它的批次或 issue 号）。
#: 收敛完成后必须把该条从这里删掉 —— 留着不删就是"清单记得比代码多"，判红。
#: 下列 19 条不是手抄的：由本守卫在 release/v1.9.0 线上实跑输出填写（16 情形自证通过之后），
#: 行号只作定位参考，判据按 (驱动, 判据) 配对，不按行号 —— 行号会随任何一次编辑漂移。
BASELINE: dict[str, str] = {
    # 批 2 的口径修复刀直接针对的两处（规格 §10 第 2 项 ②⑥）
    "bacnetip/S3": (1, "批2刀②（不变量 I1+I3；停用-重启窗口的 ASan 复现见 CB 台账）"),
    "snap7/S3": (1, "批2刀⑥（TagGroup 泄漏与塞指针同处代码，snap7drv.cpp:333-362/699-710）"),
    # 批 3 存量收编（档甲：有测试面，直接动）
    "dlt645/S1": (1, "批3档甲（S1 值池改框架 PubTagValuePool）"),
    "dlt645/S2": (1, "批3档甲（S2 手搓 DRVTIMER 改 drv_create_group_timer）"),
    "dlt645/S3": (1, "批3档甲（S3 塞 cfg 指针，改 nullptr + 锁内取）"),
    "dlt645/S4": (1, "批3档甲（S4 UnInitDevice 无摘定时器亦无取锁证据）"),
    "modbusrtu/S1": (1, "批3档甲"),
    "modbusrtu/S2": (1, "批3档甲"),
    "modbusrtu/S3": (1, "批3档甲"),
    "modbustcp/S3": (1, "批3档甲（其 I2 位置问题在批2刀③，只出 WARN 明细）"),
    # 批 3 存量收编（档乙：帧层有单测、驱动主体无 E2E）
    "snap7/S1": (1, "批3档乙"),
    "snap7/S2": (1, "批3档乙"),
    # 批 3 存量收编（档丙：add_test 零注册 ⇒ 先补最小回归测试再动，规则 7）
    "iec104/S1": (1, "批3档丙（先补测）"),
    "iec104/S2": (1, "批3档丙（先补测）"),
    "iec104/S3": (1, "批3档丙（先补测）"),
    "iec104/S4": (1, "批3档丙（先补测）"),
    "opcua/S1": (1, "批3档丙（先补测）"),
    "opcua/S2": (1, "批3档丙（先补测）"),
    "opcua/S4": (1, "批3档丙（先补测；其零锁并发面在 #272，不在本清单重复记账）"),
}


@dataclass
class Finding:
    driver: str
    rule: str
    path: str
    line: int
    detail: str


# ============================ 判据（纯函数） ============================

def _blank_comments(text: str) -> str:
    """涂掉注释后的源码视图（注释里的符号名不算证据 —— dlt645 的注释写着
    "须驱动自报 drv_set_connect_success"而代码零调用，就是这个陷阱的先例）。

    复用 `abi_surface.strip_comments` 而不是在这里再写一份：它保留换行与列位
    （行号仍对应原文件）、并且正确处理字符串字面量；两份注释解析器并存必然漂移。
    """
    return _strip_comments(text)


def _line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def _findings(rel: str, rule: str, hits: list[tuple[int, str]]) -> list[Finding]:
    drv = driver_of(rel)
    return [Finding(drv, rule, f"src/drivers/{rel}", line, detail) for line, detail in hits]


def detect_s1(rel: str, text: str) -> list[Finding]:
    """自管值池：出现 `std::deque<std::string>` 而同文件未用框架 PubTagValuePool。"""
    code = _blank_comments(text)
    if "PubTagValuePool" in code:
        return []
    found = []
    for m in re.finditer(r"std::deque\s*<\s*std::string\s*>", code):
        found.append((_line_of(code, m.start()), "自管 deque<std::string> 值池（框架 helper 同型）"))
    return _findings(rel, "S1", found) if found else []


def detect_s2(rel: str, text: str) -> list[Finding]:
    """手搓 DRVTIMER：声明了 DRVTIMER 又 memset 它，且未用 drv_create_group_timer。"""
    code = _blank_comments(text)
    if "drv_create_group_timer" in code:
        return []
    if not re.search(r"\bDRVTIMER\b", code):
        return []
    found = []
    for m in re.finditer(r"\bmemset\s*\(\s*&\w+", code):
        found.append((_line_of(code, m.start()), "手搓 DRVTIMER（phase_ms 等栈垃圾风险，helper 已收口）"))
    return _findings(rel, "S2", found)


_USERDATA_ASSIGN_RE = re.compile(r"ptr_user_data\s*\[\s*[^\]]+\s*\]\s*=\s*([^;]+);")
_GROUP_CALL_RE = re.compile(r"\bdrv_create_group_timer\s*\(")
_NULLISH = ("nullptr", "NULL", "0", "{}", "", "(void*)0", "0L")


def _is_nullish(expr: str) -> bool:
    return expr.strip() in _NULLISH


def _call_args(code: str, open_paren: int) -> tuple[list[str], int]:
    """从 '(' 位置起按**括号配平**取实参表，返回 (顶层实参列表, 闭括号位置)。

    不能用 `[^)]*` + 逗号切分：`drv_create_group_timer(pDevice, period(cfg->x), pTagGrp)`
    会在第一个 `)` 处截断 ⇒ 真违例整条漏判，且实参数错位会把第二参当成第三参报出来
    （评审 I2）。嵌套括号与嵌套逗号都由深度判断排除。
    """
    depth, args, cur, i = 1, [], "", open_paren + 1
    while i < len(code) and depth:
        ch = code[i]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                break
        if depth and ch == ",":
            args.append(cur)
            cur = ""
        elif depth:
            cur += ch
        i += 1
    if cur.strip():
        args.append(cur)
    return [a.strip() for a in args], i


def detect_s3(rel: str, text: str) -> list[Finding]:
    """把堆所有权指针塞进定时器 user_data（不变量 I1）。两种形态都要抓：
    helper 的第三参、以及手搓时给 ptr_user_data[任意下标] 赋值 —— 下标可能是宏名
    （snap7 用 PUSERDATA_INDEX_TAGGROUP），写死数字就会整类漏判。"""
    code = _blank_comments(text)
    found = []
    for m in _GROUP_CALL_RE.finditer(code):
        args, _end = _call_args(code, m.end() - 1)
        if len(args) >= 3 and not _is_nullish(args[2]):
            found.append((_line_of(code, m.start()), f"drv_create_group_timer 第三参 = {args[2]}"))
    for m in _USERDATA_ASSIGN_RE.finditer(code):
        if not _is_nullish(m.group(1)):
            found.append((_line_of(code, m.start()), f"ptr_user_data[...] = {m.group(1).strip()}"))
    return _findings(rel, "S3", found)


def _function_body(code: str, name: str) -> str:
    """取函数体（含大括号）。找不到返回空串。"""
    m = re.search(r"\b" + re.escape(name) + r"\s*\([^)]*\)\s*\{", code)
    if not m:
        return ""
    start = m.end() - 1
    depth = 0
    for i in range(start, len(code)):
        if code[i] == "{":
            depth += 1
        elif code[i] == "}":
            depth -= 1
            if depth == 0:
                return code[start:i + 1]
    return code[start:]


_HAS_TIMER_RE = re.compile(r"\bdrv_create_(group_)?timer\s*\(")


def detect_s4(rel: str, text: str) -> list[Finding]:
    """自建定时器的驱动，UnInitDevice **函数体内**须有摘定时器或取锁证据（不变量 I3）。
    证据只看 UnInitDevice 那一段 —— 锁写在 OnControl 里不兜住停用窗口。"""
    code = _blank_comments(text)
    if not _HAS_TIMER_RE.search(code):
        return []
    body = _function_body(code, "UnInitDevice")
    if not body:
        # 有定时器却没有 UnInitDevice 实现 = 停用即泄漏/悬垂，同样要报
        return _findings(rel, "S4", [(_line_of(code, code.index("UnInitDevice")
                                             if "UnInitDevice" in code else 0),
                                      "有自建定时器但无 UnInitDevice 实现（LC 契约要求配对释放）")])
    if "drv_destroy_timer" in body or "lock_guard" in body:
        return []
    return _findings(rel, "S4", [(_line_of(code, code.index(body)),
                                  "UnInitDevice 体内既无 drv_destroy_timer 也无 lock_guard 证据")])


_LOCK_DECL_RE = re.compile(r"\block_guard\b")
_DELETE_RE = re.compile(r"\bdelete\b")
_READ_USERDATA_RE = re.compile(r"(ptr_user_data|pUserData)\s*\[\s*[^\]]+\s*\](?!\s*=)")


def _enclosing_block_span(text: str, pos: int) -> tuple[int, int]:
    """包含 pos 的**最内层** {...} 区间（找不到就返回整个文本尾部）。"""
    depth, start = 0, 0
    for i in range(min(pos, len(text) - 1), -1, -1):
        if text[i] == "}":
            depth += 1
        elif text[i] == "{":
            if depth == 0:
                start = i
                break
            depth -= 1
    else:
        return 0, len(text)
    depth = 0
    for j in range(start, len(text)):
        if text[j] == "{":
            depth += 1
        elif text[j] == "}":
            depth -= 1
            if depth == 0:
                return start, j
    return start, len(text)


def detect_i3w(rel: str, text: str) -> list[Finding]:
    """`UnInitDevice` 里出现过 `lock_guard` **不等于**释放受锁保护。

    判据 S4 只看"体内有没有取锁动作"（跨函数、跨语句的位置它管不了），而真实形态正是
    "ctx 在锁块内释放、组容器在锁块外 delete"（modbustcp `:378-391`；bacnet/snap7 同族）。
    位置性证据因此单独出 WARN 明细 —— 首版不判红：静态范围分析会把"锁在 helper 里"
    误判成违例，升档要与整改同批（评审 I3 与规格 §13 议题 ② 同源）。
    """
    code = _blank_comments(text)
    body = _function_body(code, "UnInitDevice")
    if not body or "lock_guard" not in body:
        return []
    spans = [_enclosing_block_span(body, m.start()) for m in _LOCK_DECL_RE.finditer(body)]
    base = code.index(body)
    hits = [(_line_of(code, base + d.start()), "UnInitDevice 的 delete 落在所有锁作用域之外")
            for d in _DELETE_RE.finditer(body)
            if not any(s <= d.start() < e for s, e in spans)]
    return _findings(rel, "I3w", hits)


def detect_i2(rel: str, text: str) -> list[Finding]:
    """OnTimer 首次解引用早于首个 lock_guard（不变量 I2，首版只 WARN）。"""
    code = _blank_comments(text)
    body = _function_body(code, "OnTimer")
    if not body:
        return []
    read = _READ_USERDATA_RE.search(body)
    if not read:
        return []
    lock = re.search(r"lock_guard", body)
    if lock and lock.start() <= read.start():
        return []
    detail = ("OnTimer 先解引用 user_data，锁在其后"
              if lock else "OnTimer 解引用 user_data 且全函数无 lock_guard")
    return _findings(rel, "I2", [(_line_of(code, code.index(body) + read.start()), detail)])


# ============================ 扫描与判定 ============================

def driver_of(rel: str) -> str:
    """rel 已剥掉 `src/drivers/` 前缀 ⇒ 首段就是驱动目录名（键必须按驱动而非文件名）。"""
    parts = Path(rel).parts
    return parts[0] if len(parts) > 1 else "?"


#: vendored 第三方树的两种存在形态：按目录名（thirdparty/vendor/vendored）与按路径前缀
#: （snap7 把 libsnap7 源码直接放在 `snap7/src/` 下，不叫 thirdparty）。两者都必须排除：
#: 上游同步产生的命中会被算成"我们驱动自己的违例"，且我们没有修改它的权限（规则 12）。
_VENDORED_SEGMENTS = {"thirdparty", "vendor", "vendored"}
_VENDORED_PREFIXES = ("snap7/src/",)


def is_vendored(rel: str) -> bool:
    return rel.startswith(_VENDORED_PREFIXES) or bool(_VENDORED_SEGMENTS & set(Path(rel).parts[:-1]))


def collect_files(root: Path) -> dict[str, str]:
    """驱动自有源码：`src/drivers/<驱动>/**` 的 .cpp/.hpp/.h，排除 `test_*` 与 vendored 树。

    递归而非只扫一层：二层以下的自有件（helper 头拆子目录是批 3 的常见形态）必须入扫描面 ——
    只 glob `*/*` 会静默少扫，而 evidence_count 只防"一个都没扫到"（评审 I9）。
    """
    out: dict[str, str] = {}
    if not root.is_dir():
        return out
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix not in (".cpp", ".hpp", ".h"):
            continue
        if path.name.startswith("test_"):
            continue
        rel = path.relative_to(root).as_posix()
        if is_vendored(rel):
            continue
        out[rel] = path.read_text(encoding="utf-8", errors="replace")
    return out


# ============================ 取证入口（可注入） ============================

SELF_TEST_SCOPE = False
#: 自证用的"假仓库"（定义在下方 fixture 常量之后）：CLI 与 judge 走同一条代码路径，
#: 但**不碰工作树** —— 否则自证结果随工作区状态漂移（评审 I5），--json 用例更是如此。
FIXTURE_REPO: dict[str, str] = {}


def scan_files() -> dict[str, str]:
    """真实取证入口。--self-test 期间被替换成 FIXTURE_REPO（见 main 的作用域包裹）。"""
    return collect_files(DRIVERS_DIR)


def judge(files: dict[str, str]) -> tuple[list[Finding], list[Finding], int]:
    """返回 (FAIL 命中, WARN 命中, 取证文件数)。"""
    fails: list[Finding] = []
    warns: list[Finding] = []
    for rel, text in files.items():
        fails += detect_s1(rel, text)
        fails += detect_s2(rel, text)
        fails += detect_s3(rel, text)
        fails += detect_s4(rel, text)
        warns += detect_i2(rel, text)
        warns += detect_i3w(rel, text)
    return fails, warns, len(files)


def baseline_diff(fails: list[Finding]) -> tuple[set[str], set[str]]:
    """按 (驱动/判据, **命中条数**) 双向对账。

    只比键不比条数 ⇒ "同驱动同判据再犯一处"被集合去重吞掉（评审 C1）。
    条数入键而不入行号：行号随任何一次编辑漂移，条数不会。
    """
    live: dict[str, int] = {}
    for f in fails:
        key = f"{f.driver}/{f.rule}"
        live[key] = live.get(key, 0) + 1
    new = {k for k, c in live.items() if BASELINE.get(k, (0, ""))[0] != c}
    stale = {k for k in BASELINE if k not in live}
    return new, stale


def label_findings(fails: list[Finding]) -> list[tuple[str, Finding]]:
    """给每条命中打 BASELINED / NEW 标签。

    必须按**条数溢出**判，不能只看键在不在清单里 —— 后者会把"同判据再犯的那一处"
    标成已豁免，triage 时被误导（复审 Minor 4）。排序在这里定死：同键按 文件:行号 升序，
    前 N 条吃清单额度，其余为 NEW。
    """
    quota = {k: v[0] for k, v in BASELINE.items()}
    used: dict[str, int] = {}
    out: list[tuple[str, Finding]] = []
    for f in sorted(fails, key=lambda x: (x.rule, x.path, x.line)):
        key = f"{f.driver}/{f.rule}"
        used[key] = used.get(key, 0) + 1
        out.append(("NEW" if used[key] > quota.get(key, 0) else "BASELINED", f))
    return out


# ============================ 自证用例 ============================

SELF: list = []


def selftest(fn):
    SELF.append(fn)
    return fn


POOL_FIXTURE = """
void OnTimer() {
    std::deque<std::string> strs;
    pt.value = strs.back().c_str();
    drv_publish_tags(dev, pubTags.data(), (int)pubTags.size());
}
"""

TIMER_FIXTURE = """
void InitDevice() {
    DRVTIMER timerInfo;
    memset(&timerInfo, 0, sizeof(timerInfo));
    timerInfo.period_ms = 1000;
    drv_create_timer(pDevice, &timerInfo);
}
"""

GROUP_NULLPTR_FIXTURE = """
void InitDevice() { cfg->timer = drv_create_group_timer(pDevice, 1000, nullptr); }
"""

GROUP_HEAP_FIXTURE = """
void InitDevice() { drv_create_group_timer(pDevice, 1000, cfg); }
"""

MACRO_INDEX_FIXTURE = """
void InitDevice() { timerInfo.ptr_user_data[PUSERDATA_INDEX_TAGGROUP] = pTagGroup; }
"""

UNINIT_DESTROY_FIXTURE = """
long UnInitDevice(LWDEVICE* d) {
    drv_destroy_timer(d, cfg->timer);
    delete cfg;
    return 0;
}
"""

UNINIT_LOCK_FIXTURE = """
long UnInitDevice(LWDEVICE* d) {
    std::lock_guard<std::mutex> lock(g_mtx);
    delete cfg;
    return 0;
}
"""

UNINIT_BARE_FIXTURE = """
long UnInitDevice(LWDEVICE* d) {
    delete cfg;
    return 0;
}
"""

LOCK_IN_ONCONTROL_FIXTURE = """
long UnInitDevice(LWDEVICE* d) { delete cfg; return 0; }
long OnControl(LWDEVICE* d) { std::lock_guard<std::mutex> lock(g_mtx); return 0; }
"""

DEREF_BEFORE_LOCK_FIXTURE = """
long OnTimer(LWDEVICE* d, DRVTIMER* t) {
    auto* g = (DRVGROUP*)t->ptr_user_data[0];
    if (g->vecTags.empty()) return 0;
    std::lock_guard<std::mutex> lock(g_mtx);
    return 0;
}
"""

COMMENT_FIXTURE = """
// 曾考虑用 PubTagValuePool（见 drv_create_group_timer 与 ptr_user_data[cfg] 的讨论）
void OnTimer() { std::deque<std::string> strs; }
"""

# 自证用的"假仓库"：刻意包含二层文件与 vendored 文件，扫描面本身因此也在被测范围内。
FIXTURE_REPO.update({
    "selftest/selftest.cpp": POOL_FIXTURE + TIMER_FIXTURE + UNINIT_LOCK_FIXTURE,
    "selftest/nested/helper.hpp": "inline void h() { std::deque<std::string> q; }\n",
    "selftest/thirdparty/legacy.cpp": "void f() { std::deque<std::string> q; }\n",
})


@selftest
def _t_s1_flags_self_managed_pool():
    assert len(detect_s1("foo/foo.c", POOL_FIXTURE)) == 1


@selftest
def _t_s1_passes_when_framework_pool_used():
    assert detect_s1("foo/foo.c", POOL_FIXTURE + "PubTagValuePool pool;") == []


@selftest
def _t_s2_flags_manual_memset_drvtimer():
    assert len(detect_s2("foo/foo.c", TIMER_FIXTURE)) == 1


@selftest
def _t_s2_passes_with_group_timer_helper():
    """白名单分支必须真被测到：fixture 里既要有 DRVTIMER+memset 的痕迹，又要有 helper 调用，
    否则这条用例在判据被删成 return [] 时照样绿（不承重）。"""
    both = ("void Init() {\n"
            "    DRVTIMER timerInfo;\n"
            "    memset(&timerInfo, 0, sizeof(timerInfo));\n"
            "    cfg->t = drv_create_group_timer(pDevice, 1000, nullptr);\n}\n")
    assert detect_s2("foo/foo.c", both) == [], "已用 helper ⇒ 不判红"
    assert len(detect_s2("foo/foo.c", both.replace("drv_create_group_timer", "some_other_call")) ) == 1, \
        "删掉 helper 调用后必须判红（证明白名单分支真的在生效）"


@selftest
def _t_s3_flags_heap_userdata_in_helper_call():
    assert len(detect_s3("foo/foo.c", GROUP_HEAP_FIXTURE)) == 1


@selftest
def _t_s3_flags_macro_index():
    # snap7 实况：下标是宏名而不是数字 —— 写死 [0-9] 就会漏判整类
    assert len(detect_s3("foo/foo.c", MACRO_INDEX_FIXTURE)) == 1


@selftest
def _t_s3_passes_with_nullptr():
    assert detect_s3("foo/foo.c", GROUP_NULLPTR_FIXTURE) == []


@selftest
def _t_s4_flags_no_destroy_and_no_lock():
    assert len(detect_s4("foo/foo.c", TIMER_FIXTURE + UNINIT_BARE_FIXTURE)) == 1


@selftest
def _t_s4_passes_when_timer_destroyed():
    assert detect_s4("foo/foo.c", TIMER_FIXTURE + UNINIT_DESTROY_FIXTURE) == []


@selftest
def _t_s4_passes_when_release_under_lock():
    assert detect_s4("foo/foo.c", TIMER_FIXTURE + UNINIT_LOCK_FIXTURE) == []


@selftest
def _t_s4_scope_is_uninit_body_only():
    # 锁在 OnControl 里、UnInitDevice 里没有 ⇒ 仍判 FAIL（跨函数不算证据）
    assert len(detect_s4("foo/foo.c", TIMER_FIXTURE + LOCK_IN_ONCONTROL_FIXTURE)) == 1


@selftest
def _t_i2_warns_when_deref_before_lock():
    assert len(detect_i2("foo/foo.c", DEREF_BEFORE_LOCK_FIXTURE)) == 1


@selftest
def _t_i2_warn_does_not_change_verdict():
    files = {"foo/foo.c": TIMER_FIXTURE + UNINIT_DESTROY_FIXTURE + DEREF_BEFORE_LOCK_FIXTURE}
    fails, warns, _n = judge(files)
    assert not any(f.rule == "I2" for f in fails) and len(warns) == 1


@selftest
def _t_comment_text_is_not_evidence():
    # 注释里提到 PubTagValuePool 不构成合规证据（dlt645 的注释先例即此类陷阱）
    assert len(detect_s1("foo/foo.c", COMMENT_FIXTURE)) == 1


@selftest
def _t_zero_evidence_is_fail():
    """零取证（驱动目录读空）必须判红并说清是空转；已取证时不得被误判成空转。"""
    keep = globals()["scan_files"]
    try:
        globals()["scan_files"] = lambda: {}
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = run_cli([])
        assert code == 1, f"零取证的退 0 未被改判 (rc={code})"
        assert "判据空转" in buf.getvalue(), f"没指名失效原因: {buf.getvalue()[:120]}"
        globals()["scan_files"] = lambda: dict(FIXTURE_REPO)
        buf2 = io.StringIO()
        with contextlib.redirect_stdout(buf2):
            run_cli([])
        assert "判据空转" not in buf2.getvalue(), "已取证时被误判为空转 —— 恒红的门禁等于没有门禁"
    finally:
        globals()["scan_files"] = keep


@selftest
def _t_json_output_is_single_line():
    """--json 只出一行机器结果 —— 挂载层按行解析，混进人读明细就成了脏输出（形态同 check_sdk_abi）。
    取证面走 fixture 仓，因此本用例的结论不依赖工作区里此刻有没有违例。"""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = run_cli(["--json"])
    lines = buf.getvalue().strip().splitlines()
    assert len(lines) == 1, f"--json 输出不是单行，而是 {len(lines)} 行: {lines[0][:80]}"
    payload = json.loads(lines[0])
    assert payload["tool"] == "check_driver_skeleton"
    assert payload["evidence_count"] == len(FIXTURE_REPO), "自证不得真扫仓库（见 I5）"
    assert payload["status"] in ("pass", "fail")
    assert code in (0, 1) and (code == 0) == (payload["status"] == "pass"), \
        f"退出码必须与 status 同向: rc={code} status={payload['status']}"


@selftest
def _t_baseline_must_match_bidirectionally():
    global BASELINE
    keep = dict(BASELINE)
    try:
        one = {"foo/foo.c": POOL_FIXTURE}
        fails, _w, _n = judge(one)
        BASELINE = {}
        assert baseline_diff(fails)[0] == {"foo/S1"}, "新增违例须出现在集合里"
        BASELINE = {"foo/S1": (1, "x"), "bar/S2": (1, "y")}
        assert baseline_diff(fails)[1] == {"bar/S2"}, "已收敛未清理须被点名"
    finally:
        BASELINE = keep


def run_cli(argv: list[str]) -> int:
    """自证用例统一走这个入口，与挂载层跑同一条代码路径（不让用例只测函数、不测 CLI）。"""
    return main(argv)


@selftest
def _t_baseline_count_must_match_not_just_key():
    """C1：同驱动同判据的**第二处**新增违例必须咬 —— 键只到 (驱动,判据) 时集合去重会吞掉它。"""
    global BASELINE
    keep = BASELINE
    two = "void f() { std::deque<std::string> a; std::deque<std::string> b; }\n"
    try:
        fails, _w, _n = judge({"foo/foo.c": two})
        assert len(fails) == 2, f"两条命中都应报出: {fails}"
        BASELINE = {"foo/S1": (1, "只豁免一处")}
        new, stale = baseline_diff(fails)
        assert new == {"foo/S1"}, f"条数不等须按新增违例报出, 实得 {new}"
        BASELINE = {"foo/S1": (2, "两处都在册")}
        assert baseline_diff(fails) == (set(), set()), "条数相等时应干净"
    finally:
        BASELINE = keep


@selftest
def _t_s3_handles_nested_parens_in_earlier_args():
    """I2：第三参前的实参含嵌套括号时，既不能整条漏判，也不能把实参数错位当成第三参。"""
    hit = ("void Init() {\n"
           "    drv_create_group_timer(pDevice, period(cfg->x), pTagGrp);\n}\n")
    found = detect_s3("foo/foo.c", hit)
    assert len(found) == 1 and "pTagGrp" in found[0].detail, f"嵌套实参后仍须认出第三参: {found}"
    ok = "void Init() { drv_create_group_timer(pDevice, period(cfg->x), nullptr); }\n"
    assert detect_s3("foo/foo.c", ok) == [], "第二参嵌套 + 第三参 nullptr 不得误报"


@selftest
def _t_s3_real_call_with_paren_in_first_arg_not_misread():
    ok = "void Init() { cfg->timer = drv_create_group_timer(f(dev), 1000, nullptr); }\n"
    assert detect_s3("foo/foo.c", ok) == [], f"实参含括号时不得把内部逗号当分隔: {detect_s3('foo/foo.c', ok)}"


@selftest
def _t_i3w_warns_when_delete_outside_lock_scope():
    """I3：UnInitDevice 里'有 lock_guard'不等于'释放受锁保护'——delete 落在锁块外必须出 WARN。"""
    outside = ("long UnInitDevice(LWDEVICE* d) {\n"
               "    { std::lock_guard<std::mutex> l(g_mtx); close_ctx(); }\n"
               "    delete groups;\n    return 0;\n}\n"
               "long OnTimer(LWDEVICE* d, DRVTIMER* t) { return 0; }\n"
               "void Init() { drv_create_timer(d, &ti); }\n")
    fails, warns, _n = judge({"foo/foo.c": outside})
    assert not any(f.rule == "S4" for f in fails), "体内确有取锁动作 ⇒ S4 不判红"
    assert any(w.rule == "I3w" for w in warns), f"锁外的 delete 必须进 WARN 明细: {warns}"
    inside = ("long UnInitDevice(LWDEVICE* d) {\n"
              "    std::lock_guard<std::mutex> l(g_mtx);\n"
              "    delete groups;\n    return 0;\n}\n"
              "void Init() { drv_create_timer(d, &ti); }\n")
    assert not any(w.rule == "I3w" for w in judge({"foo/foo.c": inside})[1]), "delete 在锁内不该 WARN"


@selftest
def _t_json_mode_emits_single_json_line_even_with_zero_evidence():
    """I4：--ci 下 run_tool 会给每个 .py 追加 --json ⇒ 扫描模式任何分支都只能出一行 JSON。
    （--self-test 被追加 --json 时仍吐人类明细，挂载只看退出码 —— 骨架规格 §12.1 B-6。）"""
    keep_files, keep_root = globals()["scan_files"], None
    try:
        globals()["scan_files"] = lambda: {}
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = run_cli(["--json"])
        lines = buf.getvalue().strip().splitlines()
        assert len(lines) == 1, f"零取证时 --json 仍须单行, 实得 {len(lines)} 行: {lines}"
        payload = json.loads(lines[0])
        assert payload["status"] == "fail" and "判据空转" in payload["reason"], payload
        assert code == 1, f"零取证必须退 1: {code}"
    finally:
        globals()["scan_files"] = keep_files


@selftest
def _t_self_test_uses_fixture_repo_not_the_working_tree():
    """I5：自证不得依赖工作区状态 —— 挂载时 scan_files 必须走 fixture 仓。"""
    assert SELF_TEST_SCOPE, "本用例只应在 --self-test 作用域内断言"
    files = scan_files()
    assert set(files) == set(FIXTURE_REPO), f"自证取证面应为 fixture 仓: {sorted(files)[:3]}"


@selftest
def _t_collect_files_walks_below_second_level():
    """I9：驱动自有代码可能在二层以下（如 tcp_conn_params.hpp 的同级子目录），
    只 glob `*/*` 会静默少扫；同时 thirdparty/ 必须排除（vendored 不是我们的违例）。"""
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        deep = root / "foo" / "sub"
        deep.mkdir(parents=True)
        (deep / "pool.hpp").write_text("std::deque<std::string> s;\n", encoding="utf-8")
        vend = root / "bar" / "thirdparty"
        vend.mkdir(parents=True)
        (vend / "lib.cpp").write_text("std::deque<std::string> s;\n", encoding="utf-8")
        found = collect_files(root)
        assert any(rel.endswith("sub/pool.hpp") for rel in found), f"二层目录须入扫描面: {sorted(found)}"
        assert not any("thirdparty" in rel for rel in found), f"vendored 须排除: {sorted(found)}"


@selftest
def _t_driver_key_is_the_directory_not_the_file():
    assert driver_of("snap7/snap7drv.cpp") == "snap7"
    assert driver_of("foo/sub/pool.hpp") == "foo"


@selftest
def _t_overflowed_hit_is_labeled_NEW_not_baselined():
    """条数溢出那一处必须标 NEW：只按键标会把再犯的那处洗成已豁免（复审 Minor 4）。
    直接测纯函数 label_findings —— 早先版本让它跑整条 CLI，被 fixture 语料里的其它违例
    污染成 4 个 NEW：看着像判据坏了，实际是用例没 isolate（这正是要防的"用例假锋利"）。"""
    global BASELINE
    keep = BASELINE
    two = "void f() { std::deque<std::string> a; std::deque<std::string> b; }\n"
    try:
        fails, _w, _n = judge({"foo/foo.c": two})
        assert len(fails) == 2, f"两条命中都应报出: {fails}"
        BASELINE = {"foo/S1": (1, "只豁免一处")}
        assert [m for m, _f in label_findings(fails)] == ["BASELINED", "NEW"], \
            "第一条吃清单额度、第二条须标 NEW"
        BASELINE = {"foo/S1": (2, "两处都在册")}
        assert [m for m, _f in label_findings(fails)] == ["BASELINED", "BASELINED"], "额度够时都算已豁免"
        BASELINE = {}
        assert [m for m, _f in label_findings(fails)] == ["NEW", "NEW"], "无清单时两条都是新增"
    finally:
        BASELINE = keep


@selftest
def _t_vendored_trees_excluded_by_name_and_prefix():
    """vendored 排除有两条通道，都必须被钉住：目录名（thirdparty/）与路径前缀（snap7/src/）。
    只认目录名时，libsnap7 的 31 个文件会被算成我们驱动的自有代码（上游同步=凭空违例）。"""
    assert is_vendored("abeip/thirdparty/include/plctag.h")
    assert is_vendored("snap7/src/core/s7_isotcp.cpp")
    assert not is_vendored("snap7/snap7drv.cpp")
    assert not is_vendored("omronfins/fins_conn.hpp")
    assert not is_vendored("modbustcp/tcp_conn_params.hpp")


# ============================ 入口 ============================

def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="驱动侧骨架守卫")
    parser.add_argument("--self-test", action="store_true", help="只跑判据自证用例")
    parser.add_argument("--json", action="store_true", help="单行 JSON 输出")
    args = parser.parse_args(argv)

    if args.self_test:
        return _self_test_suite()

    files = scan_files()
    fails, warns, n = judge(files)
    new_violations, stale = baseline_diff(fails)
    clean = bool(files) and not (new_violations or stale)
    if not files:
        # 零取证也必须给机器出口：run_tool 在 --ci 下无条件追加 --json，
        # 吐人类文本会让挂载层拿到脏行（评审 I4）。零取证不得冒充通过 ⇒ rc=1。
        if args.json:
            print(json.dumps({"tool": "check_driver_skeleton", "status": "fail",
                              "reason": "判据空转（未取到任何驱动源码文件）",
                              "findings": [], "baseline_count": len(BASELINE),
                              "evidence_count": 0}, ensure_ascii=False))
        else:
            print(">>> check_driver_skeleton: FAIL —— 判据空转（未取到任何驱动源码文件）")
        return 1
    if not args.json:   # --json 模式只出单行机器结果（形态同 check_sdk_abi，挂载层按行解析）
        for mark, f in label_findings(fails):
            print(f"[{mark}] {f.rule} {f.path}:{f.line} {f.detail}")
        for f in sorted(warns, key=lambda x: (x.rule, x.path, x.line)):
            print(f"[WARN] {f.rule} {f.path}:{f.line} {f.detail}")
        for key in sorted(new_violations):
            got = sum(1 for f in fails if f"{f.driver}/{f.rule}" == key)
            want = BASELINE.get(key, (0, ""))[0]
            print(f"[FAIL] 未登记或条数不符的存量违例: {key}（实跑 {got} 处，清单 {want} 处）")
        for key in sorted(stale):
            print(f"[FAIL] 豁免清单里的违例已不存在（收敛后须移出清单）: {key}")
    if args.json:
        print(json.dumps({"tool": "check_driver_skeleton",
                          "status": "pass" if clean else "fail",
                          "findings": [vars(f) for f in fails],
                          "baseline_count": len(BASELINE),
                          "evidence_count": n}, ensure_ascii=False))
        return 0 if clean else 1
    if new_violations or stale:
        print(f">>> check_driver_skeleton: FAIL（取证 {n} 文件，违例 {len(fails)} 条，"
              f"未登记或条数不符 {len(new_violations)}，过期 {len(stale)}）")
        return 1
    print(f">>> check_driver_skeleton: PASS（取证 {n} 文件，存量豁免 {len(BASELINE)} 条，"
          f"条数与清单相等；WARN 明细 {len(warns)} 条不影响退出码）")
    return 0


def _self_test_suite() -> int:
    """跑判定表用例。作用域内把取证入口换成 fixture 仓 ⇒ 自证结论不随工作区状态漂移（评审 I5）。"""
    global SELF_TEST_SCOPE
    keep_scan, keep_scope = globals()["scan_files"], SELF_TEST_SCOPE
    bad = 0
    try:
        globals()["SELF_TEST_SCOPE"] = True
        globals()["scan_files"] = lambda: dict(FIXTURE_REPO)
        for case in SELF:
            try:
                case()
                print(f"[PASS] {case.__name__}")
            except Exception as exc:  # noqa: BLE001 - 自证要报告任何异常
                bad += 1
                print(f"[FAIL] {case.__name__}: {type(exc).__name__}: {exc}")
    finally:
        globals()["scan_files"] = keep_scan
        globals()["SELF_TEST_SCOPE"] = keep_scope
    if not SELF:
        print(">>> 判据空转：一个自证用例都没注册（注册表落空不得冒充通过）", file=sys.stderr)
        return 1
    print(f">>> check_driver_skeleton --self-test: {len(SELF) - bad}/{len(SELF)} 情形符合判定表")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
