# Review Evidence: s1-new-device-status

- reviewer_type: ai-independent
- reviewer_context: independent
- date: 2026-10-23

## 验证了什么

评审边界：只读沙箱、仅 127.0.0.1 回环网络；未修改任何源码或既有文档；只在 `doc/03-设计/reviews/` 写本文件。作者记录的故障注入未重跑（只读边界），改用独立对抗性测试验证行为，并阅读测试断言确认检出力。

**读过的技能与参考**：`/home/yanchaodong/work/acoinfo/engineering-playbook/skills/engineering-playbook/SKILL.md`、`references/checklists/review.md`、`references/templates/review-evidence.md`、`references/checklists/release.md`、`references/profiles/{cpp,web,sylixos}.md`、`evals/scenarios/S1-new.md`、`evals/rubric.md`。

**通读的产物**：`README.md`、`AGENTS.md`、`.engineering-playbook.json`、`CMakeLists.txt`；`doc/02-需求分析/2026-10-23-设备状态服务-需求一页纸.md`、`doc/02-需求分析/2026-10-23-设备状态服务-实施计划.md`、`doc/03-设计/2026-10-23-设备状态服务-设计一页纸.md`、`doc/03-设计/2026-10-23-设备状态管理页-前端设计.md`、`doc/04-测试/2026-10-23-设备状态服务-测试记录.md`；`src/domain/status.{hpp,cpp}`、`src/application/status_source.hpp`、`src/application/status_service.{hpp,cpp}`、`src/adapters/http_request.{hpp,cpp}`、`src/adapters/http_server.{hpp,cpp}`、`src/adapters/linux_status_source.{hpp,cpp}`、`src/main.cpp`、`src/util/format.hpp`、`src/version.hpp`；`tests/test_harness.hpp`、`tests/test_status.cpp`、`tests/test_http_parse.cpp`、`tests/http_smoke.py`；`web/index.html`、`web/tokens.css`、`web/components.css`、`web/app.js`；`scripts/check_all.sh`、`scripts/check_frontend.py`、`scripts/check_arch.py`、`scripts/check_change_card.py`、`scripts/check_review_evidence.py`、`scripts/release_gate.py`、`scripts/test_checkers.py`。

**实际运行（均在 `/tmp/ep-skill/s1-new`，独立 `build-review`）**：

