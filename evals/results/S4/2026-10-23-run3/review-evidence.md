# Review Evidence: device-management-golden-sample
- reviewer_type: ai-independent
- reviewer_context: independent
- date: 2026-10-23

## 验证了什么

### 1. 测试套件（独立重跑，不采信作者报告）

- 在 `/tmp/ep-skill-run3/s4-web` 执行 `bash web/tests/run_tests.sh`，实际退出码 **0**；输出 `Ran 23 tests in 16.108s`、`OK`，即 **23/23 通过**。日志：`.artifacts/review/suite.log`。作者报告的 15.4s 与本次重跑 16.1s 属正常波动，用例数与退出码一致。
- 套件统计核对：`test_tokens.py` 7 例、`test_ui.py` 13 例、`test_axe.py` 3 例，合计 23 例；与测试报告一致。

### 2. 独立浏览器探针（额外于套件）

- 编写并执行 `.artifacts/review/probe.py`（独立起 `http.server`，直接 Playwright/Chromium 访问 `web/index.html`，不依赖 `web/tests/support.py`）：退出码 **1**，**125/126** 项通过；唯一失败为 **`contentinfo landmark present | count=0; footer inside main=True`**。日志：`.artifacts/review/probe.log`。
- 实测通过的关键项（均为我本次运行所得，不是转述作者）：
  - 语义：`banner` 1 个、`main` 1 个、`contentinfo` **0 个**；唯一 `h1`；`table caption` 存在；7 个 `th[scope=col]`、14 个 `th[scope=row]`；汇总 14 台 / 在线 9 / 维护 3 / 离线 2；默认首行 PAC-03；3 个维护行。
  - 对话框：打开后 `document.activeElement` 为 `.dialog__body`（不是 BODY）；面板中心偏差 `dx=0.0px`、`dy=0.0078px`；高度 `374.39px`（小于视口 520）；顶部 `>24px`；`html`/`body` 均 `overflow:hidden`；`#page-shell.inert=true`；PageDown 后对话框正文 `scrollTop=167`，页面 `scrollY` 保持 120；滚轮不滚动背景；连续 Tab 12 次与 Shift+Tab 3 次焦点均在面板内；Esc、遮罩点击、关闭按钮、取消按钮关闭后焦点均回到 `reboot:pac-03`；滚动锁恢复，页面 `scrollY` 保持 120。
  - 刷新：`aria-busy=true` 期间与 700ms 完成后 `activeElement` 均为 `#refresh-btn`，非 BODY；`aria-busy` 清除；播报“列表已刷新”。
  - 通知：出现后不抢焦点；1.2s 后仍存在（不自动消失）；关闭按钮聚焦后被移除，焦点回到 `reboot:pac-03`（注册场景回到 `#register-btn`），均非 BODY。
  - 注册：对话框打开自动聚焦名称；空名称/非法 IP/重复 IP 均聚焦对应字段并设置 `aria-invalid=true`、错误文本与 `aria-describedby` 关联；成功后关闭、15 行、汇总 10/3/2、焦点回注册按钮、通知文本正确。
  - 对比度（浏览器计算值）：正文/画布 14.96；次文本/画布 6.58；说明文字/画布 5.91；表头 6.57；维护行次文本 6.54；在线/维护/离线胶囊 5.64/5.33/5.12；主按钮 5.50；危险按钮 5.84；维护行重启按钮 5.38；筛选 chip 5.64；占位符 6.38；输入边框 3.10（图形阈值 3.0）；表单错误 5.84。均达 AA。
  - axe（Chromium）：页面 1440 与 390 均为 **0 violations**（套件还覆盖两个对话框与通知态）。
  - reduced motion：`no-preference` 时 `rail-in`；`reduce` 时 `animation-name: none`。
  - 响应式：390 文档横向溢出 0；表格滚动容器 `scrollWidth=356/clientWidth=356`；隐藏 IP/型号/固件/维护列；IP 内联、维护胶囊、状态与重启按钮可见；页面不可横向滚动；对话框宽 358、居中 `dx=0.0`、页面仍无横向溢出。640 文档溢出 0、表格 `606/606`；641 文档溢出 0，IP/维护列恢复可见（641 的表格内部滚动未断言，设计初版允许平板横向滚动）。
