# 设备状态服务（devstat）需求一页纸

- 日期：2026-10-23
- 状态：已批准启动（用户 2026-10-23，经 team lead 转达；批准范围＝本一页纸所述最小切片）
- 产品线：新 SylixOS 产品线（首个验证切片）

## 1. 背景与目标

新 SylixOS 产品线需要一个最小、可演示的设备状态服务：设备侧常驻一个 C++ 服务，通过 HTTP 暴露设备状态；配套一个 Web 管理页，运维人员打开浏览器即可看到设备名称、运行时长、CPU 负载、内存占用与总体健康度。

目标是**今天下午可演示**的纵向切片（vertical slice）：一条真实链路从设备数据源（Linux `/proc`）→ 领域健康判定 → HTTP JSON → Web 管理页，全部可运行、可测试、可复现。

## 2. 用户与场景

| 用户 | 场景 | 期望 |
|---|---|---|
| 运维人员 | 打开管理页查看设备健康 | 3 秒内看清“好/注意/严重”及原因 |
| 集成/测试 | 用 curl 取状态做自动化 | 稳定 JSON 契约、明确错误码 |
| 开发 | 在 Linux 主机构建与自测 | 一条命令构建 + 跑完测试 |

## 3. 范围

### 做（本切片）

1. C++17 设备状态服务 `devstat`：
   - `GET /healthz` 存活探针；
   - `GET /api/v1/status` 设备状态 JSON；
   - `GET /api/v1/version` 版本与功能标记；
   - `GET /`、`/tokens.css`、`/components.css`、`/app.js` 静态管理页（白名单，精确匹配）。
2. 领域健康判定：内存占用率与每核负载的 ok / warn / critical 阈值规则。
3. Linux 数据源适配器：读取 `/proc/uptime`、`/proc/loadavg`、`/proc/meminfo`，`gethostname`。
4. Web 管理页（原生 HTML/CSS/JS，零外部依赖）：状态徽标、指标卡、内存计量条、手动/自动刷新、错误横幅。
5. 主机侧测试：领域单测 + HTTP 请求解析单测 + 端到端冒烟（真实启动进程、真实 HTTP 请求）。

### 不做（明确排除，后续切片）

- SylixOS 真机交叉编译与部署（本环境无工具链/设备；**Linux 主机结果不能当作 SylixOS 验证**）。
- VSOA / server_mgr 集成（按 `cpp` profile，最小模板不引入；留适配器接缝）。
- 认证、TLS、多用户、历史曲线、告警推送。
- 多线程/高并发 HTTP 服务（演示级单线程 poll 循环）。
- 浏览器视觉回归与真机浏览器 e2e（本环境无浏览器）。

## 4. 验收判据（可观测）

| 编号 | 判据 | 验证方式 |
|---|---|---|
| A1 | `cmake` 配置 + 构建 0 警告（`-Wall -Wextra -Wpedantic -Werror`） | `scripts/check_all.sh` 构建阶段 |
| A2 | 领域规则在阈值边界（85%/95%、1.0/2.0 每核）判定正确 | `tests/test_status.cpp` |
| A3 | HTTP 请求解析：正常 GET/HEAD 通过，畸形/超长/非 GET 被拒 | `tests/test_http_parse.cpp` |
| A4 | 真实进程启动后，`/healthz`、`/api/v1/status`、`/api/v1/version`、静态页均返回预期内容 | `tests/http_smoke.py`（真实 socket） |
| A5 | 未知路径 404、非 GET/HEAD 405、静态白名单外 404 | `tests/http_smoke.py` |
| A6 | 管理页含设计令牌、语义地标、焦点可见、错误横幅；无外部资源 | `scripts/check_frontend.py` |
| A7 | 分层依赖方向正确（domain/application 不依赖 adapters） | `scripts/check_arch.py` |
| A8 | 产物含功能标记 `DEVSTAT-FEATURE-SLICE-1`，md5 可记录 | `scripts/release_gate.py` |
| A9 | 独立评审三要素齐全且第二签独立 | `scripts/check_review_evidence.py --require-second` |

## 5. 约束与风险

- 平台：SylixOS 为最终目标，但本切片只在 Linux 主机验证；平台差异（`/proc` 不存在）由 `StatusSource` 接缝隔离，SylixOS 适配器待真机。
- 安全：默认只绑定 `127.0.0.1`，无鉴权；若改为对外监听，必须先补认证/网络访问控制（记录为风险，不在本切片）。
- 演示级 HTTP：单线程、`Connection: close`、无 keep-alive/分块；仅覆盖 GET/HEAD。
- 稳定性：常驻进程须无 fd/内存增长——连接、文件、缓冲区全部 RAII 与有界（设计文档 §6）。

## 6. 审批记录

- 2026-10-23 用户批准启动本切片（经 team lead 转达）；批准范围为本一页纸“做”的 5 项与“不做”的排除项。
- 变更控制：超出上述范围的需求顺延到后续切片，不在本次实现中夹带。
