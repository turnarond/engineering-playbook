"""断言框架 + 结果收集 — 所有工具的共享基础层"""
from dataclasses import dataclass, field
from datetime import datetime

@dataclass
class CheckResult:
    status: str   # "ok" | "bad" | "warn"
    label: str
    detail: str = ""

class CheckRunner:
    def __init__(self, json_mode: bool = False):
        self.passed = 0
        self.failed = 0
        self.warnings = 0
        self.json_mode = json_mode
        self.results: list[CheckResult] = []

    def ok(self, label: str, detail: str = ""):
        self.passed += 1
        self.results.append(CheckResult("ok", label, detail))

    def bad(self, label: str, detail: str = ""):
        self.failed += 1
        self.results.append(CheckResult("bad", label, detail))

    def warn(self, label: str, detail: str = ""):
        self.warnings += 1
        self.results.append(CheckResult("warn", label, detail))

    @property
    def exit_ok(self) -> bool:
        return self.failed == 0

    @property
    def total(self) -> int:
        return self.passed + self.failed

    def summary(self) -> str:
        return f"结果: {self.passed} 通过 / {self.failed} 失败"

    def to_diag_items(self) -> list[dict]:
        """返回 DiagService 要求的 items 数组格式: [{label, status}, ...].
        status 映射: ok→ok, bad→down, warn→down."""
        return [
            {"label": r.label, "status": "ok" if r.status == "ok" else "down"}
            for r in self.results
        ]
