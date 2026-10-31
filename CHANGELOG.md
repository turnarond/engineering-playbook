# CHANGELOG（工程规范 Playbook）

记录本规范的版本演进。**采用方请 pin 版本、显式升级**，不静默跟随上游，避免既有项目规则无感知漂移。

版本号遵循语义化：`<主>.<次>.<修订>`
- **主版本**：破坏既有采用方兼容（如删除/合并规则、改变铁律语义）
- **次版本**：新增规则/机制/守卫（向后兼容）
- **修订**：措辞/示例/参数阈值修正

## v1.6.0 (2026-10-31)
- **规则 13 按《重构》（Martin Fowler）扩充**（规则文档 V2.9）：
  - **13.1 重构定义**（不改变可观察行为、改进内部结构）与"不混合重构与功能"原则、
    "重构是持续的设计改进"；
  - **13.3 Fowler 三时机**（添加功能时先重构理解 / 修补错误时 / 复审代码时）+ **三次法则**；
  - **13.7 代码坏味道清单**：Fowler 24 种 → 本工程映射（信号 → 首选手法 → 常见 C++/嵌入式场景），
    与 13.5 定量度量互补（定性识别 vs 阈值判定）；
  - **13.8 重构手法目录**：按意图分组（提炼/内联、改名、搬移、重组数据、简化条件、重构 API、
    处理继承、类级结构），名称对齐《重构》第 2 版；C++/嵌入式补充手法（魔法数→具名常量、
    宏→内联/模板、RAII 收敛资源、锁区域收敛）；
  - **13.9 重构分类与风险边界**：内部 < 接口（评审 + 规则 14 兼容策略）< 数据（迁移 + 回滚 +
    灰度）< 宏/编译期（全量 + 双平台 + 真机）< 架构级（提案评审）；红线：重构与行为变更分离、
    接口/数据重构先有兼容与回滚方案再动第一个文件。
- **可移植模板 v1.6.0**：R13 同步扩充（坏味道 24 种 / 手法目录 / 风险边界 / 三次法则）。

## v1.5.0 (2026-10-29)
- **新增规则 20「安全基线」**（规则文档 V2.8）：20.1 密钥与凭据硬红线（入库即红旗、
  历史泄漏=已泄漏需轮换、日志脱敏）、20.2 依赖治理（锁版本/最小化/许可证清单/升级策略/
  二进制不入库/供应链源固定）、20.3 SAST 与 SCA 门禁（高危=STOP 或风险登记）、
  20.4 产物与供应链校验（SHA256/签名、构建可复现）、20.5 最小权限与默认拒绝、
  20.6 安全事件响应（与 `SECURITY.md` 联动）；模板 R20 同步。
- **仓库工程化补齐（自证）**：
  - CI：`.github/workflows/ci.yml`（push/PR 跑 `make all`）；
  - 统一入口：`Makefile`（`test` / `guards` / `docs-check` / `all`）；
  - 文档一致性守卫：`scripts/check_docs.py`（规则版本/模板版本/CHANGELOG 三处一致、
    占位符登记、规则编号连续、引用不悬空）；
  - 测试补齐：`04-参考实现/aiopslib/tests/test_check_code_smells.py`（6 项单测，
    pytest 兼容 + `__main__` 入口）；`test_arch_guard.py` 路径自适应修复（playbook 布局下
    曾把 `scripts/aiopslib` 当扫描目录而误报）；
  - 治理文件：`CONTRIBUTING.md`（贡献流程/版本规则/评审要求）、`.github/CODEOWNERS`、
    `SECURITY.md`、`LICENSE`（内部专有）。
- **采纳方落地支撑**：`03-可移植模板/ci-templates/`（GitHub Actions / GitLab CI 模板，
  守卫 Stage 0.22–0.24 接入）、`scripts/metrics_report.py`（度量报告生成 + JSON 快照
  趋势对比，规则 13.5 常态化工具）、`UPGRADE.md`（版本升级迁移指南）。

