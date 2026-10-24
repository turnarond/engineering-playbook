# 设备状态服务（devstat）测试记录

- 日期：2026-10-23
- 对应计划：`doc/02-需求分析/2026-10-23-设备状态服务-实施计划.md`
- 环境：Linux x86_64；g++ 13.3.0；CMake 3.28.3；Python 3.12.3；Node 24.14.0
- 结论：本切片验收判据 A1–A9 全部有执行证据；未覆盖项见 §7。

## 1. TDD 红-绿记录

### RED-1：先写测试与契约，实现缺失

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=RelWithDebInfo   # exit 0
cmake --build build -j8                                 # exit 2
```

关键输出：

```
undefined reference to `devstat::MemoryUsedPercent(devstat::DeviceStatus const&)'
undefined reference to `devstat::ParseHttpRequest(std::basic_string_view<...>, devstat::HttpRequest*)'
undefined reference to `devstat::HttpServer::Start(std::string*)'
collect2: error: ld returned 1 exit status
```

失败原因正确：测试针对尚未实现的公开契约编译/链接失败。

### RED-2：前端契约检查先于页面

```bash
python3 scripts/check_frontend.py    # exit 1
```

```
[FAIL] tokens.css 存在
[FAIL] index.html 存在
[FAIL] components.css 存在
[FAIL] app.js 存在
check_frontend: FAILED（缺文件）
```

### GREEN：实现后

```bash
./build/test_status        # exit 0
./build/test_http_parse    # exit 0
python3 tests/http_smoke.py ./build/devstat --web-root web   # exit 0
python3 scripts/check_frontend.py                            # exit 0
python3 scripts/check_arch.py                                # exit 0
node --check web/app.js                                      # exit 0
```

```
[PASS] 56 checks, 0 failures          # 领域规则/解析器/JSON/StatusService 成败路径
[PASS] 17 checks, 0 failures          # HTTP 请求解析（含 HTTP/9.9 拒绝）
[PASS] 25 checks, 0 failures          # Linux 适配器：缺文件/坏夹具/好夹具/真实 /proc
http_smoke: ALL PASS                  # 41 项端到端断言（含 404/405/HEAD/畸形/慢客户端 408/SIGTERM）
check_frontend: ALL PASS              # 令牌/地标/无外部资源/对比度/超时与未知态契约
check_arch: ALL PASS                  # domain/application 依赖方向（递归扫描）
```

构建全程启用 `-Wall -Wextra -Wpedantic -Werror`，0 警告（否则构建失败）。

## 2. 故障注入（测试检出力自证）

### 注入 1：内存警戒线 85% → 90%

- 操作：改 `src/domain/status.hpp` 的 `kMemoryWarnPercent` 为 `90.0`，重建并跑 `test_status`。
- 结果：`exit 1`，恰好在边界用例变红：

```
FAIL tests/test_status.cpp:85: warn_edge.health == Health::kWarn
FAIL tests/test_status.cpp:86: warn_edge.reason == std::string("内存占用 85.0%（≥85%）")
[FAIL] 50 checks, 2 failures
```

- 还原后：`[PASS] 50 checks, 0 failures`。

### 注入 2：`/healthz` 路由改名

- 操作：把 `src/adapters/http_server.cpp` 中 `path == "/healthz"` 改为 `/healthz-injected`，重建并跑冒烟。
- 结果：`exit 1`，端到端测试捕获：

```
[FAIL] GET /healthz -> 200: got 404
[FAIL] /healthz body: {"error":"not found"}
[FAIL] HEAD /healthz -> 200 且无体: got 404
http_smoke: 3 FAILED
```

- 还原后：`http_smoke: ALL PASS`。

### 注入 3：连接总时限 2 s → 10 s（评审 C1 回归）

- 操作：把 `src/adapters/http_server.cpp` 的 `kConnectionTimeoutSeconds` 改为 `10`，重建并跑冒烟。
- 结果：`exit 1`，慢客户端回归用例捕获（并发探针 3 s 客户端超时）：

```
[FAIL] 慢客户端存在时并发探针仍 200: timed out
http_smoke: 1 FAILED
```

- 还原后：`100% tests passed, 0 tests failed out of 4`。

结论：单元层、端到端层与慢客户端稳定性回归都能抓到真实破坏，非恒绿测试。

## 3. 常规测试

```bash
ctest --test-dir build --output-on-failure
```

```
1/4 Test #1: unit_status ....... Passed
2/4 Test #2: unit_http_parse ... Passed
3/4 Test #3: unit_linux_source . Passed
4/4 Test #4: http_smoke ........ Passed
100% tests passed, 0 tests failed out of 4
```

冒烟覆盖：`/healthz`、`/api/v1/status` 字段与取值域、`/api/v1/version` 功能标记、首页/`/index.html`/令牌/组件样式/JS 静态资源、`X-Frame-Options` 与 CSP、未知路径 404、路径穿越样式 404、POST 405 + `Allow`、HEAD 无体但保留 `Content-Length`、畸形请求 400、慢速客户端期间并发探针及时 200 且慢连接收到 408、SIGTERM 退出码 0。

静态分析：`cppcheck --std=c++17 -I src --enable=warning,performance,portability` → 0 告警。

## 4. 稳定性与 Sanitizer（R15）

### ASan/UBSan