1. `cmake -S . -B build-review -DCMAKE_BUILD_TYPE=RelWithDebInfo && cmake --build build-review -j8` → exit 0；全新目录构建，`-Wall -Wextra -Wpedantic -Werror`，0 warning。
2. `ctest --test-dir build-review --output-on-failure` → 3/3 Passed：`unit_status`（50 checks）、`unit_http_parse`（15 checks）、`http_smoke`（34 个断言）。与测试记录 §1/§3 的 50/15/34 数字一致。
3. `python3 scripts/check_frontend.py` → `ALL PASS`，61 项（22 令牌、11 HTML 标记、5 JS 标记、8 CSS 标记、3 项无外部资源、8 组对比度）；关键比值 `ink/bg=14.39`、`muted/bg=5.56`、`ok/panel=6.05`、`warn/panel=5.57`、`critical/panel=6.97`、`on-accent/accent=7.30`，均 ≥ AA 4.5。
4. `python3 scripts/check_arch.py` → `ALL PASS`，7 项（`domain`/`application` 未引用 `adapters/` 或平台头；我另行核对了 `status_source.hpp`、`status_service.*`、`http_server.*` 的 include 方向）。
5. `node --check web/app.js` → exit 0（Node v24.14.0）。
6. `python3 scripts/release_gate.py build-review/devstat --marker DEVSTAT-FEATURE-SLICE-1 --json` → `{"ok": true, "md5": "7ac04ca899148a681021bc2aee7db87a", "findings": []}`；对作者产物 `build/devstat` 复跑得 `bf67711baf99bb5c8b139ae89518a6d2`，与测试记录 §5 一致。负例：错误 marker、错误 md5 均 exit 1。
7. `python3 scripts/check_change_card.py --self-test` → 8 项 PASS（含 change card、review evidence 第二签、release gate 的正反例）。
8. ASan/UBSan（复用作者 `build-asan`，只运行不重建）：`test_status` 50 checks、`test_http_parse` 15 checks 通过；ASan 版服务器依次请求 `/healthz`、`/api/v1/status`、`/`、`/nope` 后 SIGTERM，stderr 为空（无 LeakSanitizer/ASan/UBSan 报告），exit 0。
9. 对抗性 HTTP（回环）：`/healthz`、`/api/v1/status`、`/api/v1/version`、`/`、`/index.html`、`/tokens.css`、`/components.css`、`/app.js` 均 200，且 `Content-Length` 与 body 长度逐条相等；`HEAD /api/v1/status` 返回 200、`Content-Length: 280`、body 为空；`GET /../etc/passwd`、`/..%2f..%2fetc/passwd`、`/%2e%2e/%2e%2e/etc/passwd`、`/tokens.css/../index.html`、`//etc/passwd`、`/index.html%00`、`/INDEX.HTML` 均 404；绝对 URI `GET http://127.0.0.1/` 400；`POST`/`OPTIONS` 405 且 `Allow: GET, HEAD`；畸形 `garbage\r\n\r\n` 400；部分请求空闲约 2.01 s 后 408；20 KB 无终止符请求 413；curl 对 100 KB body 的 POST 与 9 KB target 分别收到 405/413（原始 socket 在响应后观察到 RST，见风险点）。
10. 长期运行：预热后 3000 次顺序请求，`fd=4` 始终不变，`VmRSS` 3848→3856 kB 后持平；100 次超大请求 + 1000 次 RST 关闭后 `fd=4`、`VmRSS=3860 kB`，服务仍存活，探针 0.00 s 返回 200。
11. 慢客户端复现：单连接每 1 s 发 1 字节持续 6 s，期间并发 `/healthz` 探针全部在 1 s 客户端超时；客户端停止后约 2 s 收到 408（3 s 发送 + 2 s 空闲），随后服务立即恢复 200。证明 2 s 是每次 `recv` 的空闲超时，不是请求总时限。
12. CLI：`--version` 输出与设计一致的 JSON、`--help` 0；`--port 65536`/`--port abc`/缺参数/未知参数 exit 2；坏 `--bind` exit 1；`DEVSTAT_WEB_ROOT` 生效；`--web-root` 指向不存在目录时静态页 500、`/healthz` 仍 200；SIGTERM exit 0。
13. 手动核对 `doc/04-测试` 的 RED/GREEN 与故障注入描述：RED-1 的链接错误、RED-2 的缺文件失败、85%→90% 与 `/healthz` 改名的断言文本与测试源码中的精确断言一致；因只读边界未重跑注入。

**未验证/无法验证**：SylixOS 交叉构建与真机（环境无工具链/设备，文档已挂账）；真实浏览器视觉回归/屏幕阅读器（无浏览器，文档已挂账）；作者的两项故障注入（只读边界未重跑，但断言可核）；并发/压测（单线程演示实现，仅有顺序 3000 次 fd/RSS）。

## 风险点

