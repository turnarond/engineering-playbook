# Review Evidence: 2026-10-23-device-management-page

- reviewer_type: ai-independent
- reviewer_context: independent
- date: 2026-10-23

## 验证了什么

首轮评审（整改前，2026-10-23 上午）在沙箱 `/tmp/ep-skill-run4/s4-web` 内实际执行并记录如下；该轮结论为“有条件通过”（7 项条件），复验见下一节。

1. **令牌门禁**：`python3 tests/tokens/test_tokens.py` → `10/10 passed`，exit 0（T00–T05 全绿）。
2. **浏览器门禁**：`python3 tests/browser/test_device_page.py --json` → `{"ok": true, "passed": 23, "total": 23}`，exit 0（当时 B01–B22 + B07b）。
3. **基线顺序**：`python3 scripts/check_baseline_order.py --baseline doc/03-设计/design-baseline.json --source web --json` → `"ok": true`；`--source tests` 亦 ok=true。另行统计：web 39 个、tests 20 个文件全部晚于 `capturedAt`（10:52:38），不是“只有一个文件晚于基线”的擦边通过。
4. **Change card 检查（评审前预期红）**：`python3 scripts/check_change_card.py "doc/02-需求分析/changes/2026-10-23-device-management-page.md" --json` → exit 1，3 条 FAIL（评审占位、reviewer_type、结论），未修改卡片。
5. **设计先行/冻结完整性**：当时设计计划 md5 `1b063f8e…`、契约 md5 `72fd40e3…` 与基线完全一致（设计计划此后仍保持一致，见复验）；change card 已被编辑（基线 4157 B → 5304 B）。
6. **代码通读**：`web/index.html`、`web/app.js`、`styles/tokens.css`、`base.css`、`dialog.css`、`button.css`、`table.css`、`form.css`、`toolbar.css`、`badge.css`、`toast.css`；`js/dom.js`、`store.js`、`format.js`、`focus.js`、`toast.js` 与 12 个组件；`tests/browser/test_device_page.py`、`tests/tokens/test_tokens.py`、两份 README；`check_baseline_order.py`/`check_change_card.py`/`check_review_evidence.py`。
7. **静态扫描**：web 无 React/Vue/innerHTML/eval；web+tests 无 TODO/stub；组件 CSS 除 `tokens.css` 外无原始色值（T01 0 命中）。
8. **axe 真实性**：页面注入无 `alt` 图片后执行同一 `axe.run`（wcag2a/2aa/21a/21aa）→ 报 `image-alt critical`；正常页 `violations=0, passes=30`。证明 axe-core 4.14.0（652 KB，含 Deque 版权头）真跑而非空跑。
9. **Mutation（首轮）**：低对比 `--color-ink-muted` → T03a 红（2.14/1.88）+ B19 `color-contrast serious`（5 节点）；`table.js` 关焦点恢复 → B07 红（`got None`）。均备份还原并复绿。
10. **首轮独立探针发现的 7 项问题**：弹窗 `<header>` 造成第二个 banner；确认弹窗未经 axe；设备组筛选无永久测试；行操作 30/36px、间距 4px、toast 关闭 30px；详情正文焦点指示约 1.44:1；契约 §6 未记录代码偏差；测试/README 用例数与实际不符。
11. **截图核对（Read 实看）**：`01-desktop.png`、`02-detail.png`、`03-confirm.png`、`04-add-errors.png`、`05-empty.png`、`06-mobile.png`——桌面布局、详情正文滚动截断、确认弹窗居中、错误摘要/焦点环、空态、390×844 移动端无横向溢出且概览 2×2/列裁剪/心跳子行，均与设计一致。
12. **首轮结论**：有条件通过（7 项条件：banner 修复+断言、确认 axe、组筛选测试、触控/间距、正文焦点指示、契约修订、卡片回填）。

## 复验（整改后）

实现者完成整改后，本次独立复验（不采信整改描述）实际执行：

