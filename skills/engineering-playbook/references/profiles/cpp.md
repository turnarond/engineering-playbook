# C/C++ Profile

- Build: CMake for host/SylixOS; a Makefile wrapper is optional. C++17 for new code; keep C++11 only for legacy trees.
- Warnings: `-Wall -Wextra` (add `-Wpedantic` for new code); 0 new warnings.
- Structure: domain/application/adapters; no framework dependency in the domain layer.
- Tests: unit tests for pure logic; integration/smoke for I/O; a failed test must be observed RED before the fix.
- Before the first source/test edit: `freeze_baseline.py --baseline doc/02-需求分析/changes/<id>-baseline.json doc/02-需求分析/changes/<id>.md`; at review run `check_baseline_order.py --baseline ... --source src tests`.
- Platform: Linux host build must not be presented as SylixOS verification; mark device-only behavior as pending.
- Dependencies: do not require VSOA/server_mgr for the minimal template; make them adapters.
- Release: rebuild; artifact marker/md5 gate; record build command.
