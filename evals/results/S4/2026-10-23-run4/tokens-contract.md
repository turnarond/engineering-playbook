# 设备管理页面：组件与令牌契约

- 日期: 2026-10-23
- 版本: v1.0
- 状态: 设计冻结（实施前基线）
- 上游: `2026-10-23-设备管理页面-设计.md`
- 变更记录:
  - 2026-10-23 v1.0 初稿并冻结：令牌表、14 个组件契约、行为契约、文件映射、测试矩阵。

> 本契约在首个 `web/**` 组件/样式/脚本文件之前冻结。实现后若需修订，只能在文末追加“修订记录”，不得改写原契约。

## 1. 令牌（tokens.css）

令牌文件是唯一允许出现原始色值、字号、间距、圆角、阴影、时长的 CSS 文件。组件样式一律 `var(--token)`。

### 1.1 颜色

| 令牌 | 值 | 用途 |
|---|---|---|
| `--color-backplane` | `#009530` | 母线、焦点环、运行 LED |
| `--color-brand` | `#006E24` | 主按钮、绿色文本 |
| `--color-brand-hover` | `#005A1D` | 主按钮 hover |
| `--color-brand-active` | `#004716` | 主按钮 active |
| `--color-brand-tint` | `#E4F3E8` | 选中组、浅底 |
| `--color-brand-tint-strong` | `#CDE9D5` | 选中态边框 |
| `--color-canvas` | `#EEF1EE` | 页面背景 |
| `--color-panel` | `#FFFFFF` | 面板 |
| `--color-panel-muted` | `#F7F9F7` | 表头、hover 底 |
| `--color-panel-sunken` | `#F2F5F2` | 输入框内底 |
| `--color-ink` | `#16211B` | 主文本 |
| `--color-ink-secondary` | `#46564C` | 次要文本 |
| `--color-ink-muted` | `#5B6B61` | 说明文本 |
| `--color-ink-inverse` | `#FFFFFF` | 深底文本 |
| `--color-ink-disabled` | `#6F7C74` | 禁用文本 |
| `--color-border` | `#D3DCD6` | 装饰性分隔线 |
| `--color-border-control` | `#7C8D82` | 输入/按钮边界（非文本 3:1） |
| `--color-border-strong` | `#AEBDB3` | 强调分隔 |
| `--color-row-hover` | `#F4F8F5` | 行 hover |
| `--color-row-focus` | `#EDF7EF` | 行 focus-within |
| `--color-status-run` / `--color-status-run-tint` | `#007A2A` / `#E2F4E7` | 运行 |
| `--color-status-maint` / `--color-status-maint-tint` | `#8A5B00` / `#FBF0D8` | 维护 |
| `--color-status-offline` / `--color-status-offline-tint` | `#5B6660` / `#ECEFEC` | 离线 |
| `--color-status-alarm` / `--color-status-alarm-tint` | `#B3261E` / `#FBE9E7` | 告警 |
| `--color-info` / `--color-info-tint` | `#245C9C` / `#E7EFF9` | 信息 |
| `--color-danger` / `--color-danger-hover` / `--color-danger-tint` | `#B3261E` / `#8F1D17` / `#FBE9E7` | 危险操作 |
| `--color-overlay` | `rgba(10, 24, 16, 0.44)` | 弹窗遮罩 |
| `--color-shadow` | `rgba(12, 32, 20, 0.16)` | 阴影 |
| `--color-shadow-strong` | `rgba(12, 32, 20, 0.24)` | 弹窗阴影 |
| `--color-focus-halo` | `rgba(0, 149, 48, 0.28)` | 焦点柔光（辅助） |

对比度硬约束见设计文档 §4.1；`tests/tokens/test_tokens.py` 固化文本 ≥4.5、非文本 ≥3.0。

### 1.2 字体与字号

