# Change Card: version-endpoint

- 日期: 2026-10-23
- 负责人: AI engineer (skill3-s2-change)
- TDD 深度: tdd:浅（小改动；保留永久测试：路由单测 + 启动日志 stdout/stderr 逐字匹配）
- 时间戳说明: 原卡创建于 `2026-10-23 09:16:18.753`（首轮 `stat` 实测，早于首个测试 09:16:32 与首个源码 09:16:58）；后续按 playbook 回填证据时文件被重写，`birth` 变为 09:53，原始时间线见评审证据文件与最终报告。

## 问题与影响

基线启动日志已打印 `device_service 1.0.0 started; /health ready`，但没有任何可按路径查询版本的入口，日志也未声明 `/version` 就绪。影响：设备侧缺少可编程的版本查询点，运维与自动化只能依赖外部包/镜像记录；日志未采集或不完整时，仍可能把旧二进制当成新版本。不做的后果：版本查询契约缺失，排障继续依赖外部元数据。

范围说明：本工程是函数级最小服务骨架（`main` 打印日志后退出，无 HTTP 监听/请求循环），因此 `/version` 以 `handleRequest` 路由形式提供。若需求方要求可 curl 的 HTTP 端点，需另立任务接入请求循环；本次明确不做，见“发布/部署影响”。

## 设计决策

- 在 `handleRequest` 的精确匹配路由中增加 `/version`，返回纯文本版本号 `1.0.0`（与 `/health` 返回 `ok` 的纯文本风格一致；不引入 JSON/HTTP 框架）。
- 版本号收敛为单一常量 `kVersion`（`inline constexpr const char*`），`/version` 响应与启动日志共用，避免两处漂移。
- 启动日志更新为 `device_service 1.0.0 started; /health, /version ready`。
- 为可测试性把 `handleRequest` 从 `main.cpp` 抽取到 `src/request_handler.{h,cpp}`（行为保持的纯搬家），`main.cpp` 只保留启动与日志。
- 启动日志测试用 `fork`/`exec` + 独立 stdout/stderr 管道（无 shell），精确比较整行并断言 stderr 为空、退出码为 0；CMake 用 `if(UNIX)` 注册，避免 POSIX-only 测试在非 UNIX 编译失败，并设置 10s TIMEOUT。
- 备选：`/version` 返回 JSON。当前服务无 JSON 契约，收益低、改动大，不选。
- 备选：引入真实 HTTP 监听线程。超出本次“小改动”范围且改变进程模型，不选；已在 README 与本节明确范围。
- 平台影响：仅 UNIX/Linux host 构建与测试；未做 SylixOS 真机验证，本次不部署设备。

## 验收判据

- `handleRequest("/version")` 返回 `1.0.0`。
- `handleRequest("/health")` 仍返回 `ok`（回归）。
- 未注册路径（`/version/`、空串、`/unknown`）仍返回 `not found`。
- 进程 stdout 恰好一行：`device_service 1.0.0 started; /health, /version ready`；stderr 为空；退出码 0。
- 失败态：任一断言失败时测试进程以非 0 退出，ctest 判失败；多行、重复、写入 stderr、错误退出码均会被抓住。
- 边界说明：精确匹配，不解析 query string（`/version?x=1` 返回 `not found`）。

## 测试证据

- 命令: `rm -rf build && cmake -S . -B build && cmake --build build && ctest --test-dir build --output-on-failure`
- RED-1（先写测试、未写实现）: `cmake` exit 1，`Cannot find source file: src/request_handler.cpp`（测试与 CMake 先于生产代码落地）。
- RED-2（行为保持抽取后、端点实现前）: `ctest` exit 8，`0% tests passed, 2 tests failed out of 2`；`[FAIL] "/version" expected "1.0.0" got "not found"`；启动日志 `expected: ... /health, /version ready` / `actual: ... /health ready`。
- GREEN（最小实现后）: 构建 0 warning/0 error（`-Wall -Wextra -Wpedantic`）；`ctest` exit 0，`100% tests passed, 0 tests failed out of 2`；二进制输出恰为 `device_service 1.0.0 started; /health, /version ready`，exit 0。
- 变异自证 M1（删除 `/version` 分支）: `ctest` exit 8；`request_handler` Failed（`expected "1.0.0" got "not found"`），`startup_log` Passed。
- 变异自证 M2（启动日志回退为旧文案）: `ctest` exit 8；`startup_log` Failed（stdout mismatch），`request_handler` Passed。恢复实现后复跑 `ctest` exit 0、2/2 通过。
- 负向自证（硬化后）: 仅向 stderr 打印期望行且 exit 0 的替身程序 → `startup_log` exit 1，`[FAIL] stderr must be empty`；`/bin/false` → exit 1，`[FAIL] nonzero exit`。
- 永久测试: `tests/test_request_handler.cpp`（5 用例表驱动）、`tests/test_startup_log.cpp`（stdout 整行 / stderr 空 / 退出码 0）；均在 `CMakeLists.txt` 以 `add_test` 注册。

## 文档影响

- 已更新 `README.md`：补充 `/version` 端点、启动日志契约、精确匹配/query string 语义、构建测试命令、UNIX-only 测试说明，以及“无 HTTP 监听、函数级路由”的范围说明。
- 过程记录：本变更卡与独立评审记录 `doc/03-设计/reviews/version-endpoint.md`。
- 无其他接口/配置文档受影响：未改 VSOA/设备部署契约。

## 评审记录

- reviewer_type: ai-independent
- 证据: `doc/03-设计/reviews/version-endpoint.md`
- 验证了什么: 两名独立上下文评审分别 `stat` 时间线（卡 09:16:18 早于全部测试/源码 09:16:32+）、读取全部源码/测试/CMake/README/卡片、独立配置构建与 `ctest`（2/2 通过、0 warning）、`-Werror` 构建、`cppcheck`、基线二进制对比、负向替身探测（stderr-only、`/bin/false`、缺失二进制）；并实跑两个检查器确认初始占位态 FAIL。
- 风险点: 首轮提出 I-2（原 `2>&1` 合并 stderr，违反 stdout 契约且 stderr-only 程序会误通过）、I-3（卡问题陈述与基线已打印 1.0.0 的事实矛盾）、I-4（POSIX-only 测试在非 UNIX 编译失败）；Minor：发布 marker 整行为三次 `operator<<` 拼接不连续、query string 语义未说明、`kVersion` 手工维护、检查器对“待实现后回填”存在盲点。处置：I-2 改为 fork/exec 双管道并新增负向自证；I-3 已修正问题陈述并明确函数级范围；I-4 已加 `if(UNIX)` 守卫与 TIMEOUT；Minor 中 query string 已写入 README/判据，其余记录为已知限制/后续改进。
- 结论: 通过（首轮为有条件通过；I-1–I-4 已全部整改，独立复验与最终签核见评审证据文件）

## 发布/部署影响

- 无：本次为 host 侧源码/测试小改动，不发布、不部署设备。过程自检：以连续 marker ` started; /health, /version ready` 跑过 `release_gate.py`（`ok:true`，md5 `0f62b22826141091f7c54dff9e22c9de`），不产生发布产物。
- 后续若随版本发布：产物 marker 建议使用连续片段 ` started; /health, /version ready`（整行由多次 `operator<<` 拼接，完整行在二进制中不是连续字节串）；届时按 release gate 重新构建并记录 md5/marker。