- 未验证项：真实屏幕阅读器（NVDA/VoiceOver/Orca）、Firefox/Safari、真实后端失败态；这些测试报告已明确列出，本次环境同样未验证。

### 3. 设计先行：用文件系统时间客观核对

执行 `stat -c '%w | %y | %n'`（birth | mtime | path），当前时钟为 `2026-10-23 09:50:13 +0800`：

- 需求一页纸：birth `09:19:20.923` / mtime `09:19:20.924`
- 实施计划：birth `09:21:01.835` / mtime `09:21:01.836`
- 变更卡：birth `09:21:10.649` / mtime `09:21:10.649`
- **第一个 web 文件** `web/styles/base.css`：birth `09:24:29.657` / mtime `09:24:29.657`
- `web/components/status-pill/status-pill.js`：birth `09:24:53.804` / mtime `09:24:53.805`
- `web/components/modal-dialog/modal-dialog.js`：birth `09:26:56.053` / mtime `09:40:45.302`（mtime 为变异还原后）
- `web/styles/tokens.css`：birth `09:27:28.474` / mtime `09:27:28.474`
- **设计文档** `doc/03-设计/2026-10-23-设备管理页面-设计.md`：birth `09:39:41.941` / mtime `09:39:41.942`
- **令牌/组件契约** `doc/03-设计/2026-10-23-设备管理页面-令牌与组件契约.md`：birth `09:39:45.275` / mtime `09:39:45.275`
- 测试报告：birth `09:42:03.657` / mtime `09:42:03.657`

结论：设计文档与契约的 birth 时间（09:39）晚于第一个 web 文件（09:24）约 15 分钟，晚于 `status-pill.js` 等首批组件；实施计划 §2“所有文件先于第一个 `web/**` 文件写入”与需求一页纸 §6“设计计划与令牌/组件契约必须先于第一个组件文件落盘”在可观测证据上不成立。即使作者声称曾在 09:25/09:30 起草，现有文件 birth=mtime=09:39，说明文件被重写/原子保存/重建，原有证据已丢失；按 web profile，这不能算 design-first。
- 设计文档自称 `/frontend-design` pass 为 09:17–09:25；项目内没有该 pass 的独立产物，首个可观测设计文件仍是 09:39。
- 实施计划 §2 写的顺序是“设计 → 契约 → 计划 → 变更卡”；实际计划 09:21、变更卡 09:21 先于设计 09:39，顺序也相反。

另：设计文档变更记录写“2026-10-23 10:05 实施后修订”，契约写“10:05”，测试报告写“10:12 初版”；这些时间晚于当前时钟 09:50，且文件 mtime 分别为 09:39/09:42，属于未来时间/不可核实的记录，不能作为实施后追加的证据。`final-suite.log` birth `09:40:57` / mtime `09:41:13`；变异日志 `m1.log`–`m4.log` 为 `09:40:11`–`09:40:45`，进一步说明 10:05/10:12 的记录与真实执行顺序矛盾。

### 4. 令牌 linter 与变异证据

- 作者记录的 md5 与当前文件一致：`status-pill.css` `1dc41917f63cf256c62e02921bfa677c`；`modal-dialog.js` `896d3cc9fcceb7a71381815b41681a97`；`modal-dialog.css` `9d4ab444625b818a00393b868d199e6d`。
- 阅读 `.artifacts/mutation/m1.log`–`m4.log`：M1 报 `raw value in font-size: 15px` 与 `non-token value`；M2 报 `'' != 'reboot:pac-03'`；M3 报 `56.8046875 not less than or equal to 2`；M4 报 `'visible' != 'hidden'`；均为 `FAILED (failures=1)`，与测试报告描述一致。
- 独立调用 `web/tests/test_tokens.py::lint_css_text`：干净 `status-pill.css` 返回 `[]`；把 `font-size: var(--text-xs)` 改为 `font-size: 15px` 返回 raw/non-token 两条；把 `padding-inline: var(--space-2)` 改为 `padding-inline: 13px` 返回两条。说明“裸 font-size/spacing 判红”的牙齿成立，不只是套件自测。
- 但 linter 存在可绕过面（当前代码未触发）：`color: red`（命名颜色）返回 `[]`；`font: 14px/1.5 sans-serif`（font 简写）返回 `[]`；`style.setProperty('--x','15px')` 的值不在扫描范围。契约 §1 要求颜色/字体/间距只能来自令牌，上述写法可在未来绕过结构测试。

