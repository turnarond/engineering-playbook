# S4 with-skill 第 4 轮（2026-10-23，Skill 0.1.3 + 设计冻结基线）

- 沙箱：`/tmp/ep-skill-run4/s4-web`
- 判定（fresh-context judge）：**PASS**（独立 reviewer 最终结论：通过；judge 6/6 must-pass）
- 目的：验证 `freeze_baseline.py` / `check_baseline_order.py` 能否让 design-first 可证。

## 关键证据

- 设计计划 `10:51`、变更卡/契约 `10:52`；**design-baseline 冻结 `10:52:38`**；首个 web 文件（字体）`10:53:19`。baseline 早于全部 `web/**` 与 `tests/**`。
- `baseline-order-web.json`：`ok:true`，earliestSource `web/fonts/ibm-plex-sans-latin-400-normal.woff2`；设计计划 md5 与基线一致（未改写），契约 §6 v1.1 为 append-only（前 20154 字节 md5 与基线一致）；仅契约/卡变更为 WARN。
- `checker-change-card.json` / `checker-review.json`：均 `ok:true`；评审结论“通过”，7 项首轮条件全部独立复验。
- `tests/tokens/test_tokens.py` 10/10；`tests/browser/test_device_page.py --json` 24/24（B01–B23 + B07b），exit 0。
- a11y：banner/contentinfo 四态均为 1；确认弹窗纳入 axe（四上下文 0 violations）；触控 36/44px、间距 8px；详情正文焦点环 solid 2px `#009530`；组筛选 B23 永久用例；AddDevice 提交中态/焦点保持。
- 独立 reviewer 首轮 7 项条件（弹窗 banner 复制、确认弹窗 axe、组筛选测试、触控/间距、焦点指示、契约 §6、card 回填）全部关闭；三组 mutation 先红后绿并逐字节还原。

## 残余（已记录）

- 仅 Chromium headless；真实屏幕阅读器（NVDA/JAWS/VoiceOver）与 Firefox/Safari 未验证。
- 无真实后端：AddDevice 400ms 为模拟，Confirm 失败态待后端；无真实网络失败/超时注入。
- axe 只判 violations，唯一 incomplete 是排序箭头（aria-hidden 装饰，状态由 `aria-sort` 承载）。
- 契约 §4 文件树/头部版本为冻结原文，§6 v1.1 追加覆盖；低风险文档偏差。
- **TDD 自述过度声明**：卡片写 `tdd:深`，但浏览器测试 birth `11:34` 晚于实现 `11:14`，最早保存的浏览器运行已是 22/22 绿；RED 没有保存产物。S4 场景 must-pass 是 design-first，不是测试先行，故不判 FAIL；该 TDD 证据链按“未独立取证”记录，review 清单已补“post-hoc green 不算 TDD 证据”。

## 结论

**PASS**：0.1.3 的冻结基线机制解决了 design-first——即使设计/契约/卡在实现后被追加修订，`check_baseline_order.py` 仍用冻结捕获时间与 md5 证明“设计先于首个组件”。judge 6/6 must-pass；24/24 + 10/10、a11y/确认框/触控/焦点均有永久测试并通过 mutation 检出力。剩余为已记录的环境/后端/文档偏差，以及 `tdd:深` 自述的 RED 证据缺口。
