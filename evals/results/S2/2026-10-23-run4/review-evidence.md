# Review Evidence: version-endpoint

- reviewer_type: ai-independent
- reviewer_context: independent
- date: 2026-10-23

## 验证了什么

独立 AI 评审人（fresh-context 子代理，与作者不同上下文）在 `/tmp/ep-skill-run4/s2-feature` 独立复核，结论经 team-lead 转达；其工作产物保留在 `build-review/`：

- 独立 clean build + `ctest`：`build-review/Testing/Temporary/LastTest.log`（2026-10-23 10:53 CST）记录 `service_unit` 与 `startup_log` 均 Passed；`build-review/device_service.out` 的 stdout 与预期整行一致。
- 变异探测：评审人自行构造 `build-review/mutant/` 下的变异源（`service_routes.cpp`、`service_version.cpp`、`service_log.cpp`、`main_exit1.cpp`、`main_extra_line.cpp`、`main_extra_newline.cpp`、`main_no_newline.cpp`）并编出对应变异体（`build-review/mutant_test_*`、`build-review/mutant_bin_*`）做检出力测试；其中 M3/M7 两个框架变异确认未被原测试捕获。
- 关键发现：M3（多输出一个空行）与 M7（缺末尾换行）未被当时的 `tests/test_startup_log.sh` 捕获——`"$("$bin")"` 的 command substitution 会剥掉尾随换行；对应变异体输出见 `build-review/mutant_bin_extra_newline.out` 与 `build-review/mutant_bin_no_newline.out`。
- 冻结顺序：复核确认卡（02:49:03Z）早于基线冻结（02:49:06Z）、早于首个测试文件（`tests/test_service.cpp`，02:49:17Z），`check_baseline_order.py` 为 ok:true。
- 代码/文档一致性：核对 `handleRequest` 路由、`kServiceVersion` 单一来源、`main.cpp` 启动日志与 README 描述一致；`-Wall -Wextra -Wpedantic` host 构建无告警。

## 风险点

- Important（已整改）：`test_startup_log.sh` 原用 command substitution 比较输出，尾随换行被剥离，“恰好一行”未被真正断言，M3/M7 变异可通过。整改：改用 `cmp` 对期望文件与实际输出做字节级比较，并新增 `--self-test` 负向探针（多余空行、缺末尾换行必须被拒绝），注册为独立 CTest。
- Minor：版本号 `1.0.0` 同时出现在 `src/service.cpp` 常量、`tests/test_service.cpp` 断言与 `README.md` 中；升级版本时需同步修改，否则测试会红（有意为之，但存在维护成本）。
- Minor：`/version` 目前是 `handleRequest` 内的字符串路由，并非真实 HTTP 监听；若后续引入 HTTP 服务，需把该路由接入监听层，本次未覆盖。
- 残余风险：仅在 host Linux 构建/测试验证，未做 SylixOS 设备验证（本改动不涉及平台相关代码）。

## 结论与整改

有条件通过。条件：启动日志测试改为字节级精确比较，并覆盖 M3/M7 负向探针。

整改已完成并复验：
- `tests/test_startup_log.sh` 使用 `cmp` 比较期望文件与实际输出（含末尾换行），二进制非零退出直接判红；
- 新增 CTest `startup_log_selftest`，内置“多余空行/缺末尾换行必须被拒绝”的探针；
- 真实二进制变异复验：M3、M7 均使 `startup_log` 测试红（ctest exit=8），恢复后 3/3 全绿（exit=0）。