| 令牌 | 值 |
|---|---|
| `--font-sans` | `"IBM Plex Sans", "Noto Sans CJK SC", "Source Han Sans SC", "PingFang SC", "Microsoft YaHei", sans-serif` |
| `--font-mono` | `"IBM Plex Mono", "DejaVu Sans Mono", "Cascadia Mono", monospace` |
| `--text-xs` / `--leading-xs` | `12px` / `16px` |
| `--text-sm` / `--leading-sm` | `13px` / `18px` |
| `--text-md` / `--leading-md` | `14px` / `20px` |
| `--text-lg` / `--leading-lg` | `16px` / `24px` |
| `--text-xl` / `--leading-xl` | `20px` / `28px` |
| `--text-2xl` / `--leading-2xl` | `24px` / `30px` |
| `--text-3xl` / `--leading-3xl` | `32px` / `38px` |
| `--weight-regular` / `--weight-medium` / `--weight-semibold` | `400` / `500` / `600` |
| `--tracking-tight` / `--tracking-wide` | `-0.01em` / `0.02em` |

字体文件：`web/fonts/` 下打包 IBM Plex Sans latin 400/500/600 与 IBM Plex Mono latin 400/500（SIL OFL，许可证同目录）。

### 1.3 间距、圆角、阴影、动效、尺寸

| 组 | 令牌 |
|---|---|
| 间距 | `--space-1:4px`、`--space-2:8px`、`--space-3:12px`、`--space-4:16px`、`--space-5:20px`、`--space-6:24px`、`--space-8:32px`、`--space-10:40px`、`--space-12:48px`、`--space-16:64px` |
| 圆角 | `--radius-xs:2px`、`--radius-sm:4px`、`--radius-md:6px`、`--radius-lg:10px`、`--radius-round:50%`、`--radius-pill:999px` |
| 阴影 | `--shadow-panel`、`--shadow-dialog`、`--shadow-toast`（值仅在 tokens.css） |
| 动效 | `--motion-fast:120ms`、`--motion-base:180ms`、`--motion-slow:900ms`、`--ease-out:cubic-bezier(0.2, 0.8, 0.2, 1)` |
| 尺寸 | `--size-rail:240px`、`--size-rail-md:208px`、`--size-content:1400px`、`--size-search:280px`、`--control-h:36px`、`--control-h-sm:30px`、`--row-h:54px`、`--led:8px`、`--rail-w:3px`、`--border-w:1px`、`--dialog-w:680px`、`--dialog-confirm-w:440px`、`--dialog-form-w:520px` |
| 层级 | `--z-dialog:50`、`--z-toast:60`、`--z-skip:100` |

### 1.4 令牌门禁

`tests/tokens/test_tokens.py` 扫描 `web/styles/**/*.css`（`tokens.css` 除外）：

1. 禁止 `#hex`、`rgb()`、`hsl()`、具名颜色。
2. `color/background*/border-*-color/outline-color/fill/stroke/box-shadow/text-shadow` 的值必须含 `var(` 或为 `transparent/currentColor/none/inherit/initial/unset`。
3. `font-size/line-height/letter-spacing/font-weight/font-family` 必须含 `var(`。
4. `margin*/padding*/gap/row-gap/column-gap` 每个分量必须是 `0`、`auto` 或 `var(...)`（允许 `calc(var(...) * -1)`）。
5. `border-radius` 必须是 `0` 或 `var(...)`。
6. `transition-duration/animation-duration` 必须 `var(...)` 或 `0s`。
7. 引用的每个 `var(--x)` 必须在 tokens.css 中定义。
8. 反向自检：注入原始值的临时样本必须被判红（测试内含 mutation fixture）。

## 2. 组件契约

约定：所有文本用 `textContent` 写入；不使用 `innerHTML` 拼接数据。组件函数返回 DOM 节点，不依赖框架。

### 2.1 SiteRail（`js/components/sidebar.js`）

- 结构：`aside` 内 `div.brand` + `nav[aria-label="设备组"]` + `div.site-state`。
- 品牌：32px 深色方形铭牌（内联 SVG 三条母线 + 绿 LED），标题 `vPLC Console`，副标题 `M580 · 华东一厂`。
- 组按钮：`button[type=button]`，内容为 LED + 组名 + 计数；`aria-pressed="true|false"`；选中态 2px 左绿条 + tint 底。
- 键盘：原生按钮 Tab/Enter/Space；选中后不移动焦点（焦点留在按钮），表格更新。
- 计数随数据更新（`textContent`，不重建按钮）。
- 底部站点状态：LED + “站点运行中” + `固件 1.8.5`（mono）+ “最后检查 10:46”。

