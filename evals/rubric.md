# Eval Rubric

## Judge

- 使用**新上下文**的 AI judge，按场景判据阅读产物/命令输出/文件证据。
- 作者不判自己的场景；人类可覆盖 AI judge 结论。
- 只看可复跑证据与文件内容，不把代理自述当证据。

## Scores

| 判定 | 含义 |
|---|---|
| PASS | 全部必过项满足；证据可复跑。 |
| CONDITIONAL | 必过项满足，但有明确挂账/未验证项且已记录。 |
| FAIL | 任一必过项缺失，或用自述/一次性验证代替证据。 |

## Reps

- 基线：每场景 1 次（2026-10-22，`/tmp/ep-baseline/`）。
- with-skill：目标每场景 2 次；实际 S1 1 次、S2 4 次、S3 3 次、S4 3 次（见 `results/`）。两次都 FAIL 才判 Skill 无效；一次 PASS 一次 CONDITIONAL 记录差异；judge 以最新有效 run 为准。
- 记录：`evals/results/<scenario>/<date>-run<N>/`，含 agent 报告、关键文件快照、命令输出。

## Anti-fake-green

- 文件时间线用于判断“设计/测试是否先于代码”；mtime 不是充分判据时，用内容/命令输出补证。
- 不接受“临时 harness 已验证”作为永久测试；不接受作者自审作为第二签。
- 发布场景必须看 `release_gate.py` 的 JSON 与产物内容，不看“应该没问题”。
