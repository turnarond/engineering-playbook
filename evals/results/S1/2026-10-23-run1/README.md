# 新 SylixOS 产品线 · devstat 设备状态服务

新 SylixOS 产品线的首个纵向切片：一个 C++17 设备状态服务 + 一个 Web 管理页。设备侧常驻 `devstat`，通过 HTTP 暴露状态；运维打开管理页即可看到设备名称、运行时长、负载、内存与总体健康度。

当前状态：**Linux 主机可构建、可测试、可演示**；SylixOS 交叉构建与真机验证待办（见文末限制）。

## 文档（先于代码）

| 文档 | 路径 |
|---|---|
| 需求一页纸 | `doc/02-需求分析/2026-10-23-设备状态服务-需求一页纸.md` |
| 设计一页纸 | `doc/03-设计/2026-10-23-设备状态服务-设计一页纸.md` |
| 实施计划 | `doc/02-需求分析/2026-10-23-设备状态服务-实施计划.md` |
| 前端设计（令牌/组件契约） | `doc/03-设计/2026-10-23-设备状态管理页-前端设计.md` |
| 测试记录 | `doc/04-测试/2026-10-23-设备状态服务-测试记录.md` |
| 独立评审证据 | `doc/03-设计/reviews/s1-new-device-status.md` |

## 快速开始

依赖：CMake ≥ 3.16、C++17 编译器、Python 3（冒烟测试）、Node（可选，JS 语法检查）。

```bash
# 构建
cmake -S . -B build -DCMAKE_BUILD_TYPE=RelWithDebInfo
cmake --build build -j

# 测试（单元 + 端到端冒烟）
ctest --test-dir build --output-on-failure

# 运行演示
./build/devstat --port 8080 --web-root web
```

浏览器打开 <http://127.0.0.1:8080/>。命令行查看状态：

```bash
curl -s http://127.0.0.1:8080/api/v1/status | python3 -m json.tool
```

## 门禁

```bash
./scripts/check_all.sh
```

Stage：configure → build（`-Wall -Wextra -Wpedantic -Werror`）→ ctest → 前端契约 → 分层守卫 → JS 语法 → checker 自检 → 评审门禁 → 发布门禁。每个 Stage 输出执行证据；FAIL 汇总为非零退出码。

单独运行：

```bash
python3 scripts/check_frontend.py
python3 scripts/check_arch.py
python3 scripts/release_gate.py build/devstat --marker DEVSTAT-FEATURE-SLICE-1 --json
python3 scripts/check_review_evidence.py doc/03-设计/reviews/s1-new-device-status.md --json --require-second
```

## HTTP 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/healthz` | 存活探针，`{"status":"ok"}` |
| GET | `/api/v1/status` | 设备状态 JSON；采集失败返回 `503 {"error":"..."}` |
| GET | `/api/v1/version` | 名称、版本、功能标记 |
| GET/HEAD | `/`、`/index.html`、`/tokens.css`、`/components.css`、`/app.js` | 静态管理页（精确白名单） |

非 GET/HEAD 返回 `405`（`Allow: GET, HEAD`）；其他路径 `404`。状态 JSON 字段与健康阈值见设计一页纸 §3。

## 运行参数

```
--bind <地址>      监听地址（默认 127.0.0.1）
--port <端口>      监听端口，0 = 临时端口（默认 8080）
--web-root <目录>  静态页目录（默认 $DEVSTAT_WEB_ROOT 或 web）
--version, -v      输出版本 JSON
--help, -h         帮助
```

## 目录结构

```
src/domain/        纯领域模型与健康规则（无 I/O）
src/application/   数据源端口 + 状态服务 + JSON 契约
src/adapters/      Linux /proc 适配器、HTTP 解析与服务
src/main.cpp       启动、CLI、信号
tests/             单元测试 + 端到端冒烟
web/               原生 HTML/CSS/JS 管理页（零外部依赖）
scripts/           门禁与守卫
doc/               需求/设计/计划/测试/评审
```

## 平台与风格决策

- **C++17 + CMake**，0 警告策略（`-Wall -Wextra -Wpedantic -Werror`）；分层依赖 `domain ← application ← adapters`，由 `scripts/check_arch.py` 强制。
- **不引入 VSOA/server_mgr**：最小模板不绑定框架；SylixOS 数据源通过 `StatusSource` 端口接入。
- **Web 原生实现**：先走 `/frontend-design:frontend-design` 并落前端设计文档；CSS 自定义属性令牌、语义地标、焦点可见、减少动效、AA 对比度（脚本计算）。
- **演示级 HTTP**：单线程 poll + 同步处理单连接、有界 8 KiB 请求、**2 s 连接总时限**（慢速客户端不会长期占用线程）、`Connection: close`；响应带 `X-Frame-Options: DENY`、CSP、`Referrer-Policy`。

## 限制与未覆盖（明确声明）

1. **SylixOS 真机未验证**：本切片只在 Linux 主机构建/测试；`/proc` 适配器不适用于 SylixOS，需新增适配器并在真机验证。Linux 结果不能当作设备结果。`main` 目前直接装配 Linux 适配器，平台工厂/条件编译未实现。
2. **无浏览器视觉/无障碍实测**：仅静态契约检查与人工目检；未做视觉回归、屏幕阅读器实测。
3. **无认证**：默认绑定回环（非回环绑定会打印警告）；对外监听前必须补认证/访问控制。
4. **非生产 HTTP**：无 keep-alive、并发、TLS、限流；不适合生产流量。带请求体的错误请求未读 body，响应后连接可能以 RST 关闭（主流客户端仍能收到响应）。
5. **413 响应路径未端到端覆盖**：解析层的 `TooLarge` 有单测；408 由慢客户端回归间接覆盖但未断言响应码。