### 2.2 SummaryRail（`js/components/summary.js`）

- 结构：`section[aria-labelledby="summary-title"]`（标题 sr-only “设备状态概览”）+ 四状态单元 + 可用率单元。
- 单元：`led` + 标签（13px）+ 数值（24px，`tabular-nums`）+ 注（12px）。
- 状态单元不是按钮；不承担筛选（筛选在工具栏，避免双重语义）。
- 刷新时数值不闪断；只在数据变化时更新文本。
- 可用率：`99.2%` + 细条（`role="img"` + `aria-label="过去 30 天可用率 99.2%"`；条本身 `aria-hidden`）。

### 2.3 DeviceToolbar（`js/components/toolbar.js`）

- 结构：`div.toolbar`，含：
  - `label[for="device-search"]` 可见文本“搜索设备”；
  - `input#device-search[type="search"]`，`autocomplete="off"`，placeholder“名称、编号或 IP”；
  - `div[role="group"][aria-label="按状态筛选"]` + 5 个 `button[aria-pressed]`（全部/运行/维护/离线/告警），每个带 LED；
  - `label[for="type-filter"]`（sr-only 或可见“类型”）+ `select#type-filter`；
  - 结果计数 `output`（`aria-live="polite"`）；
  - 有筛选时显示的“清除全部筛选”按钮。
- 键盘：所有控件原生可聚焦；状态按钮 `aria-pressed`；Enter/Space 切换。
- 焦点：状态按钮被点击后保持焦点；不重建工具栏 DOM，只更新 `aria-pressed`、计数、清除按钮可见性。
- 搜索输入 `input` 事件去抖 120ms（`setTimeout` 可清），焦点不移动。
- 无结果时不弹 toast，由表格空状态承担。

### 2.4 DeviceTable（`js/components/table.js`）

- 结构：`div.table-panel` + `div.table-scroll[tabindex="0"][aria-label="设备清单，可横向滚动"]`（仅在窄屏需要） + `table`。
- `caption` sr-only：“设备清单，按状态排序”。
- 列：设备（名称 + 编号）、类型、位置、状态、固件、最后心跳、操作。
- 排序：`th[aria-sort]` + 内部 `button.sort-button`（可访问名称“按设备名称排序”）；点击切换 asc/desc，箭头用文本 `↑/↓`（`aria-hidden`）。
- 行：`tr[data-device-id]`，左缘 3px 状态色轨；`hover` 变色；`focus-within` 变 tint。
- 行操作：`button` “详情”（`aria-label="查看 PAC-0241 冲压线控制器 01 的详情"`）、`button` “重启”（`aria-label="重启 PAC-0241 冲压线控制器 01"`）。均 `data-focus-key="view:PAC-0241"` / `restart:PAC-0241`。
- 状态列：`StatusBadge` + 文字；不省略。
- 空：`EmptyState` 行（`td colspan`）。
- 刷新中：面板 `aria-busy="true"`，顶部 2px 不确定进度条；表格内容保持可读。
- 焦点：tbody 重建前记录 `[data-focus-key]`，重建后按同键恢复；键不存在则聚焦搜索框。绝不落到 BODY。

### 2.5 StatusBadge（`js/components/status-badge.js`）

- 结构：`span.badge.badge--run|maint|offline|alarm`，内含 `span.led[aria-hidden="true"]` + `span` 文本。
- 语义：纯展示；状态文本同时存在于表格/详情。
- 样式：2px 左色条 + tint 底 + 2px 圆角；高 24px。
- 文本映射：run→运行、maint→维护、offline→离线、alarm→告警。

### 2.6 Button（`styles/components/button.css`）

- 变体：`.btn--primary`、`.btn--secondary`、`.btn--ghost`、`.btn--danger`；尺寸 `.btn--sm`。
- 状态：hover、active、`:focus-visible`（2px backplane + 3px offset）、`[aria-disabled="true"]`（降低不透明度、`cursor: not-allowed`、保留焦点）。
- 不使用原生 `disabled` 表示“进行中”，避免焦点掉到 BODY；用 `aria-disabled` + 事件拦截。
- 最小高度 36px；移动端 44px；图标按钮必须有 `aria-label`。

### 2.7 Field（`js/components/field.js` + `styles/components/form.css`）

