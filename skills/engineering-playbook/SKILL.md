---
name: engineering-playbook
description: 当开始新产品/项目、新增功能或修复缺陷、准备发布、部署到 SylixOS/Linux 设备、或做 UI 界面工作时使用——在写代码之前与声称完成之前必读（Use when starting a new product/project, adding a feature or fix, preparing a release, deploying to SylixOS or Linux devices, or doing UI work — before writing code or claiming done）。
---

# 工程规范 Playbook

## 概述

无产物不过闸，无证据不算完成。本技能不生成工程；`adopt` 只安装治理文件。

## 启动守卫

先读 `<项目根>/.engineering-playbook.json`。

- **不存在**：不强制；建议执行 `playbook.py adopt`。用户拒绝则按常规方式工作。
- **存在**：检查 `skillVersion`；不一致 → 请求执行 `playbook.py upgrade`。随后按本技能工作。

未经用户明确确认，禁止推送/部署/修改规则文件。

## 选择路径

| 场景 | 第一份产物 | 然后 |
|---|---|---|
| 新产品/项目 | 需求一页纸 + 设计一页纸 + 计划 | 批准 → 一个纵向切片 → TDD |
| 小改动/修复 | `doc/02-需求分析/changes/<id>.md` 变更卡 | TDD → `check_change_card.py` → 评审 |
| 发布/部署 | 重新构建 + 产物标记 | `release_gate.py` → 部署 → 设备验证/回滚 |
| UI 工作 | frontend-design 计划 + 令牌/组件契约 | 实现 → 无障碍/视觉验证 |

## 闸门

1. **新项目**：需求/设计/计划获批后才能写代码；首个里程碑是一个纵向切片。
2. **变更**：代码前先写变更卡；冻结它（`freeze_baseline.py`），评审时检查顺序。`tdd:浅/中/深/免` 必须配持久测试或豁免；临时 harness 不算证据。
3. **评审**：作者自审不算第二签；第二签 = 独立 AI（`ai-independent`）或人。记录已验证项、≥1 个风险、结论。回填变更卡并重跑 `check_change_card.py`；占位符或结论不在 `- 结论:` 行 = 未完成。
4. **发布**：重新构建；`release_gate.py --marker <feature>`；旧构建也含该标记时加 `--absent-marker <旧文本>`。代码改动须传 `--change-card`/`--review-evidence`；过期/占位 = STOP。按批准流程部署；设备验证；记录 md5。
5. **文档**：更新文档，或在变更卡写明"无文档影响"。文档与代码不一致 = 缺陷。
6. **UI**：先运行 `/frontend-design:frontend-design`；首个组件前冻结设计文档；评审时检查先后顺序。框架无关的令牌/组件；保持配色；不做整站应用。

## 命令

- `python3 scripts/playbook.py adopt|upgrade|doctor --dir <已有工程>`
- `python3 scripts/check_change_card.py <变更卡> --json`
- `python3 scripts/check_review_evidence.py <评审证据> --json --require-second`
- `python3 scripts/release_gate.py <产物> --marker <文本> [--absent-marker <旧文本>] [--md5 <哈希>] [--change-card <变更卡>] [--review-evidence <证据文件>] --json`
- `python3 scripts/freeze_baseline.py --baseline <json> <文件...>`
- `python3 scripts/check_baseline_order.py --baseline <json> --source <目录> --json`

## 危险信号（常见借口 vs 事实）

| 借口 | 事实 |
|---|---|
| "今天先出个 demo，正式流程以后补" | 设计/计划先行；demo 代码也是代码。 |
| "5 行改动不成比例" | 一页纸也要写；持久测试或豁免仍必需。 |
| "写一行文档是噪音" | 记录文档影响；"无影响"有效，沉默无效。 |
| "我已经自审了" | 作者自审不是第二签。 |
| "先写代码再补卡" | 卡必须在首次源码编辑之前；补写的卡不算闸门。 |
| "评审完就结束了" | 回填变更卡并重跑检查器；占位符不算完成。 |
| "标记能搜到就行" | 旧构建也含该标记时，加 `--absent-marker`。 |
| "旧构建也能跑" | 跑发布门；过期产物 = 停止。 |

## 参考文件

- **规则权威（通用版）**：`references/rules/ENGINEERING-PLAYBOOK.md`——二十四项工程规则 + 四大机制 + 门禁范式
- **规则详版（分卷）**：`references/rules/工程开发规范-总览.md`（规则索引与版本历史）+ 四卷
  `references/rules/工程开发规范-卷*-*.md`——含"为什么"与完整判据（V2.10：卷一基础纪律 1-7、
  卷二代码与架构 8-9、卷三工程流程 10-19、卷四安全与质量 20-24）
- 模板：`references/templates/change-card.md`、`references/templates/review-evidence.md`
- 检查清单：`references/checklists/review.md`、`references/checklists/release.md`
- 语言画像：`references/profiles/cpp.md`、`web.md`、`sylixos.md`、`linux.md`