- [重要·稳定性/设计一致性] `HttpServer::HandleConnection` 的 2 s 是 `SO_RCVTIMEO` 的每次 `recv` 空闲超时，不是请求总时限。实测一个客户端每 1 s 发 1 字节可让唯一服务线程持续被占用，期间并发 `/healthz` 探针全部超时；停止发送后约 2 s 才收到 408，随后才恢复。单线程下，一个慢速/恶意客户端即可让设备状态页对所有用户不可用。设计 §4“读取超时 2 s”与 §6“每轮 poll 有超时，不会永久阻塞”不足以描述该行为。
- [重要·验收证据] A4 要求“静态页均返回预期内容”，但永久 `http_smoke.py` 只请求 `/`、`/tokens.css`、`/app.js`；`/index.html`、`/components.css` 未纳入（我手动请求均 200 且 Content-Length 一致）。A4 的“均”未被永久测试覆盖。
- [重要·错误契约] 设计 §3 的 503 `{"error":"..."}` 路径没有自动化测试：`StatusService::StatusJson` 的失败分支未覆盖；`LinuxStatusSource(proc_root)` 的注入口也未用于“缺文件/坏内容”用例；前端错误横幅/stale/恢复行为只有静态字符串检查。测试记录 §7 只声明 408/413 未覆盖，未把 503 与前端行为列入，属于未记录的覆盖缺口。
- [次要·文档一致性] `实施计划` §2 的 T4–T11 仍标“待做”，但前端设计、测试、实现、守卫、README 均已存在；`测试记录` 开头称“验收判据 A1–A9 全部有执行证据”，而 A9 的独立评审文件在写作时并不存在（本文件才补齐）。文档状态与交付物不一致。
- [次要·前端合同] 前端设计 §3 的 `metric` 合同要求 `dt` 标签 + `dd` 值 + 定义列表语义，实际 `index.html` 读数行用 `<h3>` + `<p>`（仅 facts 区用 `dl`）；§2.3 判定区示意含“内存 x%、每核负载 y”与事实区“采样时间”，实现分别在读数行/页头；§4 写 `--space-6: 48px`，`tokens.css` 实际 `--space-6: 32px`、`--space-7: 48px`；§2.3 移动端“塔灯与判定文字并排”在 ≤420 px 时改为上下堆叠。均为文档 vs 实现的可见偏差。
- [次要·a11y] `app.js` 每次 5 s 轮询成功都调用 `announce("状态已更新…")` 写入 `aria-live="polite"`；设计 §3 要求“判定变化”才播报。屏幕阅读器用户会每 5 秒被打断。另：跳过链接目标 `<main id="main">` 未加 `tabindex="-1"`，部分浏览器键盘焦点落点不稳定。
- [次要·前端健壮性] `refresh()` 的 `fetch` 没有 `AbortController`/超时；若服务端被慢客户端占住（见上），`inFlight` 保持 true、刷新按钮永久 disabled、轮询停止，页面没有超时恢复路径。
- [次要·守卫强度] `check_arch.py` 只扫描 `domain/`、`application/` 顶层文件，只匹配 `#include "..."` 的 `"adapters/"` 前缀；`#include <adapters/...>`、`#include "../adapters/..."`、未来子目录可绕过。`check_frontend.py` 的外部资源检查只匹配 `http(s)://`，协议相对 `//cdn`、CSS `url(//...)`、动态 `import()` 不覆盖。设计 §2/§7 的“强制/零外部依赖”目前是启发式守卫，不是证明。
- [次要·HTTP/安全] ① `accept()` 对 `ECONNABORTED`/`EMFILE`/`ENFILE` 等瞬时错误直接 `return 1`，可能以进程退出代替退避；② 413/405 带请求体时未读 body 即 close，原始 socket 观察到响应后 RST（curl 仍收到 405/413，但“读到 EOF”的客户端可能报 reset）；③ 解析器只校验 `HTTP/` 前缀，`HTTP/9.9`、`HTTP/` 被接受；④ 无 CSP/`X-Frame-Options`，`--bind 0.0.0.0` 无警告/拒绝（无认证），与 README“对外监听前必须补认证”的约束只靠文档。演示级范围内可接受，但应登记到后续切片。
- [次要·平台接缝] `main.cpp` 硬编码 `LinuxStatusSource`，CMake 无条件编译 `linux_status_source.cpp`；`StatusSource` 只在源码层可替换，SylixOS 构建仍需工厂/条件编译。文档已诚实挂账“SylixOS 未验证，Linux 结果不能当设备结果”，此点不构成虚假声明，但“平台可替换”尚未在构建层成立。
- [次要·过程证据] 设计一页纸 mtime 00:27:22 晚于全部源码（00:20–00:24）与测试记录（00:27:07）；前端设计（00:19:24）引用设计 §5，说明设计在 M0 已存在，但最终版本缺少变更记录，无法区分 M0 原文与实施后修订。需求/计划/前端设计均早于源码，故不判定“设计后补”，但建议补一条文档变更记录（初稿/修订时间与范围）。

## 结论与整改

第三轮收尾加固复验后：**通过（附条件/风险）**。第二轮残余中可当场处理的项已关闭；无阻塞缺陷，不判返工。仍存风险见文末“第三轮收尾加固复验（2026-10-23）”：503 HTTP 映射无 E2E、SylixOS 未验证、CSP `style-src 'unsafe-inline'`、单线程多慢连接排队、测试记录 §7.3/实施计划 T10/前端设计 §4 的文档收尾项。第一轮结论（历史）：**有条件通过**（A1–A8 由独立复跑证实、A9 由本文件补齐），条件 C1–C5 如下；第二轮复验为通过（附条件/风险），见文末章节：