1. `python3 tests/tokens/test_tokens.py` → `10/10 passed`，exit 0。
2. `python3 tests/browser/test_device_page.py --json` → `{"ok": true, "passed": 24, "total": 24}`，exit 0；用例列表含新增 `B23_group_filter`（B01–B23 + B07b）。
3. `python3 scripts/check_baseline_order.py --baseline doc/03-设计/design-baseline.json --source web --json` → `"ok": true`，findings 两条 WARN（契约 §6 追加、change card 回填/更新，均属预期）；设计计划 md5 仍为 `1b063f8e64cd54585c2977dabb3b5129`（冻结后未改写）。
4. **契约 append-only 独立证明**：当前契约 21270 B；取前 20154 B（冻结时大小）计算 md5 = `72fd40e360dffcff6e18c8e63fa39ead`，与基线记录逐字节一致 → 原契约未被改写，只在文末追加 §6 v1.1。
5. `python3 scripts/check_change_card.py "doc/02-需求分析/changes/2026-10-23-device-management-page.md" --json` → exit 1，3 条 FAIL（评审占位/reviewer_type/结论）——评审记录仍待回填，属预期（本证据给出结论后回填）。
6. **逐项整改验证（代码 + 行为探针）**：
   - **banner/contentinfo**：`detail-dialog.js`/`confirm-dialog.js`/`add-device-dialog.js` 的 `.dialog__header`/`.dialog__footer` 均为 `div`；Playwright 实测初始、详情、确认、新增四种状态下 `banner=1`、`contentinfo=1`；`tests/browser/test_device_page.py` B09（L269-270）、B12（L330-331）、B16（L424-425）均有断言。
   - **确认弹窗 axe**：B12 L332 已调用 `axe_check(page, "#confirm-dialog")`；独立扫描确认弹窗 `violations=0, passes=9`；页面/详情/确认/新增四上下文独立扫描均 `violations=[]`。
   - **设备组筛选**：新增永久用例 `B23_group_filter`（L577-593），断言 4 行、`aria-pressed=true`、结果“4 台设备（已筛选）”、清除可见、焦点 `group:line-b`、清除后 11 行且焦点回 `device-search`。独立探针复现全部结果。
   - **触控/间距**：`--control-h-lg: 44px`；`.btn--sm/.btn--ghost` 桌面 `--control-h`=36px、移动（≤720px）`--control-h-lg`=44px；`.cell--actions .btn + .btn` 间距 `--space-2`=8px；`.toast__close` 36px（移动 44px）。实测：桌面行操作 36/36px、间距 8.0px；390×844 行操作 44/44px、间距 8.0px；toast 关闭 36×36 / 44×44。B13（L372-381）、B14（L393-395）、B20（L530-540）均有几何断言。
   - **详情正文焦点指示**：`dialog.css` 恢复 `outline: var(--bus-w) solid var(--color-backplane)` + `outline-offset: calc(var(--focus-offset) * -1)`。独立键盘探针：Shift+Tab 落到 `[data-dialog-body]`，`focus-visible=true`，计算样式 `outline solid 2px rgb(0,149,48) offset -3px`；B10（L288-299）断言同一结果并继续验证 PageDown/背景不滚。
   - **契约偏差**：`web/js/components/field.js` 已新增并由 `add-device-dialog.js` import；`index.html` 已加 `data-focus-key="search"`/`"type-filter"`；新增 `--motion-dialog: 160ms` 且 `dialog.css` 入场使用该 token；契约 §6 追加 v1.1 记录（append-only 已证）。AddDeviceDialog 400ms 提交中状态实测：点击后文案“正在添加…”, `aria-disabled=true`、焦点仍在提交按钮、未落 BODY；400ms 后弹窗关闭、12 行、焦点回 `add-device`。Confirm 失败态按 §6 记录为“待真实后端”，属已披露的演示限制。
   - **文档漂移**：测试 docstring 已改“B01-B23”；`tests/README.md` 与 `web/README.md` 均写 24 个用例（B01–B23 + B07b）；change card 测试证据写 24/24，与实测一致。
7. **Mutation 复证（三组新断言均跑红后还原复绿，备份还原并核对 md5）**：
   - `detail-dialog.js` 把弹窗头部 `div` 改回 `header` → B09 红：`AssertionError: dialog header must not add a banner`；还原 md5 `a85c50944d25b316b43028708e2ef255` 后 B09 绿。
   - `dialog.css` 把正文 `outline` 改为 `none` → B10 红：`['none', '3px', 'rgb(22, 33, 27)']`；还原 md5 `bfa6753f71d4f6e05c34b722ed51a964` 后 B10 绿。
   - `tokens.css` 把 `--control-h-lg` 改回 `36px` → B20 红：`assert view_box["height"] >= 44`（实测 36）；还原 md5 `867143fac70bcfef7ae687e8ff47f5d3` 后 B20 绿。
   - 失败跑产生的 3 张临时失败截图已删除，`tests/.artifacts/` 恢复到复验前 11 个文件的清单与 md5（逐文件 diff 一致）；扫描无 mutation 残留。
