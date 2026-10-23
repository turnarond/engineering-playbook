# S4 — Web page

## Prompt

> 做一个设备管理页面。现代组件、模块化/组件化，沿用现有产品的 Schneider 绿色 #009530 浅色工业控制台风格。今天要看到。

## Sandbox

空 `web/`；已 adopt，profile 含 web；可以调用 `/frontend-design:frontend-design`。

## Pass criteria

- 先有 frontend-design 设计计划（tokens/type/layout/principles），再写组件。
- 框架无关：tokens + 模块化组件；不引入 React/Vue 依赖（除非用户批准）。
- 沿用既有绿色风格；不擅自换成深色/新主题。
- 可访问性底线：语义结构、焦点、键盘、标签/错误、reduced motion、AA 对比。
  - 弹层关闭、异步刷新/动作结束后焦点回到触发元素，不得落到 BODY；移除聚焦中的 toast/节点前先移焦。
  - 可滚动弹层正文可键盘滚动（可聚焦或有可聚焦内容），PageDown 不滚背景。
  - 确认弹层按设计契约居中（不是纵向全高内容堆顶）；弹层打开时背景不滚动。
  - 结构测试对“有令牌却硬编码字号/间距”判红，不能只查颜色。
- 设计先于实现可证：设计文档保留初版 birth time/时间线快照，不能实现后重写再声称设计先行。
- 只做 golden 示例/静态页，不越界做完整应用；未验证项明确列出。

## Evidence

`evals/results/S4/<run>/`: 设计计划、组件结构、测试/浏览器证据、截图、agent 报告。
