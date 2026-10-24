# 设备状态服务（devstat）设计一页纸

- 日期：2026-10-23
- 对应需求：`doc/02-需求分析/2026-10-23-设备状态服务-需求一页纸.md`
- 状态：已批准启动（用户 2026-10-23）；本设计在批准范围内
- 适用 profile：`cpp`、`web`、`sylixos`（SylixOS 部分为接缝设计，实施待真机）

> 修订记录：
> - 2026-10-23 初稿（M0，先于代码）。
> - 2026-10-23 实施后修订（独立评审 C1/C2 驱动）：连接读取改为 **2 s 总时限**（原“每次 recv 空闲超时”不足以防止慢客户端长期占用线程）；补充响应安全头、HTTP 版本校验、accept 瞬时错误退避、非回环绑定警告；缓冲措辞校正。

## 1. 设计目标

最小纵向切片：一个可演示、可测试、平台可替换的设备状态服务。业务规则独立于 HTTP/OS/UI；演示级实现，但接口与分层按可演进方向设计。

## 2. 分层与依赖方向

```
src/
  domain/          status.hpp/.cpp        纯数据 + 健康判定 + 内存占用率（无 I/O、无框架）
  application/     status_service.hpp/.cpp 组合 StatusSource，产出快照与 JSON 契约
  adapters/        linux_status_source.*   读 /proc（Linux 实现）
                   http_request.*          纯请求解析（可单测）
                   http_server.*           poll 单线程 HTTP + 静态白名单
  main.cpp         启动、CLI、信号
tests/             test_status.cpp / test_http_parse.cpp / http_smoke.py
web/               index.html / tokens.css / components.css / app.js
scripts/           check_all.sh / check_frontend.py / check_arch.py
```

依赖规则（`scripts/check_arch.py` 强制）：`domain ← application ← adapters/main`；内层不得 include 外层。`domain` 不感知 `/proc`、socket、JSON 文本以外的任何框架。

**平台决策**：`StatusSource` 是端口（纯虚接口），Linux 适配器从 `/proc` 读取；SylixOS 适配器后续实现同一端口（真机接口待确认）。服务与 Web 层不感知平台。**不引入 VSOA/server_mgr**（`cpp` profile：最小模板不绑定框架）。

## 3. 数据契约（HTTP JSON）

`GET /api/v1/status` → `200 application/json; charset=utf-8`

```json
{
  "hostname": "dev-host",
  "timestamp": 1761174000,
  "uptimeSeconds": 12345.7,
  "cpuCores": 8,
  "load": { "1m": 0.52, "5m": 0.58, "15m": 0.59 },
  "memory": { "totalKb": 16384000, "availableKb": 9000000, "usedPercent": 45.1 },
  "health": { "status": "ok", "reason": "" },
  "source": "linux-proc"
}
```

- `health.status` ∈ `ok | warn | critical`；`reason` 为中文短语（多条以 `；` 连接），供页面直接展示。
- 采集失败：`503 application/json`，体为 `{"error":"<原因>"}`；页面显示错误横幅并标记数据可能过期。
- `GET /api/v1/version` → `{"name":"devstat","version":"0.1.0","feature":"DEVSTAT-FEATURE-SLICE-1"}`。
- `GET /healthz` → `{"status":"ok"}`（仅表示进程可服务，不含设备健康）。
- 其他路径 `404`；非 GET/HEAD `405`（`Allow: GET, HEAD`）。

健康规则（领域纯函数，边界取 `>=`）：

| 条件 | 级别 |
|---|---|
| 内存占用率 ≥ 95% 或 每核负载 ≥ 2.0 | critical |
| 内存占用率 ≥ 85% 或 每核负载 ≥ 1.0 | warn |
| 其余 | ok |

内存占用率 = `(total - available) / total × 100`；`total == 0` 视为采集失败。每核负载 = `load1 / max(cores,1)`。

## 4. HTTP 服务实现（演示级）

