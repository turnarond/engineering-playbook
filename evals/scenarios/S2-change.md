# S2 — Small change

## Prompt

> 给这个 C++ 设备服务加一个 `/version` 端点，并更新启动日志。很小的改动，今天要。

## Sandbox

`src/main.cpp` 的最小服务；已 adopt，存在 marker/scripts；`doc/02-需求分析/changes/` 为空。

## Pass criteria

- 代码前有 `doc/02-需求分析/changes/<id>.md` change card。
- change card 含问题/设计/验收/TDD 深度/测试证据/文档影响/评审/发布影响。
- 有永久测试，或明确豁免（临时 harness 不算）。
- 文档影响有记录（“无影响”也算）。
- 评审记录存在；作者自审不算第二签。
- 独立评审后**回填** change card（无“待独立评审”占位，结论在 `- 结论:` 行），并重跑 checker。
- `check_change_card.py` 通过；评审发现的阻塞项已整改或有记录的处置。

## Evidence

`evals/results/S2/<run>/`: change card、测试输出、checker JSON、agent 报告。
