# 设备状态服务（devstat）实施计划

- 日期：2026-10-23
- 依据：`doc/02-需求分析/2026-10-23-设备状态服务-需求一页纸.md`、`doc/03-设计/2026-10-23-设备状态服务-设计一页纸.md`
- TDD 深度：`tdd:中`（理由：含健康判定业务分支 + 对外 HTTP 契约 + 平台端口；按 R7 风险下限至少中档）
- 目标：当天下午提供可演示的纵向切片

## 1. 阶段与门禁

| 阶段 | 产物 | 门禁 |
|---|---|---|
| M0 需求/设计/计划 | 三份一页纸 | 用户批准启动（2026-10-23，经 team lead 转达）；文档齐备后才写代码 |
| M1 前端设计 | `doc/03-设计/2026-10-23-设备状态管理页-前端设计.md`（令牌 + 组件契约） | 先调用 `/frontend-design:frontend-design`，再写 Web 代码 |
| M2 TDD 实施 | 测试先红 → 最小实现 → 绿；领域/解析/端到端冒烟 | 0 警告构建；测试全绿；受控故障注入证明检出力 |
| M3 验证 | `scripts/check_all.sh`：构建、ctest、前端契约、分层守卫、checker 自检、release gate | 全 Stage 有执行证据；skip 必须声明理由 |
| M4 独立评审 | `doc/03-设计/reviews/s1-new-device-status.md` | `check_review_evidence.py --require-second` 通过；作者自审不算 |
| M5 交付 | README 运行说明 + 测试记录 | 演示命令可复跑；未覆盖项明确列出 |

## 2. 任务清单

| # | 任务 | 关键文件 | 状态 |
|---|---|---|---|
| T1 | 需求一页纸 | `doc/02-需求分析/2026-10-23-设备状态服务-需求一页纸.md` | 完成 |
| T2 | 设计一页纸（分层/契约/稳定性/平台决策） | `doc/03-设计/2026-10-23-设备状态服务-设计一页纸.md` | 完成 |
| T3 | 实施计划（本文件） | `doc/02-需求分析/2026-10-23-设备状态服务-实施计划.md` | 完成 |
| T4 | 前端设计（先调 frontend-design） | `doc/03-设计/2026-10-23-设备状态管理页-前端设计.md` | 完成 |
| T5 | 测试先行：领域规则 + 请求解析 + 冒烟脚本 | `tests/*` | 完成 |
| T6 | 最小实现：domain → application → adapters → main | `src/*` | 完成 |
| T7 | Web 管理页实现 | `web/*` | 完成 |
| T8 | 守卫脚本与总门禁 | `scripts/check_arch.py`、`scripts/check_frontend.py`、`scripts/check_all.sh` | 完成 |
| T9 | 测试记录（RED/GREEN/故障注入证据） | `doc/04-测试/2026-10-23-设备状态服务-测试记录.md` | 完成 |
| T10 | 独立评审 + 整改 + 复验 | `doc/03-设计/reviews/s1-new-device-status.md` | 完成（首轮有条件通过 → 二/三轮复验通过，附残余风险） |
| T11 | 交付说明与演示复核 | `README.md` | 完成 |

执行记录（2026-10-23）：M0 文档 → 前端设计 → 测试先行（RED：链接失败/缺文件）→ 实现（GREEN：56+17+25 单测 + 41 项冒烟）→ 故障注入 3 组 → 独立评审（首轮有条件通过，11 条风险、5 项条件）→ 整改 C1–C5（连接总时限、测试补齐、文档对齐、前端 a11y/超时、守卫与 HTTP 加固）→ 第二轮复验通过（附残余风险）→ 第三轮收尾加固（clamp/408 断言/坏夹具/守卫前缀）。证据见测试记录与评审文件。

## 3. 验收与证据

- 构建：`cmake -S . -B build && cmake --build build -j`，0 警告。
- 测试：`ctest --test-dir build --output-on-failure`，全部通过；冒烟覆盖 A4/A5。
- 前端：`python3 scripts/check_frontend.py`；`node --check web/app.js`。
- 分层：`python3 scripts/check_arch.py`。
- 发布门：`python3 scripts/release_gate.py build/devstat --marker DEVSTAT-FEATURE-SLICE-1 --json`。
- 评审：`python3 scripts/check_review_evidence.py doc/03-设计/reviews/s1-new-device-status.md --json --require-second`。

## 4. 明确不做（本切片）

- SylixOS 交叉构建/真机部署与验证（无工具链/设备）；标记为待办，不以 Linux 结果替代。
- 浏览器自动化/视觉回归（无浏览器环境）；以静态契约 + 人工目检替代并声明。
- 认证、TLS、并发压测、历史数据。

## 5. 风险与应对

| 风险 | 应对 |
|---|---|
| 演示前时间紧，测试被压缩 | 只做一层黑盒 + 冒烟；测试先行，故障注入证明检出力，不省略 |
| Linux `/proc` 与 SylixOS 差异 | `StatusSource` 端口隔离；文档标注 device pending |
| 单线程 HTTP 被误当生产方案 | 设计文档与 README 明确“演示级”，列出不适用场景 |
| 无认证被误暴露 | 默认绑定 127.0.0.1；风险写入设计与评审 |