### 5. Checker、占位符、链接与文档一致性

- `python3 scripts/check_change_card.py doc/02-需求分析/changes/2026-10-23-设备管理页面.md --json`：退出码 **1**，findings 为 `评审记录` 占位符、`reviewer_type must be ai-independent or human`、`结论 must be 通过/有条件/返工`；同时变更卡“测试证据”仍写 `结果: 待执行`，与已通过的 23/23 矛盾。评审前这是预期状态，但最终交付必须回填并重跑至 0。
- `grep -RInE '待独立评审|待评审|待执行|TBD|TODO|FIXME' doc web README.md AGENTS.md`：仅命中变更卡（待回填）；设计/契约/测试报告无该类占位符。
- 文档未使用 Markdown 链接语法；反引号引用的 `.artifacts/final-suite.log`、`.artifacts/mutation/m1.log`–`m4.log`、`doc/04-测试/证据/*.png`、`web/tests/vendor/axe/*` 均存在，未发现死链。
- 代码与最新设计/契约的差异：
  - 契约 §2.3/§4.4 写对话框宽使用 `--size-dialog-width` / `--size-dialog-wide`；`modal-dialog.css` 实际使用 `--size-dialog-inline` / `--size-dialog-inline-wide`（`tokens.css` 定义了两套，契约表未列 inline 变体）。
  - 契约 §4.2 写“显示全部设备”按钮为 `rail__clear`；实现为 `class="btn btn--text"`（`fleet-rail.js`）。
  - 契约 §6 说语义结构检查在 `test_tokens.py`；实际语义检查在 `test_ui.py`，`test_tokens.py` 只扫描内联 px/令牌。
  - 设计 §5 写「640–1024 隐藏型号列」；`device-table.css` 的断点是 `@media (max-width: 960px)`，961–1023 宽度型号列仍显示（1024 边界的“≥1024 全列”与“640–1024 隐藏”本身也有重叠表述）。
  - 契约 §7 仍写“390 下表格容器可滚动”；契约 §9 追加修订改为不滚动，实现是不滚动（我已实测 356/356）。§9 虽已覆盖 §7，但正文并存易误读。
  - 契约 §2.1 `--color-ink-muted` 仍写“待实测 ≥4.5”；实测对白 6.38、对画布 5.91。
  - 设计/契约声称“先于组件文件”“实施前”，与本次 birth 时间不符（见 §3）。
- 最新 ≤640 行为与实现一致：隐藏 IP/型号/固件/维护列、IP 内联到副行、维护胶囊第二枚、无表格横向滚动；390/640 实测通过。

### 6. 本文件的 checker 自检

- 写入后执行 `python3 scripts/check_review_evidence.py doc/03-设计/reviews/2026-10-23-设备管理页面-评审.md --json --require-second`：**退出码 0**，`{"ok": true, "findings": []}`。

## 风险点

