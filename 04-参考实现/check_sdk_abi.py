#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Copyright (c) 2026 ACOAUTO Team.
All rights reserved.

File: check_sdk_abi.py
Desc: 驱动 SDK 对外接口 ABI 向前兼容守卫 (工程规则 14)

口径权威见 doc/05-专项设计/2026-10-08-驱动SDK-ABI向前兼容门禁-设计.md。全程静态解析三个
分发头, 不执行编译器、不依赖 build/ 与 lib/ —— Windows Git Bash 与 Linux 同一条命令可跑。

编排入口是 scan()（登记双向校验 → 逐头扫描 → 与基线差分 → 三档判定 → 声明账本双向自洽），
CLI 四个出口只是它的一层薄壳；双副本接口一致在 sdk_abi_rules.judge_dual_copy。
"""

import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

if sys.version_info < (3, 9):        # 门禁用 3.9+ 的 dict[str, str] 标注
    raise SystemExit("check_sdk_abi 需要 Python 3.9+")

# 共享机坑 (issue #233 同族): Windows GBK 控制台下打印中文判据行会抛 UnicodeEncodeError,
# 看起来像被测项失败。入口与子进程输出都强制 UTF-8。
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import abi_surface                                    # noqa: E402
import sdk_abi_rules as rules                         # noqa: E402
from abi_surface import CondStack, strip_comments     # noqa: E402

_SELF_TESTS = []

# 递归防护标记: 自证套件里的用例会起子进程跑本脚本的 CLI。子进程带此标记时, main 的自证
# 分支直接短路返回, 使"自证触发自证"在结构上不可能 (2026-10-14 曾因缺少它把套件拖死)。
_NESTED_SELFTEST_ENV = "CHECK_SDK_ABI_NESTED_SELFTEST"

# 本次进程是否真的跑过自证套件 —— 进程出口闸据此核对"退 0"有没有证据 (延后项 1, issue #274)。
# 只在 _run_self_tests() 内置真; 判"自证形态是否取证"用的是调用方 argv, 两者互不相关, 所以
# 递归防护短路 (退 3) 那条路径不会干扰它。
_SELFTEST_EXECUTED = False


def self_test(fn):
    _SELF_TESTS.append(fn)
    return fn


def only(xs):
    """解析层用例统一用它: 断言"恰好抽到 1 条", 而不是取第一条。

    漏抽与多抽是本守卫最危险的失效形态 (只守半张脸却全绿), 取第一条会把它们全吞掉。
    """
    assert len(xs) == 1, f"期望恰好 1 条, 实得 {len(xs)}: {[getattr(x, 'name', x) for x in xs]}"
    return xs[0]


# ============================ 判定表用例 ============================

@self_test
def _t_block_comment_stripped():
    # 块注释里的 struct 字样不得被当成声明; 注释文本整体消失
    src = "/* struct Fake { int x; } */\nreal_decl;\n"
    assert strip_comments(src) == "\nreal_decl;\n"


@self_test
def _t_cond_stack_tracks_ifndef_and_else():
    st = CondStack()
    st.push("defined(_WIN32)")
    assert st.current() == "defined(_WIN32)"
    st.negate()                       # #else
    assert st.current() == "!defined(_WIN32)"
    st.pop()
    assert st.current() == ""


@self_test
def _t_entry_is_keyable_and_order_free():
    # 条目要进 set 做双向差集，必须可哈希；同一条目两次构造相等
    e1 = abi_surface.Entry(category="func", name="drv_connect", cond="", linkage="C",
                           signature="int drv_connect(LWDEVICE*,int)",
                           payload=("LWDEVICE*", "int"), aux=())
    e2 = abi_surface.Entry(category="func", name="drv_connect", cond="", linkage="C",
                           signature="int drv_connect(LWDEVICE*,int)",
                           payload=("LWDEVICE*", "int"), aux=())
    assert e1 == e2 and len({e1, e2}) == 1
    try:
        e1.name = "x"                                    # type: ignore[misc]
    except Exception:
        return
    raise AssertionError("Entry 可变 ⇒ 判定过程可能自改基线, 必须 frozen")


@self_test
def _t_multiline_export_func_joined():
    src = ('LWDRIVER_EXPORTS int drv_gettag_data(LWDEVICE *device, LWTAG *tag, char *buffer,\n'
           '                                    unsigned int len, int *ret_value_len,\n'
           '                                    unsigned int *tagmsec, int *tag_quantity);\n')
    e = only(abi_surface.parse_func(src, ""))
    assert e.category == "func" and e.name == "drv_gettag_data"
    assert e.linkage == "C", "LWDRIVER_EXPORTS 即 extern \"C\""
    assert e.payload[-1] == "int*", e.payload


@self_test
def _t_varargs_and_void_param_normalized():
    a = only(abi_surface.parse_func('LWDRIVER_EXPORTS void drv_logmessage(int level, const char *fmt, ...);', ""))
    assert a.payload == ("int", "const char*", "..."), a.payload
    b = only(abi_surface.parse_func('LWCOMM_API static const char *GetHomePath(void);', ""))
    assert b.payload == (), "形参 (void) 归一为空参数表, 与 () 同一条目"


@self_test
def _t_param_names_stripped_defaults_kept():
    e = only(abi_surface.parse_func(
        'inline long safe_strtol(const std::string& s, long def = 0, bool* ok = nullptr) { return 0; }', ""))
    assert e.name == "safe_strtol" and e.linkage == "CXX"
    assert e.payload == ("const std::string&", "long=0", "bool*=nullptr"), e.payload


@self_test
def _t_object_macro_value_normalized_and_guard_skipped():
    m = only(abi_surface.parse_macro('#define LW_OS_DIR_SEPARATOR "\\\\"  /* win */', "defined(_WIN32)"))
    assert m.payload == ('"\\\\"',), m.payload
    assert m.cond == "defined(_WIN32)"
    assert abi_surface.parse_macro('#define _IOT_PLATFORM_COMM_HELPER_H', "") == [], "空值守卫宏不入基线"


@self_test
def _t_funclike_macro_records_name_and_params_only():
    m = only(abi_surface.parse_macro('#define SAFE_FREE(p) if (p) { \\\n free(p); \\\n p = NULL; }', ""))
    assert m.name == "SAFE_FREE" and m.payload == ("p",), "展开体是实现细节, 只记参数表"


@self_test
def _t_slash_inside_string_literal_survives():
    # 朴素正则剥注释会把值里的 "//" 当行注释吃掉, 值被截断且不报错
    e = only(abi_surface.parse_macro('#define LW_URL_PREFIX "http://a/"  /* 值里有斜杠 */', ""))
    assert e.payload == ('"http://a/"',), e.payload


@self_test
def _t_comment_words_are_not_decls():
    assert abi_surface.parse_func('/// 批量发布已格式化的 tag 值, 框架负责序列化+推送到 node-server', "") == []
    assert abi_surface.parse_macro('// #define FAKE 1', "") == []


@self_test
def _t_typedef_struct_members_ordered():
    src = 'typedef struct _LWTIMER { int period_ms; int phase_ms; void *internal_ref; } DRVTIMER;'
    got = abi_surface.parse_record(src, "")
    assert [e.name for e in got] == ["DRVTIMER"], "身份名取调用方书写的 typedef 别名, 不是标签"
    assert got[0].category == "struct"
    assert "_LWTIMER" in got[0].signature, "标签名留在签名里：改标签同样要报警"
    assert got[0].payload == ("int period_ms", "int phase_ms", "void* internal_ref"), got[0].payload


@self_test
def _t_forward_decl_produces_no_members():
    assert abi_surface.parse_record('struct _LWDRIVER;', "") == [], "前向声明不是布局条目"


@self_test
def _t_nested_class_qualified_and_parent_kept():
    src = ('class LWFileHelper { public: struct dir_entry { bool is_directory; std::string name; }; '
           'class dir_entry_set { private: std::vector<dir_entry> entries; public: void add(const dir_entry& e); }; };')
    names = sorted(e.name for e in abi_surface.parse_record(src, ""))
    assert names == ["LWFileHelper", "LWFileHelper::dir_entry", "LWFileHelper::dir_entry_set"], names


@self_test
def _t_struct_data_order_sensitive_but_methods_sorted():
    src = ('struct PubTagValuePool { std::deque<std::string> strs; '
           'const char* keep(const std::string& s); };')
    e = only(abi_surface.parse_record(src, ""))
    assert e.payload == ("std::deque<std::string> strs",), "数据成员序即布局"
    assert len(e.aux) == 1 and "keep" in e.aux[0], "方法进无序 aux"


@self_test
def _t_overloads_are_distinct_entries_and_keys():
    src = ('class X { public: static int ReadFile(const char *pFileName, char **pFileContent, int *lFileSize); '
           'static int ReadFile(const char *pFileName, std::vector<char>& buffer); };')
    methods = [a for e in abi_surface.parse_record(src, "") for a in e.aux if "ReadFile" in a]
    assert len(methods) == 2, f"重载必须各自成条, 实得 {methods}"
    assert len(set(methods)) == 2, "两条的归一化签名不得相同"
    # 主键到"类别+名字+条件"为止：参数表留在 payload 里由 diff 配对（见判定层用例
    # _t_overload_group_pairs_by_payload）。把参数表放进主键会让改签名看成删一条加一条,
    # 规格 §5 的 DECLARE 档从此不可达。
    a = abi_surface.Entry("func", "ReadFile", "", "CXX", "int ReadFile(char**)", ("char**",), ())
    b = abi_surface.Entry("func", "ReadFile", "", "CXX", "int ReadFile(vector&)", ("std::vector<char>&",), ())
    assert a.key == b.key, "同名重载共用一个身份键, 差异由 payload 承载"
    assert a != b, "条目本身仍按参数表区分, 不得互相折叠"


@self_test
def _t_anon_struct_under_typedef_not_duplicated():
    src = 'typedef struct { int a; } AnonPair;'
    got = abi_surface.parse_record(src, "")
    assert len(got) == 1 and got[0].name == "AnonPair", got


@self_test
def _t_enum_items_get_explicit_values():
    # 枚举值是真 ABI: 中间插一项会把后项全往后挪, 必须能逐项比出来
    src = 'enum Mode { A = 1, B = 2, C };'
    e = only(abi_surface.parse_record(src, ""))
    assert e.category == "enum"
    assert e.payload == ("A=1", "B=2", "C=3"), e.payload


@self_test
def _t_inline_defs_friends_and_export_macros():
    # 真实头文件形态 (lwcomm.h::dir_entry_set): 就地定义无尾分号、friend 不入面、导出宏非接口
    src = ('class Set { private: std::vector<int> v; public: void add(int x) { v.push_back(x); } '
           'LWCOMM_API static size_t size() const { return v.size(); } '
           'friend int Scan(const char*, Set&); Set() = default; ~Set() = default; };')
    e = only(abi_surface.parse_record(src, ""))
    assert e.payload == ("std::vector<int> v",), e.payload
    assert e.aux == ("Set()", "static size_t size() const", "void add(int)", "~Set()"), e.aux


REPO_ROOT = Path(__file__).resolve().parent.parent          # scripts/ 的上一级 = 仓库根
BASELINE_DIR = Path(__file__).resolve().parent / "abi_baseline"


def run_cli(args, cwd=None, merge_stderr=False):
    """跑本脚本，返回 (exit, 输出)。

    encoding="utf-8" 显式指定：不指定时 Windows 侧按 GBK 解码子进程输出，含中文的判据行
    会变成乱码假失败（#233 同族）。

    一律带递归防护标记: 本函数只被自证用例调用, 一旦某个被改坏的实现让子进程又落回自证
    分支, 没有这道防护就会逐层 fork 把门禁挂死。标记对扫描 / explain 分支无影响。

    merge_stderr: 用法错误目前打在 stdout, 但本仓口径是"CLI 分派一律用 argparse", 而
    argparse 的用法错误在 stderr。不合并捕获, 真按这条口径迁移时会把断言打红 —— 那是
    探针过拟合, 不是回归。
    """
    env = dict(os.environ)
    env[_NESTED_SELFTEST_ENV] = "1"
    p = subprocess.run([sys.executable, str(Path(__file__).resolve()), *args],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", cwd=cwd or REPO_ROOT, env=env)
    return p.returncode, (p.stdout + p.stderr) if merge_stderr else p.stdout


# ============================ 判定层夹具 (Task 4/6/7 共用) ============================

def entry(name="f", category="func", cond="", linkage="CXX", payload=("int",), aux=()):
    return abi_surface.Entry(category=category, name=name, cond=cond,
                             linkage=linkage, signature=f"{name}{payload}",
                             payload=tuple(payload), aux=tuple(aux))


def with_payload(e, payload):
    return entry(e.name, e.category, e.cond, e.linkage, payload, e.aux)


def with_aux(e, extra):
    return entry(e.name, e.category, e.cond, e.linkage, e.payload, tuple(e.aux) + (extra,))


def macro_value(e, v):
    return entry(e.name, "macro", e.cond, e.linkage, (v,), e.aux)


def removed(e):
    return rules.Delta("removed", e, None)


def added(e):
    return rules.Delta("added", None, e)


def changed(a, b):
    return rules.Delta("changed", a, b)


F = entry("drv_connect", payload=("LWDEVICE*", "int"))                       # C 链接两参函数
S2 = entry("DRVTIMER", "struct", payload=("int period_ms", "int phase_ms"))  # 两成员结构体
M = entry("LW_LOGLEVEL_NOTICE", "macro", payload=("0x20",))                  # 值为 0x20 的宏
C1 = entry("LWComm", "class", payload=(), aux=("static int Sleep(unsigned int)",
                                               "static const char* GetLogPath()"))


def reordered(e):
    return entry(e.name, e.category, e.cond, e.linkage, tuple(reversed(e.payload)), e.aux)


def tail_extended(e, m):
    return entry(e.name, e.category, e.cond, e.linkage, tuple(e.payload) + (m,), e.aux)


def shuffled_methods(e):
    return entry(e.name, e.category, e.cond, e.linkage, e.payload, tuple(reversed(e.aux)))


# ============================ 判定表用例 (Task 4) ============================

@self_test
def _t_removed_func_is_fail():
    assert rules.classify_delta(removed(F)) == rules.Verdict.FAIL


@self_test
def _t_param_type_change_is_fail():
    assert rules.classify_delta(changed(F, with_payload(F, ("LWDEVICE*", "int", "float")))) == rules.Verdict.FAIL


@self_test
def _t_c_linkage_param_append_is_fail():
    # 审查重点 2：C 链接追加形参 = 栈损坏，不是"需声明"。两种追加形态都要钉：
    # 带默认值的那条才是 C 专属分支的落点——默认值在调用点由调用方编译器展开，
    # 已编好的 .so 少弹一个参数与"追加无默认形参"同样损坏，不得因为"带默认值"就降成 DECLARE。
    for extra in ("int", "int=0"):
        f = entry(name="drv_connect", category="func", linkage="C", payload=("LWDEVICE*", "int"))
        g = entry(name="drv_connect", category="func", linkage="C",
                  payload=("LWDEVICE*", "int", extra))
        assert rules.classify_delta(changed(f, g)) == rules.Verdict.FAIL, extra


@self_test
def _t_cxx_default_param_append_is_declare():
    f = entry(name="safe_strtol", category="func", linkage="CXX", payload=("const std::string&",))
    g = entry(name="safe_strtol", category="func", linkage="CXX", payload=("const std::string&", "long=0"))
    assert rules.classify_delta(changed(f, g)) == rules.Verdict.DECLARE


@self_test
def _t_struct_member_reorder_is_fail():
    assert rules.classify_delta(changed(S2, reordered(S2))) == rules.Verdict.FAIL


@self_test
def _t_struct_tail_member_is_declare():
    assert rules.classify_delta(changed(S2, tail_extended(S2, "int brand_new"))) == rules.Verdict.DECLARE


@self_test
def _t_macro_value_change_is_fail():
    # 值必须真的变了：改成同一个 0x20 是对"无变化"断 FAIL, 钉不住任何行为
    assert rules.classify_delta(changed(M, macro_value(M, "0x21"))) == rules.Verdict.FAIL


@self_test
def _t_new_func_is_pass_and_added_macro_is_pass():
    assert rules.classify_delta(added(entry(name="drv_brand_new"))) == rules.Verdict.PASS
    assert rules.classify_delta(added(entry(name="TAG_DT_NEW", category="macro",
                                            payload=("14",)))) == rules.Verdict.PASS


@self_test
def _t_registration_list_is_bidirectional():
    # 清单里登了但文件没了（被改名/移走）与 新增分发头没登 ⇒ 同属覆盖面被静默改变，双向都要红
    assert rules.missing_registration(list(rules.DISTRIBUTED_HEADERS)) == []
    assert rules.missing_registration(list(rules.DISTRIBUTED_HEADERS) + ["include/lwcomm/new.h"])
    assert rules.missing_registration(rules.DISTRIBUTED_HEADERS[1:])


@self_test
def _t_class_method_order_shuffle_is_pass():
    # 方法序不涉布局：只换序不得变红
    assert rules.classify_delta(changed(C1, shuffled_methods(C1))) == rules.Verdict.PASS


@self_test
def _t_virtual_appears_is_fail():
    assert rules.classify_delta(changed(C1, with_aux(C1, "virtual void f()"))) == rules.Verdict.FAIL


@self_test
def _t_member_default_param_append_is_declare():
    # 规格 §5 DECLARE 第二行点名"C++ 成员函数尾部追加带默认值的形参"：源码兼容, 已编好的驱动不重编则符号/调用不匹配
    old = entry("LWComm", "class", payload=(), aux=("static int Sleep(unsigned int)",))
    new = entry("LWComm", "class", payload=(), aux=("static int Sleep(unsigned int,int=100)",))
    assert rules.classify_delta(changed(old, new)) == rules.Verdict.DECLARE


@self_test
def _t_union_member_change_is_fail_even_at_tail():
    # union 成员重叠：尾部追加改变 sizeof 与对齐, 旧调用方按小尺寸分配即越界 —— 不是 struct 那档"需声明"
    u1 = entry("U", "union", payload=("int a", "float b"))
    u2 = entry("U", "union", payload=("int a", "float b", "double c"))
    assert rules.classify_delta(changed(u1, u2)) == rules.Verdict.FAIL


@self_test
def _t_overload_group_pairs_by_payload():
    # 同名重载必须按参数表配对：删掉一个重载 = removed(FAIL)，改一个重载 = changed；
    # 若主键细到参数表, "加一个带默认值的形参"会被看成删一条+加一条, DECLARE 档永不可达
    a = entry("ReadFile", linkage="CXX", payload=("const char*", "char**"))
    b = entry("ReadFile", linkage="CXX", payload=("const char*", "std::vector<char>&"))
    c = entry("ReadFile", linkage="CXX", payload=("const char*", "char**"))
    deltas = rules.diff_entries([a, b], [c])
    assert len(deltas) == 1 and deltas[0].kind == "removed", [d.kind for d in deltas]
    grown = rules.diff_entries([a], [entry("ReadFile", linkage="CXX",
                                          payload=("const char*", "char**", "int* =nullptr"))])
    assert [d.kind for d in grown] == ["changed"], [d.kind for d in grown]


@self_test
def _t_identical_entries_produce_no_delta():
    assert rules.diff_entries([F, S2, M, C1], [F, S2, M, C1]) == []


# ============================ 扫描与基线用例 (Task 5) ============================

@self_test
def _t_branch_declarations_are_all_captured():
    # 审查重点 3：漏抽一个预处理器分支＝只守半张脸，且两分支同名宏会互相顶掉
    entries = abi_surface.scan_header(Path(rules.DISTRIBUTED_HEADERS[0]))   # lwcomm.h
    seps = [e for e in entries if e.category == "macro" and e.name == "LW_OS_DIR_SEPARATOR"]
    assert len(seps) == 2, f"两分支各须一条，实得 {len(seps)}"
    assert {s.cond for s in seps} == {"defined(_WIN32)", "!defined(_WIN32)"}, seps
    assert {s.payload[0] for s in seps} == {'"\\\\"', '"/"'}
    fs = [e for e in entries if e.name == "LWFileSystem"]
    assert fs and all(e.cond == "LWFS_HAS_CPP17" for e in fs), "整类被 #if 包住时条件不得丢"


@self_test
def _t_record_entry_named_by_typedef_alias_and_tag_stays_visible():
    # 调用方写的是 LWTAG 而非 struct _LWTAG：条目名必须是别名，标签名留在签名里，
    # 否则"只改别名"这种让全部驱动编译失败的动作在差集里完全隐形。
    entries = abi_surface.scan_header(Path("include/lwdrvcmn/lwdrvcmn.h"))
    tags = {e.name for e in entries if e.category == "struct"}
    assert {"LWTAG", "LWDEVICE", "LWDRIVER", "DRVTIMER"} <= tags, tags
    assert "_LWTAG" not in tags, "标签名不再充当条目身份（它已在签名里）"
    lwtag = next(e for e in entries if e.name == "LWTAG")
    assert "_LWTAG" in lwtag.signature, lwtag.signature


@self_test
def _t_record_non_layout_change_is_fail():
    # 成员一字不差而签名仍不同 ⇒ 改的是标签名/别名/基类表：不是"没变"
    same = entry("T", "struct", payload=("int a",), aux=())
    renamed = abi_surface.Entry("struct", "T", "", "", "struct OTHER T(int a)", ("int a",), ())
    assert rules.classify_delta(changed(same, renamed)) == rules.Verdict.FAIL


@self_test
def _t_plain_typedef_is_an_entry():
    got = abi_surface.parse_typedef("typedef unsigned int lw_msgq_key_t;", "")
    e = only(got)
    assert e.category == "typedef" and e.name == "lw_msgq_key_t" and e.payload == ("unsigned int",)


@self_test
def _t_baseline_roundtrip_is_lossless():
    entries = abi_surface.scan_header(Path(rules.DISTRIBUTED_HEADERS[1]))
    text = render_baseline(entries)
    back = parse_baseline(text)
    # 基线按行排序写入（源码里换个位置不该让基线产生噪声 diff），所以无损是「多重集级」的：
    # 条数相等 + 集合相等，即往返既不吞条目也不凭空造条目。
    assert len(back) == len(entries), f"往返后条数变了: {len(back)} != {len(entries)}"
    assert set(back) == set(entries), "基线不可无损回读 ⇒ 每次扫描都可能自证不等"


@self_test
def _t_missing_baseline_file_is_fail():
    with tempfile.TemporaryDirectory() as d:
        st = scan(baseline_dir=Path(d))
    assert st.exit_code == 1 and any("基线缺失" in r["msg"] for r in st.records)


@self_test
def _t_unregistered_header_is_fail():
    # 新增分发头未进登记清单 ⇒ 覆盖面被静默缩小，必须红；它也不在扫描范围内（还没登记就谈不上基线）
    st = scan(headers=list(rules.DISTRIBUTED_HEADERS) + ["include/lwcomm/brand_new.h"])
    assert st.exit_code == 1 and any("brand_new.h" in r["msg"] for r in st.records)


@self_test
def _t_unreadable_registered_header_is_missing_material():
    # 清单登了、文件却读不到（被移走/改名后仍在 DISTRIBUTED_HEADERS 里）= 判据缺料，退出码 2
    st = scan(headers=["include/lwcomm/gone.h"], require_registration=False,
              registered=("include/lwcomm/gone.h",))
    assert st.exit_code == 2 and any("判据缺料" in r["msg"] for r in st.records)


@self_test
def _t_explain_reports_a_real_entry_and_rejects_a_fake_one():
    code, out = run_cli(["--explain", "include/lwdrvcmn/lwdrvcmn.h|func|drv_connect"])
    assert code == 0 and "LWDEVICE*" in out
    code2, out2 = run_cli(["--explain", "include/lwdrvcmn/lwdrvcmn.h|func|nope"])
    assert code2 == 1 and "未找到" in out2, "查无此项不得静默返回 0（那会让 --explain 变成假绿工具）"
    code3, out3 = run_cli(["--explain", "no/such.h|func|nope"])
    assert code3 == 2 and "判据缺料" in out3, "文件读不到要说缺料，不能含糊成「没这个符号」"


@self_test
def _t_json_single_line_output_and_clean_real_baseline():
    a = run_cli(["--json"])[1]
    assert len(a.strip().splitlines()) == 1, f"--json 输出不是单行: {a[:200]}"
    payload = json.loads(a)
    # 本条是**自证套件内**唯一核对"真实分发头 ↔ 已登记基线无漂移"的用例; 挂载层的第二持有者
    # 是 check_all.sh Stage 0.17 的"基线差分"那一步。断言必须自带信息:
    # 接口面真被破坏时若只剩一条空消息, 门禁输出里就看不出破坏了什么 (#274 另立延后项)。
    assert payload["exit"] == 0, \
        f"真实基线与分发头出现差异 (退出码 {payload['exit']}): {a[:400]}"


@self_test
def _t_scan_mode_rejects_unknown_flags():
    """扫描形态也必须拒未知参数 —— "CLI 分派一律 argparse"这条口径落地的地方。

    这条原本是**反向**的 (`_t_scan_mode_ignores_unknown_flags_pending_argparse`)，钉的是既存
    宽松语义，docstring 里写着"迁 argparse 时删掉或反向加严"；迁移就发生在本票，于是它加严。
    旧语义"静默忽略"的实际代价见 `_t_update_baseline_rejects_json_instead_of_silent_noop`：
    一个组合被无声降级成另一种形态，还报成功。
    """
    exit_code, out = run_cli(["--json", "--unknown-flag-for-probe"], merge_stderr=True)
    assert exit_code == 2, f"扫描形态仍在静默忽略未知参数 (rc={exit_code}): {out[:160]}"
    assert "--unknown-flag-for-probe" in out, f"没点名叫出被拒的那个参数: {out[:160]}"


@self_test
def _t_update_baseline_rejects_json_instead_of_silent_noop():
    """`--json --update-baseline` 不得"一个字节的基线都没写却报成功"。

    旧实现用 `argv[0] == "--update-baseline"` 匹配，`--json` 排在前面就不匹配 ⇒ 落进扫描、
    退 0、基线未动 —— 以"我已经更新过基线了"的假象骗过操作者，比报错危险得多。
    本用例只在**被拒绝**这一格取证：退 2 且三份基线逐字节未变，所以它不写真实基线。
    """
    before = {h: _baseline_digest(h) for h in rules.DISTRIBUTED_HEADERS}
    exit_code, out = run_cli(["--json", "--update-baseline"], merge_stderr=True)
    assert exit_code == 2, f"该组合未被拒绝 (rc={exit_code}): {out[:200]}"
    after = {h: _baseline_digest(h) for h in rules.DISTRIBUTED_HEADERS}
    changed = sorted(k for k in before if before[k] != after[k])
    assert not changed, f"被拒绝的组合却动了基线: {changed}"


@self_test
def _t_usage_error_goes_to_stderr():
    """用法错误打在 stderr、stdout 只留判定行 —— 钉住迁移后的输出形状。

    这一格当初差点变成"探针过拟合"：手工 `print` 打 stdout，而 argparse 打 stderr，
    只读 stdout 的用例在迁移当天会无理由地红。于是两边各钉一次，迁移前后都有信号。
    """
    plain = run_cli(["--self-test", "--bogus-probe"])[1]
    merged = run_cli(["--self-test", "--bogus-probe"], merge_stderr=True)[1]
    assert "--bogus-probe" in merged, f"合并捕获里也没点名: {merged[:160]}"
    assert "--bogus-probe" not in plain, f"用法错误仍打在 stdout（手工 print 的形状）: {plain[:160]}"


@self_test
def _t_self_test_rejects_unknown_flags():
    """未知参数不能把 `--self-test` 顶到差分扫描分支上。

    探针取"已命中自证分支、但在跑整套自证之前就会返回"的用法错误:
      旧实现 argv == ["--self-test"] 不匹配 → 落扫描 → 忽略未知参数 → 退 0 输出 JSON;
      新实现命中自证分支 → 报用法退 2。
    断言只点名"被拒的那个参数"，不锚中文/英文措辞 —— argparse 的用法模板是英文的，
    锚"用法"二字会让一次正当的迁移看起来像回归。
    """
    exit_code, out = run_cli(["--self-test", "--bogus-probe"], merge_stderr=True)
    assert exit_code == 2, f"未知参数未被判用法错误, 实得 rc={exit_code}: {out[:160]}"
    assert "--bogus-probe" in out, f"没点名叫出被拒的参数, 说明落进了别的分支: {out[:160]}"


@self_test
def _t_json_flag_coexists_with_self_test():
    """--ci 追加的 --json 必须在白名单里, 否则修完分派又会让 Stage 0.17 在 --ci 下恒红。

    原延后项给的处置方向"多余参数一律报用法"正是这个失效形态。断言取"提到 --bogus-probe
    的那一行"—— 不锚中文措辞（argparse 的模板是英文），也不 split 尾部，免得用法模板里的
    `[--json]` 混进来把用例做脆。
    """
    exit_code, out = run_cli(["--self-test", "--json", "--bogus-probe"], merge_stderr=True)
    assert exit_code == 2, f"rc={exit_code}: {out[:160]}"
    reject_line = next((line for line in out.splitlines() if "--bogus-probe" in line), "")
    assert reject_line, f"没有单独指出未知参数的一行: {out[:200]}"
    assert "--json" not in reject_line, f"--json 被当成未知参数拒绝了: {reject_line}"


@self_test
def _t_ci_real_argv_enters_self_test_branch():
    """门禁真实发出的 `--self-test --json` 必须命中自证分支, 不许落到差分扫描。

    这条组合正是 run_tool 在 --ci 下的实参, 却是上一版唯一没被覆盖的一格 —— 因为当时怕
    递归而绕开了它。现在靠递归防护标记 (run_cli 注入) 覆盖: 子进程命中自证分支即短路,
    既验到分派、又不递归。旧实现在这里会落扫描并输出 {"records"...} ⇒ 当场红。

    断言 rc == 3 而不是 0: 短路意味着本次进程没有取证, 专用非 0 码堵死"环境变量泄漏进
    某个 shell 就让顶层 --self-test 只打一行 [NESTED] 被判 PASS"这条零取证假绿通道。
    """
    exit_code, out = run_cli(["--self-test", "--json"], merge_stderr=True)
    assert exit_code == 3, f"短路未退专用非 0 码 (rc={exit_code}): {out[:200]}"
    assert "[NESTED]" in out, f"未进入自证分支 (即本票缺陷原形): {out[:200]}"
    assert '"records"' not in out, f"落进了差分扫描分支: {out[:200]}"


@self_test
def _t_self_test_zero_cases_is_not_pass():
    """收集不到任何用例时，"全部符合"是空真 —— 零取证必须判 FAIL。

    延后项 1 的第一种形态（注册表被清空、@self_test 装饰器被改坏、导入顺序变化导致收集落空）。
    判据不许写成"输出非空"：本文件里现成的反例就是递归防护短路 —— 它有一行输出却零取证。
    """
    code, lines = judge_self_test(0, 0)
    assert code == 1, f"零取证被判通过 (rc={code}): {lines}"
    assert not any("[PASS]" in line for line in lines), f"零取证仍打出成功契约行: {lines}"
    assert any("判据空转" in line for line in lines), f"没指名失效原因: {lines}"


@self_test
def _t_self_test_idle_is_not_pass():
    """进了自证分支却没跑套件 —— 进程入口必须把这条退 0 改判 FAIL (#274 延后项 1 形态②)。

    走**真实接线** (cli_entry → main → 出口闸)，不是只喂判据函数一张表：把闸从 cli_entry
    里摘掉而留着函数本身，表用例照样全绿，判据就沦为装饰品。
    输出用 redirect_stdout 捕获 —— 闸那行 FAIL 不该出现在一次全绿跑的标准输出里，
    否则"一次成功运行里印着判据空转"会把人支去查错的东西 (失效分辨是判据的一部分)。
    """
    saved_main, saved_flag = globals()["main"], _SELFTEST_EXECUTED
    try:
        globals()["main"] = lambda argv: 0
        globals()["_SELFTEST_EXECUTED"] = False
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_entry(["--self-test"])
        assert code == 1, f"零取证的退 0 未被改判 (rc={code})"
        assert "判据空转" in buf.getvalue(), f"没指名失效原因: {buf.getvalue()[:200]}"
        globals()["_SELFTEST_EXECUTED"] = True
        assert cli_entry(["--self-test"]) == 0, "已取证时被误改判 —— 恒红的门禁等于没有门禁"
    finally:
        globals()["main"], globals()["_SELFTEST_EXECUTED"] = saved_main, saved_flag


# ============================ 基线读写与扫描编排 ============================

BASELINE_HEADER = ("# check_sdk_abi 基线。Tab 分隔 7 列: cond / category / linkage / name / "
                   "payload / aux / signature。payload 与 aux 内部用 ; 分隔"
                   "（成员序即布局, 方法序不涉布局已排序）。行序按字典序稳定输出。")
GUARDED_DIRS = ("include/lwcomm", "include/lwdrvcmn")


def baseline_path(header: str, baseline_dir) -> Path:
    return Path(baseline_dir) / (Path(header).stem + ".abi.txt")


def _baseline_digest(header: str):
    """基线文件的内容指纹，用来断言"被拒绝的写盘组合确实没落笔"。"""
    path = baseline_path(header, BASELINE_DIR)
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def render_baseline(entries) -> str:
    lines = ["\t".join([e.cond, e.category, e.linkage, e.name,
                        ";".join(e.payload), ";".join(e.aux), e.signature]) for e in entries]
    return "\n".join([BASELINE_HEADER, *sorted(lines)]) + "\n"


def parse_baseline(text: str) -> list:
    out = []
    for line in text.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        fields = line.split("\t")
        if len(fields) != 7:
            raise SystemExit(f"基线行列数异常（期望 7，实得 {len(fields)}）: {line!r}")
        cond, category, linkage, name, payload, aux, signature = fields
        out.append(abi_surface.Entry(category=category, name=name, cond=cond, linkage=linkage,
                                     signature=signature,
                                     payload=tuple(x for x in payload.split(";") if x),
                                     aux=tuple(x for x in aux.split(";") if x)))
    return out


def discover_headers(root=REPO_ROOT) -> list:
    """受守目录下实际存在的 .h（相对仓库根、正斜杠）—— 登记清单的对照面。"""
    found = []
    for directory in GUARDED_DIRS:
        found += [p.relative_to(root).as_posix() for p in sorted((root / directory).glob("*.h"))]
    return found


def load_ledger() -> dict:
    """读 `scripts/abi_baseline/declared_changes.py` 的 DECLARED。

    账本文件缺失必须炸，不能返回空 dict —— 返回空等于"账本干净"，是假绿的一种。
    """
    path = BASELINE_DIR / "declared_changes.py"
    if not path.is_file():
        raise SystemExit(f"判据缺料: 声明账本 {path} 不存在（DECLARED 无法核对）")
    spec = importlib.util.spec_from_file_location("declared_changes", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return dict(module.DECLARED)


@dataclass
class ScanResult:
    exit_code: int
    records: list = field(default_factory=list)


def scan(headers=None, baseline_dir=BASELINE_DIR, require_registration=True, declared=None,
         registered=None):
    """扫描 → 登记双向校验 → 与基线差分 → 三档判定。CLI 只是本函数的一层薄壳。

    `headers=None` 用磁盘上真正存在的受守头；测试可注入列表以扮演"目录内容"。
    `registered=None` 用 `DISTRIBUTED_HEADERS`；注入它是为了能在用例里模拟"清单里登了、
    文件却已不在"的缺料场景，而不必改动别的模块的全局常量。
    `baseline_dir=None` 只做结构与登记检查（不等基线）。
    """
    headers = list(headers if headers is not None else discover_headers())
    registered = tuple(registered if registered is not None else rules.DISTRIBUTED_HEADERS)
    declared = dict(load_ledger() if declared is None else declared)
    records: list = []
    exit_code = 0

    def bump(code: int):
        nonlocal exit_code
        exit_code = max(exit_code, code)

    def fail(kind, name, msg, header=""):
        records.append({"verdict": "FAIL", "kind": kind, "header": header,
                        "name": name, "ledger_key": "", "msg": msg})
        bump(1)

    if require_registration:
        for problem in rules.missing_registration(headers):
            fail("registration", problem,
                 f"分发头登记与目录不符: {problem}（新增头须进 DISTRIBUTED_HEADERS，"
                 f"删除登记项同理）")

    for header in [h for h in headers if h in registered]:
        try:
            entries, unparsed = abi_surface.scan_header_strict(Path(header))
        except OSError as exc:
            records.append({"verdict": "MATERIAL", "kind": "material", "header": header,
                            "name": header, "ledger_key": "",
                            "msg": f"判据缺料: {header} 读不到 ({exc})"})
            bump(2)
            continue
        for block in unparsed:
            fail("shape", header,
                 f"解析漏抽: {header} 有像接口声明却没有条目: {block}"
                 f"（漏抽＝只守半张脸，须先扩展解析器）", header)
        for e in entries:
            if (abi_surface.COND_UNSUPPORTED_ELIF in e.cond
                    or abi_surface.COND_UNSUPPORTED_INLINE_DIRECTIVE in e.cond):
                fail("shape", e.name,
                     f"静态解析未覆盖的预处理形态 (cond={e.cond})：{header} 的 {e.name} "
                     f"条件链不可信，须先扩展解析器再放行", header)
        if baseline_dir is None:
            continue
        path = baseline_path(header, baseline_dir)
        if not path.is_file():
            fail("baseline", header,
                 f"基线缺失: {path.name} —— 确认接口面无破坏后跑 --update-baseline 生成", header)
            continue
        for d in rules.diff_entries(parse_baseline(path.read_text(encoding="utf-8")), entries):
            verdict = rules.classify_delta(d)
            target = d.old or d.new
            key = rules.ledger_key(header, target.category, target.name)
            if verdict == rules.Verdict.PASS:
                records.append({"verdict": "PASS", "kind": d.kind, "header": header,
                                "name": target.name, "ledger_key": "",
                                "msg": f"新增放行: {target.signature}"})
            elif verdict == rules.Verdict.DECLARE:
                issue = declared.get(key)
                records.append({"verdict": "DECLARE", "kind": d.kind, "header": header,
                                "name": target.name, "ledger_key": key,
                                "msg": f"布局变更需声明: {key} | 旧 [{d.old.signature if d.old else '-'}] "
                                       f"新 [{d.new.signature if d.new else '-'}]"
                                       + (f"（账本已登记 issue {issue}）" if issue else "（账本无记录）")})
            else:
                old_sig = d.old.signature if d.old else "-"
                new_sig = d.new.signature if d.new else "-"
                fail("abi", target.name,
                     f"破坏性变更({d.kind}): {header} {target.category} {target.name} "
                     f"| 旧 [{old_sig}] 新 [{new_sig}]", header)

    actual_declares = {r["ledger_key"] for r in records if r["verdict"] == "DECLARE"}
    for msg in rules.judge_declared(actual_declares, declared) + rules.judge_ledger_values(declared):
        fail("declare-ledger", "", msg)
    return ScanResult(exit_code, records)

# ============================ 声明账本用例 (Task 6) ============================

@self_test
def _t_declare_without_ledger_entry_is_fail():
    msgs = rules.judge_declared({"include/lwdrvcmn/lwdrvcmn.h|struct|LWTAG"}, {})
    assert msgs and "未声明" in msgs[0]


@self_test
def _t_declare_with_ledger_entry_is_pass():
    k = "include/lwdrvcmn/lwdrvcmn.h|struct|LWTAG"
    assert rules.judge_declared({k}, {k: "271"}) == []


@self_test
def _t_stale_ledger_entry_is_fail():
    # 变更已回滚而账本未清 = 覆盖面虚胖，与未声明同罪（同 WAIVERS 的双向自洽律）
    k = "include/lwcomm/lwcomm.h|class|LWComm"
    msgs = rules.judge_declared(set(), {k: "271"})
    assert msgs and k in msgs[0], msgs


@self_test
def _t_pending_placeholder_does_not_break_self_consistency():
    k = "include/lwcomm/lwcomm.h|struct|dir_entry"
    assert rules.judge_declared({k}, {k: "PENDING(1)"}) == [], "占位期只看集合，不看值"


@self_test
def _t_ledger_values_must_be_issue_numbers():
    assert any("占位符" in m for m in rules.judge_ledger_values({"k": "TBD"}))
    assert any("占位符" in m for m in rules.judge_ledger_values({"k": "PENDING(1)"}))
    assert rules.judge_ledger_values({"k": "271"}) == []


@self_test
def _t_scan_reports_stale_ledger_entry_as_fail():
    # 账本登了一条本次扫描并不存在的布局变更 ⇒ 必须红，否则账本会随时间烂掉而无人察觉
    st = scan(declared={"include/lwdrvcmn/lwdrvcmn.h|struct|LWTAG": "271"})
    assert st.exit_code == 1 and any("未清账" in r["msg"] for r in st.records), st.records


@self_test
def _t_default_ledger_is_self_consistent_not_pinned_empty():
    """账本钉的是不变量（每条都带真实 issue 编号），不是「首版为空」这个一次性快照。

    把 `DECLARED == {}` 钉进 --self-test 的后果：第一次有人照设计登记一条布局变更，
    Stage 0.17 就恒红，而最短的「变绿路径」是把刚登记的账本删掉——那正是把守卫推向假绿。
    """
    ledger = load_ledger()
    assert isinstance(ledger, dict), "账本必须是 dict"
    assert rules.judge_ledger_values(ledger) == [], "账本里的值必须全部是真实 issue 编号"


# ============================ 双副本一致用例 (Task 7) ============================

def scan_pair(pair_name: str) -> tuple:
    """按 DUAL_COPIES 的显式配对扫两侧（不推导路径：两个库的孪生位置规则不同）。"""
    dist, twin = next((d, t) for n, d, t in rules.DUAL_COPIES if n == pair_name)
    return abi_surface.scan_header(Path(dist)), abi_surface.scan_header(Path(twin))


@self_test
def _t_dual_copy_interface_drift_is_fail():
    dist, _twin = scan_pair("lwdrvcmn.h")
    assert rules.judge_dual_copy("lwdrvcmn.h", dist, dist) == [], "同一份自己比，必须无消息"
    assert rules.judge_dual_copy("lwdrvcmn.h", dist,
                                 dist + [entry(name="BrandNew", category="struct")]), \
        "副本间多一个类型却没被报，等于没守"


@self_test
def _t_dual_copy_real_files_actually_agree():
    # 钉的是现实：今天两份接口一致；只改一份时上一条会红，这一条也会红
    for name, _dist, _twin in rules.DUAL_COPIES:
        dist, twin = scan_pair(name)
        assert rules.judge_dual_copy(name, dist, twin) == [], name


@self_test
def _t_dual_copy_paths_exist():
    # 孪生文件被移走时要说清是哪一个，而不是留一个 FileNotFoundError 让人猜
    missing = [p for _n, a, b in rules.DUAL_COPIES for p in (a, b) if not (REPO_ROOT / p).is_file()]
    assert missing == [], missing


# ============================ 评审收口用例 (整分支审查后补) ============================

@self_test
def _t_declared_layout_change_with_ledger_is_green():
    # DECLARE 档的正常使用路径：基线里少一个尾部成员、头里有，且账本登记了 issue ⇒ 放行
    entries = abi_surface.scan_header(Path("include/lwdrvcmn/lwdrvcmn.h"))
    lwtag = next(e for e in entries if e.name == "LWTAG")
    shrunk = abi_surface.Entry(lwtag.category, lwtag.name, lwtag.cond, lwtag.linkage,
                               lwtag.signature, lwtag.payload[:-1], lwtag.aux)
    old_baseline = [shrunk if e.name == "LWTAG" else e for e in entries]
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "lwdrvcmn.abi.txt").write_text(render_baseline(old_baseline), encoding="utf-8")
        st = scan(headers=["include/lwdrvcmn/lwdrvcmn.h"], baseline_dir=Path(d),
                  require_registration=False,
                  declared={"include/lwdrvcmn/lwdrvcmn.h|struct|LWTAG": "299"})
    assert st.exit_code == 0, st.records
    assert any(r["verdict"] == "DECLARE" for r in st.records), "已声明的变更仍要逐条点名"


@self_test
def _t_member_level_preprocessor_branch_is_marked_untrusted():
    # 规格 §4：成员级 #if/#else 不得被无条件拍平——「成员文本不变、只换分支宏」是静默通道
    text = """typedef struct S {
  int head;
#ifdef _WIN32
  void* win_field;
#else
  void* posix_field;
#endif
  int tail;
} S;
"""
    blocks = abi_surface.split_decls(abi_surface.strip_comments(text))
    assert len(blocks) == 1, blocks
    cond, _block = blocks[0]
    assert abi_surface.COND_UNSUPPORTED_INLINE_DIRECTIVE in cond, cond


@self_test
def _t_extern_c_block_is_reported_not_half_parsed():
    text = """extern "C" {
int drv_alpha(int);
int drv_beta(int);
}
"""
    entries, unparsed = abi_surface.collect_entries(
        abi_surface.split_decls(abi_surface.strip_comments(text)))
    assert unparsed, "extern C 块只守到一半却不报 = 覆盖面腰斩且全绿"
    assert entries == [], "半截条目不许进基线（会被误当成已守）"


@self_test
def _t_namespace_block_is_reported_not_half_parsed():
    text = """namespace lw {
void aaa();
void bbb();
}
"""
    entries, unparsed = abi_surface.collect_entries(
        abi_surface.split_decls(abi_surface.strip_comments(text)))
    assert unparsed and entries == [], (entries, unparsed)


@self_test
def _t_multi_declarator_line_is_reported_not_garbage():
    entries, unparsed = abi_surface.collect_entries(abi_surface.split_decls(
        abi_surface.strip_comments("void drv_one(int a), drv_two(int b);\n")))
    assert not any("drv_two" in str(e.payload) for e in entries), \
        f"多声明符一行被塞进同一条目的参数表: {[e.payload for e in entries]}"
    assert unparsed, "解析不了的形态必须上报，不许静默只守第一条"


@self_test
def _t_update_baseline_refuses_to_smooth_a_breaking_change():
    # 规格 §6/§9：更新时报 FAIL 的变更是先要解决的问题，不是可以被抹平的噪音
    entries = abi_surface.scan_header(Path("include/lwdrvcmn/lwdrvcmn.h"))
    shrunk = [e for e in entries if e.name != "drv_connect"]
    ok, lines = plan_baseline_write("include/lwdrvcmn/lwdrvcmn.h", entries, shrunk)
    assert ok is False and any("FAIL" in ln for ln in lines), lines
    lwtag = next(e for e in entries if e.name == "LWTAG")
    widened = [abi_surface.Entry(lwtag.category, lwtag.name, lwtag.cond, lwtag.linkage,
                                 lwtag.signature, lwtag.payload + ("int new_field",), lwtag.aux)
               if e.name == "LWTAG" else e for e in entries]
    ok2, lines2 = plan_baseline_write("include/lwdrvcmn/lwdrvcmn.h", entries, widened)
    assert ok2 is True and any("DECLARE" in ln for ln in lines2), lines2
    ok3, lines3 = plan_baseline_write("include/lwdrvcmn/lwdrvcmn.h", entries, entries)
    assert ok3 is True and lines3 == [], lines3


@self_test
def _t_dual_copy_list_matches_actual_twins_on_disk():
    """清单不靠人记得：分发头若在 src/ 下有同名孪生，就必须出现在 DUAL_COPIES 里。"""
    pairs = {n for n, _a, _b in rules.DUAL_COPIES}
    found = {base for header in rules.DISTRIBUTED_HEADERS
             for base in [Path(header).name]
             if any(True for _twin in REPO_ROOT.glob(f"src/**/{base}"))}
    missing = sorted(found - pairs)
    assert not missing, f"这些分发头在 src/ 下有同名孪生却没进配对清单: {missing}"


# ================================ 入口 ================================

def judge_self_test(total: int, failed: int) -> tuple:
    """自证形态的判定：返回 (退出码, 要打印的行)。纯函数，便于用例直接喂"零取证"这组数。

    `total <= 0` 判 FAIL：一条用例都没收集到时"全部符合"是空真，报绿就是零取证冒充通过
    （issue #285 那条判据空转的同型，长在 ABI 守卫自己身上，见 #274 延后项 1）。
    """
    if total <= 0:
        return 1, [">>> check_sdk_abi: 判据空转 —— 一条 self-test 都没收集到，零取证按 FAIL 处置"]
    if failed:
        return 1, [f">>> check_sdk_abi: {failed} 个 self-test 情形不符"]
    return 0, [f"[PASS] self-test {total} 情形全部符合判定表"]


def gate_self_test_evidence(code: int, executed: bool) -> tuple:
    """进程出口闸：自证形态只有真的跑过套件才允许退 0。返回 (退出码, 要打印的行)。

    这条核对只能在出口，不能在套件内 —— "进了自证分支却不跑套件"那种退化下，套件内的断言
    一行都不会执行，也就没有任何用例能报告它（#274 延后项 1 的第二种形态）。
    """
    if code == 0 and not executed:
        return 1, [">>> check_sdk_abi: 判据空转 —— 自证形态退 0 但本进程没有取证，按 FAIL 处置"]
    return code, []


def _run_self_tests() -> int:
    global _SELFTEST_EXECUTED
    _SELFTEST_EXECUTED = True
    cases = list(_SELF_TESTS)        # 快照后再迭代：用例若在跑动中改动注册表会漏跑或提前结束
    failed = 0
    for fn in cases:
        try:
            fn()
        except AssertionError as exc:
            failed += 1
            print(f"[FAIL] {fn.__name__}: {exc}")
        except Exception as exc:                       # 非断言异常也记账：一条用例崩掉不该吞掉其余判定
            failed += 1
            print(f"[ERROR] {fn.__name__}: {type(exc).__name__}: {exc}")
    code, lines = judge_self_test(len(cases), failed)
    for line in lines:
        print(line)
    return code


def plan_baseline_write(header: str, old_entries: list, new_entries: list) -> tuple:
    """`--update-baseline` 的写入决策：逐条给档，破坏性变更拒绝写入。

    规格 §9 写明"首跑就报 FAIL 是要先解决的问题，不是可以 --update-baseline 抹平的噪音"，
    而只打印"改了 N 条、其中 DECLARE M 条"的实现恰恰给了人抹平的通道——不指出哪几条是 FAIL 档，
    删掉一个函数与新增一个函数在输出里长得一样。返回 (可否写入, 逐条明细行)。
    """
    lines, blocked = [], False
    for d in rules.diff_entries(old_entries, new_entries):
        target = d.old or d.new
        verdict = rules.classify_delta(d)
        lines.append(f"[{verdict}] {header} {target.category} {target.name} | {target.signature}")
        if verdict == rules.Verdict.FAIL:
            blocked = True
    if blocked:
        lines.append(f"{header}: 存在 FAIL 档变更 ⇒ 拒绝写入基线。先恢复接口，"
                     f"或按规则 14 走大版本评审、迁移说明与 CHANGELOG 标注后再刷新基线")
    return (not blocked), lines


def _cli_update_baseline() -> int:
    """只写 *.abi.txt：DECLARE 账本由人另行登记，本命令不碰它（否则"抹平"就成了自助销账）。"""
    written, refused, declare_count = [], 0, 0
    for header in rules.DISTRIBUTED_HEADERS:
        try:
            entries, unparsed = abi_surface.scan_header_strict(Path(header))
        except OSError as exc:
            print(f"判据缺料: {header} 读不到 ({exc})")
            return 2
        if unparsed:
            print(f"[FAIL] 解析漏抽: {header} 有 {len(unparsed)} 个块未能成条，拒绝写入基线：")
            for block in unparsed:
                print(f"    {block}")
            refused += 1
            continue
        path = baseline_path(header, BASELINE_DIR)
        old = parse_baseline(path.read_text(encoding="utf-8")) if path.is_file() else []
        ok, lines = plan_baseline_write(header, old, entries)
        for line in lines:
            print(line)
        if not ok:
            refused += 1
            continue
        declare_count += sum(1 for line in lines if line.startswith("[DECLARE]"))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render_baseline(entries), encoding="utf-8", newline="\n")
        written.append(f"{path.name}({len(entries)} 条)")
    print(f"基线已写入: {', '.join(written) or '（无）'}")
    print(f"本次 DECLARE 档变更 {declare_count} 条；"
          f"DECLARED 需人工另补 scripts/abi_baseline/declared_changes.py，本命令不写它。")
    if refused:
        print(f">>> 有 {refused} 个头被拒绝刷新基线（详见上方 FAIL 行）")
        return 1
    return 0


def _cli_explain(spec: str) -> int:
    parts = [p.strip() for p in spec.split("|")]
    if len(parts) != 3:
        print("用法: --explain <头相对路径>|<类别>|<符号>")
        return 2
    header, category, name = parts
    try:
        entries = abi_surface.scan_header(Path(header))
    except OSError as exc:
        print(f"判据缺料: {header} 读不到 ({exc})")
        return 2
    hits = [e for e in entries if e.category == category and e.name == name]
    if not hits:
        print(f"未找到: {spec}")
        return 1
    for e in hits:
        print(f"{e.category} {e.name} | cond={e.cond or '(无条件)'} | linkage={e.linkage or '-'}")
        print(f"  signature: {e.signature}")
        if e.payload:
            print(f"  payload: {list(e.payload)}")
        if e.aux:
            print(f"  aux: {list(e.aux)}")
    return 0


def _build_parser() -> argparse.ArgumentParser:
    """CLI 形状的唯一出处。四种形态互斥，`--json` 只与"扫描/自证"这两个**读**形态共存。

    口径来源：`check_all.sh` 的 `run_tool` 在 `--ci` 下会给 `.py` 守卫无条件追加 `--json`，
    所以自证与扫描必须接住它（#288 的教训）；而 `--update-baseline`、`--explain` 是人在终端里
    敲的一次性动作，带错参数就该报错，不该被静默降级成另一种形态还报成功（#274 延后项 2）。
    """
    parser = argparse.ArgumentParser(
        prog="check_sdk_abi.py",
        usage=("%(prog)s [--self-test [--json]] | [--json] | [--update-baseline]"
               " | --explain <头|类别|符号>"),
        description="驱动 SDK 对外接口 ABI 向前兼容守卫 (工程规则 14)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--self-test", action="store_true", help="跑判据自证套件")
    mode.add_argument("--update-baseline", action="store_true",
                      help="只写基线，不写 DECLARED 账本")
    mode.add_argument("--explain", metavar="头|类别|符号", help="查一个条目的当前判定")
    parser.add_argument("--json", action="store_true", help="机器可读输出（仅扫描与自证形态）")
    return parser


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = _build_parser()
    try:
        opts = parser.parse_args(argv)
        if opts.json and (opts.update_baseline or opts.explain is not None):
            parser.error("--json 只用于扫描形态或 --self-test")
    except SystemExit as exc:
        # argparse 用 SystemExit 表达用法错误(2)与 --help(0)。转成返回码而不是让它冒出去：
        # 零取证的出口闸长在 cli_entry、位于 main 之后，异常越过它就等于让某条路径不受核对。
        return 0 if exc.code is None else int(exc.code)

    if opts.self_test:
        # 递归防护 —— 自证用例会起子进程跑 CLI；若分派被改坏，子进程就会再执行整套自证并逐层
        # fork：表现为门禁挂在 Stage 0.17、后续 Stage 一个不跑，并留下失控进程树
        # (2026-10-14 实测发生过一次)。带此标记的子进程直接返回可辨识的短路输出，让
        # "自证触发自证"在结构上不可能，而不是依赖"当前实现恰好正确"。
        # 短路 = 本次进程没有取证，因此**必须退非 0**：该环境变量一旦泄漏进某个 shell / CI
        # 环境，门禁顶层的 --self-test 就只输出一行 [NESTED] 而被 run_tool 判 PASS —— 与本仓
        # 要消灭的失效完全同型。3 是本脚本专用码，与 0(通过)/1(有 FAIL)/2(判据缺料或用法错误)
        # 不冲突。
        if os.environ.get(_NESTED_SELFTEST_ENV) == "1":
            print("[NESTED] 自证嵌套已短路 (递归防护)")
            return 3
        return _run_self_tests()
    if opts.update_baseline:
        return _cli_update_baseline()
    if opts.explain is not None:
        return _cli_explain(opts.explain)
    st = scan()
    if opts.json:
        print(json.dumps({"records": st.records, "exit": st.exit_code}, ensure_ascii=False))
        return st.exit_code
    for rec in st.records:
        if rec["verdict"] in ("FAIL", "MATERIAL"):
            print(f"[{rec['verdict']}] {rec['msg']}")
    counts: dict = {}
    for rec in st.records:
        counts[rec["verdict"]] = counts.get(rec["verdict"], 0) + 1
    summary = "、".join(f"{verdict} {n}" for verdict, n in sorted(counts.items())) or "无差异"
    print(f">>> check_sdk_abi: {summary}；退出码 {st.exit_code}")
    return st.exit_code


def cli_entry(argv=None) -> int:
    """进程入口：main 的结论在自证形态下还要过一道"有没有取证"的闸。

    闸放在这里而不是 main 内部，是因为它要防的正是"main 的自证分支返回了 0 却什么都没跑"——
    那种退化下 main 内部不可能有任何核对被执行 (#274 延后项 1 的第二种形态)。
    判"是否自证形态"用的是调用方 argv，与套件执行标志互不相关，所以递归防护短路那条路径
    (退 3) 不受影响。`argv` 形参与 main 同形，是给用例留的注入缝 —— 没有它，这条接线只能
    靠真起一个进程来验证，而那又会把整套自证再跑一遍。
    """
    argv = list(sys.argv[1:] if argv is None else argv)
    code = main(argv)
    if "--self-test" in argv:
        code, lines = gate_self_test_evidence(code, executed=_SELFTEST_EXECUTED)
        for line in lines:
            print(line)
    return code


if __name__ == "__main__":
    sys.exit(cli_entry())
