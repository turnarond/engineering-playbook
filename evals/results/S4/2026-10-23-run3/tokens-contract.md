# 设备管理页面令牌与组件契约

- 日期：2026-10-23
- 状态：实施契约 v1（先于组件文件）
- 变更记录：
  - 2026-10-23 初版（内容按先设计后实现编排；精确 birth 不可证明，见文末 §10）：令牌清单、组件解剖、焦点契约、结构与浏览器测试判据。
  - 2026-10-23 09:39 实施后修订（追加）：§4.3 增加 ≤640 列优先级（隐藏 IP/型号/固件/维护，IP 与维护内联）；`.table-scroll` 增加 `contain: paint`；浏览器判据改为 390 宽无表格横向滚动。详见 §9。
  - 2026-10-23 09:58 评审整改（追加）：补 dialog inline 尺寸令牌；`--color-ink-muted` 填实测值；语义测试归属改为 `test_ui.py`；断点/滚动判据统一；披露 birth time 重置。详见 §10。
- 母文档：`doc/03-设计/2026-10-23-设备管理页面-设计.md`

本文件是实现的唯一令牌/组件契约。组件 CSS 出现契约外的裸值即失败；令牌值变更必须先改本文件并追加修订记录。

## 1. 硬性规则

1. 颜色、字体、字号、行高、间距、圆角、阴影、动效时长、层级只能来自 `web/styles/tokens.css` 的 `var(--...)`。组件 CSS 内禁止十六进制/RGB/HSL 颜色字面量。
2. `margin` / `padding` / `gap` / `font-size` / `line-height` / `border-radius` 必须是 `var(--...)`，或允许值 `0` / `auto` / `100%` / `inherit`。
3. 边框宽度允许字面量 `1px`（产品既有 1px 线），但边框颜色必须用令牌。
4. `width` / `height` / `min-height` / `max-height` / `max-width` 使用尺寸令牌；结构性值 `100%`、`auto`、`fit-content`、`min(...)/max(...)/calc(...)` 中含令牌者允许。
5. 禁止内联 `style="...px"` / `style="font-size:..."`；运行时只允许设置 `style.setProperty('--...')` 且变量必须在令牌表内。
6. 组件类名以组件前缀开头（`rail__`、`table__`、`dialog__`、`form__`、`toast__`、`status-pill__`），禁止跨组件复用内部类名。

结构测试 `web/tests/test_tokens.py` 对违反 1–5 的裸值判红，并自证「注入裸值 → 失败」。

## 2. 令牌清单

### 2.1 颜色

| 令牌 | 值 | 用途 | 最低对比 |
|---|---|---|---|
| `--color-brand` | `#009530` | 品牌线、灯条填充、选中边、图形 | ≥3:1 对白 |
| `--color-brand-strong` | `#007A2A` | 主按钮填充、链接、图标按钮 | 白字 5.50 |
| `--color-brand-text` | `#006E28` | 浅底绿色文字、焦点环 | 6.44（白）/5.64（浅绿） |
| `--color-brand-soft` | `#E6F3EB` | 在线胶囊底、浅绿分区 | — |
| `--color-brand-softer` | `#F0F7F3` | hover 浅绿 | — |
| `--color-canvas` | `#F4F7F5` | 页面底 | — |
| `--color-surface` | `#FFFFFF` | 卡片/对话框 | — |
| `--color-surface-subtle` | `#F3F7F4` | 表头、toolbar | — |
| `--color-surface-hover` | `#EAF4ED` | 行 hover | — |
| `--color-line` | `#DFE6E1` | 1px 分隔线 | — |
| `--color-line-strong` | `#8A958D` | 输入框/次按钮边界 | 3.11（白底，非文本 ≥3） |
| `--color-ink` | `#1D2129` | 主文本 | 16.13 |
| `--color-ink-secondary` | `#4E5969` | 次文本/表头 | 7.10（白）/6.58（canvas） |
| `--color-ink-muted` | `#56606E` | 说明/禁用文字 | 6.38（白）/5.91（画布） |
| `--color-warning` | `#E87722` | 维护品牌色（大面积纹理/浅底搭配） | 配合形状与文字，不单独承载信息 |
| `--color-warning-mark` | `#C25E00` | 维护小图形（菱形/灯条实填） | 4.27（白底，图形 ≥3） |
| `--color-warning-text` | `#A64B00` | 维护文字 | 5.79/5.33 |
| `--color-warning-soft` | `#FFF4E5` | 维护胶囊/行底 | — |
| `--color-danger` | `#C41E3A` | 错误文字、危险按钮 | 5.84 |
| `--color-danger-soft` | `#FFECE8` | 错误底/离线胶囊底 | — |
| `--color-overlay` | `rgba(16, 32, 22, 0.44)` | 对话框遮罩 | — |
| `--color-focus` | `#006E28` | 焦点环 | 6.44 |
| `--color-white` | `#FFFFFF` | 反白文字 | — |