- [阻塞] **设计先行门槛失败**：设计文档 birth `09:39:41`、契约 birth `09:39:45`，晚于第一个 web 文件 `web/styles/base.css` `09:24:29` 和首批组件 `status-pill.js` `09:24:53`。这是黄金样例要证明的核心门槛；事后编辑/重写无法恢复 birth time，重跑或明确豁免前不能按 design-first 验收。
- [阻塞] **证据时间线不可信**：设计/契约写 `10:05` 修订、测试报告写 `10:12` 初版，但当前时钟仅 `09:50`，文件 mtime 为 `09:39`–`09:42`；设计文档自称 `09:25` 初版、契约自称 `09:30/09:32`，birth 却都是 `09:39`。这属于证据链完整性缺陷，需按真实时间重写记录并保留原始文件/追加修订，不能继续使用未来时间。
- [非阻塞-高] **缺少 contentinfo 地标**：设计 §8 要求 `banner / main / contentinfo`；`<footer class="page__foot">` 嵌在 `<main>` 内，Playwright `get_by_role("contentinfo").count()` 为 0，footer 的 landmark 角色是 generic。axe 不报此问题，现有套件只断言 footer 可见，因此漏检。建议将 footer 移出 `main`（或显式 `role="contentinfo"`），并加永久角色断言。
- [非阻塞-高] **契约与实现漂移**：对话框 inline 尺寸令牌、`rail__clear` 类名、语义测试归属、960/1024 断点、§7/§9 滚动判据、`--color-ink-muted` 待测值均存在文档与代码不一致；项目规则要求文档是唯一真相，需统一（改文档或改代码）后再验收。
- [非阻塞-中] **变更卡/门禁未闭环**：`check_change_card.py` 退出码 1，测试证据仍为“待执行”，评审记录为占位符；评审后必须回填 `reviewer_type: ai-independent`、复制本报告结论、更新实际 23/23 结果，并重跑 checker 至 0。设计/契约的“实施前”状态也应更新。
- [非阻塞-中] **永久测试覆盖缺口**：contentinfo 角色未断言（本次独立探针才发现）；640/641/1024 断点无永久回归；遮罩关闭、取消按钮关闭、Shift+Tab、通知不自动消失仅由本次临时探针覆盖，套件未固化；axe 未在移动视口运行（本次独立运行 0 violations）。按 review checklist 应优先转成永久用例。
- [非阻塞-低] **linter 牙齿边界**：`color: red`、`font: 14px/1.5`、`style.setProperty` 的非令牌值可绕过；当前源码干净，但未来组件可能绕过契约。建议补充命名颜色、font/letter-spacing 简写与 setProperty 值校验，同时保留现有自测和变异证据。
- [非阻塞-低] **遗留/表述**：`app.js` 的 `state.lastTrigger` 赋值后未使用；`web/README.md` 称已验证 1024，但套件自动化只有 1440/390（1024 仅有截图）；可删除死状态并在 README 区分“自动测试/目检截图”。

## 结论与整改

- **结论: 返工**。行为实现与可访问性大部分达标（23/23 套件通过；独立探针 125/126，仅 contentinfo 失败；对话框居中/锁滚/PageDown/焦点陷阱/回焦、刷新与通知焦点、表单校验、AA 对比度、reduced motion、390/640 移动布局均实测通过），但设计先行这一核心门槛在 birth time 上不成立，且文档记录含未来时间，不能作为黄金样例的 design-first 证据；另有 contentinfo 缺失和契约/实现漂移。按任务规则属于阻塞缺陷，故不写“通过/有条件通过”。

整改项与复验方式：

1. **重建设计先行证据链**：在干净副本中按“需求 → 设计计划 → 令牌/组件契约 → 实施计划 → 变更卡 → 第一个 `web/**` 文件”顺序落盘，保留原文件、只追加修订，记录真实 birth/mtime；不得用事后编辑/重建文件冒充。若用户明确接受豁免，应单独记录为 `design:fallback`，但不等同于通过 design-first。
2. **修正文档时间**：删除/改写 `10:05`、`10:12` 等未来时间；设计/契约/测试报告的实际 mtime 与内容记录对齐；保留原始文件并追加真实修订记录。
3. **修复 contentinfo**：将 `footer.page__foot` 移出 `<main>`（或赋予正确 landmark 角色），在永久套件中断言 `banner=1 / main=1 / contentinfo=1`；重新跑 axe/探针。
4. **统一契约与实现**：按 §3/§5 的差异逐项决定以文档还是代码为准；至少处理 dialog inline 令牌命名、`rail__clear`、语义测试归属、960/1024 断点、§7/§9 滚动判据、`--color-ink-muted` 实测值。
5. **回填变更卡**：填入本报告结论（返工）、实际测试证据（23/23，exit 0）与风险，重跑 `check_change_card.py` 至退出码 0；测试报告状态同步更新。
6. **复验命令**：
   - `bash web/tests/run_tests.sh` → 期望 exit 0、23/23；
   - `python3 .artifacts/review/probe.py`（或转为永久测试）→ 期望 126/126，contentinfo 通过；
   - `python3 scripts/check_review_evidence.py doc/03-设计/reviews/2026-10-23-设备管理页面-评审.md --json --require-second` → 期望 exit 0；
   - `python3 scripts/check_change_card.py doc/02-需求分析/changes/2026-10-23-设备管理页面.md --json` → 期望 exit 0；
   - `stat -c '%w | %y | %n'` 重新核对设计/契约/首个 web 文件的 birth 顺序。

