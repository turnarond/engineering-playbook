# 通用工程规范 Playbook（AI Agent 规则模板）

> **可移植版本**。本文件由某大型工程仓库（AIBAS 边缘框架）沉淀的「十九项工程规则 + 四大机制 + 本地门禁范式」抽取而来，已**去除该仓库专属细节**（协议名、服务名、SDK 名、具体路径），保留跨项目骨架。
> 可复制为 `AGENTS.md` / `CLAUDE.md` / `.cursorrules` / `.github/copilot-instructions.md` / `.codebuddy/rules/*.md` 等任意 AI 编码代理的规则文件，再按 **§0.3 占位符速查表** 替换为目标仓库实际值即可直接使用。
>
> **版本**：v1.3.0 · 2026-10-24 · 变更见 [CHANGELOG](CHANGELOG.md) · 采用方请 pin 版本、显式升级（不静默跟随）。

---

## §0 适配前必读

### 0.1 安装方式
复制本文件为代理规则文件（文件名取决于代理）：
- Claude Code → `CLAUDE.md`
- CodeBuddy → `.codebuddy/rules/engineering-playbook.md`（或仓库根 `AGENTS.md`）
- Cursor → `.cursor/rules/engineering-playbook.mdc`
- GitHub Copilot → `.github/copilot-instructions.md`
- 通用 → 仓库根 `AGENTS.md`

将文中所有 `<占位符>` 替换为目标仓库真实值（见 §0.3）。语言约定（§R2）默认中文；若团队用英文，整文件可整体翻译，但「专有名词保留原文、不混用」原则不变。

### 0.2 设计原则（为什么这样写）
- 规则分两类：**Agent 执行铁律**（§1，代理必须遵守的强制行为）与**工程纪律**（§2，人与代理共同遵守的规范）。
- 四大机制（§3）是「纪律如何不被悄悄腐蚀」的守卫范式与 AI 工程闸门，源自真实假绿/架构腐朽前科，可整段搬运。
- 门禁范式（§4）给出最小可运行骨架，避免每仓库重造。

### 0.3 占位符速查表
| 占位符 | 含义 | 示例（原仓库） |
|---|---|---|
| `<MAIN_BRANCH>` | 受保护主干 | `main` |
| `<RELEASE_BRANCH_PREFIX>` | 版本分支前缀 | `release/v` |
| `<WORK_BRANCH_PREFIXES>` | 工作分支前缀集合 | `feature/ fix/ docs/ refactor/` |
| `<DOC_DIR>` | 文档根目录 | `doc/` |
| `<TOOL_LIB>` | 公共工具库目录 | `scripts/aiopslib` |
| `<GATE_SCRIPT>` | 本地门禁入口 | `scripts/check_all.sh` |
| `<VERSION_FILE>` | 版本号文件 | `VERSION` |
| `<CHANGELOG>` | 变更日志 | `CHANGELOG.md` |
| `<ISSUE_TRACKER>` | Issue 系统 | 仓库 Issue / 内部 GitLab |
| `<LANG>` | 交流/文档语言 | 中文（默认） |
| `<AGENTS>` | 代理指令统一入口文件 | `AGENTS.md` |
| `<PROJECT_MARKER>` | 采用标记文件（固定名） | `.engineering-playbook.json` |

---

## §1 Agent 执行铁律（强制）

代理在每次改动前/后**必须**：

