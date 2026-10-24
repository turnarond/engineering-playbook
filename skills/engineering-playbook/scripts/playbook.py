#!/usr/bin/env python3
"""工程接入/升级/自检：只安装治理文件，不创建工程或应用代码。"""
import argparse
import json
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
REPO = SKILL.parents[1]
PLUGIN = REPO / ".claude-plugin" / "plugin.json"
SCRIPTS = [
    "check_change_card.py",
    "check_review_evidence.py",
    "release_gate.py",
    "freeze_baseline.py",
    "check_baseline_order.py",
    "test_checkers.py",
]
DOC_DIRS = [
    "00-总览", "01-蓝图", "02-需求分析", "03-设计",
    "04-测试", "05-运维", "06-参考", "07-知识产权",
]


def skill_version():
    try:
        return json.loads(PLUGIN.read_text(encoding="utf-8")).get("version", "0.1.0")
    except Exception:
        return "0.1.0"


def detect_profiles(root):
    profiles = []
    if (root / "CMakeLists.txt").is_file() or (root / "src").is_dir():
        profiles.append("cpp")
    if (root / "web").is_dir() or (root / "package.json").is_file():
        profiles.append("web")
    if (root / "scripts" / "sylixos.toolchain.cmake").is_file() or \
       (root / "sylixos.toolchain.cmake").is_file():
        profiles.append("sylixos")
    return profiles or ["cpp"]


def ensure_docs(root):
    for name in DOC_DIRS:
        (root / "doc" / name).mkdir(parents=True, exist_ok=True)
    (root / "doc" / "02-需求分析" / "changes").mkdir(parents=True, exist_ok=True)
    (root / "doc" / "03-设计" / "reviews").mkdir(parents=True, exist_ok=True)


def copy_scripts(root, overwrite=False):
    dst = root / "scripts"
    dst.mkdir(parents=True, exist_ok=True)
    for name in SCRIPTS:
        src = HERE / name
        target = dst / name
        if src.is_file():
            if target.exists() and not overwrite:
                print(f"WARN: kept existing scripts/{name}; use `playbook.py upgrade` to replace",
                      file=sys.stderr)
                continue
            shutil.copy2(src, target)
            target.chmod(0o755)


def write_marker(root, name, profiles):
    marker = root / ".engineering-playbook.json"
    data = {
        "name": name or root.name,
        "skillVersion": skill_version(),
        "scriptsVersion": skill_version(),
        "profiles": profiles,
        "adoptedAt": date.today().isoformat(),
    }
    marker.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8")
    return marker


def write_agents(root):
    p = root / "AGENTS.md"
    if not p.exists():
        p.write_text(
            "# Engineering Playbook\n\n"
            "This project is adopted (`.engineering-playbook.json`). "
            "Use the `engineering-playbook` skill before writing code, "
            "preparing a release, or deploying.\n",
            encoding="utf-8")


def maybe_hooks(root, enabled):
    if not enabled:
        return
    hook_dir = None
    try:
        top = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, timeout=10)
        if top.returncode == 0 and top.stdout.strip():
            if Path(top.stdout.strip()).resolve() != root.resolve():
                print("WARN: --with-hooks skipped (project root is a subdirectory "
                      "of a git repo; install the hook at the repo root)",
                      file=sys.stderr)
                return
        probe = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--git-path", "hooks"],
            capture_output=True, text=True, timeout=10)
        if probe.returncode == 0 and probe.stdout.strip():
            candidate = Path(probe.stdout.strip())
            hook_dir = candidate if candidate.is_absolute() else root / candidate
    except Exception:
        pass
    if hook_dir is None:
        legacy = root / ".git" / "hooks"
        if (root / ".git").is_dir():
            hook_dir = legacy
    if hook_dir is None:
        print("WARN: --with-hooks ignored (not a git repo)", file=sys.stderr)
        return
    hook_dir.mkdir(parents=True, exist_ok=True)
    hook = hook_dir / "pre-commit"
    body = (
        "#!/bin/sh\n"
        "# engineering-playbook hook: self-tests only; run card/review gates before release.\n"
        "python3 scripts/test_checkers.py || exit 1\n")
    if hook.exists():
        alt = hook_dir / "pre-commit.engineering-playbook"
        alt.write_text(body, encoding="utf-8")
        alt.chmod(0o755)
        print(f"WARN: existing pre-commit kept; wrote {alt} for manual merge",
              file=sys.stderr)
        return
    hook.write_text(body, encoding="utf-8")
    hook.chmod(0o755)