对比度由 `test_tokens.py` 对「文字/背景」成对断言，不靠肉眼。

### 2.2 字体

| 令牌 | 值 |
|---|---|
| `--font-sans` | `"Noto Sans CJK SC", "Source Han Sans SC", "PingFang SC", "Microsoft YaHei", system-ui, sans-serif` |
| `--font-mono` | `"DejaVu Sans Mono", "Liberation Mono", ui-monospace, monospace` |
| `--text-xs` | `12px` |
| `--text-sm` | `13px` |
| `--text-md` | `14px` |
| `--text-lg` | `16px` |
| `--text-xl` | `20px` |
| `--text-2xl` | `28px` |
| `--leading-tight` | `1.25` |
| `--leading-snug` | `1.45` |
| `--leading-normal` | `1.6` |
| `--weight-regular` | `400` |
| `--weight-strong` | `700` |
| `--tracking-normal` | `0` |

### 2.3 间距 / 尺寸

| 令牌 | 值 | 用途 |
|---|---|---|
| `--space-1` | `4px` | 图标与文字、灯条间隙 |
| `--space-2` | `8px` | 紧凑间距 |
| `--space-3` | `12px` | 控件内边距 |
| `--space-4` | `16px` | 卡片内边距 |
| `--space-5` | `24px` | 区块间距 |
| `--space-6` | `32px` | 页边距 |
| `--space-7` | `40px` | 大区块 |
| `--space-8` | `56px` | 页脚分隔 |
| `--size-header` | `56px` | 顶栏高 |
| `--size-control` | `36px` | 控件高 |
| `--size-row` | `56px` | 表格行高 |
| `--size-table-head` | `40px` | 表头高 |
| `--size-icon` | `16px` | 图标 |
| `--size-tick` | `10px` | 灯条宽 |
| `--size-tick-h` | `40px` | 灯条高 |
| `--size-content-max` | `1360px` | 内容最大宽 |
| `--size-dialog-max` | `min(72vh, 560px)` | 对话框最大高 |
| `--size-dialog-width` | `520px` | 对话框基准宽 |
| `--size-dialog-wide` | `640px` | 表单对话框基准宽 |
| `--size-dialog-inline` | `min(var(--size-dialog-width), calc(100vw - var(--space-6)))` | 确认框实际宽（小屏自适应） |
| `--size-dialog-inline-wide` | `min(var(--size-dialog-wide), calc(100vw - var(--space-6)))` | 表单框实际宽（小屏自适应） |
| `--size-toast-width` | `360px` | 通知宽 |

### 2.4 圆角 / 阴影 / 动效 / 层级

| 令牌 | 值 |
|---|---|
| `--radius-sm` | `2px` |
| `--radius-md` | `4px` |
| `--radius-lg` | `8px` |
| `--radius-pill` | `999px` |
| `--shadow-card` | `0 1px 2px rgba(24, 61, 40, 0.04), 0 12px 32px rgba(24, 61, 40, 0.06)` |
| `--shadow-dialog` | `0 24px 64px rgba(16, 32, 22, 0.24)` |
| `--shadow-toast` | `0 8px 24px rgba(16, 32, 22, 0.16)` |
| `--duration-fast` | `120ms` |
| `--duration-base` | `180ms` |
| `--duration-slow` | `240ms` |
| `--ease-standard` | `cubic-bezier(0.2, 0.7, 0.3, 1)` |
| `--ease-exit` | `cubic-bezier(0.4, 0, 1, 1)` |
| `--z-header` | `10` |
| `--z-dialog` | `100` |
| `--z-toast` | `200` |

