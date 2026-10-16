#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Copyright (c) 2026 ACOAUTO Team.
All rights reserved.

File: sdk_abi_rules.py
Desc: SDK 对外接口面的差异判定层 (check_sdk_abi 的后半程, 工程规则 14)

口径权威见 doc/05-专项设计/2026-10-08-驱动SDK-ABI向前兼容门禁-设计.md §4-§5。
本模块只做两件事: 把两组接口面条目配成差异 (diff_entries), 以及给每条差异定档
(classify_delta)。解析与基线读写不在这里 (见 abi_surface.py / check_sdk_abi.py)。
"""

from dataclasses import dataclass
from typing import Optional


#: 受守分发头清单的**唯一**定义处: 解析层、CLI、双副本守卫都从这里取, 两处各写一份必然漂移。
#: 判据按目录定死 (规格 G4) —— 这两个目录下的每个 .h 都必须在清单内, 由 missing_registration 双向对账。
DISTRIBUTED_HEADERS = (
    "include/lwcomm/lwcomm.h",
    "include/lwdrvcmn/lwdrvcmn.h",
    "include/lwdrvcmn/comm_helper.h",
    "include/lwdrvcmn/drvkit.h",
)


class Verdict:
    """三档判定。用裸字符串而非 Enum: 档位直接进 JSON 出口与中文摘要, 不该带包装。"""

    PASS, DECLARE, FAIL = "PASS", "DECLARE", "FAIL"
    _ORDER = {PASS: 0, DECLARE: 1, FAIL: 2}

    @classmethod
    def stricter(cls, a: str, b: str) -> str:
        """同一条差异的两个侧面都变化时取更严的一档 (规格 §5 "取更严")。"""
        return a if cls._ORDER[a] >= cls._ORDER[b] else b


@dataclass(frozen=True)
class Delta:
    """一条差异。kind: removed | added | changed。"""

    kind: str
    old: Optional[object]
    new: Optional[object]


def missing_registration(found_paths: list) -> list:
    """覆盖面双向对账: 目录里冒出的未登记头, 与清单里已消失的头, 都算覆盖面被静默改变。"""
    found = list(found_paths)
    unregistered = [p for p in found if p not in DISTRIBUTED_HEADERS]
    vanished = [h for h in DISTRIBUTED_HEADERS if h not in found]
    return unregistered + vanished


def _is_strict_prefix(old: tuple, new: tuple) -> bool:
    """旧序列是新序列的严格前缀 ⇒ 只在尾部加了东西, 已有各项原位不动。"""
    n = len(old)
    return len(new) > n and tuple(new[:n]) == tuple(old)


def _params_extend(old_params: tuple, new_params: tuple) -> bool:
    """形参表的尾部追加且新增项全部带默认值 ⇒ 源码兼容 (旧调用点仍可编译)。"""
    return _is_strict_prefix(old_params, new_params) and all("=" in p for p in new_params[len(old_params):])


def _method_parts(sig: str) -> tuple:
    """把归一化方法签名拆成 (头部, 参数表, 尾注), 与 abi_surface 的生成侧对称。"""
    head, _, rest = sig.partition("(")
    close = -1
    for i, ch in enumerate(rest):
        if ch == ")":
            close = i
            break
    if close < 0:
        return head, (rest,) if rest else (), ""
    params = tuple(p for p in rest[:close].split(",") if p)
    return head, params, rest[close + 1:].strip()


def _func_verdict(old, new) -> str:
    if _params_extend(old.payload, new.payload):
        # C 链接无名字修饰, 调用方按 cdecl 清栈: 旧调用者少弹一个参数就是栈损坏, 硬破坏。
        # C++ 侧默认值在调用点展开, 源码兼容但已编好的 .so 与新头不匹配 ⇒ 需声明。
        return Verdict.FAIL if old.linkage == "C" else Verdict.DECLARE
    return Verdict.FAIL


def _record_payload_verdict(old, new) -> str:
    if old.payload == new.payload:
        # 成员一字不差而签名仍不同 ⇒ 变的是标签名/别名/基类表：名字与布局可比性都在接口面上
        return Verdict.PASS if old.signature == new.signature else Verdict.FAIL
    if old.category == "union":
        # union 成员重叠: 连尾部追加都会改 sizeof 与对齐, 旧调用方按小尺寸分配即越界。
        return Verdict.FAIL
    if _is_strict_prefix(old.payload, new.payload):
        # 成员不需要"带默认值"这一条: 已有成员原位不动就是源码兼容, 变的是 sizeof —— 二进制不兼容, 正是 DECLARE 档
        return Verdict.DECLARE
    return Verdict.FAIL                                # 换序、改类型、删除、改访问分段


def _methods_verdict(old, new) -> str:
    old_aux, new_aux = set(old.aux), set(new.aux)
    if old_aux == new_aux:
        return Verdict.PASS
    gone, fresh = old_aux - new_aux, new_aux - old_aux
    if any(sig.startswith("virtual ") for sig in gone | fresh):
        return Verdict.FAIL                     # vtable 出现或消失: 布局级破坏
    if not gone:
        return Verdict.PASS                     # 只增方法: 不改布局, 不改已有符号
    for gone_sig in gone:
        head, params, _flags = _method_parts(gone_sig)
        for fresh_sig in fresh:
            f_head, f_params, _ = _method_parts(fresh_sig)
            if f_head == head and _params_extend(params, f_params):
                break                           # 这一条是"尾部追加带默认值的形参"
        else:
            return Verdict.FAIL                 # 方法改名/删方法/非默认参追加
    return Verdict.DECLARE


def classify_delta(d: Delta) -> str:
    if d.kind == "added":
        return Verdict.PASS
    if d.kind == "removed":
        return Verdict.FAIL
    if d.kind != "changed":
        raise ValueError(f"未知差异类型: {d.kind}")
    old, new = d.old, d.new
    if old.category == "func":
        return _func_verdict(old, new)
    if old.category in ("struct", "class", "union"):
        return Verdict.stricter(_record_payload_verdict(old, new), _methods_verdict(old, new))
    if old.category == "enum":
        # 隐式值已在解析层展开成显式: 中间插一项会把后项全体往后挪, 子集关系即失效。
        return Verdict.PASS if set(old.payload) <= set(new.payload) else Verdict.FAIL
    if old.category == "macro":
        return Verdict.FAIL                     # 改值与改参数表同档: 调用方已按旧值内联
    return Verdict.FAIL                         # 未知类别: 宁可误报, 不可静默放行


def _group(entries: list) -> dict:
    groups: dict = {}
    for e in entries:
        groups.setdefault(e.key, []).append(e)
    return groups


def diff_entries(old: list, new: list) -> list:
    """按条目身份键 (类别, 名字, 条件) 配对, 组内再按完整内容配对。

    身份键不到参数表: 那样"给函数尾部追加一个带默认值的形参"会被看成"删一条 + 加一条",
    判成 removed ⇒ FAIL, 规格 §5 的 DECLARE 档从此不可达。重载由组内精确配对处理:
    两边各剩一条 ⇒ changed; 剩多条 ⇒ 按增删上报 (从严, 不猜)。
    """
    old_groups, new_groups = _group(old), _group(new)
    deltas: list = []
    for key in sorted(set(old_groups) | set(new_groups)):
        left = list(old_groups.get(key, []))
        right = list(new_groups.get(key, []))
        for e in list(left):
            if e in right:
                right.remove(e)
                left.remove(e)
        if len(left) == 1 and len(right) == 1:
            deltas.append(Delta("changed", left[0], right[0]))
            continue
        deltas.extend(Delta("removed", e, None) for e in left)
        deltas.extend(Delta("added", None, e) for e in right)
    return deltas


# ===================== 声明账本的双向自洽 (规格 §5.1) =====================

import re

_ISSUE_NO_RE = re.compile(r"^\d{1,6}$")


def ledger_key(header: str, category: str, name: str) -> str:
    """账本键的唯一定义处：判定层与扫描层都用它，两处各拼一份就会各错一份。"""
    return f"{header}|{category}|{name}"


def judge_declared(actual_declares: set, ledger: dict) -> list:
    """实际 DECLARE 集合与账本双向对账：多一条（未声明）与少一条（未清账）都是错。

    单向校验的失效方向是账本随时间烂掉：变更回滚了、声明还留着，下次真有人改同一处
    就被"已声明"顶回来——那是一条谁也说不清理由的红线（同 WAIVERS 的双向自洽律）。
    """
    keys = set(ledger)
    msgs = [f"未声明的布局变更: {key} —— 源码兼容但二进制不兼容（旧 .so 不重编即错位），"
            f"须在 declared_changes.py 的 DECLARED 里带 issue 编号登记"
            for key in sorted(actual_declares - keys)]
    msgs += [f"账本有声明但本次扫描没有该布局变更（未清账）: {key} —— "
             f"变更已回滚就把账本一起清，留着它等于覆盖面虚胖"
            for key in sorted(keys - actual_declares)]
    return msgs


def judge_ledger_values(ledger: dict) -> list:
    """账本的值必须是真实 issue 编号。PENDING(n) 只允许出现在本地未提交的中间态。"""
    return [f"DECLARED[{key}] 的值 {value!r} 不是 issue 编号：占位符须在提交前换成真实编号"
            for key, value in sorted(ledger.items()) if not _ISSUE_NO_RE.match(str(value))]


# ===================== 分发副本的接口一致 (规格 G3 / N4) =====================

#: 显式配对，不做路径推导：四对孪生分别在 `src/driver-sdk/lwdrvcmn/`（三对）与
#: `src/comms/lwcomm/`（一对），两个库的目录规则不一致，写死才看得见，推导会假装有规则。
#: 用例 `_t_dual_copy_list_matches_actual_twins_on_disk` 会去 `src/` 按文件名反查同名孪生，
#: "有孪生却没进清单"即判红——清单不靠人记得（首版就漏过 `lwcomm.h` 一次）。
DUAL_COPIES = (
    ("lwdrvcmn.h", "include/lwdrvcmn/lwdrvcmn.h", "src/driver-sdk/lwdrvcmn/lwdrvcmn.h"),
    ("comm_helper.h", "include/lwdrvcmn/comm_helper.h", "src/driver-sdk/lwdrvcmn/comm_helper.h"),
    ("drvkit.h", "include/lwdrvcmn/drvkit.h", "src/driver-sdk/lwdrvcmn/drvkit.h"),
    ("lwcomm.h", "include/lwcomm/lwcomm.h", "src/comms/lwcomm/lwcomm.h"),
)


def judge_dual_copy(pair_name: str, a: list, b: list) -> list:
    """只比接口摘要集合（签名 + 预处理器条件），不比字节。

    字节级一致由 Stage 0.4 的 `check_comm_helper_sync.sh` 唯一负责（规格 N4）；本函数管的是
    "两份副本对外承诺的是不是同一张脸"——只改一侧时，驱动按分发头编译、库按源码侧实现，
    错位要到运行时才暴露。
    """
    only_a = sorted({(e.cond, e.signature) for e in a} - {(e.cond, e.signature) for e in b})
    only_b = sorted({(e.cond, e.signature) for e in b} - {(e.cond, e.signature) for e in a})
    if not (only_a or only_b):
        return []

    def brief(items):
        shown = "; ".join(sig for _cond, sig in items[:3])
        return f"[{shown}]" + ("…" if len(items) > 3 else "")

    return [f"双副本接口不一致 [{pair_name}]: 仅分发侧 {brief(only_a)} | 仅源码侧 {brief(only_b)}"]