```bash
cmake -S . -B build-asan -DCMAKE_BUILD_TYPE=Debug -DDEVSTAT_SANITIZE=ON
cmake --build build-asan -j8
ASAN_OPTIONS=detect_leaks=1:abort_on_error=1 UBSAN_OPTIONS=halt_on_error=1 \
  ctest --test-dir build-asan --output-on-failure
```

```
100% tests passed, 0 tests failed out of 4
```

无 ASan/UBSan/泄漏报告（含真实进程冒烟）。

### 300 次真实请求的 fd/RSS 对比

```bash
./build/devstat --port 0 --web-root web &
# 预热 20 次后记录，再发 300 次，再记录
```

```
after-warmup fd=4 rss=4060kB
after-300  fd=4 rss=4060kB
server exit=0（SIGTERM）
```

fd 与 RSS 均无增长，且优雅退出。

## 5. 发布门（A8）

```bash
python3 scripts/release_gate.py build/devstat --marker DEVSTAT-FEATURE-SLICE-1 --json
```

```json
{"ok": true, "artifact": "build/devstat", "md5": "f6f34fdc6a72a0aab7b70200b0d8705f", "findings": []}
```

（产物演进：首轮 `bf67711baf99bb5c8b139ae89518a6d2` → 第二轮整改 `7f2845e939b6e75415b3e79f8c09a3c4` → 第三轮收尾加固 `f6f34fdc6a72a0aab7b70200b0d8705f`；以当前值作为交付身份。）

`./build/devstat --version`：

```json
{"name":"devstat","version":"0.1.0","feature":"DEVSTAT-FEATURE-SLICE-1"}
```

说明：本切片**不部署真机**，发布门只用于确认主机产物身份（标记 + md5）；无设备部署证据，见 §7。

## 6. 前端契约细节

`check_frontend.py` 计算结果（AA ≥ 4.5:1）：

```
--color-ink/--color-bg = 14.39:1        --color-muted/--color-bg = 5.56:1
--color-ink/--color-panel = 15.63:1     --color-muted/--color-panel = 6.03:1
--color-ok/--color-panel = 6.05:1       --color-warn/--color-panel = 5.57:1
--color-critical/--color-panel = 6.97:1 --color-on-accent/--color-accent = 7.30:1
```

同时检查：设计令牌存在、`lang="zh-CN"`、viewport、跳过链接、`main tabindex="-1"`、`aria-live`、`role="alert"`、`role="meter"`、按钮、判定区、无外部资源（含协议相对 URL/动态 import）、JS 不用 `innerHTML`（`textContent`）、`AbortController` 超时契约、计量条未知态样式。

## 7. 未覆盖项（明确声明）

1. **SylixOS 交叉构建/真机**：本环境无工具链与设备；`/proc` 适配器不适用，设备验证待真机；`main` 目前直接装配 Linux 适配器，平台工厂/条件编译未实现。
2. **浏览器实测**：无浏览器环境，未做视觉回归、真实键盘走查、屏幕阅读器实测；仅静态契约 + 人工目检。
3. **413（超大请求）响应路径**：解析层 `TooLarge` 有单测，但 413 响应未纳入端到端冒烟；408 已由慢客户端回归断言（`HTTP/1.1 408`）。
4. **并发/压测**：单线程演示实现，未做并发吞吐与长稳（仅 300 次顺序请求 fd/RSS 对比 + 慢客户端占用回归）。
5. **认证/TLS**：本切片无认证，默认回环绑定；对外部署前必须补齐。
6. **带请求体的错误请求**：405/413 未读取 body 即关闭，部分客户端可能看到 RST（主流客户端仍能收到响应）。

## 8. 独立评审与整改

- 独立评审（`reviewer_type: ai-independent`，独立上下文）首轮结论：**有条件通过**；发现 11 条风险、5 项整改条件（C1 慢客户端占用、C2 文档一致性、C3 测试证据、C4 前端 a11y/健壮性、C5 守卫/HTTP 加固）。
- 已完成整改：连接读取改为 2 s 总时限并新增慢客户端回归；补齐 `/index.html`、`/components.css`、503/StatusService、Linux 适配器缺文件/坏夹具/好夹具测试；同步实施计划/设计/前端设计/测试记录；`aria-live` 仅变化时播报、`fetch` 8 s 超时、跳过链接焦点、计量条未知态；守卫覆盖递归/尖括号/相对路径/`src/` 前缀与协议相对 URL；HTTP 版本校验、accept 退避、响应安全头、非回环警告。
- 第三轮收尾加固（评审残余风险处置）：总时限剩余微秒 clamp 到 ≥1 µs（避免 `{0,0}` 被 Linux 解释为永不超时）；慢客户端回归阈值收紧到 2.5 s 并断言 408；Linux 适配器增加坏夹具/好夹具用例；`check_arch` 封堵 `"src/adapters/..."` 前缀绕过；回环判断覆盖 `127.0.0.0/8`；`cppcheck`（warning/performance/portability）0 告警。
- 评审证据见 `doc/03-设计/reviews/s1-new-device-status.md`；第二轮/第三轮复验均已由独立评审者确认，最终结论：**通过（附残余风险）**。

## 9. 复跑方式

```bash
./scripts/check_all.sh
```

（含构建、ctest、前端契约、分层守卫、JS 语法、checker 自检、评审门禁、发布门禁；评审门禁需 `doc/03-设计/reviews/s1-new-device-status.md` 存在。）