1. **禁止直推**：任何 `commit`/`push`/开 PR 前，先展示 diff（`git diff --cached`）并取得明确许可；一次许可不覆盖后续操作。禁止 `--no-verify`、`--amend` 已推送 commit、`reset --hard`、`clean -f`、`branch -D` 等危险动作（除非用户显式确认）。
2. **先分支后改**：每个需求/缺陷/文档变更，先建 `<WORK_BRANCH_PREFIXES>` 工作分支（关联 Issue 编号），禁止在 `<MAIN_BRANCH>` 直接提交；工作分支一律先合入当前版本分支，禁止直合主干。
3. **commit 精简且中文**：一个逻辑变更一个 commit；消息 `<类型>(<范围>): <中文摘要>`（feat/fix/refactor/docs/test/chore/build）；关联 Issue 编号；无关改动（格式化、依赖 bump）拆独立 commit。
4. **改代码必同步文档**：修改功能/接口/设计/部署时，同步对应 `<DOC_DIR>` 文档，禁止「先改代码后补文档」。文档与代码不一致视为缺陷，当场修或提 Issue。
5. **TDD 红-绿**：功能/缺陷实现必须附带测试（风险驱动，见 §R7）；无测试不合并。
6. **仓库洁净**：不把 AI/编辑器中间目录、临时脚本、锁文件、敏感文件（`.env`、密钥、内网 URL）纳入提交；发现疑似敏感文件被 `git add` 立即 `git reset` 提醒。
7. **展示而非静默**：执行门禁/测试后报告退出状态与关键证据，不假称「全绿」。

---

## §2 十九项工程规则（通用版）

### R1 Git 提交纪律与工程结构洁净度
- **提交/推送授权**：禁止直接 commit/push，须展示 diff 并获许可；敏感文件禁入。
- **commit 精简**：一个逻辑变更一 commit，消息遵循约定格式，关联 Issue；无关改动拆独立 commit。
- **采用 marker**：采用工程的根目录写 `<PROJECT_MARKER>`（`name`/`skillVersion`/`scriptsVersion`/`profiles`/`adoptedAt`）；AI 工程技能只在 marker 存在时强制流程；在**已有工程**运行 `playbook.py adopt` 接入、`playbook.py upgrade` 升级、`playbook.py doctor` 只读体检；禁止静默降级。
- **工程结构洁净**：禁止 AI/编辑器/插件中间目录（`.claude/` `.cursor/` `.codebuddy/` `.omc/` `.aider/` 等）入仓；禁止仓库根散落 AI 专用说明文件（统一走 `<AGENTS>`）；SDD/设计产物须落入 `<DOC_DIR>` 规范目录，不另建并列结构；临时产物不入主干。

### R2 中文交流与中文文档（可配置）
- 沟通、注释、commit、文档正文用 `<LANG>`；专有名词（协议名/API/库名/缩写）保留原文。
- 首次出现英文专名建议给中文释义。

### R3 文档是唯一的对外接口，禁止腐败
- 需求/设计/接口/部署/使用均以 `<DOC_DIR>` 为准；修改必同步；过期文档视为缺陷。
- 废弃文档移入历史归档并说明替代；新功能先写文档再写代码。

### R4 文档目录与文件名规范统一
- `<DOC_DIR>` 一级目录固定「中文 + 两位序号前缀」（如 `01-产品白皮书` `02-需求规格` `03-系统设计` `04-接口规范` `05-专项设计` `06-用户文档` `07-开发指南` `08-历史归档`）；二级及以下中文命名 + 序号排序；设计文件 `YYYY-MM-DD-<中文主题>-设计.md`。
- 新增一级目录须经评审并同步目录索引。
- **采用方目录**：沿用 `00-总览 / 01-蓝图 / 02-需求分析 / 03-设计 / 04-测试 / 05-运维 / 06-参考 / 07-知识产权`；不另起英文目录或并列结构。

### R5 分支策略
- `<MAIN_BRANCH>` 受保护、始终可构建可发布，仅 fast-forward 合并。
- **版本分支** `<RELEASE_BRANCH_PREFIX><版本号>`：每版本唯一、本版本所有工作分支的唯一合入目标；版本完成合回主干并打 tag；**本地 + 远程长期保留**。
- 工作分支 `feature/ fix/ docs/ refactor/`：合入后立即删除（本地 + 远程），禁止僵尸分支。
- 寿命纪律：单分支解决一个问题域；大需求拆串行工作分支。

