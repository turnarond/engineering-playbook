# 设备管理页面 设计令牌与组件契约

> 变更记录：2026-10-23 初稿（UI 闸门产物：framework-agnostic tokens + component contract）；同日补齐 on-solid / nav-hover / backdrop / 阴影令牌与控件边界对比度，修订零值态、移动端表头语义、状态动作语义与测试命令。
> 配套：《2026-10-23-设备管理页面-视觉设计方案.md》。实现：`web/styles/tokens.css`、`web/js/components/`。

## 1. 设计令牌（CSS 自定义属性）

令牌是唯一来源；组件禁止写死颜色与字号。变量名前缀 `--ds-`（design system），便于整体迁移。

### 1.1 色彩

```css
:root {
  /* 基底 */
  --ds-color-canvas: #F1F4F1;
  --ds-color-panel: #FFFFFF;
  --ds-color-sidebar: #F7F9F7;
  --ds-color-sidebar: #F7F9F7;
  --ds-color-line: #D3DAD5;
  --ds-color-line-strong: #7F8C85; /* 控件边界 ≥3:1 */
  --ds-color-nav-hover: #EDF2EE;
  --ds-color-backdrop: rgba(20, 27, 23, 0.42);

  /* 文字 */
  --ds-color-ink: #1C2320;
  --ds-color-ink-2: #5A655F;
  --ds-color-ink-inverse: #F5F7F5;
  --ds-color-on-solid: #FFFFFF;

  /* 品牌（Schneider green） */
  --ds-color-brand: #009530;        /* 仅非文字：灯、边线、标记 */
  --ds-color-brand-ink: #006B27;    /* 文字/图标 */
  --ds-color-brand-strong: #00732A; /* 主按钮底（白字 AA） */
  --ds-color-brand-strong-hover: #005E20;
  --ds-color-brand-wash: #E8F3EB;

  /* 机壳炭灰 */
  --ds-color-housing: #2B3134;
  --ds-color-housing-2: #363D40;
  --ds-color-housing-hover: #3E4649;
  --ds-color-housing-active: #444E49;
  --ds-color-housing-line: #4A5350;
  --ds-color-ann-label: #C3CCC7;
  --ds-color-ann-count: #F5F7F5;

  /* 状态：浅底（表格/详情） */
  --ds-color-run: #0B7A2F;
  --ds-color-standby: #1E5FA8;
  --ds-color-maintenance: #946200;
  --ds-color-fault: #B0231B;
  --ds-color-offline: #5D6663;

  /* 状态：暗底背光灯（对比度 ≥3:1） */
  --ds-lamp-run: #2FBF63;
  --ds-lamp-standby: #6FA8E8;
  --ds-lamp-maintenance: #F0A93B;
  --ds-lamp-fault: #FF6B5E;
  --ds-lamp-offline: #9AA5A0;

  /* 浅底状态浅色底（详情提示框） */
  --ds-color-fault-wash: #FBEDEC;
  --ds-color-maintenance-wash: #FBF3E3;
  --ds-color-standby-wash: #EAF1FA;
  --ds-color-run-wash: #E8F3EB;
  --ds-color-offline-wash: #EFF1F0;

  /* 危险动作 */
  --ds-color-fault-line: #E2B7B2;
  --ds-color-fault-strong: #8E1B15;

  /* 焦点 */
  --ds-color-focus: #005E22;
  --ds-color-focus-dark: #9FE8B6;
  --ds-shadow-dialog: 0 18px 48px rgba(16, 24, 20, 0.22);
  --ds-shadow-toast: 0 10px 30px rgba(16, 24, 20, 0.28);
  --ds-shadow-plate-inset: inset 0 1px 0 rgba(255, 255, 255, 0.07);
}
```

### 1.2 字体与字号

