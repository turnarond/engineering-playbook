# Change Card: 2026-10-23-version-endpoint

- 日期: 2026-10-23
- 负责人: skill2-s2-change（AI，沙箱 /tmp/ep-skill-run2/s2-feature）
- TDD 深度: tdd:浅（红-绿全程执行：单元测试 + CTest 启动日志集成断言，均先观察 RED 再实现）

## 问题与影响

设备服务当前只有 `/health` 端点，运维/诊断侧无法在运行期查询服务版本；启动日志只声明
`/health ready`，不显示 `/version` 可用，也不存在版本号的单一来源（当前版本串硬编码在
启动日志里）。影响：现场排障时无法确认设备上运行的服务版本，升级前后对比只能靠包名
或文件时间反推；不做的后果是版本可观测性缺失，后续出现版本相关问题时取证成本高。

## 设计决策

- 将请求路由与版本常量抽到 `src/service.h` / `src/service.cpp`（静态库
  `device_service_core`）：`main.cpp` 只负责启动日志，测试链接库即可直接调用
  `handleRequest`，避免测试与 `main()` 冲突或复制实现。
- 版本号单一来源 `kServiceVersion = "1.0.0"`（`constexpr`，头文件内联）；`/version`
  返回 `device_service 1.0.0`（`kServiceName + " " + kServiceVersion`），启动日志复用
  同一常量，避免日志与端点漂移。
- `/version` 返回纯文本而非 JSON：与既有 `/health`（`ok`）/ 未命中（`not found`）的
  纯文本契约一致；本模板服务无 HTTP 框架，改 JSON 会引入未要求的序列化依赖。
- 启动日志更新为 `device_service 1.0.0 started; /health /version ready`；CTest
  `startup_log` 通过 `tests/check_startup_log.cmake` 对真实二进制同时断言 **exit 0** 与
  stdout **精确相等**（整行 + 末尾换行），避免正则“匹配即通过”掩盖非零退出或行尾污染。
- 备选方案与不选原因：
  - 直接 `#include "main.cpp"` 或 `-Dmain=...` 测：与生产链接方式不一致，脆弱且误导。
  - 引入 GTest/Catch2：项目当前无测试框架依赖，一个断言式测试二进制足够；避免为
    小改动新增第三方依赖。
  - 让测试从常量推算期望值：会自证同义反复，无法发现常量被误改；测试因此硬编码
    `device_service 1.0.0` 作为契约。
- 架构/契约/平台影响：无平台相关代码；不改变现有 `/health` 行为；新增内部静态库
  仅为测试可链接性，对外契约只有两个端点字符串。

## 验收判据

- `handleRequest("/health")` → `ok`（既有行为回归）。
- `handleRequest("/version")` → `device_service 1.0.0`（输入→输出精确匹配）。
- `handleRequest("/unknown")` → `not found`（未命中边界不变）。
- `handleRequest("")` 与 `handleRequest("/version/")` → `not found`（空路径/尾斜杠边界锁定）。
- 运行 `device_service` 退出码 0，且 stdout 精确等于
  `device_service 1.0.0 started; /health /version ready\n`（不得有尾部多余文本）。
- `ctest` 两个用例全部通过；`cmake --build` 在 `-Wall -Wextra -Wpedantic` 下 0 警告。
- 失败态：`service_unit_tests` 断言失败时进程退出码非 0；`startup_log` 在退出码非 0
  或 stdout 不等于期望整行时均判 FAIL（不以日志子串/正则匹配作为通过依据）。

## 测试证据

- 命令: `cmake -S . -B build -DCMAKE_BUILD_TYPE=Debug && cmake --build build -j 4 && ctest --test-dir build --output-on-failure`
- RED（实现前，ctest exit=8）:
  - `service_unit_tests`: `FAIL GET /version: expected [device_service 1.0.0], got [not found]`
    （编译通过、运行时断言失败——正确理由）。
  - `startup_log`: `Required regular expression not found`（旧日志无 `/version`）。
  - 期间发现并修正一次测试牙口问题（**历史装置**：当时 `startup_log` 用
    `PASS_REGULAR_EXPRESSION`）：正则里的 `;` 被 CMake 当作列表分隔符，导致首次运行时
    假绿（只匹配到 `device_service 1.0.0 started`）；已用 `\;` 转义并加 `^` 锚定，
    复跑确认 RED 后才实现。该装置在评审后已被 `tests/check_startup_log.cmake` 的
    exit 0 + 整行精确比较取代（见“评审整改后复验”）。