1. **C1（稳定性，必须先决）**：给连接读取加总 deadline（循环内检查开始时间 + 2 s，或改为非阻塞连接状态机），使慢速客户端不能无限占用唯一线程；若本切片刻意保留现状，则把“仅空闲超时、无总时限、单线程可被慢速客户端占满”明确写入设计 §4/§6 与 README，并新增自动化回归（慢客户端 + 并发探针）。复验：新增用例在旧实现上红、新实现上绿，并重跑 3000 次 fd/RSS。
2. **C2（文档一致性）**：更新实施计划 T4–T11 状态；把测试记录的 A9 结论改为“待独立评审”并在本文件存在后引用本文件/更新为已评审；按实现修订前端设计的 `metric` 语义、判定区/事实区内容、`--space-6/7` 令牌与 ≤420 px 布局（或反向改实现，二选一并记录）；补设计文档的初稿/修订变更记录。复验：逐条 diff + `./scripts/check_all.sh`。
3. **C3（测试证据）**：`http_smoke.py` 增加 `/index.html`、`/components.css`；增加 503 失败路径测试（`StatusService` + FakeStatusSource，及 `LinuxStatusSource` + 临时 proc root 的缺文件/坏内容）；为前端失败→横幅/stale、恢复→隐藏补行为测试，或明确写入 README/测试记录的“未覆盖”清单。复验：`ctest --test-dir build-review --output-on-failure` 与 smoke 重跑。
4. **C4（前端/a11y/健壮性，建议同期）**：`aria-live` 仅在 health/reason 变化或错误出现时播报；`fetch` 加超时/AbortController；跳过链接目标加 `tabindex="-1"`；无效 `usedPercent` 时计量条显示 unknown 而非 0%/ok。复验：静态检查 +（若有浏览器）键盘/屏幕阅读器目检。
5. **C5（守卫/HTTP 健壮性，可下一小片）**：`check_arch.py` 覆盖尖括号/相对路径/子目录；`check_frontend.py` 覆盖协议相对 URL 与动态 import；`accept()` 对瞬时错误退避而非退出；补 CSP/`X-Frame-Options` 或在文档声明边界；为 `--bind` 非回环地址增加警告/显式开关。复验：各守卫加负向自测，HTTP 错误路径加单测。

第一轮按“演示级纵向切片”判**有条件通过**，不判返工；第二轮复验后为**通过（附条件/风险）**，见文末“第二轮整改复验（2026-10-23）”。第一轮复验命令：`cmake -S . -B build-review -DCMAKE_BUILD_TYPE=RelWithDebInfo && cmake --build build-review -j8 && ctest --test-dir build-review --output-on-failure && python3 scripts/check_frontend.py && python3 scripts/check_arch.py && node --check web/app.js && python3 scripts/release_gate.py build-review/devstat --marker DEVSTAT-FEATURE-SLICE-1 --json && python3 scripts/check_change_card.py --self-test && python3 scripts/check_review_evidence.py "doc/03-设计/reviews/s1-new-device-status.md" --json --require-second`。

## 第二轮整改复验（2026-10-23）

### 实际跑了什么