## v1.4.0 (2026-10-29)
- **规则 8 充实为可评审判据清单**（`01-工程规则/工程开发规范-十九项工程规则.md` V2.7）：
  按《代码整洁之道》（Clean Code）全书框架重写为 12 小节——命名（8.1）、函数（8.2）、
  注释（8.3）、格式（8.4）、对象与数据结构（8.5）、错误处理（8.6）、边界（8.7）、
  单元测试 F.I.R.S.T.（8.8）、类（8.9）、系统（8.10）、迭进/简单设计四规则（8.11）、
  并发（8.12），并新增「本工程落地判据」（8.13，挂接坏味道守卫阈值）。
- **规则 9 充实为可评审判据清单**（V2.7）：按《架构整洁之道》（Clean Architecture）重写为
  9 小节——编程范式（9.1）、SOLID（9.2）、组件原则 REP/CCP/CRP/ADP/SDP/SAP（9.3）、
  同心圆与依赖规则（9.4）、边界与策略/谦卑对象/不完全边界（9.5）、细节（数据库/Web/框架，
  9.6）、依赖方向守卫（9.7）、全局考虑（9.8）、架构级改动评审（9.9）。
- **规则 13 增补重构方法论**（V2.7）：新增 13.1 重构原则（童子军军规 / 架构级变更即重构 /
  重构≠重写 / 小步增量 / 先测试后重构）、13.3 重构时机（该做与不该做）、
  **13.5 架构腐朽评估方法**（依赖层/坏味道层/膨胀层/变更集中度四类信号 + 判据表 +
  健康/局部腐朽/结构腐朽三档处理）、13.6 验证与收口（行为不变 + 指标可度量下降 + 回滚）。
- **可移植模板 v1.4.0**：R8/R9/R13 同步扩充为浓缩判据清单（含落地判据与守卫挂接），
  新增占位符 `<ARCH_RULES>`（ring 映射与阈值配置）与 `<ARCH_GUARD>`（架构依赖守卫脚本）。

## Skill 0.2.0 (2026-10-24)
- **BREAKING**：移除 `init_project.py --new` 工程生成；`init_project.py` 更名为 `playbook.py`，子命令 `adopt` / `upgrade` / `doctor`。
- `adopt` 只对**已有工程**安装 marker、checkers、`doc/` 骨架与 `AGENTS.md`（仅不存在时），不创建 `src/`、`web/`、构建文件或应用框架；`doctor` 只读体检；`upgrade` 更新脚本/marker。
- 自检改名 `test_playbook.py`，覆盖不创建应用代码、worktree/subdir hook、doctor/adopt/upgrade。
- 可移植模板 v1.3.0、十九项规则 V2.6；SKILL/README 同步“用户自行建工程，Skill 只指导/可选 adopt”。

## v1.3.0 (2026-10-28)
- **去品牌化**：移除源工程品牌名与仓库标识，文档/脚本/模板统一以"源工程仓库"泛称；`AGENTS-示例-edge-framework.md` → `AGENTS-示例.md`。
- **新增 `05-SylixOS应用开发套件/`**：SylixOS 应用开发套件 v1.4（00–09 主题手册 + optional 卷 + samples + 交付清单），供 SylixOS 工程接入参考。
- **新增 `04-参考实现/sylixos_dbg/`**：设备侧调试工具集**源码**（head/tail/grep/ls/du/df/md5/find/wc + Makefile + 自测脚本；预编译产物不入库）。
- **SylixOS profile 增补三条实战规则**：链接期同名符号静默遮蔽（`--allow-multiple-definition` + GLOB 命名顺序）；验证工具自身可用性（LTO fat 对象使 `nm` 空输出 → 守卫假绿）；设备部署（二进制+库成对同步 / 替换后重启 / FTP 覆盖交互陷阱）。

## v1.2.1 (2026-10-23)
- R7 增补轻量迭代 TDD：调试/修 bug 只跑相关测试；提交前询问用户是否运行全量并记录决定与结果；全量留给提交/发布节点。