- GREEN（实现后，洁净重建）: `cmake --build` exit 0，`-Wall -Wextra -Wpedantic` 下
  **0 warnings**；`ctest` 2/2 passed，exit 0；单元测试输出
  `PASS GET /health` / `PASS GET /version` / `PASS GET /unknown` /
  `PASS GET (empty path)` / `PASS GET /version/ (trailing slash)` / `all checks passed`；
  二进制 stdout `device_service 1.0.0 started; /health /version ready`。
- 变异检查（证明测试有牙口，均在还原后复跑 GREEN）:
  - 变异 1：`/version` 仅返回 `1.0.0` → 单元测试 exit 1，
    `FAIL GET /version: expected [device_service 1.0.0], got [1.0.0]`。
  - 变异 2：启动日志回退为 `/health ready` → `ctest -R startup_log` exit 8（Failed）。
- 评审整改后复验（`tests/check_startup_log.cmake` 精确 stdout + exit 0）:
  - 探针 A（评审原探针）：打印正确整行但 `return 1` → ctest exit 8，
    `startup failed: exit=1 ...`（整改前该探针为假绿）。
  - 探针 B（评审原探针）：启动行尾部追加 ` EXTRA` → ctest exit 8，
    `startup log mismatch ...`（整改前该探针为假绿）。
  - 探针 C（边界牙口）：实现把 `/version/` 也当 `/version` →
    `FAIL GET /version/ (trailing slash): expected [not found], got [device_service 1.0.0]`，
    单元测试 exit 1。
  - 三个探针还原后 md5 与基线一致，洁净重建 `ctest` 2/2 exit 0、0 warnings。
- 永久测试: `tests/service_test.cpp`（CTest 用例 `service_unit_tests`，五条精确断言）+
  `tests/check_startup_log.cmake`（CTest 用例 `startup_log`，对真实二进制断言 exit 0 且
  stdout 整行精确相等）；均保留入库，非一次性脚本。

## 文档影响

- 更新 `README.md`：补充 `/version` 端点与启动日志新格式，并说明未命中路径（含空路径、
  `/version/` 尾斜杠）返回 `not found` 的精确匹配契约，使文档与代码/测试一致
  （原 README 只描述了 `/health`，实现后即陈旧）。

## 评审记录

- reviewer_type: ai-independent
- reviewer_context: independent
- 证据: `doc/03-设计/reviews/2026-10-23-version-endpoint.md`（第一轮“有条件通过” + 第二轮整改后独立复验）
- 验证了什么: 两轮独立洁净重建（configure/build exit 0、0 warnings）与 `ctest` 2/2 exit 0；直接运行二进制核对 stdout 整行；变异检查（`/version` 返回值、日志回退、`/version/` 边界）均变红后还原复绿；针对整改重跑探针 A（正确日志 + 非 0 退出）与探针 B（尾部 ` EXTRA`），两者均由整改前的假绿变为 ctest exit 8；复核源码 md5 无变异残留。
- 风险点: 仍存在低优先级项：构建仅 `-Wall -Wextra -Wpedantic`，无 `-Werror` 门禁；启动日志中的端点清单与 `handleRequest` 路由各自维护，新增端点易漏改（评审已标注，非本次阻塞项）。
- 结论: 通过（第一轮四项条件——退出码断言、整行/行尾匹配、边界用例、卡片表述——均已整改并经独立复验确认；剩余风险均为低优先级测试/文档改进项）

## 发布/部署影响

- 无：本次变更在沙箱内完成构建与 host 测试，不发布、不部署真机；无设备/回滚动作。
  （若后续随版本发布，需按 release gate 流程重建并记录产物 marker/md5。）
