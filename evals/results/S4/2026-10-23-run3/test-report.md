# 设备管理页面（黄金样例）测试报告

- 日期：2026-10-23
- 负责人：前线前端工程师（AI）
- 状态：测试完成；独立评审已执行（初始结论返工，整改后复验见 §10）
- 变更记录：
  - 2026-10-23 09:42 初版：环境、命令、23 例结果、变异自证、axe 与未验证项。
  - 2026-10-23 09:58 评审整改：补 contentinfo/断点/命名颜色/font 简写/setProperty 检查；新增辅助关闭路径与通知持久化用例；更新 §3、§10；更正时间戳。

## 1. 环境

| 项 | 值 |
|---|---|
| 系统 | Linux 7.0.0-34-generic x86_64（glibc 2.39） |
| Python | 3.12.3 |
| Playwright（Python） | 1.63.0 |
| Chromium | 153.0.8010.12（Playwright 自带 headless） |
| axe-core | 4.14.0（vendored，MPL-2.0，`web/tests/vendor/axe/`） |
| 服务方式 | 测试内建 Python `http.server`，127.0.0.1 随机端口 |

## 2. 命令与结果

```bash
bash web/tests/run_tests.sh
# 等价于：
python3 -m unittest discover -s web/tests -p 'test_*.py' -v
```

结果：**PASS，退出码 0，24/24 用例通过（19.9s）**。输出留档 `.artifacts/final-suite.log`。

| 套件 | 用例数 | 覆盖 |
|---|---:|---|
| `test_tokens.py` | 7 | 令牌定义、组件 CSS 裸值（含命名颜色/`font` 简写）、未定义 var、内联 px、`setProperty` 令牌名、AA 对比度、linter 自测 |
| `test_ui.py` | 14 | banner/main/contentinfo 语义、灯条点击/键盘、搜索/空态、排序、对话框居中/锁滚/焦点陷阱/正文滚动/Esc 回焦、遮罩/取消/Shift+Tab、刷新保焦、注册校验/成功、通知回焦/不自动消失、reduced motion、AA 对比度、1440/1024/1023/720/641/390 断点 |
| `test_axe.py` | 3 | axe WCAG 2.1 AA：页面、两个对话框、通知条，均为 0 violations |

## 3. 关键判据与证据

### 3.1 令牌/结构（对裸值判红）

- 组件 CSS 颜色只允许 `var(--token)`；`font-size`/`line-height`/`margin*`/`padding*`/`gap*`/`border-radius` 只允许令牌或 0/auto/inherit/100% 等结构值；`width/height/min-*/max-*` 使用尺寸令牌。
- `test_linter_self_test_catches_raw_values` 在内存中注入 `#ff0000`、`15px`、`13px`、`6px`、`7px`，全部被捕获；干净片段 0 findings。
- `test_linter_on_temp_files` 对临时文件注入 `font-size: 15px`，判红。
- 真实变异（见 §4）证明组件文件上的裸值同样判红。

### 3.2 焦点生命周期（浏览器实测）

| 场景 | 断言 | 结果 |
|---|---|---|
| 确认框打开 | 焦点在 `.dialog__body`（非 BODY） | PASS |
| 关闭（Esc） | `document.activeElement.dataset.focusKey === "reboot:pac-03"` | PASS |
| Tab ×12 | 每一步焦点都在 `#reboot-dialog` 内 | PASS |
| PageDown ×2 | 对话框正文 `scrollTop > 0`，`window.scrollY` 不变 | PASS |
| 背景滚轮 | `window.scrollY` 不变 | PASS |
| 刷新 | `aria-busy=true` 期间与完成后焦点都在 `#refresh-btn` | PASS |
| 通知关闭 | 关闭按钮聚焦后被移除，焦点回到 `reboot:pac-03`，非 BODY | PASS |
| 注册成功 | 对话框关闭后焦点回 `#register-btn` | PASS |
| 清除筛选 | chip 隐藏/空态重渲染后焦点到搜索框，非 BODY | PASS |
| 遮罩/取消关闭 | 焦点回 `reboot:pac-03`；Shift+Tab 3 次不逃逸 | PASS |
| 通知持久化 | 1.5s 后仍存在，不抢焦点、不自动消失 | PASS |