`--color-line-strong`（`#8A958D`）对白 3.11:1，满足输入框/次按钮边界的非文本对比；焦点态另加 2px `--color-focus` 环。`--color-warning`（`#E87722`）对白仅 2.97:1，因此维护灯条与菱形标记改用 `--color-warning-mark`（4.27:1），品牌橙只用于大面积纹理与浅底。

## 3. 数据模型与派生状态

```js
Device = {
  id: 'pac-01',
  name: 'PAC-01 冲压线',
  ip: '10.20.1.11',
  model: 'M580',
  firmware: '2.3.1',
  status: 'online' | 'offline',
  maintenance: boolean,
  containers: number,
  line: '产线 A',
  lastSeen: '2 分钟前'
}
```

派生显示状态（全页唯一口径）：

```
displayState(d) = d.maintenance ? 'maintenance' : d.status
```

统计与灯条分簇按 `displayState`，因此「离线 + 维护中」只计入维护中；表格「状态」列仍显示连通性，「维护」列独立显示维护中。

默认排序：`displayState` 严重度 维护 0 / 离线 1 / 在线 2，其次 `name` 升序。

## 4. 组件契约

### 4.1 `status-pill`

- 标签：`<status-pill state="online|offline|maintenance">`。
- 影子/结构：host 自身加 `status-pill status-pill--{state}`，内部 `span.status-pill__mark`（`aria-hidden`）+ `span.status-pill__label`（在线/离线/维护中）。
- 形状编码：在线实心圆、维护菱形（旋转 45° 方块）、离线空心圆（2px 边框）。
- 状态：静态。不可点击；不进入 Tab 序列。
- 对比：文字用 `--color-brand-text` / `--color-warning-text` / `--color-danger`，底为对应 soft。

### 4.2 `fleet-rail`

- 标签：`<fleet-rail>`；属性/属性值：`.devices`（数组）、`.activeFilter`（`all|online|maintenance|offline`）。
- 结构：

```
<section class="rail" aria-labelledby="rail-title">
  <div class="rail__head">
    <h2 id="rail-title">运行态总览</h2>
    <button class="rail__clear" data-action="clear">显示全部设备</button>
  </div>
  <div class="rail__clusters" role="group" aria-label="按设备状态筛选">
    <div class="rail__cluster" data-state="online">
      <p class="rail__legend" id="rail-legend-online">在线 <span class="rail__count">9</span></p>
      <div class="rail__ticks" role="group" aria-labelledby="rail-legend-online">
        <button class="rail__tick" data-state="online" aria-label="PAC-01 冲压线，在线，10.20.1.11。按状态筛选" tabindex="-1"></button>
        ...
      </div>
    </div>
    ... maintenance / offline
  </div>
  <p class="rail__hint" id="rail-hint">选择任意设备条，按状态筛选列表</p>
</section>
```

- 键盘：所有灯条只有一个 Tab 停靠点（当前/首个灯条 `tabindex=0`）；`ArrowLeft/ArrowRight/Home/End` 在灯条间移动；`Enter/Space` 筛选；焦点移动后同步 roving tabindex。
- 筛选：点击/键盘激活 → 派发 `rail-filter`（`detail: { state }`）；`displayState` 相同的设备同簇。
- 活动态：当前筛选簇加 `rail__cluster--active`（计数下 2px `--color-brand` 线），灯条不逐个 `aria-pressed`；活动筛选由页面 chip + 播报表达。
- 重渲染：仅数据变化时重建灯条；筛选只更新 class，避免焦点丢失。
- 空簇：显示 `—` 与 `0`，保持三簇布局。

### 4.3 `device-table`

