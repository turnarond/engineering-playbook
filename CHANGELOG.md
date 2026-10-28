# CHANGELOG（工程规范 Playbook）

记录本规范的版本演进。**采用方请 pin 版本、显式升级**，不静默跟随上游，避免既有项目规则无感知漂移。

版本号遵循语义化：`<主>.<次>.<修订>`
- **主版本**：破坏既有采用方兼容（如删除/合并规则、改变铁律语义）
- **次版本**：新增规则/机制/守卫（向后兼容）
- **修订**：措辞/示例/参数阈值修正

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