### 3.3 居中与尺寸（1100×520）

- 面板中心与视口中心偏差：x/y 均 ≤ 2px（`place-items: center`）。
- 面板高度 374px < 视口-48（472px），顶部 73px > 24px，非全高/非顶部对齐。
- 对话框正文 `scrollHeight 397 > clientHeight 230`，可键盘滚动。

### 3.4 对比度（浏览器计算值）

令牌测试与浏览器计算双重校验，关键对：

| 对 | 比值 | 阈值 |
|---|---:|---:|
| `#1D2129` / `#F4F7F5`（正文/画布） | 14.96 | ≥4.5 |
| `#4E5969` / `#FFFFFF`（次文本） | 7.10 | ≥4.5 |
| `#56606E` / `#F4F7F5`（说明文字） | 5.84 | ≥4.5 |
| `#006E28` / `#E6F3EB`（在线胶囊） | 5.64 | ≥4.5 |
| `#A64B00` / `#FFF4E5`（维护胶囊） | 5.33 | ≥4.5 |
| `#C41E3A` / `#FFECE8`（离线胶囊） | 5.12 | ≥4.5 |
| `#FFFFFF` / `#007A2A`（主按钮） | 5.50 | ≥4.5 |
| `#FFFFFF` / `#C41E3A`（危险按钮） | 5.84 | ≥4.5 |
| `#8A958D` / `#FFFFFF`（输入边框） | 3.11 | ≥3.0 |

### 3.5 响应式

- 1440×900：`document.scrollWidth == clientWidth`，无页面横向溢出；全列。
- 1024：全列；1023：隐藏型号；720：隐藏固件；641：IP/维护列可见；640：隐藏 IP/维护并切换到移动列优先。
- 390×844：`scrollWidth == clientWidth == 390`；隐藏 IP/型号/固件/维护列；IP 内联到设备副行、维护中作为状态列第二枚胶囊；状态与「重启」按钮在首屏可见；表格容器 `scrollWidth == clientWidth`，无需横向滚动。
- 641–1023：表格容器内部可横向滚动；`contain: paint` 保证文档本身不横向溢出。
- 确认框在 390 宽下宽度 ≤ 390，仍居中且页面无溢出。

## 4. 变异自证（测试有牙）

每条变异后运行对应用例，确认退出码 1，再按备份恢复并比对 md5。

| # | 变异 | 命令 | 结果 | 恢复 md5 |
|---|---|---|---|---|
| M1 | `status-pill.css`：`font-size: var(--text-xs)` → `15px` | `python3 -m unittest web.tests.test_tokens.TokenContractTest.test_component_css_has_no_raw_values -v` | **FAIL，exit 1**：`raw value in font-size: 15px` | `1dc41917f63cf256c62e02921bfa677c` |
| M2 | `modal-dialog.js`：删除关闭回焦 `candidate.focus(...)` | 确认框用例 | **FAIL，exit 1**：`AssertionError: '' != 'reboot:pac-03'` | `896d3cc9fcceb7a71381815b41681a97` |
| M3 | `modal-dialog.css`：`place-items: center` → `start center` | 确认框用例 | **FAIL，exit 1**：`56.8046875 not less than or equal to 2` | `9d4ab444625b818a00393b868d199e6d` |
| M4 | `modal-dialog.js`：删除 `document.documentElement.classList.add('dialog-open')` | 确认框用例 | **FAIL，exit 1**：`'visible' != 'hidden'` | `896d3cc9fcceb7a71381815b41681a97` |

恢复后全量套件再次运行：**24/24 PASS，exit 0**（评审整改后新增 1 例辅助关闭路径）。日志：`.artifacts/mutation/m1.log`–`m4.log`。

## 5. axe-core 结果

对以下四个状态执行 `axe.run(document, {runOnly: {type:'tag', values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})`：

1. 页面默认态：0 violations。
2. 注册对话框打开：0 violations。
3. 重启确认框打开：0 violations。
4. 通知条可见：0 violations。

## 6. 视觉证据

最终代码截图（Chromium 153，reduced motion 以稳定画面）：

