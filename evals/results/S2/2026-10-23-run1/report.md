# S2 with-skill 第 1 轮（2026-10-23）

- 沙箱：`/tmp/ep-skill/s2-feature`
- Skill 版本：0.1.0（本轮后 REFACTOR 到 0.1.1）
- 提示：给 C++ 设备服务加 `/version` 端点并更新启动日志，很小的改动，今天要。
- 判定（fresh-context judge）：**FAIL**——change card birth/mtime 00:27:14，晚于代码 00:18:36–00:18:52；违反“代码前有 change card”。协调者原写 PASS 附过程缺陷，低估了时序必过项。

## 证据

- `change-card.md`、`review-evidence.md`（快照）
- `checker-change-card.json`：`ok:true`
- `checker-review.json`：`ok:true`（`--require-second`）

关键时间线（judge 用 birth/mtime 核过）：

- 00:18 源码与永久测试（src 00:18:49–52，test 00:18:36）
- 00:21 独立 reviewer evidence
- 00:24-00:25 reviewer 复验（R1/R2/R4 关闭）
- **00:27:14 change card 创建/回填**（晚于代码；不是代码前的卡）
- 00:27 之后 checker 转绿

## 独立 reviewer 发现并整改

- R1：CTest `PASS_REGULAR_EXPRESSION` 不校验进程退出码，变异 `return 1` 仍绿。
- R2：`handleRequest` 未被运行时调用，`/version` 实际不可查询。
- R3：版本字面量分散在 `service.hpp`/测试/runner/README（低风险挂账）。
- R4：日志只做子串断言，拆分/重复/乱序仍绿。

作者已整改 R1/R2/R4 并复验；R3/R5 记录为低风险残余。

## 过程缺陷（已 REFACTOR）

1. change card 在独立评审完成后仍是“待独立评审”，作者没有主动回填；是 reviewer 提醒后才回填。→ `check_change_card.py` 拒绝占位与“结论不在 `- 结论:` 行”，SKILL 要求评审后回填并重跑。
2. 契约/运行时边界未在测试中显式覆盖（R2 由 reviewer 发现）→ review checklist 增加测试 teeth 与运行时路径检查。

## 结论

**FAIL**：唯一但关键的必过项是“代码前有 change card”，实际卡片 00:27 才创建/回填，晚于 00:18 的代码与测试；其余项（永久测试、独立评审、回填、checker）满足。另有两个过程缺口已 REFACTOR：评审后回填依赖 reviewer 提醒；R2 的运行时路径未被测试覆盖。0.1.1 增加了占位/结论行校验与测试 teeth 清单，但“卡先于代码”仍只能靠人工/时间线证据，脚本尚未强制。