- 结构：`div.field` + `label.field__label[for]` + 控件 + `p.field__hint`（可选）+ `p.field__error[id][role="alert"]`（仅错误时）。
- 错误：控件 `aria-invalid="true"` + `aria-describedby` 指向错误；错误文本以“请输入/请选择”开头并给出示例。
- 必填标记：标签后 `span[aria-hidden="true"]` “*” + 控件 `required`（原生校验关闭 `novalidate`，由脚本统一处理）。
- 焦点：错误出现后聚焦第一个无效控件。

### 2.8 Meter（`js/components/meter.js`）

- 结构：`div.meter` + 标签 + 值（mono）+ `div.meter__track[role="progressbar"][aria-valuemin/max/now][aria-label]`。
- 颜色：≤80% 品牌绿；>80% 维护色；不单靠颜色，数值文本始终存在。
- 无动画或 120ms 宽度过渡（减少动效下关闭）。

### 2.9 Dialog（`js/components/dialog.js`）

- 使用 `<dialog>` + `showModal()`；`aria-labelledby` 指向标题、`aria-describedby` 指向说明。
- 打开：记录触发元素（`data-focus-key` 或节点）；聚焦 `[data-autofocus]`；`html.has-dialog` 锁定滚动。
- 关闭（按钮/Esc/`cancel`）：`dialog.close()` → `close` 事件统一归还焦点（同键优先，节点次之，搜索框兜底）。
- Tab 圈定：keydown 捕获 Tab/Shift+Tab，在弹窗内可聚焦元素间循环。
- 关闭动画：160ms；减少动效下 0.01ms。
- 遮罩点击不关闭（避免误触丢焦点）；Esc 可关闭。
- 详情正文：`div.dialog__body[tabindex="0"][aria-label="设备详情内容，可用方向键滚动"]`；`overflow-y:auto`、`overscroll-behavior:contain`、`max-height:60vh`。
- 确认弹窗：`--dialog-confirm-w` 440px，`margin:auto` 居中；正文含设备编号/名称/后果；默认焦点“取消”。

### 2.10 DetailDialog（`js/components/detail-dialog.js`）

- 标题：设备名称；副标题：编号（mono）+ `StatusBadge`。
- 正文定义列表（`dl`）：类型、型号、固件、IP、机柜、容器、序列号、连续运行、最后心跳。
- 指标：CPU/内存/温度三个 `Meter`。
- 最近事件：`ol`，3 条，时间用 mono。
- 底部：`关闭` 按钮（`data-autofocus`）。
- 只读，不提供重启（重启只在行操作，避免嵌套弹窗与焦点链复杂化）。

### 2.11 ConfirmDialog（`js/components/confirm-dialog.js`）

- 标题“重启设备？”；正文含设备编号、名称、“将在约 30 秒内离线，正在运行的控制任务将中断。”
- 按钮：`取消`（`data-autofocus`）、`确认重启`（danger）。
- 提交：按钮 `aria-disabled="true"` + 文案“正在发送…”，焦点保持；900ms 后成功：关闭、toast、设备状态改为“维护”、心跳“刚刚”。
- 失败态（模拟入口保留）：`role="alert"` 错误行 + 可重试；本次演示不触发。
- 关闭后焦点回 `restart:<id>`。

### 2.12 AddDeviceDialog（`js/components/add-device-dialog.js`）

- 标题“添加设备”；说明“设备接入后需完成一次心跳才会显示为运行。”
- 字段：设备名称（text，必填，≤30）、IP 地址（text，必填，IPv4 正则）、设备类型（select，必填：PAC/ECSM/PLC/网关）、设备组（select，必填：生产线 A/生产线 B/仓储）。
- 校验：提交时统一校验；顶部错误摘要 `div[role="alert"]`（“请修正 2 处问题”）+ 每字段错误；焦点到第一个无效字段；`aria-invalid`/`aria-describedby`。
- 成功：新增设备（状态“维护”、心跳“刚刚”、固件“—”），清空筛选并渲染；关闭；toast“设备已添加 / … 将在首次心跳后显示为运行。”；焦点回“添加设备”按钮。
- 取消/Esc：不新增；焦点回触发按钮。

### 2.13 ToastRegion（`js/components/toast.js`）