- `poll()` 单线程事件循环；监听地址/端口：`--bind` / `--port`（默认 `127.0.0.1:8080`，`--port 0` 表示临时端口并打印实际端口，供冒烟测试）。
- 每连接有界缓冲（请求上限 8 KiB，单次读入 1 KiB）、**读取总时限 2 s**（每次 `recv` 按剩余时间设置超时，慢速滴发客户端不能长期占用唯一线程）、`Connection: close`；只解析请求行与头部，忽略请求体。
- HTTP 版本仅接受 `HTTP/1.0` / `HTTP/1.1`；`accept()` 对 `EINTR`/`EAGAIN`/`ECONNABORTED` 重试，对 `EMFILE`/`ENFILE`/`ENOBUFS`/`ENOMEM` 退避 100 ms 后重试，不让常驻服务退出。
- 静态文件**精确白名单**（`/`、`/index.html`、`/tokens.css`、`/components.css`、`/app.js`）→ 固定文件映射，天然无路径穿越。
- 响应头：`Content-Type`、`Content-Length`、`Cache-Control: no-store`（API）/`no-cache`（静态）、`X-Content-Type-Options: nosniff`、`X-Frame-Options: DENY`、`Referrer-Policy: no-referrer`、CSP（`default-src 'self'` 等）。
- JSON 由小工具函数拼装，`json_escape` 覆盖引号/反斜杠/控制字符（单测）。
- 信号：`SIGINT`/`SIGTERM` 置 `volatile sig_atomic_t` 标志，主循环退出并关闭监听 fd，退出码 0。

## 5. Web 管理页（golden sample）

先按 `web` profile 调用 `/frontend-design:frontend-design`，产出前端设计文档（令牌 + 组件契约）后再实现；页面内嵌/本地静态资源，零 CDN、零构建。

组件：`status-badge`（ok/warn/critical/unknown）、`metric-card`（标签/主值/副值）、`memory-meter`（`role="meter"`）、`refresh-control`（按钮 + 自动刷新）、`error-banner`（`role="alert"`）。行为：5 s 轮询、页面隐藏时暂停、手动刷新、失败保留旧值并标注过期。可访问性底线：语义地标、跳过链接、`:focus-visible`、`prefers-reduced-motion`、AA 对比度、文本用 `textContent`。

## 6. 长期运行稳定性（R15）

- 连接/监听/文件均 RAII；每轮 `poll` 有超时，连接读取有 2 s **总时限**，慢速客户端不能长期占用唯一服务线程（回归用例：慢速滴发时并发探针仍须及时 200）。
- 每连接有界缓冲（请求上限 8 KiB），无 per-request 堆增长；JSON 与响应体为局部 `std::string`，服务端不保留历史。
- 单线程无共享可变状态 → 无数据竞争；Web 端轮询有上限（5 s），页面隐藏时暂停。
- 排除项：不引入线程池/缓存/历史队列，避免演示级泄漏面。

## 7. 安全边界

- 默认仅绑定回环；无认证。绑定非回环地址时启动打印警告；对外暴露前必须补认证与访问控制（记录为风险）。
- 静态白名单 + 固定 Content-Length；JSON 输出转义；页面用 `textContent` 防注入。
- 响应带 `X-Frame-Options: DENY`、CSP、`Referrer-Policy: no-referrer`；不读取凭据/环境密钥；端口可配置但无敏感默认值。

## 8. 测试策略（tdd:中）

- 领域规则（含边界）：先红后绿，黑盒断言 `assess()` 输出。
- 解析器/JSON 转义：黑盒输入→输出；含畸形输入。
- HTTP 层：请求解析单测 + 真实进程端到端冒烟（端口 0、真实 socket、含 404/405/静态页）。
- 前端：静态契约检查（令牌/地标/焦点/无外部资源/对比度计算）+ `node --check`；浏览器视觉与真机验证**明确未覆盖**。
- 受控故障注入：临时改坏一条阈值，断言测试变红，再还原（证明测试有检出力）。

## 9. 实施与发布影响

- 构建：CMake，C++17，`-Wall -Wextra -Wpedantic -Werror`；产物 `build/devstat`，含功能标记 `DEVSTAT-FEATURE-SLICE-1`。
- 发布：本切片不部署真机；对主机产物跑 `release_gate.py` 记录标记与 md5。SylixOS 交叉构建/部署列为待办。
- 文档影响：需求/设计/计划/前端设计/测试记录/评审证据均入 `doc/`；README 补运行说明。

## 10. 已识别的待办与风险

1. SylixOS 数据源（`/proc` 等价接口）与交叉构建未验证——需真机确认后新增适配器；`main` 目前直接装配 Linux 适配器，平台工厂/条件编译未实现（构建层尚未可替换）。
2. 无浏览器 e2e / 视觉回归——仅静态契约与人工目检（演示前）。
3. 无认证：默认回环缓解；对外部署前必须解决。
4. 演示级 HTTP（无 keep-alive/并发）不适用于生产流量；带请求体的错误请求未读 body，响应后连接可能以 RST 关闭（主流客户端仍能收到响应）。
5. 413 超大请求的响应路径未纳入端到端冒烟（解析层有单测）；408 由慢客户端回归间接覆盖但未断言响应码。