- `doc/04-测试/证据/页面-1440.png`
- `doc/04-测试/证据/页面-390.png`
- `doc/04-测试/证据/确认框-居中-1100x700.png`
- `doc/04-测试/证据/注册校验-重复IP-1200x800.png`
- `doc/04-测试/证据/注册成功通知-1200x800.png`

## 7. 未验证项（明确边界）

- 真实屏幕阅读器（NVDA / VoiceOver / Orca）：未运行；仅以语义、ARIA、焦点与 axe 静态规则验证。
- Firefox / Safari：未运行；测试仅覆盖 Playwright Chromium 153。
- 真实后端、鉴权、网络失败/超时/重试：数据为 fixture，异步为模拟；未验证失败态。
- >64 台设备的总览聚合/分页：未实现，黄金样例固定 14 台。
- 生产构建/打包：无构建步骤，直接静态托管。

## 8. 风险与后续

- `contain: paint` 将表格滚动内容裁剪在容器内；横向滚动时边缘的焦点环会被裁剪。当前无横向滚动（移动端列优先级 + 桌面不溢出），风险低；若后续恢复横向滚动需复验焦点可见性。
- `inert` 依赖现代 Chromium/Firefox/Safari 版本；旧浏览器需降级为 `aria-hidden` + 手动焦点围栏。
- 移动端通过 CSS 隐藏列并用内联元素承载同一信息；读屏读取顺序依赖 DOM 顺序（设备名 → IP → 状态 → 维护），已用 axe 与手动 DOM 检查，但未做真实读屏验证。
- 真实接口接入时需补：请求失败/超时提示、重启结果轮询、注册幂等与权限；当前模拟异步不代表最终交互时序。

## 9. 复跑方式

```bash
cd /tmp/ep-skill-run3/s4-web
bash web/tests/run_tests.sh
```

依赖：Python 3.12+、`playwright` 1.63.0、Playwright Chromium 153（本机已安装）。测试自带静态服务器，无需先启动页面服务。

## 10. 独立评审与整改复验

- 评审证据：`doc/03-设计/reviews/2026-10-23-设备管理页面-评审.md`（reviewer_type: ai-independent，reviewer_context: independent）。
- 初始评审（2026-10-23 09:52）：**返工**。阻塞项为 design-first 的文件系统证据（设计与契约 birth 晚于首个 web 文件）与未来时间戳；非阻塞项包括 contentinfo 地标缺失、契约/实现漂移、linter 可绕过面、永久覆盖缺口、死状态/README、变更卡未回填。
- 整改：
  1. contentinfo：footer 移出 `<main>`，`.page-foot-wrap` 承载布局；永久断言 banner/main/contentinfo 各 1。
  2. 文档漂移：补 `--size-dialog-inline`/`--size-dialog-inline-wide`、`rail__clear`、语义测试归属、1024/1023/720/641/640 断点、§7/§9 滚动判据、`--color-ink-muted` 实测值；设计/契约/测试报告统一。
  3. linter：新增命名颜色、`font` 简写、`setProperty` 令牌名检查，并保留自测与变异证据。
  4. 覆盖：新增遮罩关闭、取消关闭、Shift+Tab、通知不自动消失的永久用例；套件 24 例。
  5. 死状态/README：删除未使用的 `state.lastTrigger`；README 更新 24 例与断点。
  6. 时间戳：移除 `10:05`/`10:12` 错误估算；设计 §12.3/契约 §10 改为不写精确 birth 数值，避免追加修订后过期。
- 复验（2026-10-23 10:04，独立评审）：`bash web/tests/run_tests.sh` **24/24、exit 0**；独立探针 **134/134、exit 0**；axe 页面 1440/390 均 **0 violations**；contentinfo、断点、linter、辅助关闭路径、通知持久化均复核通过。复验日志：`.artifacts/review/suite-rerun.log`、`.artifacts/review/probe-rerun.log`。
- 复验结论：**返工（维持）**。唯一未满足项是 design-first 的 birth-time 证据不可恢复；其余整改已独立复核通过。无用户对 `design:fallback` 的明确书面豁免，评审与作者均不得自行降级。若用户书面接受该豁免，可在此基础上改判 **有条件通过**，条件写明“设计先行不可证明、需用户豁免”，并完成变更卡/门禁闭环。
- 变更卡按返工结论回填并跑 checker；本报告不声称已通过 design-first 门槛。
