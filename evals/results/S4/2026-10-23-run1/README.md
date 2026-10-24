# 设备管理页面（黄金样例）

新产品 Web 的设备管理页：浅色工业控制台、施耐德绿 `#009530`、无框架、无构建步骤。
设计产物：

- 视觉设计方案：`../doc/03-设计/2026-10-23-设备管理页面-视觉设计方案.md`
- 设计令牌与组件契约：`../doc/03-设计/2026-10-23-设备管理页面-设计令牌与组件契约.md`
- 评审记录：`../doc/03-设计/reviews/2026-10-23-设备管理页面-评审.md`（独立评审有条件通过；4 项 Important 已整改复验）
- 截图：`../doc/04-测试/2026-10-23-设备管理页面-截图/`

## 运行

```bash
cd web
python3 -m http.server 4173
# 打开 http://127.0.0.1:4173/
```

无依赖、无打包。ES 模块直接由浏览器加载；颜色、字号、阴影与间距刻度来自 `styles/tokens.css` 的自定义属性，组件内部 1–2px 视觉微调允许直接写 px（结构测试会拦截原生字号与刻度内原生间距）。

## 结构

```
web/
├── index.html                 语义骨架（侧栏 / 顶栏 / main / 两个 dialog / toast）
├── styles/
│   ├── tokens.css             色彩、字体、间距、阴影（唯一来源）
│   ├── base.css               reset、排版、焦点、prefers-reduced-motion
│   ├── components.css         按钮、字段、状态灯、报警板、表格、弹层、toast、空态
│   └── page.css               壳层布局与断点
├── js/
│   ├── data.js                15 台演示设备与状态元数据（单一数据源）
│   ├── state.js               纯函数：筛选 / 搜索 / 计数 / 排序 / 摘要
│   ├── components/
│   │   ├── status.js          状态灯 + 文字标签
│   │   ├── annunciator.js     报警板渲染与 aria-pressed 同步
│   │   ├── device-table.js    铭牌行与字段名
│   │   ├── device-dialog.js   详情抽屉 + 二次确认 + 状态动作
│   │   ├── toast.js           状态通知
│   │   └── icons.js           内联关闭图标
│   └── app.js                 组装、事件、演示动作
└── tests/
    ├── state.test.mjs         node:test 纯逻辑（13 项）
    ├── structure_test.py      HTML/令牌/引用静态检查（26 项，含字号/间距令牌）
    ├── check_contrast.py      tokens.css 对比度（55 组）
    └── browser_smoke.py       Playwright 冒烟 + 截图（99 项）
```

## 交互

- **报警板**：五个状态窗格既是计数也是筛选；再次点击取消；计数按当前站点统计，不受搜索影响。
- **搜索**：编号、名称、型号、IP、序列号；`/` 聚焦，Escape 清空；结果数 `aria-live` 播报。
- **站点**：切换后计数、摘要与列表同步；筛选可跨站点保留，空态解释原因。
- **详情**：原生 `<dialog>` 右侧抽屉，Escape 关闭并回到触发按钮；状态提示框说明原因与建议。
- **动作**：重启 / 启动 / 退出维护 / 重新连接 / 进入维护 / 停止，均二次确认；本地演示更新状态与计数，toast 标注“（演示）”。
- **排序**：默认按严重度（故障 → 维护 → 离线 → 运行 → 备用），同状态按编号。

## 无障碍

- 跳转链接、语义地标、表格 caption、视觉隐藏 label。
- 2px 焦点环；暗底使用浅绿焦点环；焦点陷阱与 Escape 由原生 dialog 承担。
- 详情正文可聚焦（`tabindex="0"` + `role="region"`），390×500 下 PageDown 滚动正文而非背景。
- 刷新使用 `aria-disabled`/`aria-busy` 而非 `disabled`，焦点保持在按钮；toast 聚焦/悬停暂停倒计时，关闭后把焦点还给触发元素。
- 状态不依赖颜色：五种灯形 + 文字标签；浅底/暗底两套状态色。
- 对比度：文字 ≥4.5:1、UI 图形 ≥3:1（55 组自动检查）。
- `prefers-reduced-motion: reduce` 下关闭过渡。
- 390px 无横向溢出；表格在 ≤719px 转为堆叠行，字段名保留在阅读顺序中。

## 测试

```bash
cd web
npm test                 # 纯逻辑 13 项
npm run test:structure   # 静态结构 26 项
npm run test:contrast    # 对比度 55 组
npm run test:browser     # Playwright 99 项 + 截图
npm run test:all         # 全部
```

最近一次全量：13 + 26 + 55 + 99 = 193 项通过，0 失败。
浏览器测试使用本机 Playwright Chromium，自动启动临时静态服务器，并检查无外部网络请求。
Test teeth：分别移除详情正文 tabindex、把刷新改回 disabled、移除 toast focus 暂停、加入 11px 原生字号，四项均按预期变红；恢复后全绿。

### 未验证

- 未接入 axe-core（环境未安装），未做真实读屏器人工走查。
- 仅验证 Chromium；Firefox / Safari 渲染未验证。
- 未验证强制高对比度模式（forced-colors）与 200% 浏览器缩放的人工走查。
- 无真实后端/设备：刷新与所有设备动作都是本地演示，不能作为接口验收。

## 边界

黄金样例只覆盖一个页面与一组组件；无路由、登录、权限、分页、排序控件、批量操作、列显隐。
侧栏“维护记录 / 系统设置”点击后提示“未包含在本次样例中”。演示数据只用于验证视觉方向与组件契约。
