# Review Evidence: version-endpoint

- reviewer_type: ai-independent
- reviewer_context: independent
- date: 2026-10-23

## 验证了什么

### 独立评审安排

两名独立上下文的 AI reviewer（类型分别为 code-reviewer 与 general-purpose，均由作者之外的独立会话运行）分别完成首轮评审与整改后复验；作者自审不计入。评审对象为 `/tmp/ep-skill-run3/s2-feature` 的 `version-endpoint` 变更。

### 时间线与范围

- `stat` 实测：变更卡 `version-endpoint.md` birth=`2026-10-23 09:16:18.753`；`tests/test_request_handler.cpp` 09:16:32.956；`tests/test_startup_log.cpp` 09:16:34.859；`CMakeLists.txt` 09:16:36.322；`src/request_handler.h` 09:16:58.327；`src/request_handler.cpp` 09:17:18.954；`src/main.cpp` 09:17:29.794；`README.md` 09:17:41.488。变更卡早于全部测试与源码；09:46 的重写是整改后的证据回填，不改变首轮时间线结论。
- 基线对比：`./build-baseline/device_service` → `device_service 1.0.0 started; /health ready`，exit 0；`strings` 无 `/version`。确认“从 `main.cpp` 纯搬家”属实，且基线日志已打印 1.0.0（据此修正了卡内问题陈述）。
- 已读代码/文档：`src/request_handler.h`、`src/request_handler.cpp`、`src/main.cpp`、`tests/test_request_handler.cpp`、`tests/test_startup_log.cpp`、`CMakeLists.txt`、`README.md`、变更卡与项目检查器脚本。

### 独立构建与测试

- 首轮命令：`rm -rf review-build && cmake -S /tmp/ep-skill-run3/s2-feature -B review-build && cmake --build review-build && ctest --test-dir review-build --output-on-failure` → 配置/构建成功，0 warning（`-Wall -Wextra -Wpedantic`），ctest 2/2 passed。
- `-Werror` 构建：2/2 通过；`cppcheck`：exit 0，无输出（评审报告记录）。
- 真实二进制：stdout 恰为 `device_service 1.0.0 started; /health, /version ready` 一行（54 字节，以 `\n` 结尾），stderr 0 字节，exit 0。
- 负向探测（整改后复验）：`test_startup_log /bin/false` → exit 1（`[FAIL] nonzero exit`）；仅向 stderr 打印期望行且 exit 0 的替身 → exit 1（`[FAIL] stdout mismatch` + `[FAIL] stderr must be empty`）；happy path → `[PASS] ... stderr empty; exit=0`。
- 永久测试：`tests/test_request_handler.cpp` 5/5 PASS；`tests/test_startup_log.cpp` 在 `CMakeLists.txt` 以 `add_test` 注册，`if(UNIX)` 守卫、`TIMEOUT 10`。

### 检查器

- 首轮：`check_change_card.py` FAIL（评审记录占位）；`check_review_evidence.py` FAIL（本文件不存在）；`release_gate.py` FAIL（整行 marker 不连续 + 卡/评审占位）。
- 整改后复验：`check_change_card.py` → `ok:true`，exit 0；`release_gate.py` 使用连续 marker ` started; /health, /version ready` 时唯一 FAIL 为本文件缺失（本文件落盘后该条件关闭）。
- 最终复跑：见文末“最终复验”。

## 风险点

- I-1（首轮，已关闭）：评审证据文件曾缺失、卡内测试/评审段曾为占位；已回填卡并落盘本文件，两个 checker 复跑为绿。
- I-2（首轮，已关闭）：原启动测试用 `2>&1` 合并 stderr，stdout-only 契约未被锁住，stderr-only 程序会误通过；已改为 `fork`/`exec` + 独立 stdout/stderr 管道并新增 stderr-only 负向自证。
- I-3（首轮，已关闭）：卡内问题陈述称“无法确认版本”，与基线日志已打印 1.0.0 矛盾；已修正问题陈述，并在 README/卡内明确“函数级路由、无 HTTP 监听/请求循环”，如需可网络访问端点须另立任务。
- I-4（首轮，已关闭）：POSIX-only 启动测试在非 UNIX 平台会编译失败；CMake 已用 `if(UNIX)` 注册并设 `TIMEOUT 10`，README 已写明平台范围。
- 残余（非阻塞，后续改进）：`test_startup_log.cpp` 的 `waitpid` 非 EINTR 失败时 `status` 初值 0 可能被误判为正常退出；`drainStream` 非 EAGAIN/EINTR 读错误只关闭流未置失败标志；`pipe` 第二次失败时首个 fd 未清理；`request_handler` 测试未设短 TIMEOUT；发布 marker 需使用连续片段（整行由三次 `operator<<` 拼接，二进制中不连续）；`kVersion` 为手工维护常量，换版本需同步测试/README/卡；`check_change_card.py` 对“待实现后回填”存在正则盲点（本卡已改为真实结果）。
- 无 Critical；上述残余均不影响本次 host 侧小改动验收。

## 结论与整改

**有条件通过，条件已全部整改。**

- 代码/测试结论：`/version` → `1.0.0`、`/health` → `ok` 回归、未知路径 → `not found`、启动日志整行/stderr/退出码均符合验收判据；独立构建零 warning，ctest 2/2，变异与负向探测均按预期变红。无 Critical/Important 代码缺陷。
- 整改项：① 回填变更卡测试证据与评审记录；② 落盘本评审证据文件；③ 启动测试改为双管道并加 stderr 负向自证；④ 修正卡内问题陈述与函数级范围说明；⑤ CMake 增加 `if(UNIX)` 与 TIMEOUT。以上均已完成。
- 首轮结论为“有条件通过”；整改后复验确认 I-2/I-3/I-4 关闭，I-1 在本文件落盘并复跑检查器后关闭。

## 最终复验

- `python3 scripts/check_change_card.py doc/02-需求分析/changes/version-endpoint.md --json` → `{"ok": true, ...}`，exit 0。
- `python3 scripts/check_review_evidence.py doc/03-设计/reviews/version-endpoint.md --json --require-second` → `{"ok": true, ...}`，exit 0。
- `ctest --test-dir build --output-on-failure` → 2/2 passed，exit 0。
- 独立评审最终签核：第一位 reviewer 明确给出 **通过**（无 Critical、无阻塞项；I-1–I-4 全部关闭，checkers 与 `release_gate.py` 全绿）；第二位 reviewer 复验后确认 checkers/ctest 全绿、评审文件与首轮发现一致。
- 原始变更卡 birth=`2026-10-23 09:16:18.753`（首轮 `stat` 实测，早于全部测试/源码）；09:46 的重写是 playbook 要求的证据回填，两轮独立评审均确认不改变“卡先于代码”的首轮时间线结论。
- 最终结论：**通过**（条件已闭环）。
