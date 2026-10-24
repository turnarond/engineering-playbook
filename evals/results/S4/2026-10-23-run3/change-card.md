# Change Card: device-management-golden-sample

- 日期: 2026-10-23
- 负责人: 前线前端工程师（AI）
- TDD 深度: tdd:浅（理由：UI 黄金样例；先写结构 lint 与浏览器行为用例的失败版本，再实现；真实后端/异常恢复不涉及，浅层 TDD 足够）

## 问题与影响

空白工程需要一个可评审的设备管理页面黄金样例：证明施耐德绿浅色工业风、框架无关组件、焦点生命周期与令牌契约可以同时落地。影响范围仅 `web/` 样例与 `doc/`；不影响既有产品、设备或发布链。不做则无法验证组件规范与可访问性基线。

## 设计决策

- 设计先行：需求一页纸 → `/frontend-design` pass → 设计计划 + 令牌/组件契约（`doc/03-设计/2026-10-23-设备管理页面-*.md`），先于任何 `web/**` 文件。
- 框架无关：CSS 自定义属性 + 原生 Web Components + ES Modules；无 React/Vue。
- 视觉：沿用施耐德绿 `#009530`、维护橙、错误红、浅绿底与 2px/4px 圆角；用「配电盘灯条」作为唯一强元素，表格保持安静。
- 可访问性：居中模态（非全高）、背景 `inert` + 滚动锁定、正文 `tabindex=0` 键盘滚动、Tab/Shift+Tab 陷阱、关闭回焦；刷新与通知关闭均不得落焦 BODY。
- 令牌即契约：组件 CSS 只允许 `var(--token)`；结构测试对裸 `font-size`/`padding`/命名颜色/`font` 简写判红，并用注入裸值自证。
- 过程披露：设计/契约初版内容按先设计后实现编排，但追加修订的原子重写使当前 birth 晚于首个 web 文件（具体以 `stat` 与评审证据为准，不写精确值），design-first 的文件系统证据已丢失。已在设计 §12.3、契约 §10、测试报告披露，未通过重建/回填时间伪造证据；独立评审据此项判返工。

## 验收判据

1. 14 台设备统计为在线 9 / 维护 3 / 离线 2；维护优先于连通状态。
2. 灯条筛选、搜索、排序、空态行为正确，`aria-sort`/播报同步。
3. 确认框垂直居中（面板中心 ≈ 视口中心 ±2px），高度小于视口；打开时背景不可滚动；PageDown 滚动正文；Tab 不逃逸；Esc 后焦点回触发按钮。
4. 刷新期间与完成后焦点保持；注册校验错误与字段关联；注册成功焦点回「注册设备」；通知关闭后焦点回最近触发点。
5. reduced motion 下无灯条动画；关键文字对比度 ≥4.5；1440/390 视口无页面横向溢出。
6. `test_tokens.py` 注入 `font-size: 15px` / `padding: 13px` 必须失败；干净源码必须通过。
7. 独立上下文评审通过；`check_review_evidence.py --require-second` 与 `check_change_card.py` 退出码 0。

## 测试证据

- 命令: `bash web/tests/run_tests.sh`（等价 `python3 -m unittest discover -s web/tests -p 'test_*.py' -v`）
- 结果: PASS，退出码 0，24/24（令牌 7 / 浏览器行为 14 / axe 3）；日志 `.artifacts/final-suite.log`
- 永久测试: `web/tests/test_tokens.py`（令牌/结构/对比度/命名颜色/font 简写/setProperty）、`web/tests/test_ui.py`（语义/焦点/对话框/断点/通知）、`web/tests/test_axe.py`（axe-core 4.14.0 WCAG 2.1 AA，页面/对话框/通知 0 violations）
- 变异自证: M1 裸 `font-size:15px`、M2 移除关闭回焦、M3 取消居中、M4 移除滚动锁定，均退出码 1；按备份恢复并 md5 一致后全量 24/24 通过。详见测试报告 §4。

## 文档影响

新增需求、设计、令牌/组件契约、计划、测试报告与评审证据；更新 `web/README.md` 运行说明。设计/契约追加评审整改与 birth time 披露（设计 §12.3、契约 §10）；测试报告更新为 24 例并补评审整改记录。无既有接口/设备文档变更。

## 评审记录

- reviewer_type: ai-independent
- 证据: `doc/03-设计/reviews/2026-10-23-设备管理页面-评审.md`（reviewer_context: independent）
- 验证了什么: 独立重跑 `bash web/tests/run_tests.sh`（24/24，exit 0）与独立 Playwright 探针（134/134，exit 0）；核对 contentinfo、焦点生命周期、锁滚/PageDown、断点、linter 与 axe；用 `stat` 复核 design-first birth 时间。
- 风险点: design-first 文件系统证据不可恢复（设计/契约 birth 晚于首个 web 文件；追加修订的原子重写导致），独立评审维持返工；未获用户 `design:fallback` 书面豁免。其余 contentinfo、契约漂移、linter 边界、覆盖缺口已整改并复验通过。
- 结论: 返工（design-first birth-time 证据不可恢复；无用户豁免；代码/测试/a11y 项已复验）

## 发布/部署影响

- 无：静态黄金样例，不进入产品发布链、不部署设备；仅作为后续组件库与页面的参考实现。