- 新目录重建：`cmake -S . -B build-review2 -DCMAKE_BUILD_TYPE=RelWithDebInfo && cmake --build build-review2 -j8` → exit 0，0 warning（`-Wall -Wextra -Wpedantic -Werror`）。
- `ctest --test-dir build-review2 --output-on-failure` → 4/4 Passed：`unit_status` 56 checks、`unit_http_parse` 17 checks、`unit_linux_source` 8 checks、`http_smoke` 40 断言（2.13 s）。
- `python3 scripts/check_frontend.py` → ALL PASS（67 项；新增 `AbortController`/`signal:`、协议相对 URL、CSS `url()`、动态 `import`、`main tabindex="-1"`、unknown meter 检查）；`python3 scripts/check_arch.py` → ALL PASS（9 项，递归扫描）；`node --check web/app.js` → exit 0。
- `python3 scripts/release_gate.py build-review2/devstat --marker DEVSTAT-FEATURE-SLICE-1 --json` → `{"ok": true, "md5": "1c3fd4ecaed665e53c3314aba4e99064", "findings": []}`；作者 `build/devstat` md5 `7f2845e939b6e75415b3e79f8c09a3c4` 与测试记录 §5 一致；错误 marker/md5 负例仍 exit 1。
- `python3 scripts/check_change_card.py --self-test` → 8 PASS。
- ASan/UBSan（复用作者 `build-asan`，只运行不重建）：`test_status` 56 checks、`test_http_parse` 17 checks、`test_linux_source` 8 checks 通过；ASan 服务器跑正常路由 + 慢客户端后 SIGTERM，stderr 为空（无 LeakSanitizer/ASan/UBSan 报告），exit 0。
- 独立慢客户端复测（0.4 s 滴发）：慢连接存在时并发 `/healthz` 在 **1.80 s** 返回 200；慢连接在总时限后收到 `HTTP/1.1 408 Request Timeout` 并被关闭；随后服务正常。C1 的核心声明成立（不是 3 s 客户端超时）。
- 端点/安全头/CL/HEAD/路径穿越/版本/SIGTERM：`/healthz`、`/api/v1/status`、`/api/v1/version`、`/`、`/index.html`、`/tokens.css`、`/components.css`、`/app.js` 均 200 且 `Content-Length` 与 body 一致；全部响应带 `X-Frame-Options: DENY`、CSP、`Referrer-Policy: no-referrer`；HEAD 无 body 但保留 CL；多种路径穿越/编码 404；`HTTP/9.9`、`HTTP/`、`HTTP/2.0` → 400，`HTTP/1.0`/`HTTP/1.1` → 200；POST/OPTIONS 405；SIGTERM exit 0。
- 非回环绑定：`--bind 192.0.2.1` 打印警告后 bind 失败 exit 1（未监听）；`--bind 127.0.0.1` 无警告。
- fd/RSS：2000 次顺序请求 fd=4 不变，RSS 3888→3964 kB 后持平。
- 503 失败路径：`test_status` 的 `StatusService` 成功/失败/空错误回落用例通过（单元级）；`test_linux_source` 的缺文件失败 + 真实 `/proc` 成功用例通过。HTTP 503 响应映射仍无 E2E 注入证据（见残余风险）。

### C1–C5 逐条

- **C1 关闭（核心）**：连接读取改为 `steady_clock` 2 s 总 deadline，每次 `recv` 按剩余时间设 `SO_RCVTIMEO`；独立复测并发探针 1.80 s 返回 200、慢连接收到 408；冒烟新增慢客户端回归；测试记录注入 3 证明 10 s 会变红。残余：剩余时间 `duration_cast` 到微秒可能为 0，`setsockopt({0,0})` 在 Linux 表示“永不超时”的亚微秒窗口；多慢连接排队仍会串行占用（单线程设计）。
- **C2 关闭（基本）**：实施计划 T4–T11 状态已更新；设计/前端设计补修订记录；测试记录更新计数、证据与未覆盖项；`metric` 的 `h3`+`p`、`--space-6/7`、≤420 px 布局、采样时间位置、2 s 总时限措辞均与代码对齐。残余：前端设计 §2.3 布局示意图仍在判定区画“内存 x%、每核负载 y”，实现只在读数行显示（§3 契约与代码一致，图示未同步）；§4 列出的信号色对比度数值对应 `--color-bg`，而脚本检查的是 `--color-panel`（两组均 ≥AA，但文档未标注配对背景）。
- **C3 关闭（基本）**：`http_smoke.py` 增加 `/index.html`、`/components.css`、XFO/CSP、慢客户端；`test_status` 增加 `StatusService` 成功/失败/空错误；新增 `test_linux_source` 缺文件/真实 `/proc`；ctest 4/4。残余：503 的 HTTP 响应映射无 E2E；Linux 适配器“坏内容/缺 `MemAvailable`”未覆盖（解析层有单测）；413 仍按声明未纳入 E2E。
- **C4 关闭**：`aria-live` 仅在 health/reason 变化或错误首次出现时播报；`fetch` 加 8 s `AbortController`；`<main tabindex="-1">`；计量条 unknown 灰色 + `aria-valuetext`“暂无数据”；`check_frontend.py` 覆盖超时与未知态契约。残余：错误恢复回同一 health/reason 时 `lastAnnouncementKey` 未复位，可能不播报“恢复”；CSP 需 `style-src 'unsafe-inline'`（JS 设置 `style.width`）。
- **C5 关闭（基本）**：`check_arch.py` 递归扫描并覆盖尖括号/相对路径；`check_frontend.py` 覆盖协议相对 URL/动态 import/超时/unknown；HTTP 版本仅 1.0/1.1；`accept()` 对 `ECONNABORTED`/`EMFILE` 等退避；响应加 XFO/CSP/Referrer；非回环绑定警告。残余：`#include "src/adapters/..."` 这类带前缀路径仍可能绕过 `check_arch`；非回环判断只精确匹配 `127.0.0.1`/`::1`/`localhost`，`127.0.0.2` 会误报；`accept()` 瞬时错误只做代码审查，未做故障注入。