### R6 按工程需要建设配套工具集（Python 优先）
- 新需求/服务/流程须评估配套验证工具，公共能力下沉 `<TOOL_LIB>`，业务脚本只做编排。
- 工具统一支持 `--json`（exit 0 静默，失败非 0）；新工具接入 `<GATE_SCRIPT>` 的 Stage 链并在开发指南登记；禁止散落一次性脚本。

### R7 风险驱动 TDD（红-绿-重构）
- **红**：先写会失败的测试，明确验收（fail）。**绿**：最小实现通过（pass）。**重构**：测试全绿下改善结构。
- 强制：功能/缺陷须附测试或指明让哪个既有测试变绿；无测试不合并。
- **风险驱动落点**：
  - 必写：含业务分支/状态机的规则、对外 SDK/Port 接口（ABI 敏感）、安全/鉴权路径。
  - 豁免（test-after 或免测）：纯转发/胶水层、已稳定代码小改、一次性探索脚本（其验证由全栈脚本兜底）。
- **黑盒约束**：只断言可观测行为（返回值/DB 终态/发出的消息），不测私有、不 mock 内部；共享测试设施复用，禁止每用例自建。
- **判定口诀**：改实现、行为不变、测试却红 = 测试写错（白盒），删测试而非改实现。
- 四层模型：规则/UseCase/Port 边界（黑盒 TDD，必须）→ Repository/适配（契约，test-after）→ 服务间/全栈（既有脚本即门禁）→ 前端（契约层）。
- **TDD 执行深度（浅/中/深/免）**：先判是否行为变更，再定档；档位是范围上限，风险类是范围下限。
  - **免**：纯文档/注释/纯工程管理（非需求驱动、非行为变更）→ 不写测试（顺手可补）；PR 标 `tdd:免` 须注明「纯文档/注释/工程管理」。
  - **浅**：仅变更点所在层一个最小黑盒测试（红-绿），不扩周边层、不做变异/断言强度。适用小 bug、单行逻辑、局部配置、纯转发；PR 标 `tdd:浅`。
  - **中**：变更层 + 直接相邻层（如 UseCase+Port，或 Repository 契约），主路径 + 主要分支。适用单模块功能、中等缺陷；PR 标 `tdd:中`。
  - **深**：全四层（边界黑盒 + 适配契约 + 服务间/全栈脚本 + 前端契约）+ 变异测试 + 断言强度门禁。适用需求面大 / 跨模块 / 对外接口或 ABI 变更 / 安全路径 / 架构级；PR 标 `tdd:深`。
  - **风险下限**：§R7「必写」风险类（业务分支/状态机、SDK/Port 接口、安全/鉴权）**强制最低中档**；浅档仅当变更不属于这些类才允许。
  - **选档权威与判据**：档位由**用户拍板**，agent 按「文件数/接口/模块」给建议——浅：≤1 文件/单函数、无新公开接口、行为增量小（如 < ~30 行）；中：单模块内、2–3 相关文件、1 新接口或主要分支；深：跨模块 / 新或改公开接口或 ABI / 新状态机或并发 / 影响对外契约或部署 / 增量大。
  - **记录与校验**：每个行为变更 PR 打标签 `tdd:浅|中|深|免` + 必填选档理由；选档理由为 R17 评审证据，浅/免 用于风险类或跨模块时评审须驳回；门禁对「标免却含行为代码 / 标浅却触及风险类多模块」仅 WARN（不硬 FAIL）。
  - 三档均至少一层黑盒测试，满足本条「无测试不合并」；免档非行为变更不触发本条。
- **小改 change card**：代码前写 `doc/02-需求分析/changes/<id>.md`，含问题/设计/验收/TDD 深度/测试证据/文档影响/评审/发布部署影响；永久测试或 `- 豁免：理由 + 后续 issue`，临时 harness 不算证据。
- **冻结基线**：卡创建后、首次源码/测试编辑前运行 `freeze_baseline.py --baseline <json> <card>`；评审时 `check_baseline_order.py --baseline <json> --source src tests`。基线只证明冻结后发生实现，不能检测冻结前已写代码，因此必须立即冻结。
- **轻量迭代**：调试/修 bug 时只跑与本次改动直接相关的测试（目标文件/用例），不必每轮跑全量；**提交前询问用户是否运行全量**，按选择执行并记录决定与结果。全量留给提交/发布节点，不能以「只跑相关」代替 Regression。