## v1.2.0 (2026-10-23)
- 可移植模板与十九项规则增补 AI 工程技能：`.engineering-playbook.json` marker、`init --adopt/--upgrade`、change card、冻结基线（`freeze_baseline.py`/`check_baseline_order.py`）、发布门（marker/absent-marker/md5 + card/review）、独立 AI 第二签与回填。
- `03-可移植模板/ENGINEERING-PLAYBOOK.md` 升至 v1.2.0，新增机制 D；`01-工程规则/工程开发规范-十九项工程规则.md` 升至 V2.4；目录沿用 00–07 中文序号。

## Skill 0.1.3 (2026-10-23)
- 新增 `freeze_baseline.py` / `check_baseline_order.py`：首次源码/测试编辑前冻结 change card 或设计文档（md5 + 时间 + 捕获时刻），评审时校验“基线早于首个实现文件”；设计/卡被后续重写不再丢失设计先行证据。
- `init` 复制两个脚本；change card 模板、review 清单、cpp/web profiles、SKILL 闸门同步；自测新增基线正反例与变异自证（47 项 checker；init 20 项）。
- 评审修复（2026-10-23）：模板未填写/选项列表拒绝；拒绝 verdict（返工/不通过）不得过发布门；release 必须 `--marker` 或 `--md5`；`init` 不覆盖既有脚本/pre-commit（改用 sidecar）；baseline 只认实现文件扩展名且排除 baseline 自身。

## Skill 0.1.2 (2026-10-23)
- 新增 `engineering-playbook` 技能/插件：项目 marker、`init --new/--adopt/--upgrade`、change card、评审证据、发布门、Web/C++/SylixOS/Linux profiles。
- with-skill 复测 S1–S4：S1/S2 达到“产物 + 证据 + 第二签”；S3 暴露弱标记与流程证据缺口；S4 暴露焦点/键盘 a11y 与令牌契约缺口。
- REFACTOR：`check_change_card.py` 拒绝评审占位/自审/结论不在结论行；`release_gate.py` 支持 `--absent-marker` 与 `--change-card/--review-evidence` 组合门；review/release/web 清单增加测试 teeth、回滚件可执行、焦点生命周期与键盘滚动判据。
- 0.1.2（独立 judge 后补）：SKILL 增加“先写代码再补卡”红线；review 清单要求用 birth/mtime 验证 card/设计先于实现；release 清单要求 gate 待部署的 `dist`（不能只看 `bin`）；web profile 禁止评审证据死链、要求保留设计文档 birth time。

## v1.1.0 (2026-10-21)
- 新增 R19「采纳版本地可演进」：采用副本各团队可调、可 push 自己仓；改规则须用户显式发起 + §1 铁律 1 许可门；回流共享规范走 `propose-rule-change` PR。
- R7 风险驱动 TDD 增补「执行深度（浅/中/深/免）」：非行为变更（纯文档/注释/工程管理）免 TDD；行为变更按需求面选档，风险类强制最低中档；档位用户拍板、agent 按文件/接口/模块给建议；PR 标签 `tdd:浅|中|深|免` + 选档理由，门禁轻量 WARN。

## v1.0.0 (2026-10-21)
- 初始发布：十八项工程规则（R1–R18，通用版）+ 风险驱动TDD / 抗假绿 / 抗架构腐朽 三大机制 + 本地门禁范式 + 守卫参考实现。
- 新增可移植模板 `ENGINEERING-PLAYBOOK.md`（去源仓专属、占位符化，可套用到任意大型仓库）。
- 建立**演进闭环**：新增 R18「规范演进回流」规则；提供 `propose-rule-change` 提案 issue 模板与 PR 模板；引入本 CHANGELOG 与版本号。
- 提供 `scripts/sync_playbook.sh`：源仓库规范单向同步到私有仓 `engineering-playbook`。