```css
:root {
  --ds-font-display: "Liberation Sans Narrow", "Arial Narrow", "Nimbus Sans Narrow", sans-serif;
  --ds-font-ui: "Noto Sans CJK SC", "Noto Sans", "Liberation Sans", sans-serif;
  --ds-font-mono: "DejaVu Sans Mono", "Noto Sans Mono CJK SC", monospace;

  --ds-text-2xs: 11px;  /* 品牌副标题、徽标、字段名 */
  --ds-text-xs: 12px;   /* 元数据、表头 */
  --ds-text-sm: 13px;   /* 表格技术值 */
  --ds-text-md: 14px;   /* 正文、按钮、行名 */
  --ds-text-lg: 16px;   /* 区块标题、品牌 */
  --ds-text-xl: 20px;
  --ds-text-2xl: 24px;  /* 页面标题 */
  --ds-text-meter: 40px;/* 报警板计数，display 字体 */
  --ds-text-meter-sm: 28px; /* 窄屏报警板计数 */

  --ds-leading-tight: 1.25;
  --ds-leading-body: 1.55;
}
```

### 1.3 间距、圆角、层级

```css
:root {
  --ds-space-1: 4px;
  --ds-space-2: 8px;
  --ds-space-3: 12px;
  --ds-space-4: 16px;
  --ds-space-5: 20px;
  --ds-space-6: 24px;
  --ds-space-8: 32px;
  --ds-space-10: 40px;
  --ds-space-14: 56px;

  --ds-radius: 3px;
  --ds-border: 1px solid var(--ds-color-line);
  --ds-control-height: 36px;
  --ds-control-height-sm: 32px;

  --ds-z-toast: 60;
  --ds-transition-fast: 120ms ease;
  --ds-transition-dialog: 200ms ease;
}
```

### 1.4 令牌使用规则

1. 正文文字对比度 ≥4.5:1（12–14px 也按正文处理）；UI 图形 ≥3:1。
2. `--ds-color-brand` 禁止承载文字；文字用 `--ds-color-brand-ink`。
3. 暗底元素只用 `--ds-lamp-*`，浅底元素只用 `--ds-color-<status>`。
4. 状态色不得作为唯一区分手段：必须同时有形状与文字。
5. 透明度只允许用于禁用/零值态（≤0.6），不用于正文。
6. 间距令牌是布局刻度；组件内部 1–2px 的视觉微调可直接写 px。颜色、字号、阴影必须走令牌。

## 2. 组件契约

每个组件给出：目的、结构、状态、ARIA、键盘、响应式、实现文件。

### 2.1 App shell（侧栏 + 顶栏 + 工作区）

- 结构：`body > .skip-link + .shell > aside.sidebar + div.workspace > header.topbar + main#main`。
- 状态：导航项 active（`aria-current="page"`）；未实现项点击后 toast 说明。
- ARIA：`nav[aria-label="主导航"]`；`main` 可聚焦（`tabindex="-1"`）以承接跳转链接；`lang="zh-CN"`。
- 键盘：首个 Tab 为“跳到主要内容”；Enter 激活后焦点进入 `main`，并显示键盘焦点环。
- 刷新：使用 `aria-disabled` / `aria-busy` 保持焦点与可发现性；不得用 `disabled` 把焦点丢回 BODY。
- 响应式：≤1023 侧栏转顶部横条；≤639 顶栏换行。
- 文件：`index.html`、`styles/page.css`。

### 2.2 State lamp（状态灯）

- 结构：内联 SVG（10×10）+ 可见状态文字。五种形状：实心圆（运行）、圆环（备用）、菱形（维护）、实心三角（故障）、圆环斜线（离线）。
- 状态：颜色由 `.status--<state>` 提供；暗底由 `.status--on-dark` 覆盖为 `--ds-lamp-*`。
- ARIA：SVG `aria-hidden="true"`；文字即名称，颜色不承担语义。
- 键盘：不可聚焦（纯展示）。
- 尺寸：灯 10px；文字 13px（表格）/12px（报警板）。
- 文件：`js/components/status.js`（灯与标签）、`styles/components.css`。

### 2.3 Annunciator（报警板 / 状态筛选）

