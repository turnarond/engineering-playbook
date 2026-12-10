#!/usr/bin/env python3
"""文档一致性守卫（规范仓库自身工程化）——规则 3「文档不允许腐败」的自动化面。

V2.10 起规则文档拆分为总览 + 四卷，本脚本做**多文件**校验：
  1. 总览版本行（`**文档版本**: Vx.y`）存在且格式正确；
  2. 可移植模板版本（`> **版本**：vX.Y.Z`）存在，且等于 CHANGELOG 顶部第一个 `v` 版本条目；
  3. 模板正文中出现的每个 <UPPER_SNAKE> 占位符都在 §0.3 速查表登记；
  4. **跨卷**规则编号从 1 连续（`## 规则 N.`，分布在 总览/卷*.md）；
  5. 模板规则编号从 1 连续（`### RN `），且数量与规则总数一致；
  6. 规则/模板正文中引用的规则编号不超过最大编号（防悬空引用）；
  7. 技能包 `skills/engineering-playbook/references/rules/` 的规则副本与权威正文逐字节一致（防副本漂移）。

用法：
  python3 scripts/check_docs.py [--root <repo>] [--json]
退出码：0 = 全部通过；1 = 有失败项（FAIL）；2 = 用法/环境错误。
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys

DEFAULT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RULES_DIR = "01-工程规则"
OVERVIEW = os.path.join(RULES_DIR, "工程开发规范-总览.md")
VOL_PATTERN = os.path.join(RULES_DIR, "工程开发规范-卷*.md")
TEMPLATE = "03-可移植模板/ENGINEERING-PLAYBOOK.md"
CHANGELOG = "CHANGELOG.md"
SKILL_RULES = os.path.join("skills", "engineering-playbook", "references", "rules")

RE_RULE_VERSION = re.compile(r"^\*\*文档版本\*\*:\s*V(\d+\.\d+)\s*$", re.M)
RE_TEMPLATE_VERSION = re.compile(r"^> \*\*版本\*\*：v(\d+\.\d+\.\d+)", re.M)
RE_CHANGELOG_V = re.compile(r"^## v(\d+\.\d+\.\d+)", re.M)
RE_RULE_HEAD = re.compile(r"^## 规则 (\d+)\.", re.M)
RE_TEMPLATE_RULE = re.compile(r"^### R(\d+) ", re.M)
RE_PLACEHOLDER = re.compile(r"<([A-Z][A-Z0-9_]{2,})>")
RE_PLACEHOLDER_ROW = re.compile(r"^\|\s*`?<([A-Z][A-Z0-9_]{2,})>`?\s*\|", re.M)
RE_RULE_REF = re.compile(r"(?:规则|R)\s*(\d+)")


def _read(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def _check_sequence(name: str, nums: list[int], fails: list[str]) -> None:
    if not nums:
        fails.append(f"{name}: 未找到任何规则编号")
        return
    expect = list(range(1, len(nums) + 1))
    if nums != expect:
        fails.append(f"{name}: 规则编号不连续 {nums[:8]}...（期望 1..{len(nums)}）")


def run(root: str) -> tuple[list[str], list[str]]:
    """返回 (fails, oks)。"""
    fails: list[str] = []
    oks: list[str] = []

    overview_path = os.path.join(root, OVERVIEW)
    tpl_path = os.path.join(root, TEMPLATE)
    log_path = os.path.join(root, CHANGELOG)
    vol_paths = sorted(glob.glob(os.path.join(root, VOL_PATTERN)))

    for p in (overview_path, tpl_path, log_path):
        if not os.path.isfile(p):
            fails.append(f"缺文件: {os.path.relpath(p, root)}")
    if not vol_paths:
        fails.append(f"缺卷文件: {VOL_PATTERN}")
    if fails:
        return fails, oks

    overview_text = _read(overview_path)
    tpl_text = _read(tpl_path)
    log_text = _read(log_path)
    vol_texts = {os.path.relpath(p, root): _read(p) for p in vol_paths}

    # 1. 总览版本行
    mv = RE_RULE_VERSION.search(overview_text)
    if not mv:
        fails.append(f"{OVERVIEW}: 未找到 `**文档版本**: Vx.y` 行")
    else:
        oks.append(f"规则总览版本 V{mv.group(1)}")

    # 2. 模板版本 + CHANGELOG 一致性
    mt = RE_TEMPLATE_VERSION.search(tpl_text)
    if not mt:
        fails.append(f"{TEMPLATE}: 未找到 `> **版本**：vX.Y.Z` 行")
    else:
        tpl_ver = mt.group(1)
        oks.append(f"模板版本 v{tpl_ver}")
        first_v = RE_CHANGELOG_V.search(log_text)
        if not first_v:
            fails.append(f"{CHANGELOG}: 未找到 `## vX.Y.Z` 版本条目")
        elif first_v.group(1) != tpl_ver:
            fails.append(
                f"版本不一致: 模板 v{tpl_ver} != CHANGELOG 顶部 v{first_v.group(1)}"
            )
        else:
            oks.append(f"模板版本与 CHANGELOG 顶部一致（v{tpl_ver}）")

    # 3. 占位符登记
    declared = set(RE_PLACEHOLDER_ROW.findall(tpl_text))
    used = set(RE_PLACEHOLDER.findall(tpl_text))
    unregistered = sorted(used - declared)
    if unregistered:
        fails.append(f"模板占位符未在 §0.3 登记: {', '.join(unregistered)}")
    else:
        oks.append(f"占位符全部登记（{len(used)} 个）")

    # 4. 跨卷规则编号连续（总览 + 各卷；按**数值**排序——卷文件名字面序不等于卷号序）
    rule_nums: list[int] = [int(x) for x in RE_RULE_HEAD.findall(overview_text)]
    for rel in vol_texts:
        rule_nums += [int(x) for x in RE_RULE_HEAD.findall(vol_texts[rel])]
    rule_nums = sorted(rule_nums)
    _check_sequence("规则文档（总览+卷）", rule_nums, fails)
    if rule_nums:
        oks.append(f"规则编号跨卷连续（1..{len(rule_nums)}，共 {len(vol_texts)} 卷）")

    # 5. 模板规则编号连续且数量一致
    tpl_nums = [int(x) for x in RE_TEMPLATE_RULE.findall(tpl_text)]
    _check_sequence(TEMPLATE, tpl_nums, fails)
    if tpl_nums:
        if len(tpl_nums) != len(rule_nums):
            fails.append(
                f"规则数量不一致: 文档 {len(rule_nums)} 条 vs 模板 {len(tpl_nums)} 条"
            )
        else:
            oks.append(f"模板规则数量一致（{len(tpl_nums)} 条）")

    # 6. 引用不悬空（总览+卷+模板里引用的规则编号 <= 最大编号）
    max_n = max(rule_nums) if rule_nums else 0
    sources = [("总览", overview_text), (TEMPLATE, tpl_text)]
    sources += [(rel, txt) for rel, txt in vol_texts.items()]
    for name, text in sources:
        bad = sorted({int(n) for n in RE_RULE_REF.findall(text) if int(n) > max_n})
        if bad:
            fails.append(f"{name}: 引用了不存在的规则编号 {bad}（最大 {max_n}）")
    if max_n:
        oks.append(f"规则引用无悬空（最大编号 {max_n}）")

    # 7. 技能包规则副本不得漂移（权威正文只应有一份）
    skill_rules = os.path.join(root, SKILL_RULES)
    if os.path.isdir(skill_rules):
        drift: list[str] = []
        for name in [os.path.basename(p) for p in glob.glob(os.path.join(root, RULES_DIR, "*.md"))]:
            copy_path = os.path.join(skill_rules, name)
            if os.path.isfile(copy_path) and _read(os.path.join(root, RULES_DIR, name)) != _read(copy_path):
                drift.append(name)
        tpl_copy = os.path.join(skill_rules, os.path.basename(TEMPLATE))
        if os.path.isfile(tpl_copy) and tpl_text != _read(tpl_copy):
            drift.append(os.path.basename(TEMPLATE))
        if drift:
            fails.append(f"技能包规则副本与权威正文不一致（应同步）: {', '.join(drift)}")
        else:
            oks.append("技能包规则副本与权威正文一致")

    return fails, oks


def _utf8_output() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def main() -> int:
    _utf8_output()
    ap = argparse.ArgumentParser(description="文档一致性守卫（版本/占位符/规则引用/分卷）")
    ap.add_argument("--root", default=DEFAULT_ROOT, help="仓库根目录")
    ap.add_argument("--json", action="store_true", help="JSON 输出")
    args = ap.parse_args()

    fails, oks = run(args.root)
    if args.json:
        print(json.dumps({"ok": not fails, "fails": fails, "oks": oks}, ensure_ascii=False))
    else:
        for line in oks:
            print(f"✅ {line}")
        for line in fails:
            print(f"❌ {line}")
        print("check_docs: " + ("ALL PASS" if not fails else f"{len(fails)} FAIL"))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