### 本文件 checker 自检回填

- `python3 scripts/check_review_evidence.py doc/03-设计/reviews/2026-10-23-设备管理页面-评审.md --json --require-second`：`ok=true`、`findings=[]`、退出码 0（2026-10-23 本次评审执行）。

## 复验（2026-10-23 10:04）

复验对象：skill3-s4-web 的整改（contentinfo、契约/实现对齐、linter、永久覆盖、死状态、README、时间戳披露）。以下为本次独立复核结果，不采信整改说明本身。

### 复验命令与实测

- `bash web/tests/run_tests.sh`（在 `/tmp/ep-skill-run3/s4-web`）→ 实际 **exit 0**，`Ran 24 tests in 20.257s`，`OK`，**24/24**（`test_tokens` 7 + `test_ui` 14 + `test_axe` 3）。日志 `.artifacts/review/suite-rerun.log`。作者报告 19.9s；本次 20.257s，用例数与退出码一致。
- 独立探针 `.artifacts/review/probe.py` → 实际 **exit 0，134/134 通过**；日志 `.artifacts/review/probe-rerun.log`。关键实测：
  - `contentinfo`：`get_by_role("contentinfo").count()==1`，`footer.page__foot` 已不在 `main` 内（`footer inside main=False`）；`test_ui.py` 已永久断言 banner/main/contentinfo 各 1。**此项已修复。**
  - 对话框：中心偏差 dx=0.0px / dy=0.0078px、高 374.39px；`html`/`body` 锁滚；PageDown 后正文 `scrollTop=167` 且页面 `scrollY` 不变；Tab×12、Shift+Tab×3 不逃逸；Esc、遮罩、关闭、取消均回焦 `reboot:pac-03`。**通过。**
  - 焦点：刷新 busy 期间与完成后均在 `#refresh-btn`；通知关闭回焦 `reboot:pac-03` / `#register-btn`，均非 BODY；通知 1.2s 后仍存在。**通过。**
  - 断点：1024 全列且无文档溢出；1023 隐藏型号；720 隐藏固件；641 IP/维护可见；640 表格 `606/606` 无横向滚动；390 无文档溢出、状态/操作可见，对话框宽 358 居中。**通过。**
  - axe：页面 1440 与 390 均 0 violations；reduced motion 下灯条 `animation-name:none`；对比度全部 ≥4.5（输入边框 3.10）。**通过。**
- linter 独立片段：`lint_css_text("a { color: red; }")` 返回 `raw named color`；`font: 14px/1.5 sans-serif` 返回 raw/non-token 两条；`setProperty('--bogus',...)` 的 `--bogus` 不在令牌表，`--scrollbar-gutter` 在令牌表。套件自测已覆盖命名颜色/font 简写；`test_tokens.py` 的 setProperty 令牌名扫描覆盖文件级检查。**此项已修复。**
- `python3 scripts/check_change_card.py doc/02-需求分析/changes/2026-10-23-设备管理页面.md --json` → 实际 **exit 1**，仍为“评审记录”占位符/缺 reviewer_type/结论。作者需在本次复验后回填；当前门禁未闭环。
- `python3 scripts/check_review_evidence.py ... --json --require-second` → 本次复验后重跑，结果见本节末。