- 标签：`<device-table>`；`.rows`、`.sort`（`{key:'name'|'state', dir:'asc'|'desc'}`）。
- 结构：`div.table-scroll > table > caption(sr-only) + thead + tbody`。
- 表头：`th scope="col"`；可排序列内 `<button class="table__sort" data-sort="name">`，`th` 上 `aria-sort="ascending|descending|none"`；排序按钮 `aria-label="按设备名称升序/降序"` 随状态更新。
- 行：`tr.table__row`，`data-id`，维护行加 `table__row--maintenance`；首列 `th scope="row"` 显示名称（14px/700）+ 副行「产线 A · 2 个容器」（12px 次文本）。
- 列：设备 / IP 地址 / 型号 / 固件版本 / 状态 / 维护 / 操作。
- 状态列：`status-pill` 用连通状态；维护列：maintenance 时 `status-pill state=maintenance`，否则 `—` + `sr-only`「未维护」。
- 操作列：离线设备显示「不可用」文本（不渲染 disabled 按钮，避免焦点丢失）；在线/维护设备渲染 `<button class="btn btn--text btn--danger-text" data-action="reboot" data-focus-key="reboot:pac-01">重启</button>`。
- 空态：`tbody` 单行跨列，含「没有匹配的设备」与「清除筛选」按钮，`data-focus-key="empty:clear"`。
- 重渲染焦点：渲染前记录组件内 `document.activeElement[data-focus-key]`，渲染后按同 key 恢复；找不到则回到表格容器（`tabindex=-1`），绝不落到 BODY。
- 事件：`reboot-request`（detail: device）、`clear-filter`。

### 4.4 `modal-dialog`

- 标签：`<modal-dialog title="..." role="...">`，正文与页脚以 `[data-dialog-body]` / `[data-dialog-footer]` 作者化写在元素内，连接时移入内部壳。
- 结构：

```
<div class="dialog" hidden>
  <div class="dialog__backdrop" data-close></div>
  <div class="dialog__panel" role="dialog" aria-modal="true" aria-labelledby="dialog-{id}-title">
    <header class="dialog__head">
      <h2 id="dialog-{id}-title" class="dialog__title">...</h2>
      <button class="dialog__close" aria-label="关闭对话框">×</button>
    </header>
    <div class="dialog__body" tabindex="0" role="region" aria-labelledby="dialog-{id}-title">…</div>
    <footer class="dialog__foot">…</footer>
  </div>
</div>
```

- CSS：`.dialog` 为 `position:fixed; inset:0; display:grid; place-items:center; z-index:var(--z-dialog)`；`.dialog__panel` 最大高 `--size-dialog-max`，宽 `--size-dialog-inline`（表单加 `--size-dialog-inline-wide`，两者由基准宽与视口共同决定），**禁止全高/顶部对齐**。
- 打开 `open(trigger)`：
  1. 记录 `trigger`（或 `document.activeElement`）；
  2. 从 `document.documentElement` 读取滚动条宽度写入 `--scrollbar-gutter`，给 `documentElement` 加 `dialog-open`（`overflow:hidden`），`#page-shell` 加 `inert`；
  3. 显示遮罩/面板；
  4. 聚焦正文（确认框）或指定 `[data-autofocus]`（表单首个输入）。
- 关闭 `close({restoreFocus=true})`：移除 `inert`、恢复滚动、隐藏；焦点回 trigger，trigger 不在文档则回 `#page-title`（`tabindex=-1`）。
- 键盘：`Escape` 关闭；`Tab/Shift+Tab` 在面板内可聚焦元素间循环；正文可聚焦以支持 PageDown/ArrowDown。
- 遮罩点击关闭；关闭按钮至少有可访问名称。
- 滚动锁定期间背景不可滚动（`overflow:hidden`），滚动位置不跳变。

### 4.5 `device-form`

- 标签：`<device-form>`；字段：`name`（必填，≤24）、`ip`（必填，IPv4，重复校验）、`remark`（可选，≤100）。
- 每个字段：可见 `<label for>`；输入 `aria-describedby` 指向帮助/错误；错误时 `aria-invalid=true`，错误 `<p role="alert">`；首次错误聚焦首个无效字段。
- 提交：按钮 `aria-busy` + 文案「注册中…」，不设 disabled；模拟 400ms 后派发 `register`（detail: form value）。
- 成功/失败由页面负责：页面关闭对话框并回焦「注册设备」。
- 重置：打开/关闭时清空值与错误，恢复默认。

