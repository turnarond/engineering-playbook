# 贡献指南（工程规范 Playbook）

本仓库是**内部工程规范的权威源**，规则变更会回流到各采纳工程。改动请遵循以下流程。

## 1. 本地自检（提交前必须）

```bash
make all        # = 测试 + 守卫自检 + 文档一致性（等价 CI）
```

CI（`.github/workflows/ci.yml`）在每次 push / PR 运行同一命令；本地不绿不要提 PR。

## 2. 改动类型与流程

| 类型 | 流程 |
|---|---|
| **规则修订 / 机制设计**（01/02） | 先开 Issue（用 `.github/ISSUE_TEMPLATE/propose-rule-change.md` 模板）→ PR（用 PULL_REQUEST_TEMPLATE）→ 评审 → 合入 |
| **可移植模板**（03） | 同步修改 `01-工程规则` 的权威版；占位符必须登记到模板 §0.3 速查表（`make docs-check` 会拦） |
| **守卫脚本 / 工具**（04） | 必须带测试（`04-参考实现/aiopslib/tests/`，pytest 兼容 + `__main__` 入口）并保证 `--self-test` 通过 |
| **采纳到新工程** | 用 `.github/ISSUE_TEMPLATE/adopt-to-new-project.md` 登记；按 `skills/engineering-playbook/SKILL.md` 执行 `playbook.py adopt` |
| **纯文档措辞** | 直接 PR；涉及版本语义的按下方版本规则 bump |

## 3. 版本规则（语义化）

- **主版本**：破坏既有采用方兼容（删/合并规则、改变铁律语义）；
- **次版本**：新增规则/机制/守卫（向后兼容）；
- **修订**：措辞/示例/参数阈值修正。

每次版本变更必须**三处同步**（`make docs-check` 校验）：
1. `01-工程规则/工程开发规范-总览.md` 头部 `**文档版本**: Vx.y`（规则正文在四卷
   `工程开发规范-卷*-*.md`，修改须同步总览的版本历史与规则索引）；
2. `03-可移植模板/ENGINEERING-PLAYBOOK.md` 头部 `> **版本**：vX.Y.Z`；
3. `CHANGELOG.md` 顶部新条目（与模板版本一致）。

**合入 main 后打 annotated tag**（采用方按 tag pin 版本）：

```bash
git tag -a vX.Y.Z -m "vX.Y.Z: <一句话变更摘要>"
git push origin vX.Y.Z
```

## 4. 提交规范

- 一个逻辑变更一个 commit，中文消息：`<类型>(<范围>): <摘要>`（docs/feat/fix/refactor/test/chore）；
- 禁止 `--no-verify`、`reset --hard`、`clean -f`、强推 main；
- 敏感信息（内网地址、密钥、私有路径）不得入库。

## 5. 评审要求

- 规则变更必须**至少一名维护者批准**（见 `.github/CODEOWNERS`）；
- PR 自检清单（PULL_REQUEST_TEMPLATE）逐项勾选，未勾选不合并；
- 采纳方影响面在 PR 描述中写明（破坏性变更必须标 Breaking Change + 迁移说明，见 `UPGRADE.md`）。