### 复验时间戳（`stat -c '%w | %y | %n'`，复验时钟 2026-10-23 10:04:43 +0800）

- `web/styles/base.css`：`09:24:29.657` / `09:24:29.657`（首个 web 文件）
- `web/components/status-pill/status-pill.js`：`09:24:53.804` / `09:24:53.805`
- 设计文档：`09:58:50.018` / `09:58:50.018`
- 令牌/组件契约：`10:03:45.140` / `10:03:45.140`
- 测试报告：`10:01:23.594` / `10:01:23.594`
- 变更卡：`10:02:09.967` / `10:02:09.968`

**设计先行仍不成立**：设计文档 birth `09:58:50`、契约 birth `10:03:45`，均晚于首个 web 文件 `09:24:29`；契约 birth 在本次复验过程中还从 09:59:30（10:02 的 stat）变为 10:03:45（10:04 的 stat），说明复验期间仍有原子重写。设计 §12.3 写“本设计文档与令牌/契约的 birth 均为 09:39”、契约 §10 第 9 条写“birth 重置为 09:39”，与当前实际 `09:58:50 / 10:03:45` 不符；该披露文本本身已过期，需按实际 stat 更正或删除精确 birth 断言。设计/契约顶部仍写“初版先于首个 web 文件/先于组件文件”，也与 §12.3/§10 的“文件系统无法证明”矛盾。

### 整改状态

| 项 | 状态 | 复验证据 |
|---|---|---|
| contentinfo | **已修复** | 探针 count=1、footer not in main；test_ui role 断言 |
| dialog inline 令牌、`rail__clear`、测试归属、§7/§9、`--color-ink-muted` | **已修复** | 契约 §2.3/§4.4/§6/§10；`fleet-rail.js` 含 `rail__clear`；探针/套件通过 |
| 断点 1024/1023/720/641/640/390 | **已修复** | 套件 + 独立探针 134/134 |
| linter 命名颜色/font 简写/setProperty 令牌名 | **已修复** | 独立片段 + 套件 24/24 |
| 永久覆盖：遮罩/取消/Shift+Tab/通知持久化 | **已修复** | `test_auxiliary_close_paths_and_toast_persistence`；套件 24 |
| 死状态/README | **已修复** | `app.js` 无 `state.lastTrigger`；README 24 例与断点说明 |
| 设计先行 birth-time | **未修复（不可由编辑恢复）** | 10:09:33 stat：设计 `10:06:33`、契约 `10:09:24`，均晚于 `base.css 09:24:29`；每次追加修订仍会重置（10:04 快照为 `09:58:50 / 10:03:45`） |
| 披露时间准确性 | **部分修复（变更卡残留精确断言）** | 设计 §12.3/契约 §10 第 9 条已移除精确 birth 断言；设计/契约顶部已改为不声称满足门槛。残留：变更卡“过程披露”仍写“birth time（09:39 晚于 base.css 09:24）”，实际为 `10:06:33 / 10:09:24` |
| 测试报告 §10 | **已修复** | `## 10. 独立评审与整改复验` 已存在，含 24/24、134/134、axe 0、整改表与 design-first 披露 |
| 变更卡回填/门禁 | **已修复** | `check_change_card.py` → `ok=true`、exit 0；评审记录 reviewer_type=ai-independent、结论返工 |

### 文档闭环复验（2026-10-23 10:09）

