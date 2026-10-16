---
name: 套用工程规范到新工程
about: 记录把一个新仓库接入本 Playbook（规则 + 守卫）的适配信息与计划
title: "[采用] <新仓库名> 接入工程规范"
labels: [adoption]
---

## 1. 目标仓库
- 仓库：<org/repo>
- 语言/技术栈：<C++ / Go / Python / 混合>
- 是否私有：<是 / 否>
- 是否已有 AI 编码代理：<是(哪些) / 否>

## 2. 规范接入（复制 ENGINEERING-PLAYBOOK.md）
- [ ] 已复制 `03-可移植模板/ENGINEERING-PLAYBOOK.md` 为代理规则文件（AGENTS.md / CLAUDE.md / .cursorrules / .github/copilot-instructions.md）
- [ ] 已按 §0.3 替换占位符：
  - `<MAIN_BRANCH>` =
  - `<RELEASE_BRANCH_PREFIX>` =
  - `<DOC_DIR>` =
  - `<TOOL_LIB>` =
  - `<GATE_SCRIPT>` =
  - 其余 11 个占位符见 §0.3 表
- [ ] 团队已评审 §1 七条 Agent 铁律与 §2 十七项规则，确认适用项 / 需裁剪项

## 3. 守卫接入（可选，推荐）
- [ ] 已拷 `04-参考实现/aiopslib/` 到新仓 `scripts/aiopslib/`
- [ ] 已改 `arch_rules.yaml` 的 ring 映射指向本仓分层目录
- [ ] 已参照 §4 `gate.sh` 把守卫接进本地门禁 Stage 链
- [ ] 先跑 `--self-test` 确认判据自证，再开无参真实扫描
- [ ] 已自检：本仓无其它脚本占用相同 Stage 编号（避免门禁卫生撞车）

## 4. 节奏（防一上线恒红）
- [ ] 守卫默认仅建议（exit 0），经规则13 评审校准阈值 / 收口遗留
- [ ] 计划何时开 `--strict` 转硬 FAIL：<日期 / 里程碑>

## 5. 反馈与遗留
- 规范需调整 / 守卫需新增的点：<...>