- 目的：状态计数 + 单状态筛选，页面的主视觉。
- 结构：`div.annunciator[role="group"][aria-label="按设备状态筛选"] > button.annunciator__window × 5`；每格含灯、标签、计数。
- 数据：计数按**当前站点**统计，忽略搜索与状态筛选（保持面板稳定）；顺序固定为 故障、维护、离线、运行、备用。
- 状态：默认（计数 >0 灯亮）、零值（仅灯变暗、计数转次级文字色，文本仍达 AA，仍可点）、`aria-pressed="true"`（2px 状态色内描边 + 提亮底 + 标签转白）、hover、focus-visible。
- ARIA：`aria-pressed` 表达筛选开关；可见文本“故障 1”即无障碍名称；灯 `aria-hidden`。
- 键盘：Tab 依次进入 5 格；Enter/Space 切换；再次激活同一格取消筛选。
- 响应式：桌面 5 列；≤639 仍保持 5 列，计数 28px、标签 11px，全部状态计数保持可见。
- 文件：`js/components/annunciator.js`、`styles/components.css`。

### 2.4 Search field（搜索）

- 结构：`label.visually-hidden + svg[aria-hidden] + input[type="search"] + kbd[aria-hidden]`。
- 行为：按设备编号、名称、型号、IP、序列号即时过滤；`Escape` 清空；全局 `/` 聚焦（输入框/下拉/dialog 内不触发）。
- ARIA：可见占位符不作为标签，使用视觉隐藏 `<label for>`；结果数由列表区的 `aria-live="polite"` 播报；`kbd` 提示隐藏于读屏。
- 状态：默认、focus（2px 焦点环）、有值（隐藏 `/` 提示）、无结果（触发空态）。
- 键盘：Tab 进入；输入即筛选；Escape 清空；无自定义键拦截。
- 响应式：≤639 独占一行。
- 文件：`index.html`、`js/app.js`、`styles/components.css`。

### 2.5 Device table（铭牌行）

- 结构：`table > caption.visually-hidden + thead + tbody#device-rows`；每行 7 个 `td`：状态、设备（编号 + 中文名）、型号、地址、固件、最近上报、操作。
- 排序：默认按严重度（故障→维护→离线→运行→备用），同状态按编号；筛选后保持该排序。
- 状态：默认、hover（浅底）、`focus-within`（行内 2px 品牌线）、空态（整块替换为提示 + “清除筛选”）。
- ARIA：`caption` 描述列含义；每行唯一可聚焦元素为“查看”按钮，`aria-label="查看 <编号> <名称>详情"`；状态文字随行朗读。
- 键盘：Tab 逐行进入“查看”；Enter/Space 打开详情；返回时焦点回到原按钮。
- 响应式：720–1023 隐藏型号/固件列；≤719 表格转堆叠行并恢复这两项（带 `.cell-key` 字段名），表头视觉隐藏但保留在无障碍树，状态与动作保持可见。
- 文件：`js/components/device-table.js`、`styles/components.css`。

### 2.6 Device dialog（详情抽屉）

- 结构：原生 `<dialog id="device-dialog" aria-labelledby="device-dialog-title">`，右侧全高；头部（标题 + 关闭）、可滚动正文（状态说明 + 定义列表）、固定底部动作。
- 状态：打开（滑入，`prefers-reduced-motion` 时立即出现）、关闭；内容随所选设备刷新。
- ARIA：原生 `showModal()` 提供 `aria-modal` 与焦点陷阱；标题 `h2` 关联；状态提示框 `role="note"`。
- 键盘：打开后焦点进入关闭按钮；Tab 在弹层内循环；Escape 关闭并回到触发按钮。详情正文可聚焦（`tabindex="0"`、`role="region"`、`aria-label`），PageDown 在正文内滚动，不滚动背景。
- 动作：主操作随状态变化（重启 / 启动 / 退出维护 / 重新连接），次操作“进入维护”（维护态隐藏），危险操作“停止”（离线态隐藏），均二次确认；关闭为图标按钮。
- 响应式：桌面宽 460px 贴右；≤639 全宽、全高。
- 文件：`js/components/device-dialog.js`、`styles/components.css`。