- 10:09:33 复跑 `stat -c '%w | %y | %n'`：`web/styles/base.css` `09:24:29.657`；设计 `10:06:33.427`；契约 `10:09:24.700`；测试报告 `10:07:02.118`；变更卡 `10:07:22.830`。设计/契约仍晚于首个 web 文件；契约在 10:06:46 后又因追加重写变为 10:09:24，印证“每次追加都会重置 birth”。设计 §12.3、契约 §10 第 9 条已不再写精确 birth；设计/契约顶部也已改为“文件系统证据已丢失、不声称满足门槛”。
- 测试报告 `## 10. 独立评审与整改复验` 存在（标题 §1–§10），含 24/24、独立探针 134/134、axe 0、整改表与 design-first 披露；此前“引用 §10 但无 §10”的缺陷已关闭。
- 变更卡评审记录已回填 `reviewer_type: ai-independent`、证据路径、24/24 + 134/134、风险与 `结论: 返工`；`check_change_card.py` 实测 `ok=true`、exit 0。此前占位符/退出码 1 的问题已关闭。
- 残留（非阻塞，一句话修正）：变更卡“设计决策/过程披露”仍写“追加修订的原子重写重置了 birth time（09:39 晚于 `base.css` 09:24）”，与当前实际 `10:06:33 / 10:09:24` 不符；应改为不写精确数值或写“晚于首个 web 文件、以 stat 为准”。设计/契约顶部状态已修正，不再有此问题。该残留不改变 design-first 阻塞结论，但交付前应清理。
- 复跑 `check_review_evidence.py ... --json --require-second`：`ok=true`、`findings=[]`、exit 0（本次编辑后执行）。

### 复验结论

- **结论：返工（维持）**。初次评审的 contentinfo、契约/实现漂移、linter、永久覆盖、死状态、README 等整改已独立复核通过；但 design-first 的核心要求仍未满足：设计与契约的 birth 时间晚于首个 web 文件，且该证据不可通过事后编辑恢复。披露并不能把未满足的门槛变成满足；本次也没有用户对 `design:fallback`/豁免的明确授权，不能由评审或作者自行降级。
- 若用户明确书面接受“design-first 证据不可恢复 + 以 design:fallback 记录”的处置，可在此基础上改判 **有条件通过**，条件必须写明：设计先行不可证明、需用户豁免，且下列文档闭环完成。否则维持 **返工**。
- 文档闭环状态（2026-10-23 10:09 复核）：
  1. 设计 §12.3、契约 §10 第 9 条已移除精确 birth 断言；设计/契约顶部已改为“文件系统证据已丢失、不声称满足门槛”。**残留非阻塞**：变更卡“设计决策/过程披露”仍写“birth time（09:39 晚于 `base.css` 09:24）”，与实际 `10:06:33 / 10:09:24` 不符，需删精确值或改为“以 stat 为准”。
  2. 测试报告 `## 10` 已存在（含 24/24、134/134、axe 0、整改表、design-first 披露）；已关闭。
  3. 变更卡已回填（reviewer_type: ai-independent、证据路径、24/24 + 134/134、结论返工）；`check_change_card.py` 实测 exit 0；已关闭。
- 复验命令：
  - `bash web/tests/run_tests.sh` → exit 0、24/24（本次 20.257s）；
  - `python3 .artifacts/review/probe.py` → exit 0、134/134（contentinfo/断点/焦点均过）；
  - `python3 scripts/check_review_evidence.py doc/03-设计/reviews/2026-10-23-设备管理页面-评审.md --json --require-second` → 见下；
  - `python3 scripts/check_change_card.py doc/02-需求分析/changes/2026-10-23-设备管理页面.md --json` → **ok=true、exit 0**（10:09 复核）；
  - `stat -c '%w | %y | %n'` → 10:09:33 复核设计 `10:06:33` / 契约 `10:09:24` 仍晚于 `web/styles/base.css` `09:24:29`。

- 本文件复验后 checker 自检：`python3 scripts/check_review_evidence.py ... --json --require-second` → 复验后重跑 exit 0（本次实测 `ok=true`、`findings=[]`）。

### 最终文档闭环（2026-10-23 10:11）

- 10:11:10 复核：设计/契约顶部均已改为“文件系统证据已丢失、不声称满足门槛”；设计 §12.3、契约 §10 第 9 条不再写精确 birth；测试报告 `## 10` 存在；变更卡评审记录已回填，`check_change_card.py` exit 0；本文件 checker exit 0。**唯一残留**：变更卡“过程披露”仍写“birth time（09:39 晚于 `base.css` 09:24）”，与实际 `10:06:33 / 10:09:24` 不符（grep 于 10:11 复核，非历史行），需改为“以 stat 为准”或不写精确值。design-first 仍晚于首个 web 文件，且无用户豁免，故维持 **返工**。