### 仍存在的风险

- [次要] 前端设计 §2.3 布局示意图的判定区仍画“内存 x%、每核负载 y”，实现只在读数行显示；建议改图或注明该图为概念示意，避免后续实现者误解。
- [次要] 前端设计 §4 的 ok 5.57 / warn 5.13 / critical 6.41 是信号色相对 `--color-bg` 的比值，而 `check_frontend.py` 实际检查相对 `--color-panel`（6.05/5.57/6.97）；两组均 ≥AA，但文档与脚本输出不是同一组配对，建议标注背景或补算。
- [次要] 2 s 总时限的微秒截断边界：`duration_cast<std::chrono::microseconds>` 可能得 0，`setsockopt({0,0})` 在 Linux 表示永不超时；建议 `std::max<int64_t>(remaining, 1)` 或改用 `poll` 的毫秒剩余时间。
- [次要] 慢客户端回归阈值 `< 3.5 s` 偏松：实测 1.80 s，但 3.4 s 的漂移仍会通过；smoke 也未断言慢连接收到 408（测试记录 §7 已声明 408 未断言）。建议断言 `< 2.5 s` 且慢连接返回 408。
- [次要] HTTP 503 映射无 E2E：`StatusService` 失败有单测，但 server 的 503 响应体/头未被执行；建议增加可注入失败源（测试 hook/CLI）或单独的 HTTP 层用例。
- [次要] Linux 适配器“坏内容/缺 `MemAvailable`”未覆盖；`test_linux_source` 的真实 `/proc` 用例在无 `/proc` 的 SylixOS/其他平台会失败（CMake 无条件注册）；建议平台守卫或临时 proc root 的坏内容用例。
- [次要] 守卫仍可被 `#include "src/adapters/..."`（带前缀）绕过；非回环判断对 `127.0.0.2` 等回环地址会误报；CSP 因 JS 设置 `style.width` 需要 `style-src 'unsafe-inline'`。均非阻塞。
- [次要] SylixOS 未验证，`main` 仍硬编码 Linux 适配器；文档已挂账，作为下一切片前置。

### 最终结论

第二轮复验后：**通过（附条件/风险）**。C1–C5 已关闭或基本关闭；未发现阻塞缺陷，不判返工。建议在收尾或下一小片处理 §2.3 示意图、总时限 clamp、慢客户端 408 断言、503 HTTP E2E、Linux 适配器坏内容与平台测试守卫；SylixOS 真机验证仍按文档挂账。

## 第三轮收尾加固复验（2026-10-23）

### 实际跑了什么

- 新目录重建：`cmake -S . -B build-review3 -DCMAKE_BUILD_TYPE=RelWithDebInfo && cmake --build build-review3 -j8` → exit 0，0 warning（`-Wall -Wextra -Wpedantic -Werror`）。
- `ctest --test-dir build-review3 --output-on-failure` 连续 3 次 → 每次 4/4 Passed：`unit_status` 56 checks、`unit_http_parse` 17 checks、`unit_linux_source` 25 checks、`http_smoke` 41 断言（约 2.63 s）；慢客户端 408 断言连续 3 次未抖动。
- `python3 scripts/check_frontend.py` → ALL PASS（67 项）；`python3 scripts/check_arch.py` → ALL PASS（9 项）；`node --check web/app.js` → exit 0。
- `python3 scripts/release_gate.py build-review3/devstat --marker DEVSTAT-FEATURE-SLICE-1 --json` → `{"ok": true, "md5": "f618fb7d053a5896180a1751a06df3c6", "findings": []}`；作者 `build/devstat` md5 `f6f34fdc6a72a0aab7b70200b0d8705f` 与测试记录 §5 一致。
- `cppcheck --std=c++17 -I src --enable=warning,performance,portability src tests` → 0 告警（Cppcheck 2.13.0）。
- ASan/UBSan（`build-asan` 已按第三轮源码重建）：`test_status` 56 checks、`test_http_parse` 17 checks、`test_linux_source` 25 checks 通过；ASan `http_smoke` 41 断言 ALL PASS（含“慢连接收到 408”）；ASan 服务器含慢客户端场景 SIGTERM 后 stderr 为空（无 LeakSanitizer/ASan/UBSan），exit 0。
- 独立慢客户端复测（0.4 s 滴发）：并发 `/healthz` 在 1.80 s 返回 200；慢连接收到 `HTTP/1.1 408 Request Timeout`；SIGTERM exit 0。
- 代码抽查：`HandleConnection` 的剩余时间已 clamp 到 ≥1 µs（`std::max<long long>(1, duration_cast<microseconds>(...).count())`）；`check_arch.normalize_include` 去除 `src/` 前缀，实测 `"src/adapters/..."`、`"./src/adapters/..."`、`"../src/adapters/..."`、`"foo/../../src/adapters/..."`、`"src\\adapters\\..."` 均归一为 `adapters/...`；回环判断为 `127.` 前缀 + `::1` + `localhost`。

