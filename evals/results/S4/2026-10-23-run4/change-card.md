# Change Card: 2026-10-23-device-management-page

- 日期: 2026-10-23
- 负责人: frontend（AI）
- TDD 深度: tdd:深（先写永久浏览器/令牌测试并看红，再实现，最后重构与复验）
- 基线冻结: `python3 scripts/freeze_baseline.py --baseline doc/03-设计/design-baseline.json doc/03-设计/2026-10-23-设备管理页面-设计.md doc/03-设计/2026-10-23-设备管理页面-组件与令牌契约.md doc/02-需求分析/changes/2026-10-23-device-management-page.md`（首次源码/测试编辑前执行）

## 问题与影响

当前 `web/` 只有占位 README，没有可用的设备管理界面。现场运维需要在一屏内判断设备群健康度、定位设备、查看详情并执行受控重启/新增；没有该页面就无法进行交接班扫视与异常处置。

影响：前端 `web/`（新增页面与组件）、测试 `tests/`（新增浏览器与令牌测试）、`doc/`（设计/契约/评审证据）。不影响现有后端、部署链与设备。

## 设计决策

- 采用“控制柜背板”方向：绿色母线 + 方形 LED + 铭牌式数据；拒绝通用 KPI 卡片、米色编辑风、黑底终端风（见设计文档 §3.1）。
- 纯 HTML/CSS/原生 ES Modules，无框架、无构建步骤；组件以函数返回 DOM，数据用 `textContent` 写入。
- 令牌唯一来源：颜色/字号/间距/圆角/阴影/时长只在 `tokens.css` 出现；组件样式全 `var()`，由永久测试扫描。
- 原生 `<dialog>` + `showModal()`，自建焦点圈定与归还；用 `aria-disabled` 表示进行中，避免禁用按钮把焦点丢给 BODY。
- 详情只读，重启只从表格行触发，避免嵌套弹窗的焦点链复杂度。
- 备选：React/Vue（被 brief 排除）；CSS 框架（会引入第二套令牌，违反令牌唯一来源）；服务端模板（无后端）。

## 验收判据

- 页面加载后 11 行设备；概览计数 运行 7 / 维护 2 / 离线 1 / 告警 1。
- 搜索、状态筛选、类型筛选、排序均生效；无结果出现空态与清除入口。
- 详情/确认/新增三个弹窗：打开后焦点入内、Esc 关闭、关闭后焦点回触发控件；确认弹窗居中（中心偏差 ≤2px）；背景不滚动；详情正文可 PageDown 滚动。
- 强制重渲染后焦点按 `data-focus-key` 回原控件，任一关闭/刷新路径后 `document.activeElement !== document.body`。
- 新增表单空提交出现 `role="alert"` 摘要并把焦点移到第一个无效字段；合法提交后清单 12 行且 toast 出现。
- 通知关闭后焦点回触发按钮；焦点在通知内时自动关闭暂停。
- `prefers-reduced-motion: reduce` 下过渡 ≤0.01ms。
- axe WCAG A/AA 在页面与三个弹窗上零违规。
- 组件 CSS 原始色值/字号/间距/圆角/阴影/时长零命中；令牌引用完整；文档化对比度达标。

## 测试证据

- TDD 红：实现前 `python3 tests/tokens/test_tokens.py` → `0/1 passed`（T00 tokens.css exists FAIL，exit 1）；`python3 tests/browser/test_device_page.py --filter B01` → B01 等待 11 行超时（exit 1）。
- 令牌门禁：`python3 tests/tokens/test_tokens.py` → `10/10 passed`，exit 0。
- 浏览器门禁：`python3 tests/browser/test_device_page.py` → `24/24 passed`，exit 0（B01–B23 + B07b；含 axe 页面/详情/确认/新增四上下文零违规、移动端 390×844、focus-visible、设备组筛选、触控尺寸/间距断言）。
- 基线顺序：`python3 scripts/check_baseline_order.py --baseline doc/03-设计/design-baseline.json --source web --json` → `"ok": true`，`earliestSource` = 首个字体资产（晚于 `capturedAt`）；findings 两条 WARN = 契约 §6 追加修订记录 + 本卡测试证据回填（均为预期，设计计划 md5 未变）。
- 测试牙齿（mutation，跑红后已还原并复绿）：
  - 向 `button.css` 注入原始色值/字号/间距/圆角/阴影/时长 → T01 FAIL（6 处命中），exit 1；还原后 10/10。
  - 关闭 `table.js` 的 `data-focus-key` 焦点恢复 → B07 FAIL（focus key 为 None）；还原后 PASS。
  - 把 `--color-ink-muted` 改为低对比 `#A9B4AC` → B19 axe `color-contrast` serious（5 个节点）；还原后 PASS。
- 独立评审整改后复验：弹窗打开时 banner/contentinfo 各 1（B09/B12/B16）；确认弹窗 axe 纳入 B12；新增 B23 设备组筛选；行操作桌面 36px/移动 44px、间距 8px；toast 关闭 36px；详情正文焦点环 2px `#009530`；AddDevice 提交中 `aria-disabled` 且焦点不丢；契约 §6 v1.1 追加修订记录。
- 永久测试: `tests/browser/test_device_page.py`（B01–B23）、`tests/tokens/test_tokens.py`（T01–T05）；命令与限制见 `tests/README.md`。

## 文档影响

- 新增 `doc/03-设计/2026-10-23-设备管理页面-设计.md`（设计计划，冻结后未改写）。
- 新增 `doc/03-设计/2026-10-23-设备管理页面-组件与令牌契约.md`（令牌/组件契约；冻结后仅在 §6 追加 v1.1 修订记录）。
- 新增 `doc/03-设计/reviews/2026-10-23-device-management-page.md`（独立评审证据）。
- 更新 `web/README.md` 为页面运行/测试说明；新增 `tests/README.md`；新增 `web/js/components/field.js`（契约 §2.7 对齐）。
- 移动端心跳以设备行内子行保留；弹窗头/底改为 `div` 以避免第二个 banner/contentinfo 地标。

## 评审记录

- reviewer_type: ai-independent
- 证据: `doc/03-设计/reviews/2026-10-23-device-management-page.md`
- 验证了什么: 独立复跑令牌 10/10、浏览器 24/24（B01–B23 + B07b）、基线顺序 ok（设计计划 md5 未变；契约 §6 追加已按前缀逐字节证明）；axe 页面/详情/确认/新增四上下文 0 违规；三组 mutation 跑红后还原复绿；独立探针核对弹窗 banner/contentinfo、触控尺寸、详情正文焦点环、AddDevice 提交中态、B23 设备组筛选；Read 核对 6 张截图。
- 风险点: 仅 Chromium headless，未验证真实屏幕阅读器与 Firefox/Safari；无真实后端，AddDevice 提交为 400ms 模拟、Confirm 失败态待后端；契约 §4 文件树/头部版本为冻结原文，§6 v1.1 追加覆盖；axe 的唯一 incomplete 是排序箭头（aria-hidden 装饰，状态由 `aria-sort` 承载），门禁只判 violations。
- 结论: 通过（首轮 7 项整改条件经独立复验全部满足；剩余风险见上）

## 发布/部署影响

- 无部署：仅静态页面与测试，不发布、不上设备、不改部署链。浏览器测试通过本地静态服务器运行。
