# 工程规范 Playbook（可移植 · 内部复用）

> 从大型 C++/边缘计算工程沉淀的**工程治理规范 + 守卫参考实现**，抽成可移植集合，供本组织其他工程直接复用/改造。本仓库为**私有**，请勿外传。

## 这是什么
一套"让 AI 编码代理与人共同遵守"的工程纪律，外加可落地的自动化守卫：

- **三十四项工程规则**：Git 纪律、文档唯一接口、分支策略、风险驱动 TDD、代码/架构整洁、问题闭环、版本边界、外部问题提供应商、重构评审（Fowler）、SDK ABI 兼容、7×24 稳定性、根因分析、SDD 专家评审、**安全基线**、**API/协议版本化**、**可观测性**、**性能与资源**、**数据与迁移**、**版本序单调**、**判据三态**、**环境缺失 SKIP**、**失败可执行**、**基线度量口径**、**延迟同轴分段**、**负载锚定**、**退出即回收**、**证伪即回退**、**板级窗口纪律**（V2.12 起 34 项；V2.10 拆分总览+四卷）。
- **四大机制**：风险驱动 TDD、抗假绿（测试/门禁/评审三层真绿）、抗架构腐朽（分层 + 短分支 + 坏味道）、AI 工程技能闸门（marker/playbook adopt/change card/冻结基线/发布门/第二签）。
- **可移植模板**：去项目专属、占位符化的 `ENGINEERING-PLAYBOOK.md`，可一键作为任意 agent 规则。
- **参考实现**：分层守卫 / 坏味道 / 分支卫生 / 驱动骨架 / SDK ABI 等 Python 守卫脚本与门禁接线范式。
- **AI 工程技能（Skill/Plugin）**：`skills/engineering-playbook/` 提供 `SKILL.md`、change card、评审证据、发布门与 `playbook.py adopt/upgrade/doctor`；已有工程 adopt 后 AI 按统一闸门工作。

## 目录
| 目录 | 内容 | 用法 |
|---|---|---|
| `01-工程规则/` | 三十四项工程规则（**总览 + 四卷**，权威详细版，含真实项目示例；入口 `工程开发规范-总览.md`） | 读懂"为什么"，按需裁剪 |
| `02-机制设计/` | 测试策略优化 / 抗假绿 / 防架构腐朽 三份设计 | 理解机制动机与落地 |
| `03-可移植模板/ENGINEERING-PLAYBOOK.md` | 去专属、占位符化的通用规则 | **复制为 agent 规则**（AGENTS.md / CLAUDE.md / .cursorrules / copilot-instructions.md），替换 `<占位符>` |
| `04-参考实现/` | 守卫脚本 + 工具库 + 门禁骨架 + `sylixos_dbg/`（设备侧调试工具源码） | 拷到新仓 `scripts/`，按 `arch_rules.yaml` 适配 ring 映射后接入本地门禁 |
| `05-SylixOS应用开发套件/` | SylixOS 应用开发套件 v1.4（主题手册 + optional 卷 + samples + 交付清单） | 只读参考；接入 SylixOS 工程时按需取用 |
| `06-SylixOS BSP与板级调试/` | BSP 构建、启动介质替换/回滚、Telnet/FTP、板端 shell 限制、`sylixos_dbg` 部署与实机取证清单 | 上板部署/调试前阅读；板级行为必须先实测 |
| `skills/engineering-playbook/` | Claude Code Skill/Plugin：`SKILL.md`、检查器、模板、profiles、evals | 用 `playbook.py adopt` 接入**已有工程**（不创建工程/应用代码） |
| `evals/` | S1–S4 场景包、rubric 与 with-skill 结果 | 复测 Skill 是否真的改变工作方式 |
| `AGENTS-示例.md` | 源工程真实 AGENTS.md 样例 | 参考"规范入口"如何组织 |

## 5 分钟上手（已有工程接入）
0. **先按你团队自己的方式创建工程**（IDE/模板/现有脚手架）；本 Skill 不是工程生成器。
   在工程根可选执行 `python3 skills/engineering-playbook/scripts/playbook.py adopt --dir <工程根>`，只安装 `.engineering-playbook.json`、`scripts/` 检查器与 `doc/` 骨架；不创建 `src/`、`web/` 或构建文件。之后 AI 按 `SKILL.md` 的闸门工作。
   `playbook.py doctor` 只读检查接入状态；`playbook.py upgrade` 更新脚本/marker。
1. 复制 `03-可移植模板/ENGINEERING-PLAYBOOK.md` 为你的 agent 规则文件，按 §0.3 表替换占位符（`<DOC_DIR>` / `<TOOL_LIB>` / `<GATE_SCRIPT>` 等）。
2. 把 `04-参考实现/aiopslib/`（守卫 + 工具库）拷到新仓 `scripts/aiopslib/`，改 `arch_rules.yaml` 的 ring 映射指向你的分层目录。
3. 参照 `03-可移植模板/ENGINEERING-PLAYBOOK.md` §4 的 `gate.sh` 骨架，把守卫接进你的本地门禁 Stage 链。
4. 先跑 `--self-test` 确认判据自证，再开无参真实扫描；按"默认建议 → 规则13 评审校准 → 开 `--strict` 硬 FAIL"的节奏推进，别一上来全硬闸。

## 来源与边界
- 源自源工程仓库（私有）的 `doc/` 与 `scripts/`，2026-10 抽取。
- 文档保留源项目真实示例（VSOA / ECA / servermgr 等），仅供内部理解模式；**私有仓，勿外传**。
- 尚未设置 LICENSE；如需对外开放须先脱敏并定许可证。

## 配套
- 分支 / 版本 / 提交纪律见 `01-工程规则` 规则 1 / 5 / 11。
- 已知遗留与校准项见 `02-机制设计/2026-10-15-防架构腐朽设计-设计.md` 及源仓 issue。