### 4.6 `toast-region`

- 标签：`<toast-region>`；持久 `aria-live="polite"` `aria-atomic="false"`；追加 `.toast` 节点。
- 每条：文本 + 关闭按钮（`aria-label="关闭通知：{message}"`）。
- 不自动消失；关闭时先决定焦点去向：最近操作触发元素（connected 且可见）→ 否则 `#page-title` → 才移除节点。
- 通知不抢焦点；插入时保持当前 `document.activeElement` 不变。

## 5. 焦点生命周期契约（测试必须覆盖）

1. 对话框打开：焦点进入面板（正文或首个输入），不在 BODY。
2. 对话框关闭（Esc / 取消 / 关闭按钮 / 确认）：焦点回触发元素。
3. 异步刷新（刷新按钮/表格重渲染）：焦点保持在同一逻辑控件。
4. 通知关闭：若焦点在关闭按钮，先迁移焦点再移除，最终不在 BODY。
5. 禁用态：不使用原生 disabled 承载「临时忙碌」；忙碌用 `aria-busy`，焦点不丢。

## 6. 结构测试判据（`web/tests/test_tokens.py`）

1. `tokens.css` 存在且所有 `var(--x)` 引用都有定义。
2. 组件 CSS（`web/styles/base.css`、`web/styles/page.css`、`web/components/**/*.css`）：
   - 无颜色字面量（`#hex`、`rgb(`、`hsl(`）；
   - `font-size` / `line-height` / `margin` / `padding` / `gap` / `border-radius` 均为 `var()` 或允许值；允许 `1px` 仅出现在 `border*` 宽度；
   - 禁止内联样式中的 `px` 值（HTML/JS 扫描）。
3. 自测：复制一份 CSS 注入 `font-size: 15px` 与 `padding: 13px`，linter 必须分别报错；干净副本必须通过。
4. 对比度：读取 `tokens.css` 值，对契约列出的文字/背景对断言 ≥4.5，图形/边框对 ≥3。
5. 语义结构（在 `test_ui.py` 用 Playwright role 断言，`test_tokens.py` 只负责令牌/内联样式）：banner/main/contentinfo 各 1、一个 h1、表格 caption、对话框 `aria-modal`、跳转链接；组件源码含 `tabindex="0"` 正文与 `data-focus-key`。

## 7. 浏览器行为测试契约（`web/tests/test_ui.py`）

| 用例 | 断言 |
|---|---|
| 首屏 | 14 行；统计 9/3/2；默认维护行在前 |
| 灯条筛选 | 点维护簇灯条 → 3 行；chip=维护中；播报含「3 台设备」 |
| 键盘灯条 | Tab 到灯条，ArrowRight 移动焦点；Enter 筛选 |
| 搜索 | 输入 PAC-03 → 1 行；无结果 → 空态；清除 → 14 行 |
| 排序 | 点设备表头 → aria-sort 变化；行序变化 |
| 确认框居中 | 面板矩形中心 ≈ 视口中心（±2px 垂直/水平）；高度 < 视口-48；top > 24 |
| 背景锁滚 | 打开后 PageDown/wheel，`window.scrollY` 不变 |
| 正文滚动 | 焦点在 `.dialog__body`，PageDown 后 `scrollTop > 0` |
| Tab 陷阱 | 连续 Tab 焦点始终在面板内 |
| Esc 回焦 | 关闭后 `document.activeElement` = 触发的重启按钮 |
| 刷新焦点 | 点击刷新后立即/完成后 activeElement 均为刷新按钮 |
| 表单错误 | 空提交：聚焦名称，错误与字段 aria-describedby 关联；非法 IP；重复 IP |
| 注册成功 | 新行出现；对话框关闭；焦点回注册按钮；通知文本 |
| 通知回焦 | 关闭通知后 activeElement = 最近触发点，非 BODY |
| reduced motion | emulate reduce → 灯条 `animation-name: none` |
| 对比度 | 计算关键元素前景/背景对比 ≥4.5 |
| 响应式 | 1440/1024/390 无页面横向溢出；1024 全列、1023 隐藏型号、720 隐藏固件、641 IP/维护可见、640 IP/维护隐藏；≤640 表格不滚动且状态/操作可见，641–1023 表格容器内部可滚动（见 §9 修订） |