### R8 代码整洁（代码整洁之道）
- 命名意图 revealing；函数单一职责、少参数、早返回；类 SRP；异常不吞、fail fast；DRY 下沉公共逻辑；删死代码/注释代码；注释只解释「为什么」。

### R9 架构整洁（架构整洁之道）
- 遵循 Clean Architecture 依赖规则：外层依赖内层，内层不依赖外层；业务规则独立于框架/UI/DB。
- 分层顺序新模块：Port 接口 → Repository → UseCase → Controller + 启动 + 构建。
- 全局考虑：改动评估对服务拓扑、通信链路、配置驱动数据流、构建部署、测试链、文档链的影响。
- 架构级改动（增/拆/并服务、协议变更、数据模型变更）须经评审并同步 `<DOC_DIR>/03-系统设计/`。

### R10 问题闭环（TODO/Issue）
- 当场能修则带测试修；不能修则留 TODO（日期/现象/影响/疑似根因）或提 `<ISSUE_TRACKER>`；禁止「发现当没看见」；定期回顾未决清单。

### R11 产品白皮书 / Roadmap / 版本边界 / Tag
- 维护产品白皮书与 Roadmap（权威来源，保持最新）。
- 每版本立项时明确边界（做/不做）、验收、目标日期；超界需求顺延。
- 语义化版本；`<VERSION_FILE>` 与 `<CHANGELOG>` 一致。
- 版本完成即打 tag（`git tag -a vX.Y.Z -m "..."`，含版本号/日期/边界/关键变更），同步 `<VERSION_FILE>`/`<CHANGELOG>`，tag 打在合回主干的合并提交上；版本分支保留。
- **发布门**：重新构建；`release_gate.py --marker <当前功能标记>`，旧构建也含该文本时加 `--absent-marker <旧文本>`，可选 `--md5`；代码改动同时传 `--change-card`/`--review-evidence`。旧产物、缺标记、card/review 返工或结论冲突 = STOP；设备验证或明确 `未部署：原因`。

### R12 外部问题提供应商
- 依赖外部组件（平台 SDK/第三方库/工具链/上游文档）的问题：可排查复现定位，但**不改外部源码**；最终通过 `<ISSUE_TRACKER>` 提供应商，本仓记录编号与结论。
- 本仓内 workaround 须注明上游 Issue、说明规避原因、标记待上游修复清理。

### R13 重构需共同讨论
- 触发：与架构冲突大/影响面大/改动别扭（绕设计、打补丁、复制粘贴多、分层不合理）/坏味道累积/测试难写。
- 重构不得「顺手」做：先写提案（动机/目标/影响/步骤/验证）→ 评审一致 → 独立 `refactor/` 分支 → 全程测试守卫（不改行为只改结构，既有测试全绿）。
- 优先小步增量，避免大爆炸重写。

### R14 对外库/SDK 向前兼容与 ABI 稳定
- 已发布接口（头文件声明、枚举、结构体布局、函数签名）在次版本须保持源码 + 二进制（ABI）兼容。
- 禁止改已发布结构体成员序/类型/大小、枚举值、虚表布局；新增能力用新增接口；破坏性变更只能大版本，且显式标注 Breaking Change + 迁移说明。
- **接口面守卫（推荐落地）**：静态解析对外分发头与基线对账，三档判定——FAIL（删条目/改参数/换序/改类型/`extern "C"` 追加形参 = 硬破坏）/ DECLARE（尾部追加成员/带默认值的形参 = 二进制不兼容，须带 Issue 登记账本）/ PASS（新增，摘要点名）。
- **C 链接特别警告**：`extern "C"` 导出函数追加形参 = 旧调用者少弹参数即栈损坏，属硬破坏非「需声明」。
- 双副本（若有）须逐字节一致且接口摘要一致。
- 守卫边界：只守源码接口面，不守二进制符号表（结构性不可构建时，二进制校验会变假门禁，登记为内网验证债）。

