# Change Card: 2026-10-23-add-version-endpoint

- 日期: 2026-10-23
- 负责人: skill-s2-change（AI，团队任务）
- TDD 深度: tdd:浅（纯函数单测 + 启动日志 smoke；已先观察 RED 再实现 GREEN）

## 问题与影响

`device_service` 当前只有 `/health` 路由，进程自述里没有版本信息，运维/联调只能靠部署记录推断运行版本。本次新增 `/version` 端点，并在启动日志中打印版本与可用端点。影响所有调用该服务路由的使用者（新增只读契约）；不做则版本不可观测，排障依赖外部记录。

## 设计决策

- 沿用现有 `handleRequest(path)` 纯函数路由形态：精确匹配 `"/version"`，返回纯文本版本号（与 `/health` 的纯文本风格一致，不引入 JSON 依赖）。
- 版本号收敛为单一常量 `kServiceVersion`，`/version` 响应与启动日志共用，避免两处漂移。
- 为可单测，把 `handleRequest` 与版本常量提取到 `src/service.hpp`（inline）；`src/main.cpp` 保留进程入口与启动日志。提取是行为不变的前置重构。
- 否决的备选：在 `main.cpp` 内硬编码两个字符串（无法单测、日志与端点易漂移）；返回 JSON（当前服务无 JSON 契约，超出本次范围）。
- 启动日志 smoke 用 CMake 脚本 runner（`tests/check_startup_log.cmake`）同时校验进程退出码与整行逐字节一致，避免 CTest 正则命中即忽略非零退出码、以及子串匹配漏掉格式/顺序回归（评审 R1/R4 整改）。
- 架构/契约/平台影响：新增一个只读端点；仅做 Linux host 构建与测试，沙箱无 SylixOS/设备目标，设备侧行为不在本次范围。

## 验收判据

- `handleRequest("/version")` 返回 `1.0.0`（纯文本，无换行）。
- 既有行为不变：`handleRequest("/health")` → `ok`；`handleRequest("/")`、`handleRequest("/version/")`、`handleRequest("")` → `not found`（精确匹配，不做前缀/尾斜杠兼容）。
- 启动日志包含版本与两个端点：`device_service 1.0.0 started; /health, /version ready`。
- 构建 0 新增警告（`-Wall -Wextra -Wpedantic`）。

## 测试证据

- 命令: `cmake -S . -B build && cmake --build build && ctest --test-dir build --output-on-failure`
- 结果: RED（实现前，原始 3 用例）3/3 失败：`version_unit` 报 `FAIL /version: expected [1.0.0], got [not found]`，两个启动日志用例正则不匹配（记录见 `ctest-red.log`）。GREEN（最终树）2/2 通过，`ctest exit=0`；构建 `warning:` 计数为 0（`-Wall -Wextra -Wpedantic`）。
- 永久测试: `tests/test_version.cpp`（CTest `version_unit`，含 `/health`、`/version`、`/`、`/version/`、空串边界）+ `tests/check_startup_log.cmake`（CTest `startup_contract`，断言退出码 0 且启动日志整行精确匹配）。评审整改后对 runner 做变异复验：实现前日志、`return 1`、日志拆两行、端点顺序颠倒四种变体均判红（exit 1），真实构建判绿（exit 0）。

## 文档影响

更新 `README.md`：补充端点契约（`/health`、`/version`）与启动日志说明；仓库内无其它文档描述该接口。

## 评审记录

- reviewer_type: ai-independent（独立上下文；证据见 `doc/03-设计/reviews/2026-10-23-add-version-endpoint.md`）
- 验证了什么: 独立复跑全新构建 `build-review2`（cmake/build/ctest，2/2 通过、exit 0、0 warning）；逐字节核对 `/version`、既有路由与启动日志；在 runner 与 ctest 两层做变异实验（`return 1`、日志拆两行、端点顺序颠倒、实现前旧日志、移除 `/version`、版本漂移）均按预期判红，真实构建判绿。
- 风险点: 残余低风险——R3 版本字面量分散在 `service.hpp`/测试/runner/README，升级需同步；R2 当前未绑定传输层，端点仅为纯函数契约、运行时仅启动日志可观测；R5 runner 未设 CTest `TIMEOUT` 且按 LF 行尾比较（当前仅 Linux host 范围）。
- 结论: 通过（无阻塞缺陷；R1/R2/R4 已整改并复验关闭，R3/R2/R5 为低风险后续项）

## 发布/部署影响

- 无：本次为沙箱内源码变更，不发布、不部署，未生成发布产物，故不适用 `release_gate.py`。