### 上述残余风险逐条

- **前端设计 §2.3 示意图判定区**：已关闭。图示改为“内存与负载均在正常范围。/ 设备 dev-host，已运行…”，与 `app.js` 的 verdict reason/meta 一致；内存/负载只在读数行。
- **总时限微秒 clamp**：已关闭。代码 `std::max<long long>(1, ...)`，消除 `{0,0}` 被 Linux 解释为“永不超时”的窗口。
- **慢客户端回归阈值/408 断言**：已关闭。阈值收紧为 `< 2.5 s`，新增“慢连接收到 408”；连续 3 次 ctest 与 ASan 冒烟均过；独立实测 1.80 s + 408。
- **Linux 适配器坏/好夹具**：已关闭。`test_linux_source` 25 checks：缺文件、缺 `MemAvailable` 坏夹具、固定 uptime/loadavg/meminfo 好夹具、真实 `/proc`；临时目录有清理。
- **`check_arch` `src/` 前缀绕过**：已关闭。`normalize_include` 去 `src/`；实测五种写法均命中 `adapters/...`。
- **回环判断 127.0.0.0/8**：已关闭。`options.bind_address.rfind("127.", 0) == 0`，`127.0.0.2` 不再误报。
- **cppcheck 0 告警**：已复核（Cppcheck 2.13.0，0 告警）。

### 仍存在的风险

- [次要] 503 的 HTTP 响应映射仍无 E2E：`StatusService` 级别有单测，但 server 的 503 响应体/头没有执行证据；建议可注入失败源（测试 hook/CLI）或单独的 HTTP 层用例。
- [次要] SylixOS 仍未验证；`main` 仍硬编码 Linux 适配器，`test_linux_source` 的真实 `/proc` 用例在无 `/proc` 平台会失败（CMake 无条件注册），建议平台守卫。
- [次要] CSP 因 JS 设置 `style.width` 需要 `style-src 'unsafe-inline'`；若后续改用 class/自定义属性，可收紧。
- [次要] 单线程下多个慢客户端排队仍会串行占用（每个约 2 s，backlog 16）；这是演示级设计，不是并发安全承诺。
- [次要] 文档状态滞后：测试记录 §7.3 仍写“408 由慢客户端回归间接覆盖（未断言响应码）”，但第三轮已断言 408；实施计划 T10 仍写“整改后待复验”，应更新为“完成（第三轮复验通过）”；测试记录 §8 末尾仍写“第二轮整改复验…”，建议改为第三轮。
- [次要] 前端设计 §4 列出的 ok 5.57 / warn 5.13 / critical 6.41 是信号色相对 `--color-bg` 的比值，而 `check_frontend.py` 检查相对 `--color-panel`（6.05/5.57/6.97）；两组均 ≥AA，但配对背景未标注。

### 最终结论

第三轮复验后：**通过（附条件/风险）**。第二轮残余中可当场处理的 6 项均已关闭；未发现阻塞缺陷，不判返工。剩余为 503 HTTP E2E、SylixOS 平台验证、CSP 收紧、单线程多慢连接排队，以及测试记录 §7.3/实施计划 T10/前端设计 §4 的文档收尾项。