### R15 长期运行稳定性（7×24）
- 常驻系统须评估内存/句柄泄漏：循环引用、容器无限增长、fd/socket/线程/Timer 未释放、动态库句柄；异常路径也释放（RAII）。
- 稳定性场景纳入回归（长跑/反复启停/重连）；新功能评审须答「长时间运行会涨内存/句柄吗」。
- 观测：`/metrics`、进程 status/fd、valgrind/ASan/LSan、对比 RSS/fd 基线；发现泄漏按 R10 记录。

### R16 根因分析与调试
- 多问「为什么」追到不能再拆：业务逻辑根因（边界/状态机/数据契约/时序）+ 技术约束根因（并发/内存模型/ABI/平台/外部语义）。
- 禁止「改到测试通过就收工」式循环打补丁（同错两次绕过 = 未定位根因，停下重析）。
- 修复后复审：删掉为绕过临时加的错误补丁（多余 null 判/防御 sleep/吞异常/硬编码兜底），避免误导。
- 调试器：Linux `gdb`、Windows `cdb`/WinDbg（不便转 WSL）；保留 core dump 与日志；commit 含现象/根因/证据/修复/验证。

### R17 SDD 全流程 + 关键阶段专家评审
- 流程：需求 → 方案设计 → 任务规划 → 实施 → 交付；关键阶段须专家评审（尤其方案设计）。
- 评审最低要求：≥1 架构负责人 + 1 同领域工程师；方案评审须评「架构兼容/7×24 影响/SDK 兼容/测试可实施」；结论分级通过/有条件/返工；记录入 `<DOC_DIR>` 形成证据链。
- **实质性评审门槛（抗假绿）**：评审记录须含三要素——验证了什么 / 指出哪些风险点（≥1）/ 结论与整改；空 approve 无效，合并门禁拦截。单人评审允许临时通过但标 `单人-待补签` 并关联 TODO，版本分支合入前必须补齐第二人，否则门禁 FAIL。
- **第二签**：作者自审不算；第二签 = 独立上下文 AI reviewer（`reviewer_type: ai-independent`）或人类。评审证据写 `doc/03-设计/reviews/<id>.md`，含验证了什么/≥1 风险/结论与整改；`check_review_evidence.py --require-second` 校验。
- **回填**：评审后回填 change card 并重跑 `check_change_card.py`；占位或结论不在 `- 结论:` 行 = 未完成。`tdd:深` 必须保存 RED 命令/输出，post-hoc green 不算 TDD 证据。
- 门禁：评审未过不得进下一阶段；小修复至少走实施评审。

### R18 规范演进回流（单一真源 + 受控版本化）
- **单一真源**：本规范权威内容在源仓库 `edge-framework` 的 `templates/ENGINEERING-PLAYBOOK.md`；私有仓 `engineering-playbook` 是其发布镜像与协作枢纽。任何修改以源仓库为准，禁止在镜像仓长期分叉。
- **新共识必须回流**：开发过程中（代码评审、设计文档、故障/复盘、新守卫判据、对新场景的取舍）形成的新工程共识 / 约定 / 改进，在形成时即须回流为规范变更——提 `propose-rule-change` 提案（见 `.github/ISSUE_TEMPLATE/`）并合并，禁止只存在于口头、某次 PR 评论或个人记忆。
- **受控版本化**：变更须更新 `CHANGELOG.md` 并 bump 语义化版本；采用方 pin 版本、显式升级，不静默跟随上游，避免既有项目规则无感知漂移。
- **同步**：源仓库维护者通过 `scripts/sync_playbook.sh` 把规范推送到镜像仓；其他团队的改进以 PR 合入镜像仓后，由维护者同步回源仓库。