- 结构：`div.toast-region[role="region"][aria-label="通知"][aria-live="polite"]`，最多 3 条。
- Toast：左 3px 状态条 + 标题 + 正文 + `button.toast__close[aria-label="关闭通知：…"]`。
- 自动关闭：6000ms；`mouseenter`/`focusin` 暂停，`mouseleave`/`focusout` 恢复。
- 关闭：若焦点在 toast 内，先聚焦触发键（`data-focus-key`）或搜索框，再移除；自动关闭时焦点在 toast 内则跳过，等焦点离开。
- 新 toast 插入到列表尾部；超过 3 条时移除最旧且不含焦点的条目。

### 2.14 EmptyState（`js/components/empty-state.js`）

- 结构：`div.empty`（在表格内以 `tr > td` 承载）+ 线性 SVG 机柜图（`aria-hidden`）+ 标题“没有匹配的设备”+ 说明 + “清除全部筛选”按钮。
- 按钮触发统一清除：搜索、状态=全部、类型=全部；焦点回搜索框（因为空状态按钮会随渲染消失）。

## 3. 行为契约

### 3.1 数据与排序

- 11 台设备，组：生产线 A 5、生产线 B 4、仓储 2。
- 状态计数：运行 7、维护 2、离线 1、告警 1。
- 默认排序：状态严重度（告警 > 离线 > 维护 > 运行），同级按名称。
- 可排序列：设备、类型、状态、最后心跳；`aria-sort` 单一列生效。
- 搜索匹配：名称、编号、IP，大小写不敏感；与状态/类型/组为 AND。
- 结果计数文案：“11 台设备” / “3 台设备（已筛选）”。

### 3.2 刷新

- 点击“刷新”：`aria-busy` + 进度条；700ms 后更新“最后同步”时间、运行设备心跳前移、live region 公告“设备状态已刷新，共 11 台设备”。
- 焦点：若焦点在刷新按钮则保持；若在表格内控件，按 `data-focus-key` 恢复；否则不主动移动。

### 3.3 焦点键

- 格式：`view:<id>`、`restart:<id>`、`add-device`、`refresh`、`search`、`type-filter`、`status:<value>`、`group:<value>`。
- 解析顺序：同键元素 → 记录节点（仍连接且可见）→ `#device-search`。

### 3.4 弹窗滚动锁

- 打开：`document.documentElement.classList.add("has-dialog")`；CSS 对 `html.has-dialog, html.has-dialog body` 设 `overflow:hidden`。
- 关闭：移除 class；多个弹窗时以 `dialog[open]` 存在为准。

### 3.5 错误与空态

- 表单错误：摘要 + 行内错误；不弹 toast。
- 空态：表格内；不弹 toast。
- 操作成功/失败：toast；失败用 `role="alert"` 文案“操作失败：…”。

## 4. 文件映射

```
web/
  index.html                  语义骨架 + 挂载点 + 跳链 + live region
  app.js                      bootstrap：store/render/事件接线
  js/
    dom.js                    h() 轻量节点构造、文本安全写入
    store.js                  设备数据、筛选、排序、订阅
    format.js                 相对时间、IPv4 校验、转义文本
    focus.js                  focus key 记录/恢复、焦点圈定
    toast.js                  ToastRegion
    components/
      sidebar.js  summary.js  toolbar.js  table.js
      status-badge.js  empty-state.js  meter.js
      dialog.js  detail-dialog.js  confirm-dialog.js  add-device-dialog.js
  styles/
    tokens.css                唯一原始值来源
    base.css                  重置、字体、焦点、sr-only、跳链、减少动效
    layout.css                外壳、侧栏、标题区、概览条
    components/
      button.css  badge.css  sidebar.css  summary.css  toolbar.css
      table.css  dialog.css  form.css  toast.css  empty.css  meter.css
  fonts/                      IBM Plex woff2 + OFL
tests/
  browser/test_device_page.py Playwright 行为/无障碍/视觉几何测试
  tokens/test_tokens.py       令牌唯一来源 + 对比度 + mutation 自检
  vendor/axe.min.js           axe-core 4.14.0（测试注入）
```

## 5. 测试矩阵

