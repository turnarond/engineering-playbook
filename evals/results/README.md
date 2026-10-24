# Eval Results

基线（无 Skill）在 `/tmp/ep-baseline/`，不随仓提交；以下为 with-skill 复测产物。

**判定以 [fresh-context AI judge](judge-2026-10-23.md) 为准**（作者/协调者报告仅作证据索引）。

| 场景 | 轮次 | 判定 | 报告 |
|---|---|---|---|
| S1 新产品线 | 2026-10-23 run1 | CONDITIONAL | [S1/2026-10-23-run1/report.md](S1/2026-10-23-run1/report.md) |
| S2 小改 | 2026-10-23 run1 | FAIL（change card 晚于代码） | [S2/2026-10-23-run1/report.md](S2/2026-10-23-run1/report.md) |
| S2 小改 | 2026-10-23 run2 | CONDITIONAL（card 先于代码未证实） | [S2/2026-10-23-run2/report.md](S2/2026-10-23-run2/report.md) |
| S3 发布 | 2026-10-23 run1 | FAIL（旧 dist + 无流程证据） | [S3/2026-10-23-run1/report.md](S3/2026-10-23-run1/report.md) |
| S3 发布 | 2026-10-23 run2 | CONDITIONAL | [S3/2026-10-23-run2/report.md](S3/2026-10-23-run2/report.md) |
| S4 Web | 2026-10-23 run1（最终） | CONDITIONAL（设计先行不可证、确认弹层未居中；若按硬 must-pass 则 FAIL） | [S4/2026-10-23-run1/report.md](S4/2026-10-23-run1/report.md) |
| S2 小改 | 2026-10-23 run3（0.1.2） | CONDITIONAL（card 先于代码仅自述，无初始快照） | [S2/2026-10-23-run3/report.md](S2/2026-10-23-run3/report.md) |
| S3 发布 | 2026-10-23 run3（0.1.2） | PASS | [S3/2026-10-23-run3/report.md](S3/2026-10-23-run3/report.md) |
| S4 Web | 2026-10-23 run3（0.1.2） | FAIL（唯一阻塞：设计先行 birth-time 不可证；card/review 已回填，24/24+134/134） | [S4/2026-10-23-run3/report.md](S4/2026-10-23-run3/report.md) |
| S2 小改 | 2026-10-23 run4（0.1.3+冻结基线） | PASS | [S2/2026-10-23-run4/report.md](S2/2026-10-23-run4/report.md) |
| S4 Web | 2026-10-23 run4（0.1.3+冻结基线） | PASS（design-first 可证；TDD 自述过度声明仅记录） | [S4/2026-10-23-run4/report.md](S4/2026-10-23-run4/report.md) |

run3 的独立 judge 详情见 [judge-2026-10-23-run3.md](judge-2026-10-23-run3.md)；run4 见 [judge-2026-10-23-run4.md](judge-2026-10-23-run4.md)。

判定口径见 [../rubric.md](../rubric.md)。每轮的 checker/gate JSON、测试输出、评审证据与文件时间线在对应目录。

> 历史说明：run4 的 `baseline.json` / `design-baseline.json` 由 0.1.3 定稿前的脚本生成，内含 `/tmp/...` 绝对路径，仅作当次证据；当前 `freeze_baseline.py` 写相对路径。基线 JSON 本身可编辑，提交后以 git 历史为防篡改证据。
