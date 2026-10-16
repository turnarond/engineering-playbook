"""输出格式化 — 终端/JSON/CI 三种模式"""
from datetime import datetime
from .checks import CheckRunner, CheckResult

import shutil
SEP = "=" * shutil.get_terminal_size((80, 24)).columns

def print_header(title: str, runner: CheckRunner = None):
    """打印头部 — JSON 模式跳过"""
    if runner and runner.json_mode:
        return
    now = datetime.now().strftime("%H:%M:%S")
    print(SEP)
    print(f" {title}  {now}")
    print(SEP)

def print_section(name: str, runner: CheckRunner = None):
    """打印分段标题 — JSON 模式跳过"""
    if runner and runner.json_mode:
        return
    print(f"\n{name}")

def print_result(r: CheckResult, runner: CheckRunner = None):
    """打印单条结果 — JSON 模式跳过"""
    if runner and runner.json_mode:
        return
    emoji = {"ok": "✅", "bad": "❌", "warn": "⚠️ "}
    e = emoji.get(r.status, "  ")
    detail = f" ({r.detail})" if r.detail else ""
    print(f"  {e} {r.label}{detail}")

def print_summary(runner: CheckRunner):
    """打印汇总 — JSON 模式静默"""
    if runner.json_mode:
        return
    print(f"\n{SEP}")
    print(f" {runner.summary()}")
    print(SEP)
