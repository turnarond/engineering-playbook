# Review Evidence: 2026-10-23-add-version-endpoint

- reviewer_type: ai-independent
- reviewer_context: independent
- date: 2026-10-23

## 验证了什么

第二轮独立复验（作者已按上轮 R1/R2/R4 整改）。所有构建/测试在全新目录完成；变异实验只在 /tmp 独立副本进行，未改动仓库源码（本轮仅更新本证据文件）。

阅读的最终树文件：
- `/tmp/ep-skill/s2-feature/CMakeLists.txt`（`startup_contract` 改为调用 runner）
- `/tmp/ep-skill/s2-feature/tests/check_startup_log.cmake`（先判退出码、再整行精确比较）
- `/tmp/ep-skill/s2-feature/src/service.hpp`、`src/main.cpp`、`tests/test_version.cpp`
- `/tmp/ep-skill/s2-feature/README.md`（补充“纯路由助手、未绑定传输层、不可网络访问”）
- `/tmp/ep-skill/s2-feature/doc/02-需求分析/changes/2026-10-23-add-version-endpoint.md`（测试证据已更新为原始 RED 3/3、最终 GREEN 2/2 与 runner 变异复验）

1) 全新构建与测试（工作目录 `/tmp/ep-skill/s2-feature`）：
- `rm -rf build-review2 && cmake -S . -B build-review2` → exit 0。
- `cmake --build build-review2` → exit 0；构建日志 `warning:` 计数为 0；两个目标 `flags.make` 均为 `-std=gnu++17 -Wall -Wextra -Wpedantic`。
- `ctest --test-dir build-review2 --output-on-failure` → exit 0，2/2 通过（`version_unit`、`startup_contract`）。
- `./build-review2/device_service` → exit 0，输出 `device_service 1.0.0 started; /health, /version ready`；`od -c` 确认整行仅结尾一个 `\n`、无多余空格。
- `cmake -DSERVICE=/tmp/ep-skill/s2-feature/build-review2/device_service -P tests/check_startup_log.cmake`（真实二进制判绿对照）→ exit 0。

2) runner 变异实验（每个变异体单独编译，`cmake -DSERVICE=<mutant-bin> -P tests/check_startup_log.cmake`）：
- 变异 a（正确日志后 `return 1`）→ runner exit 1，报 `device_service exited with 1`（R1 关闭：先断言退出码）。
- 变异 b（日志拆成两行）→ runner exit 1，报 `unexpected startup log`。
- 变异 c（端点顺序改为 `/version ready, /health`）→ runner exit 1。
- 变异 d（实现前旧日志 `device_service started; /health ready`）→ runner exit 1。
- 追加边界：e（正确行后多一行）→ exit 1；f（缺少结尾换行）→ exit 1；g（打印正确日志后 `abort()`）→ exit 1，报 `exited with Subprocess aborted`。
- 对照：真实 `build-review2/device_service` → runner exit 0。
结论：R4 关闭——整行 `STREQUAL`（含换行）锁死分隔符、端点顺序、单行格式与多余输出；R1 关闭——非零退出与异常终止均判红。

3) ctest 层端到端变异（验证 CMake 接线，而不只是 runner 直跑）：
- 对 a/b/c/d 四种变异分别复制最终树并重新构建，`ctest --output-on-failure` 均 exit 8，`startup_contract` 判红（`version_unit` 保持通过），报错分别为 `device_service exited with 1` / `unexpected startup log`。
- 核心功能回归：临时副本删除 `/version` 分支 → ctest exit 8、`version_unit` 红（`FAIL /version: expected [1.0.0], got [not found]`），`startup_contract` 保持绿。
- 版本漂移：临时副本把 `kServiceVersion` 改为 `1.1.0` → ctest exit 8，`version_unit` 与 `startup_contract` 同时判红。

4) 逐条对照 change card 验收判据：判据 1（`/version` 返回 `1.0.0` 无换行）、判据 2（`/health`、`/`、`/version/`、空串行为不变）、判据 3（启动日志整行精确）、判据 4（0 新增警告）全部成立；未发现功能缺陷。

## 风险点

- R3（残余，低）：版本字面量仍分散在四处——`src/service.hpp` 的 `kServiceVersion`、`tests/test_version.cpp` 的 `"1.0.0"`、`tests/check_startup_log.cmake` 的 expected 字符串、`README.md` 的端点表与启动日志示例。版本升级需同步修改；测试两处会因漂移判红（已由 bump 变异证实），但 README 可能静默过期。建议后续用 `configure_file`/生成头收敛，或在 README 增加“版本升级需同步四处的清单”。
- R2（残余，低）：README 已澄清 `handleRequest` 为纯路由助手且当前不可网络访问（整改有效）；但 change card 的“问题与影响”仍以“运维/联调只能靠部署记录推断运行版本”为动机，而当前运行时可观测增量实际只有启动日志一行。属产品范围说明，建议在后续真正绑定传输层时再兑现“可查询端点”。
- R5（残余，低）：`startup_contract` 未显式设置 CTest `TIMEOUT`，进程若挂起需依赖 CTest 默认 1500s 超时；且 runner 的逐字节比较假设 LF 行尾，若未来在 Windows 文本模式下构建测试会因 CRLF 假红。当前 change card 明确仅 Linux host 范围，故不阻塞，建议补 `TIMEOUT` 并注明行尾前提。

## 结论与整改

本轮复验结论：通过。上轮 R1/R2/R4 整改均已独立复验关闭：`startup_contract` 先断言进程退出码为 0，再对启动日志做整行精确比较；变异 a（`return 1`）、b（拆两行）、c（顺序颠倒）、d（实现前旧日志）在 runner 与 ctest 两层均判红，真实二进制判绿；README 已明确未绑定传输层。原有核心回归（移除 `/version`）与版本漂移仍被 `version_unit`/`startup_contract` 捕获。残余 R3（版本字面量多处）、R2（“端点”产品口径）与 R5（超时/行尾可移植性）均为低风险改进项，不阻塞本次变更。复验方式：重跑 `cmake -S . -B build-review2 && cmake --build build-review2 && ctest --test-dir build-review2 --output-on-failure`（应 2/2、exit 0、0 warning）；对 runner 重跑 a–d 变异（应全部 exit 1）并跑真实二进制（应 exit 0）；版本升级时执行 bump 变异确认两测试判红。change card 的“评审记录”仍为“待独立评审”，按任务约束未代填，需作者依据本证据回填。