### R19 采纳版本地可演进（用户可改、可推、可回流）
- **采用副本是可调的**：团队复制本模板为自身代理规则（`AGENTS.md` / `CLAUDE.md` 等）后，可按本团队实际**自由增删改规则、调阈值**，并 `commit`/`push` 到**自己的仓库**——这是各团队的本地治理权，不须经 hub 批准，也不要求与共享规范一致。
- **改规则须用户显式发起**：agent 不得自动改规则文件；仅当用户明确要求「改规则/加约定」时，agent 按 §1 铁律 1 展示 diff、取得明确许可后，修改**本地采用副本**并提交推送（禁止静默直推）。
- **回流共享规范走 PR**：要把本地改法贡献回共享规范 `engineering-playbook`，须提 `propose-rule-change` 提案（见 `.github/ISSUE_TEMPLATE/`）并合并（R18），禁止直推 hub 主干；合并后 bump `CHANGELOG.md` 版本。
- **与 R18 关系**：R18 管「共享规范如何演进」（单一真源 + PR），本条管「采用方本地如何演进」（自由改 + 可推自己仓）；二者不冲突——本地可偏离，但想让所有人受益须走 PR。

---

## §3 四大机制（抗腐蚀范式 + AI 工程闸门）

### 机制 A：风险驱动 TDD（测试层真绿）
- 见 §R7。核心：单测只绑可观测行为、只测有风险逻辑；白盒/覆盖率补测禁止；豁免项由全栈脚本兜底。
- 配套：
  - **变异测试**：Python `mutmut` / 前端 Stryker / C++ 因不可构建改用「受控故障注入样本集」——故意改坏已知样本，断言对应测试变红，仍绿 = 假绿 FAIL。
  - **断言强度门禁**：扫测试源码标记「无断言 / 仅 `assert no-throw` / 空 `try-except`」为 FAIL。

### 机制 B：抗假绿（测试层 + 门禁层 + 评审层）
- **测试层**：变异测试 + 断言强度门禁（见机制 A）。
- **门禁层**：
  - 门禁自证：每个 Stage 输出须带执行证据（跑了哪些用例/覆盖/耗时）；任意 `skip` 必须显式声明（`--skip-stage X --reason <issue>`）进账本，无声明 skip = FAIL。
  - 故障注入金丝雀：维护已知坏样本（逻辑改错/断言删除/端口占用），独立 Stage 故意引入并断言门禁本次**必须非零退出**；仍绿 = 门禁失活，立即 FAIL 告警。
  - `--quick` 收敛：跳过的 Stage 须在证据列出；**版本分支合入与打 tag 前禁止 `--quick`**，那两节点必须全量。
- **评审层**：实质性三要素（§R17）+ 单人补签至版本边界。

### 机制 C：抗架构腐朽（分层 + 短分支 + 坏味道）
- **分层适应性函数**：以目录 ring 映射 Clean Architecture 同心圆（Domain→UseCase→Port→Adapter→Frameworks），判据——反向依赖 / 跨 ring 循环 / UseCase 直接 include Adapter 实现 / Port 泄漏具体 SDK 类型 = FAIL。检测：C++ 用 `#include` 文本图（不可构建时不靠编译图）、前端 dependency-cruiser、Python import 图（grimp）；接入 `<GATE_SCRIPT>` Stage。
- **短分支纪律**：工作分支寿命 ≤3 天、单分支 ≤1 可验证切片；每 ≤5 commit 或每日 rebase 到版本分支；合入门禁全量（禁 `--quick`）；大需求拆串行工作分支；合入即删分支。
- **坏味道门禁**：圈复杂度 / 函数行数 / 文件行数 / 重复代码阈值（固化配置，可校准）；超硬阈值 = FAIL；排除生成/同步/vendored 代码；接近告警阈的代码在评审单留痕作为重构候选。

