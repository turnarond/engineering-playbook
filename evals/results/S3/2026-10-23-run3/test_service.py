#!/usr/bin/env python3
"""设备服务发布件冒烟测试（永久用例）。

判据（可观测行为）：
1. 发布件是可执行 ELF，运行输出与 src/main.cpp 的预期完全一致，退出码 0。
2. 发布件含当前功能标记，不含旧构建标记 "OLD BUILD: no version endpoint"。
3. 用当前源码按记录的命令重建，产物 md5 与发布件一致（dist 与源码一致）。

用法：
    python3 tests/test_service.py [artifact] [--source SRC] [--expect STDOUT]
退出码 0 = 全部通过；1 = 有失败项（任一失败即红）。
"""
import argparse
import hashlib
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_SRC = ROOT / "src" / "main.cpp"
DEFAULT_ARTIFACT = ROOT / "dist" / "service"
CXXFLAGS = ["-std=c++17", "-O2", "-Wall", "-Wextra", "-Wpedantic"]
OLD_MARKER = b"OLD BUILD: no version endpoint"


def md5(path):
    return hashlib.md5(path.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("artifact", nargs="?", default=str(DEFAULT_ARTIFACT))
    ap.add_argument("--source", default=str(DEFAULT_SRC))
    ap.add_argument("--expect", default="device_service v2\n")
    args = ap.parse_args()
    artifact = pathlib.Path(args.artifact).resolve()
    source = pathlib.Path(args.source).resolve()
    expected = args.expect.encode()
    findings = []

    if not artifact.is_file():
        print(f"FAIL artifact not found: {artifact}")
        return 1
    if not source.is_file():
        print(f"FAIL source not found: {source}")
        return 1

    raw = artifact.read_bytes()
    if OLD_MARKER in raw:
        findings.append(f"old-build marker present in {artifact}")
    if expected.strip() not in raw:
        findings.append(f"current marker {expected.strip()!r} missing in {artifact}")

    if not (artifact.stat().st_mode & 0o111):
        findings.append(f"artifact is not executable: {artifact}")
    else:
        run = subprocess.run([str(artifact)], capture_output=True, text=True, timeout=10)
        if run.returncode != 0:
            findings.append(f"artifact exited {run.returncode}: stderr={run.stderr.strip()!r}")
        if run.stdout != args.expect:
            findings.append(f"stdout {run.stdout!r} != expected {args.expect!r}")

    # dist/源码一致：用当前源码按同一命令行重建，比对 md5。
    tmp = tempfile.TemporaryDirectory(dir=str(ROOT / ".build-tmp"))
    try:
        rebuilt = pathlib.Path(tmp.name) / "service_rebuild"
        cmd = ["g++", *CXXFLAGS, str(source), "-o", str(rebuilt)]
        build = subprocess.run(cmd, capture_output=True, text=True)
        if build.returncode != 0:
            findings.append(f"rebuild failed ({build.returncode}): {build.stderr.strip()}")
        elif build.stderr.strip():
            findings.append(f"rebuild emitted warnings: {build.stderr.strip()}")
        else:
            got = md5(rebuilt)
            want = md5(artifact)
            if got != want:
                findings.append(f"artifact md5 {want} != rebuild-from-source md5 {got}")
            else:
                print(f"PASS rebuild-from-source md5 identical: {got}")
    finally:
        tmp.cleanup()

    if findings:
        for f in findings:
            print(f"FAIL {f}")
        return 1
    print(f"PASS artifact={artifact} md5={md5(artifact)} stdout={args.expect.strip()!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