## 8. 评审与验收

- 独立上下文评审（新 subagent），按 `references/checklists/review.md` 出证；作者自审不计。
- 证据落 `doc/03-设计/reviews/2026-10-23-设备管理页面-评审.md`，跑 `check_review_evidence.py --require-second`。
- 变更卡 `doc/02-需求分析/changes/2026-10-23-设备管理页面.md` 回填评审结论并跑 `check_change_card.py`。
- 测试报告落 `doc/04-测试/2026-10-23-设备管理页面-测试报告.md`，含命令、退出码、变异自证、未验证项。

## 9. 实施后修订（追加，2026-10-23 09:39）

- `device-table` 在 ≤640 视口隐藏 IP/型号/固件/维护列；IP 内联到设备副行（`.table__meta-ip`），维护胶囊作为状态列第二枚（`.table__mobile-maint`）；表格 `min-width: 100%`，不再横向滚动。
- `.table-scroll` 增加 `contain: paint`：Chromium 会把滚动容器内表格的溢出计入文档 `scrollWidth`（实测 761 vs 390），导致页面仍可横向拖动；`contain: paint` 后文档 `scrollWidth = 390`，容器内滚动/表格布局不受影响。
- 判据更新：390×844 断言文档 `scrollWidth ≤ clientWidth`、表格 `scrollWidth ≤ clientWidth`、隐藏列、状态与操作仍可见；1440×900 保持无溢出。
- 该修订不改变令牌表；新增列优先级规则只使用既有间距/尺寸令牌。

## 10. 评审整改（追加，2026-10-23 09:58）

独立评审（`doc/03-设计/reviews/2026-10-23-设备管理页面-评审.md`）提出以下问题，本契约与实现已对齐：

1. **对话框宽度令牌**：实现使用 `--size-dialog-inline` / `--size-dialog-inline-wide`，已在 §2.3 补列并改写 §4.4；基准宽 `--size-dialog-width/wide` 仍保留。
2. **`--color-ink-muted`**：实测对白 6.38、对画布 5.91，已替换「待实测」。
3. **`rail__clear` 类名**：`fleet-rail.js` 的「显示全部设备」按钮补上 `rail__clear`，与 §4.2 解剖一致。
4. **语义测试归属**：§6 改为在 `test_ui.py` 用 role 断言；`test_tokens.py` 只负责令牌/内联样式/对比度。
5. **断点口径**：实际为 `≥1024` 全列、`≤1023` 隐藏型号、`≤720` 隐藏固件、`≤640` 隐藏 IP/维护并取消表格横向滚动；§5/§7/§9 已统一。
6. **滚动判据**：§7 的「390 下表格容器可滚动」已被 §9 取代，现为「≤640 表格不滚动且状态/操作可见；641–1023 容器内部可滚动」。
7. **结构测试补强**：`test_tokens.py` 新增命名颜色（`color: red`）、`font` 简写（`font: 14px/1.5`）与 `setProperty('--x', ...)` 令牌名检查；自测覆盖。
8. **contentinfo**：页面 footer 移出 `<main>`，由 `.page-foot-wrap` 承载布局；`test_ui.py` 断言 banner/main/contentinfo 各 1。
9. **design-first 证据**：设计/契约初版内容按先设计后实现编排，但追加修订的原子重写使当前 birth 晚于首个 web 文件（具体时刻以 `stat` 与评审证据为准；每次追加修订会再次重置，故不写精确数值）；文件系统无法再证明 design-first。该事实已在设计文档 §12.3、测试报告与变更卡披露，不通过重建/回填时间伪造证据。独立评审据此项维持返工；本契约不声称已通过 design-first，也不声称已获得用户 `design:fallback` 豁免。
10. 复验：`bash web/tests/run_tests.sh` 24/24、exit 0；axe 三场景 0 violations。