| # | 用例 | 断言 |
|---|---|---|
| B01 | 页面加载 | 标题、landmarks（banner/nav/main/footer）、H1、跳链 |
| B02 | 初始清单 | 11 行；计数 7/2/1/1；概览计数与表格一致 |
| B03 | 搜索 | 输入“冲压” → 2 行；焦点仍在搜索框 |
| B04 | 状态筛选 | 点“告警” → 1 行；`aria-pressed=true`；清除恢复 11 |
| B05 | 类型筛选 + 空态 | 组合无结果 → 空态；点清除 → 11 行；焦点回搜索 |
| B06 | 排序 | 点“设备” → `aria-sort` 切换、首行变化、焦点在排序按钮 |
| B07 | 焦点回退 | 焦点在行“详情”上触发重渲染（程序化刷新）→ 焦点按 key 回原按钮，不回 BODY |
| B08 | 刷新 | `aria-busy` → 结束；live region 公告；焦点在刷新按钮 |
| B09 | 详情弹窗 | 打开、标题、焦点在关闭；Esc 关闭；焦点回“详情” |
| B10 | 正文键盘滚动 | 聚焦正文，PageDown 后 scrollTop 增加；窗口 scrollY 不变 |
| B11 | 背景滚动锁 | 弹窗打开时 wheel 不改变窗口 scrollY |
| B12 | 确认弹窗几何 | 中心偏差 ≤2px；初始焦点“取消”；Esc 回“重启” |
| B13 | 重启 | 提交中 `aria-disabled` 且焦点不丢；成功后 toast、状态“维护”、焦点回“重启” |
| B14 | 通知关闭 | 聚焦通知关闭按钮并点击 → 通知移除、焦点回触发按钮 |
| B15 | 通知自动关闭暂停 | 聚焦通知内，等待 >6s，通知仍在；移开焦点后关闭 |
| B16 | 表单校验 | 空提交 → 摘要 `role=alert`、焦点名称、`aria-invalid`、错误文本 |
| B17 | 表单成功 | 合法提交 → 关闭、12 行、toast、焦点回“添加设备” |
| B18 | 减少动效 | emulate reduce → 按钮过渡 ≤0.01ms |
| B19 | axe | 页面 + 详情 + 确认 + 新增四个上下文 WCAG A/AA 零违规 |
| B20 | 移动端 | 390×844：无页面横向溢出；概览 2×2；表格列裁剪；axe 通过 |
| T01 | 令牌唯一来源 | 原始色值/字号/间距/圆角/阴影/时长 = 0 命中 |
| T02 | 令牌引用 | 所有 `var(--x)` 已定义 |
| T03 | 对比度 | 文档化文本对 ≥4.5、非文本 ≥3.0 |
| T04 | mutation 自检 | 注入原始值/低对比样本必须判红 |

## 6. 修订记录

- 2026-10-23 v1.0 冻结。实现后的偏差与补充只能追加在本节下方。
- 2026-10-23 v1.1（实现完成后追加，设计主干不变；独立评审有条件通过后的整改记录）：
  - `js/components/field.js` 已抽离落地，文件映射与 §2.7 对齐。
  - 弹窗动效采用入场 160ms（新增 `--motion-dialog`）；关闭立即执行以确保焦点归还时机，不做退场动画。
  - AddDeviceDialog 提交中状态：400ms 模拟异步，按钮 `aria-disabled`、焦点保持；演示版无真实后端。
  - ConfirmDialog 失败态：演示版仅成功路径，失败态待真实后端接入；§2.11 的“失败态模拟入口”不实现。
  - `search`、`type-filter` 焦点键已落到 DOM。
  - 触控尺寸收敛为桌面 36px / 移动 44px（新增 `--control-h-lg`），行操作间距 8px；详情正文焦点环恢复为 2px `--color-backplane`。
  - 移动端心跳改为设备行内子行保留，避免行操作被横向滚动挤出；信息面与设计 §6.2 一致。
  - 确认弹窗纳入 axe 扫描（B12）；新增设备组筛选 B23；弹窗头部/底部改为 `div`，避免模态打开时出现第二个 banner/contentinfo 地标。
  - 说明：文档头部“版本 v1.0”与 §4 文件树保留冻结时原文；本节 v1.1 为追加覆盖，`field.js` 以 §6 与 §2.7 为准。
