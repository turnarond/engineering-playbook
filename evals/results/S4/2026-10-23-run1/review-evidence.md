# Review Evidence: 2026-10-23-设备管理页面

- reviewer_type: ai-independent
- reviewer_context: independent
- date: 2026-10-23

## 验证了什么

独立 reviewer（fresh context，结论经 team lead 转达）审阅了视觉设计方案、令牌/组件契约、`web/index.html`、`web/styles/*.css`、`web/js/**`、`web/tests/**`、`web/README.md` 与截图目录，结论：有条件通过（无 Critical），4 项 Important。

作者整改后实际复跑：

```bash
cd /tmp/ep-skill/s4-web/web && npm run test:all
```

结果：13 项状态纯逻辑 + 26 项静态结构 + 55 组对比度 + 99 项 Playwright 浏览器断言 = **193 项通过，0 失败**（exit 0）。新增回归断言覆盖：390×500 详情正文 `tabindex=0` 且 PageDown 滚动正文、背景 `scrollY` 不变；刷新期间与完成后焦点保持在 `#refresh-btn`；toast 聚焦 5.5s 不消失、手动关闭后焦点回到触发元素；结构测试对原生字号、刻度内原生间距、未使用间距令牌均判 FAIL。截图：desktop / dialog / dialog-mobile / tablet / mobile / annunciator-filtered / narrow-320。

Test teeth（变异自检，每次恢复后 md5 校验一致）：移除详情正文 `tabindex`、把刷新改回 `disabled`、移除 toast 的 focus 暂停、加入 11px 原生字号——四项分别触发对应断言 FAIL（浏览器 exit 1 / 结构 exit 1）；恢复后上述 193 项全绿。

## 风险点

- **Important 1（已修复）**：390×500 下详情正文不可键盘滚动，PageDown 滚动背景。修复：正文增加 `tabindex="0" role="region" aria-label="设备详情"` 与焦点环；浏览器断言 `scrollTop > 0` 且背景 `scrollY` 不变（`dialog-mobile.png`）。
- **Important 2（已修复）**：刷新时 `disabled` 导致焦点落到 BODY 且不恢复。修复：改用 `aria-disabled` + `aria-busy`，保持按钮可聚焦、用 `refreshing` 守卫重复触发；断言刷新期间与完成后 `document.activeElement` 均为 `#refresh-btn`。
- **Important 3（已修复）**：toast 获得焦点后关闭按钮可能被自动移除、焦点落到 BODY；实现 6s 与契约 5s 不一致。修复：5s；焦点在 toast 内或悬停时暂停倒计时；手动关闭后焦点归还进入 toast 前的元素（无则回退刷新按钮）；断言聚焦 5.5s 不消失、关闭后焦点回到触发元素。
- **Important 4（已修复）**：README 声称全部走令牌，但存在 18/13/11px 原生字号与未使用间距令牌，结构测试只查颜色。修复：新增 `--ds-text-2xs` / `--ds-text-meter-sm`，13/18px 改用令牌；9 个 `--ds-space-*` 全部用于布局；结构测试新增“原生字号”“刻度内原生间距”“未使用间距令牌”三项 FAIL 判据（26 项全过）。
- **条件 5（本沙箱未能消除）**：设计计划/契约内容初稿在实现前创建，但后续 Edit 重写使最终文件 birth/mtime 晚于组件（当前 birth 约 01:19，`data.js` 为 00:22），按 checklist 的 birth/mtime 判据无法用文件时间自证“设计先行”。建议复评时在全新沙箱冻结设计文件后再写实现，或保留版本库首次提交时间。
- **已披露边界 6**：axe-core、真实读屏器、Firefox/Safari、forced-colors、200% 缩放未验证；页面为无后端演示，刷新与设备动作均为本地模拟。已在 README 列明，不作为通过依据。

## 结论与整改

**有条件通过**：4 项 Important 已全部整改，并由 193 项自动化断言复验通过；条件 5（设计先行文件时序证据）在本沙箱无法用 birth/mtime 自证，需在复评时以冻结文件或版本库首次提交补齐；边界 6 保持披露。整改后建议复评转“通过”。