### 2.7 Confirm dialog（二次确认）

- 结构：居中 `<dialog id="confirm-dialog" aria-labelledby="confirm-title" aria-describedby="confirm-desc">`；标题、说明、取消 + 确认。
- 状态：文案随动作变化；主操作用主按钮，停止用红底白字；确认后关闭两层弹层并触发演示动作。
- ARIA：`aria-describedby` 关联影响说明；Escape 等同取消；焦点打开落在“取消”，降低误触。
- 键盘：Tab 在取消/确认间循环；Enter 触发当前焦点按钮；Escape 取消。
- 响应式：宽 `min(420px, calc(100vw - 32px))`。
- 文件：`js/components/device-dialog.js`、`styles/components.css`。

### 2.8 Toast（状态通知）

- 结构：`div.toast-region[role="status"][aria-live="polite"][aria-atomic="true"]`，内部单条 toast（文本 + 关闭按钮）。
- 行为：5 秒自动消失；焦点在 toast 内或鼠标悬停时暂停倒计时；手动关闭后焦点归还进入 toast 前的元素（无则回退刷新按钮）；同一时刻只保留一条；toast 本身不抢焦点；演示动作消息以“（演示）”结尾。
- ARIA：区域常驻 DOM，避免读屏漏播；关闭按钮 `aria-label="关闭通知"`。
- 键盘：关闭按钮可 Tab 到达（不强制）；Escape 不处理（避免与 dialog 冲突）。
- 响应式：桌面右下 360px；≤639 左右各 12px 全宽。
- 文件：`js/components/toast.js`、`styles/components.css`。

### 2.9 Empty state（空态）

- 结构：标题“没有符合条件的设备” + 一句原因 + “清除筛选”按钮。
- 状态：搜索无结果 / 搜索与状态组合无结果 / 状态筛选无结果 / 站点无设备四种文案。
- ARIA：位于表格容器内，结果计数同步播报 0；按钮为唯一焦点。
- 键盘：Enter 清除筛选并回到列表。
- 文件：`js/components/device-table.js`、`styles/components.css`。

## 3. 无障碍结论表

| 要求 | 决策 | 验证 |
|---|---|---|
| 语义地标 | header / nav / main / 表格 caption / dialog | 浏览器冒烟断言 |
| 键盘全路径 | 跳转链接、筛选、搜索、行动作、弹层、确认 | Playwright 键盘用例 |
| 键盘滚动 | 详情正文 `tabindex=0` + region 标签 | 390×500 PageDown 断言 |
| 焦点生命周期 | 刷新 `aria-disabled` 保焦；toast 暂停/归还焦点；dialog 返回触发 | 浏览器断言 `document.activeElement` |
| 焦点可见 | 2px 实色环 + 2px 偏移；暗底用浅绿 | 键盘用例检查 outline |
| 标签与错误 | 视觉隐藏 label；空态给出原因与动作 | DOM 断言 |
| 对比度 AA | 文字 ≥4.5，图形 ≥3 | `tests/check_contrast.py` |
| 非颜色通道 | 五种灯形 + 文字标签 | 代码审查 + 截图 |
| 减弱动效 | `prefers-reduced-motion` 全部关闭 | Playwright emulate |
| 目标尺寸 | 控件 ≥32px，行按钮 32px，图标按钮 36px | CSS 审查 |
| 缩放/窄屏 | 390px 无横向溢出；表格堆叠 | Playwright 截图 + scrollWidth |
| 语言 | `<html lang="zh-CN">` | DOM 断言 |

## 4. 验证方式

```bash
# 纯逻辑
cd web && npm test          # 等价于 node --test tests/*.test.mjs
# 静态结构
python3 tests/structure_test.py
# 对比度
python3 tests/check_contrast.py
# 浏览器冒烟（Playwright + Chromium）
python3 tests/browser_smoke.py
# 本地预览
python3 -m http.server 4173
```

未验证项在每个测试脚本的结尾输出中显式列出（例如未接入 axe-core、未做真实读屏器人工走查）。