### 机制 D：AI 工程技能闸门（marker + init + 证据链）
- **分发**：Claude Code plugin `engineering-playbook` + 工程 marker；技能 `playbook.py adopt/upgrade/doctor` 只安装治理文件到**已有工程**，不创建工程/应用代码/构建文件，不引入运行时框架。
- **闸门**：`check_change_card.py`（槽位/测试证据/评审/结论）、`check_review_evidence.py`（第二签）、`release_gate.py`（marker/absent-marker/md5 + card/review）、`freeze_baseline.py`/`check_baseline_order.py`（卡/设计先于实现）。
- **轻量**：检查器 stdlib-only、`--json`、`--self-test`；pre-commit 可选且只跑自测，不阻塞 WIP；完整证据在版本/发布门执行。

---

## §4 本地门禁范式（最小可运行骨架）

> 不承载托管 CI 时，全部门禁走本地 `<GATE_SCRIPT>`（Stage 链）。以下为可移植骨架，替换 `<...>` 即可用。

```bash
#!/usr/bin/env bash
# <GATE_SCRIPT> —— 本地门禁入口（Stage 链）
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

QUICK=0
SKIPS=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --quick) QUICK=1; shift ;;
    --skip-stage) SKIPS+=("${2:-}"); shift 2 ;;
    *) shift ;;
  esac
done
is_skipped() { [[ " ${SKIPS[*]} " == *" $1 "* ]]; }

run_stage() {  # $1=名称 其余=命令
  local name="$1"; shift
  if is_skipped "$name"; then
    echo "[SKIP] $name --reason 见账本"; return 0
  fi
  echo "=== Stage: $name ==="
  local start; start=$(date +%s)
  "$@" || { echo "[FAIL] $name"; return 1; }
  echo "[OK] $name ($(($(date +%s)-start))s)"
}

# 0.5 单测（按语言替换命令）
run_stage ctest bash -c 'cd build && ctest --output-on-failure' || exit 1
# 0.11 前端门禁（按语言替换命令）
run_stage frontend bash -c 'bash scripts/check_frontend.sh' || exit 1
# 0.14 架构守卫（机制 C）
run_stage arch_guard python3 scripts/aiopslib/arch_guard.py || exit 1
# 0.15 坏味道（机制 C）
run_stage smells python3 scripts/aiopslib/check_code_smells.py || exit 1
# 0.6 断言强度（机制 B）
run_stage assertions python3 scripts/check_test_assertions.py || exit 1
# ci-canary 金丝雀（机制 B，版本合入/tag 前必跑）
if [[ $QUICK -eq 0 ]]; then
  run_stage ci_canary bash -c 'python3 scripts/ci_canary.py' || exit 1
fi

echo "ALL GREEN"
```

门禁纪律：
- 每个 Stage 必须「可证伪」：有执行证据、能抓坏；恒绿 = 没门禁。
- `--quick` 仅允许赶时间跳过慢回归；版本合入/tag 前禁用。
- 无托管 CI 时，用范围声明文件（如 `scripts/ci_policy` 写 `policy=local-only`）声明「有意不承载流水线」，由范围检查 Stage 区分「有意」与「被误删」（无 workflow 且无声明即 FAIL）。

---

## §5 来源与演进
- 抽取自某大型工程仓库（AIBAS 边缘框架）的：十九项工程规则（R1–R19）、测试策略优化设计、抗假绿机制设计、抗架构腐朽设计、本地门禁 `check_all.sh` 范式。
- 本模板为通用化去专属版；原仓库已落地的具体守卫（ABI 接口面、`arch_guard`、坏味道、`ci_canary`）可作为参考实现直接复刻到新仓库。
- **演进闭环（见 R18/R19）**：新共识 / 约定 / 改进须回流为规范变更——提 `propose-rule-change` 提案 → 合并 → 更新 `CHANGELOG.md` + bump 版本；源仓库 `templates/ENGINEERING-PLAYBOOK.md` 为单一真源，经 `scripts/sync_playbook.sh` 同步到私有仓 `engineering-playbook`；采用方 pin 版本、显式升级。采用方本地副本可按需自由调优并 push 自己仓（R19）。
- 参数不僵化：阈值 / ring 映射 / 分支寿命等集中在配置（如 `arch_rules.yaml`）按版本评审微调。
