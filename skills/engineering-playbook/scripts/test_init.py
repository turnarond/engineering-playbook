#!/usr/bin/env python3
"""init_project.py 自检：new / adopt / upgrade / marker / scripts。"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
INIT = HERE / "init_project.py"


def run(args):
    return subprocess.run([sys.executable, str(INIT), *args],
                          capture_output=True, text=True)


def check(cond, label):
    print(("  PASS: " if cond else "  FAIL: ") + label)
    return 0 if cond else 1


def main():
    failed = 0
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        newp = d / "demo"
        r = run(["--new", "--name", "demo", "--dir", str(newp),
                 "--profiles", "cpp,web", "--json"])
        failed += check(r.returncode == 0, "new project init succeeds")
        marker = newp / ".engineering-playbook.json"
        failed += check(marker.is_file(), "marker written")
        if marker.is_file():
            m = json.loads(marker.read_text(encoding="utf-8"))
            failed += check(m.get("profiles") == ["cpp", "web"], "profiles recorded")
        failed += check((newp / "scripts" / "check_change_card.py").is_file(),
                        "checker copied")
        failed += check((newp / "scripts" / "freeze_baseline.py").is_file(),
                        "baseline freezer copied")
        failed += check((newp / "scripts" / "check_baseline_order.py").is_file(),
                        "baseline order checker copied")
        failed += check((newp / "doc" / "02-需求分析" / "changes").is_dir(),
                        "change card dir created")

        adopt = d / "existing"
        adopt.mkdir()
        (adopt / "README.md").write_text("existing\n", encoding="utf-8")
        (adopt / "scripts").mkdir()
        (adopt / "scripts" / "check_change_card.py").write_text("custom\n", encoding="utf-8")
        (adopt / ".git" / "hooks").mkdir(parents=True)
        (adopt / ".git" / "hooks" / "pre-commit").write_text("custom hook\n", encoding="utf-8")
        r = run(["--adopt", "--dir", str(adopt), "--json", "--with-hooks"])
        failed += check(r.returncode == 0, "adopt existing succeeds")
        failed += check((adopt / ".engineering-playbook.json").is_file(),
                        "adopt writes marker")
        failed += check((adopt / "README.md").read_text(encoding="utf-8") == "existing\n",
                        "adopt leaves existing files intact")
        failed += check((adopt / "scripts" / "check_change_card.py").read_text(encoding="utf-8") == "custom\n",
                        "adopt preserves existing script")
        failed += check((adopt / ".git" / "hooks" / "pre-commit").read_text(encoding="utf-8") == "custom hook\n",
                        "adopt preserves existing pre-commit")
        failed += check((adopt / ".git" / "hooks" / "pre-commit.engineering-playbook").is_file(),
                        "adopt writes sidecar hook")
        r = run(["--adopt", "--dir", str(adopt), "--json"])
        failed += check(r.returncode != 0, "adopt already adopted rejected")

        nonempty = d / "nonempty"
        nonempty.mkdir()
        (nonempty / "file.txt").write_text("x\n", encoding="utf-8")
        r = run(["--new", "--dir", str(nonempty), "--json"])
        failed += check(r.returncode != 0, "new on non-empty dir rejected")

        repo = d / "repo"
        repo.mkdir()
        subprocess.run(["git", "init"], cwd=repo, capture_output=True)
        subprocess.run(["git", "config", "user.email", "t@example.test"], cwd=repo)
        subprocess.run(["git", "config", "user.name", "test"], cwd=repo)
        (repo / "README.md").write_text("repo\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=repo, capture_output=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=repo, capture_output=True)
        wt = d / "wt"
        w = subprocess.run(["git", "-C", str(repo), "worktree", "add", str(wt)],
                           capture_output=True, text=True)
        if w.returncode == 0:
            r = run(["--adopt", "--dir", str(wt), "--json", "--with-hooks"])
            failed += check(r.returncode == 0, "worktree adopt with hooks succeeds")
            hooks = repo / ".git" / "hooks"
            failed += check((hooks / "pre-commit").is_file()
                            or (hooks / "pre-commit.engineering-playbook").is_file(),
                            "worktree hook installed in shared hooks dir")
        else:
            print("  SKIP: git worktree unavailable")

        subrepo = d / "subrepo"
        subrepo.mkdir()
        subprocess.run(["git", "init"], cwd=subrepo, capture_output=True)
        subprocess.run(["git", "config", "user.email", "t@example.test"], cwd=subrepo)
        subprocess.run(["git", "config", "user.name", "test"], cwd=subrepo)
        (subrepo / "README.md").write_text("subrepo\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=subrepo, capture_output=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=subrepo, capture_output=True)
        sub = subrepo / "proj"
        sub.mkdir()
        r = run(["--adopt", "--dir", str(sub), "--json", "--with-hooks"])
        failed += check(r.returncode == 0, "subdirectory adopt with hooks succeeds")
        failed += check(not (subrepo / ".git" / "hooks" / "pre-commit").exists(),
                        "subdirectory adopt does not install parent repo hook")

        r = run(["--upgrade", "--dir", str(newp), "--json"])
        failed += check(r.returncode == 0, "upgrade succeeds")

    print(f"test_init: {'ALL PASS' if failed == 0 else str(failed) + ' FAILED'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