def doctor(root):
    findings = []
    marker = root / ".engineering-playbook.json"
    data = {}
    if not marker.is_file():
        findings.append({"level": "FAIL", "field": "marker",
                         "message": f"not adopted: {marker}"})
    else:
        try:
            data = json.loads(marker.read_text(encoding="utf-8"))
        except Exception as exc:
            findings.append({"level": "FAIL", "field": "marker",
                             "message": f"invalid marker: {exc}"})
        else:
            if not isinstance(data, dict):
                findings.append({"level": "FAIL", "field": "marker",
                                 "message": "marker must be a JSON object"})
                data = {}
            elif data.get("skillVersion") != skill_version():
                findings.append({"level": "WARN", "field": "skillVersion",
                                 "message": f"{data.get('skillVersion')} != {skill_version()}"})
    for name in SCRIPTS:
        if not (root / "scripts" / name).is_file():
            findings.append({"level": "FAIL", "field": "script",
                             "message": f"missing scripts/{name}"})
    for name in DOC_DIRS:
        if not (root / "doc" / name).is_dir():
            findings.append({"level": "WARN", "field": "doc",
                             "message": f"missing doc/{name}"})
    return {"ok": not any(f["level"] == "FAIL" for f in findings),
            "dir": str(root), "marker": str(marker),
            "skillVersion": data.get("skillVersion"),
            "profiles": data.get("profiles", []),
            "findings": findings}


def main():
    ap = argparse.ArgumentParser(
        description="Install/upgrade engineering-playbook governance files in an "
                    "existing project. This script never creates a project or "
                    "application code.")
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="command")
    p_adopt = sub.add_parser("adopt", help="install marker/scripts/doc skeleton in an existing project")
    p_adopt.add_argument("--dir", default=".")
    p_adopt.add_argument("--name")
    p_adopt.add_argument("--profiles")
    p_adopt.add_argument("--with-hooks", action="store_true")
    p_adopt.add_argument("--json", action="store_true")
    p_upgrade = sub.add_parser("upgrade", help="update marker/checker scripts in an adopted project")
    p_upgrade.add_argument("--dir", default=".")
    p_upgrade.add_argument("--json", action="store_true")
    p_doctor = sub.add_parser("doctor", help="read-only check of marker/scripts/doc skeleton")
    p_doctor.add_argument("--dir", default=".")
    p_doctor.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        from test_playbook import main as run_self_tests
        return run_self_tests()
    if not args.command:
        ap.error("command is required: adopt | upgrade | doctor")

    root = Path(args.dir).expanduser().resolve()
    if args.command == "adopt":
        if not root.is_dir():
            print(f"FAIL: not a directory: {root}", file=sys.stderr)
            return 1
        if (root / ".engineering-playbook.json").exists():
            print("FAIL: already adopted; use upgrade", file=sys.stderr)
            return 1
        profiles = [p.strip() for p in args.profiles.split(",") if p.strip()] \
            if args.profiles else detect_profiles(root)
        ensure_docs(root)
        copy_scripts(root)
        marker = write_marker(root, args.name, profiles)
        write_agents(root)
        maybe_hooks(root, args.with_hooks)
        result = {"ok": True, "command": "adopt", "dir": str(root),
                  "marker": str(marker), "profiles": profiles,
                  "skillVersion": skill_version()}
    elif args.command == "upgrade":
        marker = root / ".engineering-playbook.json"
        if not marker.is_file():
            print("FAIL: not adopted; use adopt", file=sys.stderr)
            return 1
        try:
            data = json.loads(marker.read_text(encoding="utf-8"))
        except Exception as exc:
            print(f"FAIL: invalid marker: {exc}", file=sys.stderr)
            return 1
        if not isinstance(data, dict):
            print("FAIL: marker must be a JSON object", file=sys.stderr)
            return 1
        data["skillVersion"] = skill_version()
        data["scriptsVersion"] = skill_version()
        marker.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                          encoding="utf-8")
        copy_scripts(root, overwrite=True)
        result = {"ok": True, "command": "upgrade", "dir": str(root),
                  "marker": str(marker), "profiles": data.get("profiles", []),
                  "skillVersion": skill_version()}
    else:  # doctor
        result = doctor(root)
        result["command"] = "doctor"

    if getattr(args, "json", False):
        print(json.dumps(result, ensure_ascii=False))
    else:
        print(("OK: " if result["ok"] else "FAIL: ") + str(root))
        for f in result.get("findings", []):
            print(f"  [{f['level']}] {f['field']}: {f['message']}")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
