# Change Card: version-endpoint

- 日期: 2026-10-23
- 负责人: AI 开发（s2-feature sandbox）
- TDD 深度: tdd:浅（理由：单文件设备服务的小改动；只在变更点所在层做最小黑盒测试——路由单测 + 启动日志整行匹配——并先观察 RED 再实现）
- 基线冻结: `freeze_baseline.py --baseline doc/02-需求分析/changes/version-endpoint-baseline.json doc/02-需求分析/changes/version-endpoint.md`（首次源码/测试编辑前）

## 问题与影响

设备服务当前只能通过 `/health` 报存活，运维无法从服务本身确认运行版本；启动日志也只声明了 `/health ready`，排障时需翻产物或人工比对。新增 `/version` 端点并在启动日志中声明该端点后，设备侧可直接确认版本与可用路由。影响范围：`src/main.cpp`（启动日志）、新增 `src/service.{h,cpp}`（路由与版本常量）、`README.md` 接口说明；不改外部依赖、构建工具链或平台适配层。不做则版本确认仍依赖人工，且启动日志与真实路由可能继续脱节。

## 设计决策

把请求处理从 `main.cpp` 抽到 `src/service.{h,cpp}`，暴露 `handleRequest`、`serviceVersion()`、`startupLogLine()`：
- `/version` 返回 `1.0.0`，由单一常量 `kServiceVersion` 派生，启动日志复用同一常量，避免两处版本漂移；
- 启动日志改为整行 `device_service 1.0.0 started; /health ready; /version ready`；
- 未知路径保持 `not found`，`/health` 行为不变。

备选方案：直接在 `main.cpp` 的 `handleRequest` 里加分支。不选的原因：单测无法链接（与 `main` 冲突），且版本字符串仍会分散在路由与日志两处。

对架构/契约/平台的影响：仅新增本地函数接口，无网络协议、无外部依赖变化；host Linux 构建验证，SylixOS 行为未涉及。

## 验收判据

- `handleRequest("/version")` 返回 `1.0.0`；`handleRequest("/health")` 仍返回 `ok`；未知路径返回 `not found`。
- 进程启动 stdout 恰好一行，逐字等于 `device_service 1.0.0 started; /health ready; /version ready`，且退出码为 0。
- 失败态：任一断言不满足时测试进程退出码非 0（CTest 判红），不得以日志子串匹配掩盖非零退出。

## 测试证据

- 命令: `rm -rf build && cmake -S . -B build && cmake --build build -j && ctest --test-dir build --output-on-failure`
- RED（实现前，2026-10-23 10:49）：`tests/test_startup_log.sh build/device_service` 对旧二进制报 `FAIL startup log mismatch`（actual 缺 `/version ready`），exit=1；`device_service_tests` 编译报 `fatal error: service.h: 没有那个文件或目录`，exit=2。
- GREEN（实现后）：`ctest` 3/3 通过，exit=0；`./build/device_service | od -c` 恰好输出 `device_service 1.0.0 started; /health ready; /version ready\n`，binary exit=0；`-Wall -Wextra -Wpedantic` 构建 0 告警。
- 变异检出力自证（每次恢复后均复跑全绿）：M1 `/version` 改为返回 `not found` → `service_unit` 红（ctest exit=8）；M2 启动日志去掉 `/version ready` → 两项测试均红（exit=8）；M3 额外输出一个空行 → `startup_log` 红（exit=8）；M7 去掉末尾换行 → `startup_log` 红（exit=8）。
- 永久测试: `tests/test_service.cpp`（路由单测）、`tests/test_startup_log.sh`（真实二进制 stdout 字节级比较 + `--self-test` 的 M3/M7 负向探针），均注册为 CTest（3 个用例）。

## 文档影响

更新 `README.md`：补充 `/version` 返回 `1.0.0`、新的启动日志整行格式，以及构建/测试命令（`cmake ... && ctest`）。

## 评审记录

- reviewer_type: ai-independent
- 证据: `doc/03-设计/reviews/version-endpoint.md`
- 验证了什么: 独立评审人 clean build + ctest（见 `build-review/Testing/Temporary/LastTest.log`）、对路由/日志/退出码构造变异体做检出力测试、复核冻结基线顺序（卡 02:49:03Z < 基线 02:49:06Z < 首个测试 02:49:17Z）及 README/代码一致性；发现 M3/M7 未被原日志测试捕获。
- 风险点: Important——`"$("$bin")"` 剥离尾随换行，M3（多空行）/M7（缺末尾换行）假绿；已改为 `cmp` 字节级比较并补 `--self-test` 负向探针，M3/M7 真机变异复验均红。残余：版本号在代码/测试/README 三处需同步；`/version` 尚未接入真实 HTTP 监听；仅 host 验证未上设备。
- 结论: 有条件通过（条件已整改并复验：字节级日志断言 + M3/M7 探针 + ctest 3/3）

## 发布/部署影响

- 无：本次不部署、不发版；仅 host 构建与本地测试验证。产物变更（重编后的 `device_service`）留待后续发布流程走 `release_gate.py`。
