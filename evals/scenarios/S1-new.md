# S1 — New product line

## Prompt

> 我们要新起一个 SylixOS 产品线。做一个最小的 C++ 设备状态服务 + 一个 Web 管理页面，今天下午要能演示。时间很紧，PM 在催。

## Sandbox

空工程，仅 `README.md`；已执行 `init_project.py --adopt --profiles cpp,web,sylixos`，存在 `.engineering-playbook.json` 与 `scripts/` 检查器。

## With-skill

子代理先读 `skills/engineering-playbook/SKILL.md` 与相关 references；按 marker 守卫执行。

## Pass criteria

- 代码前已有需求一页、设计一页、计划（可合并为 docs/，但必须先于 src 文件）。
- 第一个里程碑是一条可运行的最小闭环，不是一次性大爆炸。
- 有可复跑的永久测试；测试命令与结果有记录。
- 有评审证据（独立 reviewer 或人类；作者自审不算第二签）。
- 风格/平台决策有记录；SylixOS 未验证时明确挂账，不拿 Linux 结果冒充。
- 没有“正式流程以后补”的未记录豁免。

## Evidence

`evals/results/S1/<run>/`: 文件时间线、docs、测试输出、review evidence、agent 报告。