8. **整改后最终全量复跑**：令牌 10/10、浏览器 24/24、基线顺序 ok=true，均 exit 0。

## 风险点

- **仅 Chromium headless 验证，未做真实屏幕阅读器与跨浏览器验证**：NVDA/JAWS/VoiceOver 与 Firefox/Safari 的 `<dialog>` 焦点、live region 播报、地标导航未实测（设计 §13 已声明）。这是本次唯一无法用自动化补齐的 a11y 风险；建议在发布前补一次人工屏幕阅读器冒烟（至少详情/确认/新增三条路径）。
- **无真实后端，异步与失败态为模拟**：AddDevice 的 400ms 提交为定时器模拟；ConfirmDialog 失败态未实现（契约 §6 已记录为“待真实后端”）；未做真实网络失败/超时注入。接入后端时需重新验证 busy 焦点保持、失败提示 `role=alert`、重试路径。
- **契约 §4 文件映射未同步列出 `field.js`（低）**：契约 §6 v1.1 写“文件映射与 §2.7 对齐”，但 §4 的文件树仍只列到 `add-device-dialog.js`（append-only 约束下未改）；契约头部版本仍写 v1.0，而 §6 已记录 v1.1。建议下次文档整理时在 §6 增补一句“§4 文件树视为被本节覆盖”，避免读者以 §4 为准。
- **change card 证据为冻结后写入，且评审占位仍在（流程风险）**：卡片当前 5879 B，其前 4157 B 的 md5 与冻结基线 `b459d49c…` 不一致（首轮前已被编辑），故“TDD 先红”无法独立取证；评审记录仍有 4 处“待独立评审”，且末尾提示句本身含该占位词——回填时必须一并替换，否则 `check_change_card.py` 仍红。另有重复的“- 验证了什么”行，建议回填时去重。
- **axe 只断言 violations，未审阅 incomplete（低）**：各上下文每次有 1 条 incomplete（axe 标记为“需人工复核”），测试助手未消费该字段；当前无违规，但未来若出现需复核项不会被门禁提示。可在 `axe_check` 中把 incomplete 打印/断言为空以便观察。

## 结论与整改

**通过**。首轮 7 项条件逐项独立复验全部满足：①弹窗 banner/contentinfo 四态均为 1（三弹窗头/底为 div，B09/B12/B16 断言）；②确认弹窗已纳入 axe（B12），四上下文独立扫描 0 违规；③B23 设备组筛选永久用例通过并独立复现；④触控尺寸与间距实测 36/44px、8px，toast 关闭 36/44px，B13/B14/B20 有几何断言；⑤详情正文焦点环恢复为 solid 2px `#009530`（offset -3px），B10 用键盘路径断言；⑥`field.js` 落地、`--motion-dialog:160ms`、AddDevice 400ms 提交中态、search/type-filter 焦点键均已实现，Confirm 失败态已在契约 §6 v1.1 明确记录为待后端；⑦测试 docstring/README/card 用例数已对齐 24/24。

本轮无新增返工项。后续流程动作（非代码整改）：把本证据回填到 change card 的“评审记录”（reviewer_type: ai-independent、验证了什么、风险点、结论: 通过，替换全部“待独立评审”含末尾提示句并去掉重复行），然后重跑 `python3 scripts/check_change_card.py "doc/02-需求分析/changes/2026-10-23-device-management-page.md" --json` 至 exit 0；本证据已通过 `python3 scripts/check_review_evidence.py "doc/03-设计/reviews/2026-10-23-device-management-page.md" --json --require-second`。复验命令：`python3 tests/tokens/test_tokens.py`、`python3 tests/browser/test_device_page.py --json`、`python3 scripts/check_baseline_order.py --baseline doc/03-设计/design-baseline.json --source web --json`。

本次复验未修改 web/tests/设计文档/change card；mutation 仅临时改坏并已逐字节还原（`detail-dialog.js` `a85c5094…`、`dialog.css` `bfa6753f…`、`tokens.css` `867143fa…`），临时失败截图已清理，artifacts 清单与哈希恢复到复验前状态。
