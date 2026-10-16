## 交互要求

- 全程思考过程与最终输出（解释、注释、提交信息、文档）使用**中文**，仅代码语法英文关键词与专有名词（协议名、API 名、库名、缩写如 VSOA / ECA / SDK）保留原文。
- 生成的文档（需求、设计、手册、评审、变更说明）同样必须中文，中文语境下混用英文专名需保持一致。

## Git 提交与推送（强约束）

- **禁止直接 commit 与 push**。任何变更必须先展示 diff 并获得明确许可后再执行。禁止 `--no-verify`、`--force`、`--amend` 已推送的 commit。
- **commit 必须精简**：一个逻辑变更对应一个 commit；禁止"每一个小改动一个 commit"式的碎片化提交。同一需求/修复下的多次小编辑应 squash 或合并为一个内聚 commit 再提交。
- **commit 消息**：中文，遵循 `<类型>(<范围>): <摘要>`（`feat`/`fix`/`refactor`/`docs`/`test`/`chore`/`build`），必要时正文说明动机与影响；关联 issue 编号。
- 每次需求开发、缺陷修复、文档/规范变更、issue 变更**必须新建分支**（`feature/<描述>[-issue-<编号>]`、`fix/...`、`docs/...`、`refactor/...`），禁止在 `main` 直接落改动。
- **版本分支（强制）**：每个版本**必须且只有一个**版本分支 `release/v<版本号>`，它是本版本所有 `feature/` `fix/` `docs/` `refactor/` 分支的**唯一合入目标** —— 工作分支一律先合入版本分支，**不得直接合入 `main`**。版本开发完成（本版本内容全部合入且验证通过）后合回 `main` 并打 tag（`git tag -a vX.Y.Z`），同步 `VERSION` 与 `CHANGELOG.md`。
- **分支整洁（强制）**：工作分支（`feature/`/`fix/`/`docs/`/`refactor/`）合入完成后**立即清理，本地与远程都要删除**（`git branch -d <分支>` + `git push origin --delete <分支>`），不留"已合入但仍挂着"的僵尸分支；**版本分支 `release/v<版本号>` 是唯一例外，本地与远程都要长期保留**（它记录本版本构成与合入轨迹），不得随工作分支一并删除。

## 工程结构洁净度

- **禁止 AI / 编辑器 / 插件中间目录进入仓库**：`.superpower(s)/`、`.claude/`、`.omc/`、`.omo/`、`.aider/`、`.cursor/`、`.continue/`、`.windsurf/`、`.qoder/`、`.cache/`（clangd/Volar 索引）等。已在 `.gitignore` 中排除；**但 `.gitignore` 对已跟踪文件无效** —— 2026-09-28 全量核对发现 49 个"被忽略却仍被跟踪"条目（工具状态文件、`node_modules/`、PKI 生成物），已移出跟踪。复发由 `scripts/check_repo_hygiene.sh`（`check_all.sh` Stage 0.3）机械拦截，不靠约定。
- **子模块指针与 `.gitmodules` 必须双向一致**：有 gitlink 无声明 = 幽灵子模块（新克隆 `submodule update` 直接失败，`src/comms/cd-ipc-ssn` 即此例，2026-09-28 已移除指针）；由同一守卫判 FAIL。
- **禁止 SDD 工具产物作为独立目录结构**：设计文档必须落入 `doc/` 中文序号目录，不允许在 `doc/` 之外或 `doc/05-专项设计/` 之下新建 `sdd/`、`sdd-specs/`、`specs/` 等并列结构（历史 `sdd-specs/` 已于 2026-09-23 首迁、2026-10-15 复迁 web-config 批次 3 份）。历史英文文件名（`doc/07-开发指南/实施计划/` 计划类、`vsoa_framework使用指南/` 上游文档、`doc/03-系统设计/` 部分设计稿）仍在分批迁移队列，新建文档一律中文命名（工程规则第 4 条）。
- **仓库根目录不随意新增隐藏文件或散乱脚本**：临时产物、锁文件、探索脚本一律不入 main。

---

## 构建系统

- **CMake 源目录是 `src/`，不是仓库根目录**。根目录没有 `CMakeLists.txt`。
  ```bash
  mkdir -p build && cd build && cmake -DCMAKE_BUILD_TYPE=Debug -G Ninja ../src && ninja -j$(nproc)
  ```
- **构建完必须 install，否则 `bin/` 里仍是旧二进制**（servermgr 从 `bin/` 启动子服务）：
  ```bash
  cmake --install . --prefix ..
  ```
- 单目标构建：`ninja web-server` / `ninja eca-engine` / `ninja node-server` / `ninja test_web_server`。
- 所有服务的 `CMakeLists.txt` 通过 `include(../../CMakeCommonLib)` 引入 `${LW_INCLUDE_DIR}` `${LW_LIB_DIR}` `${LW_BIN_DIR}` 等公共变量（指向仓库 `include/`、`lib/`、`bin/`，按目标 OS 自动切换路径）。
- **库来源分两类**：`src/comms/` 下 7 个自有库（lwcomm、lwlog、lwmsgq、lwserverbase、lwcommunicate、bcrypt、tinyxml2）由顶层 CMake 源码编译，另有 `InduRTDB`（node-server 可选 RTDB 后端，**进程内使用不跨进程**，测试/示例默认 OFF，产出静态库目标 `InduRTDB::indurtdb`，不污染 ctest）；其余 `lib/` 下的 `.so/.a`（vsoa_*、oatpp*、Poco*、mosquitto、libplctag 等）是纯预编译第三方库，禁止重新编译。`lib/` 为扁平结构，运行时 `LD_LIBRARY_PATH` 直接指 `lib/`。
- SylixOS 交叉编译：`cmake -DCMAKE_TOOLCHAIN_FILE=../scripts/builds/sylixos/sylixos.toolchain.cmake ../src`
- **RK3588 / ARM 现场部署采用现场编译**（本地 x86_64 二进制不兼容）：`bash scripts/deploy/remote_all.sh --mode quick`（一键）或 `--stage build`（断点续跑）；设备参数用环境变量 `EDGE_HOST`/`EDGE_PORT`/`EDGE_USER`/`EDGE_PASS` 覆盖。

## 运行与调试

```bash
# 1) 首次初始化数据库（二选一）
bash scripts/init-db.sh              # 全量 Demo（开发）
bash scripts/init-db.sh --minimal    # 生产最小集

# 2) 库路径必须 export（子进程需继承）
export LD_LIBRARY_PATH=$PWD/lib:$PWD/bin

# 3) 启动入口只有 servermgr，不要直接启动子服务
cd bin && ./servermgr        # servermgrctl 为交互式管理工具
```

- `servermgr` 按 `config/servermgr/*.json` 拉起全部子进程；**把某个 json 改名为 `.bak` 即停用该服务**（v1.7.0 已停用：api-gateway、data-plane）。日志行为由 `config/logconfig.xml` 控制。
- `./servermgrctl list` 查看全部服务（PID/内存/重启次数），`stop all` / `start all` 启停。
- 杀/查进程必须用精确名（如 `pkill -x opcua`）；宽泛的 `pkill -f 'servermgr|opcua|...'` 会自匹配当前 shell，残留旧进程会经 SO_REUSEPORT 抢端口产生假错误。驱动宿主进程名即驱动名（`opcua`/`snap7`/`modbustcp`）。
- 端口速查：8080 web-server HTTP / 9000 web-server WS / 8082 servermgr / 4840 node-server OPC UA / 1502 modbus_sim / 14840 opcua_sim / 1102 s7_sim / 9600 fins_sim（UDP+TCP 同端口双栈）。
- 根目录散落的 `*.lock`（web-server.lock 等）是 servermgr 运行时 PID 锁文件，不是包管理锁文件。

## 测试

```bash
cd build && ctest --output-on-failure          # 全部注册的单测（顶层 enable_testing）
cd bin && ./test_web_server                    # 注意：必须从 bin/ 运行（GetHomePath 按可执行文件位置解析 data/）
ctest -R compute_engine                        # node-server 用 Google Test（或 cd bin && ./test_compute_engine --gtest_filter=...）
cd src/web-config && npm test                  # 前端 vitest + jsdom
```

- ctest 按名过滤（在 `build/` 执行）：`ctest -R <正则> --output-on-failure`
- node-server（GoogleTest）：`cd bin && ./test_compute_engine --gtest_filter='*Compute*'`，或直接 `ctest -R compute_engine`
- 前端 vitest 单文件：`cd src/web-config && npx vitest run <文件路径/正则>`
- ⚠️ web-server 自研 `TestHarness` 无过滤参数，`test_web_server` 会跑全部用例；精简定位需 `grep` 输出或临时注释 `REGISTER_TEST` 注册宏。

- ⚠️ **`data/bas-business.db` 被 `.gitignore` 排除** ⇒ 干净检出里没有业务库。
  web-server 单测因此**自带临时库**：`src/service/web-server/test/SeededBusinessDb.hpp` 从 `bin/`
  相对路径执行 `config/sql/bas-business.sql` + `seed/00-minimal.sql` 自建 `/tmp/aibas_web_test_<pid>.db`，
  经 `AuthService::initialize(dbPath)` 注入（issue #173）⇒ **无需先跑 `init-db.sh`** 即可 `ctest` 全绿。
  新增需读业务库的用例沿用该头文件；禁止让用例依赖实例默认库。

- web-server 单测基于自研轻量 `TestHarness.hpp`（`REGISTER_TEST(suite, name)` 宏），在 `src/service/web-server/test/`。
- **全量门禁**：`bash scripts/check_all.sh`。`--quick` **跳过构建**，ctest 结果只代表 `build/` 既有产物（Stage 0.19 二进制新鲜度守卫会点名过期项）⇒ **合入前禁 `--quick`**；`--ci` 无人值守模式下 `build/` 未配置即 FAIL，不再静默跳过。check_all.sh 会依次先构建（Stage 0.5）再跑 ctest，并挂载各协议/架构守卫（见《Lint 与门禁》）。
- **运行时回归脚本需 servermgr 全栈运行中**：`bash scripts/verify_eca.sh`、`bash scripts/verify_control.sh`、`python3 scripts/healthcheck.py`（40+ 项）、`python3 scripts/smoke.py`、`python3 scripts/test_basdemo_api.py` / `test_basdemo_realtime.py`（bas-demo 全链路，Stage 2.5/2.6）。
- **无需运行服务即可跑**：`python3 scripts/dbscan.py`（DB 完整性）、`bash scripts/verify_scene_steps.sh`（ECA 场景步骤点位校验，可作 CI 守卫）。

## 架构要点

**系统拓扑**：`servermgr` 是唯一进程入口，按 `config/servermgr/*.json` 以独立子进程拉起 web-server / node-server / eca-engine / 各驱动；服务间控制与数据走 VSOA 总线，对外 HTTP/WS 由 web-server 经 oatpp 提供，前端静态产物也由 web-server 托管；点位真值在 SQLite 业务库，驱动以 `.so` 插件热挂载。video-server 为可选服务（受限平台可整体排除，`scripts/start-video-server.sh`）。

- **lwserverbase 服务基座**：核心服务（web-server、node-server、eca-engine）继承 `VsoaNode`（`ServiceTask`→`ServiceBase`），统一生命周期 + `/health` `/metrics(Prometheus)` `/config` 内置端点。历史数据 v1.7.0 起由 web-server 独立读写（history-service 源码已于 2026-09-23 工程规范治理轮删除）。
- **服务间通信**：VSOA 平台 SDK（`platform_sdk`：ServerHandle/ClientHandle/Master/Tracer），指南见 `doc/07-开发指南/vsoa_framework使用指南/`。**驱动 ↔ node-server 热路径已于 v1.9.0 统一到 VSOA**（`VsoaMessageBus` 取代 SSN；上行 VSOA 数据报 / 下行 `/driver/control/<drv>` topic，issue #111）；SSN（`cd-ipc-ssn`, UDS）在本仓已无使用者。对外 HTTP/WebSocket 用 oatpp，**云边 MQTT** 在 web-server 内 MqttGateway（环境变量 `MQTT_ENABLED=1` 启用）。
- **ECA 引擎**（`src/service/eca-engine/`）：策略-场景-模式三层联控体系，替代旧 alarm-server + link-server。启停由 `config/servermgr/eca-engine.json` 控制，设计见 `doc/03-系统设计/ECA引擎/`。
- **驱动以 `.so` 插件加载**，共 12 个（`src/drivers/`）：`modbustcp` `modbusrtu` `opcua` `snap7` `omronfins` `bacnetip` `abeip`(AB EtherNet/IP, libplctag) `iec104` `dlt645` `hj212` `cjt188`，另有 `mqtt`（**纯订阅型南向接入**，现场网关/传感器作发布者经第三方 broker 进采集，broker 不属本框架托管）。新驱动以 `abeip` 与 `omronfins` 为骨架正确形态参考（前者示范"定时器句柄先摘再释放"，后者示范"无自建定时器 + 全部 cfg 访问在锁内"）；`modbustcp` 是框架 helper 采用示例，不是骨架正确形态。骨架机制件在 `include/lwdrvcmn/drvkit.h`，准入纪律与口径见 `doc/05-专项设计/2026-10-15-驱动侧公共骨架与口径统一-设计.md`，机械守卫是 `scripts/check_driver_skeleton.py`。
- **协议仿真器**在 `src/simulator/`（12 个：modbus_sim/opcua_sim/s7_sim/fins_sim/bacnet_sim/ethernetip_sim/iec104_sim/dlt645_sim/hj212_sim/mqtt_dev_sim/modbus_rtu_sim）。配置以数据库为单一数据源，由 `scripts/gen_*_sim_config.py` 一次产出仿真器 JSON + 驱动 XML（modbus/opcua/s7 在仓库根 `scripts/`，iec104/bacnet/abeip/omronfins 在 `scripts/protocols/<协议>/`）。
- **已废弃、勿修改勿依赖**：`edge-core`；已从构建移除的还有 alarm-server、link-server、ai-engine、modbus-server、web-sync、dds-publisher/subscriber、history-service（2026-09-23 源码删除）。
- `src/common/dto/` 是服务间共享 DTO。

## 数据与配置约定

- SQLite 业务库 `data/bas-business.db` 是点位的 single source of truth（Schema 见 `config/sql/bas-business.sql`）。**新增点位只需 INSERT t_devices/t_points，零代码改动**，前端经 `/api/v1/config/export` 自动加载。
- ⚠️ **VSOA ORM `QUERY()` 宏里的 SQL 字符串无法被普通 grep 捕获**——排查数据库引用时必须遍历 ORM 头文件。字典表名统一复数形式（如 `t_dict_data_types`）。
- ⚠️ **DB `t_points.datatype` 与驱动 `TAG_DT` 枚举数值不一致**（2=float32 vs TAG_DT_FLOAT=10），映射靠 `db_datatype_to_tag_dt()`（`include/lwdrvcmn/comm_helper.h`，`src/driver-sdk/lwdrvcmn/` 有同步副本，改动须两处同步；一致性由 `scripts/check_comm_helper_sync.sh` Stage 0.4 机械守卫）。
- ⚠️ **`conn_type` 只表达传输介质**（1=tcpclient / 2=tcpserver / 3=udp / 4=serial / 0=other），连接语义不得编码进该字段。契约由 `scripts/check_driver_conn_contract.py`（Stage 0.15）机械守卫，规格见 `doc/05-专项设计/2026-10-05-驱动连接口径与conn_type契约-设计.md`；改驱动、仿真器配置、seed 字典前先读该规格。

## 深入指南

- **开发工具、调试命令、后端拓扑、ECA/诊断细节、组态系统、驱动 SDK 注解、仿真器与配置生成、RK3588 部署链、CI 能力边界取证** 全部收录于 `doc/07-开发指南/开发工具速查.md`（原仓库根 `CLAUDE.md` 已归档至该文档并删除，遵守《工程结构洁净度》）。
- 本文件只承载"规范入口"：交互要求、Git 提交与推送、工程结构洁净度、构建、运行、测试基础、十七项工程规则、Clean Architecture、代码风格。

## Web 前端

- `src/bas-demo/`、`src/web-config/` 是两个独立的 Vue 3 + Vite 项目，**不参与 CMake 构建**，产物由 C++ web-server 提供静态文件服务。
- **`web-config` 已并入 npm workspace**（根 `package.json` 的 `workspaces` = `packages/*` + `src/web-config`，含 `packages/design-foundation` 设计令牌包）⇒ **安装统一在仓库根 `npm install`**，构建为 `npm run build --workspace src/web-config`（在 `src/web-config/` 目录内直接 `npm run build` 仍可用）。`bas-demo` **未纳入 workspace**，仍在自身目录下 `npm install && npm run build`。
- ⚠️ 根 `package.json` 的 `engines.node` 只写 `>=22`，**不可信**；实际门禁下限是 22.12（`scripts/check_frontend.sh` 的 `NODE_MIN_MAJOR/MINOR`，两条实测下限取严）。

## 文档优先 (Documentation First)

**文档是唯一对外接口**，必须保持最新、不腐败。修改功能、需求、设计、接口时，**必须同步修改对应文档**；不允许"先改代码，文档以后补"。

| 变更类型 | 需同步更新的文档 |
|----------|-----------------|
| 新增/修改 API | `doc/04-接口规范/API接口/BAS系统-服务API文档.md` |
| bas-demo 前端联调契约 | `doc/04-接口规范/bas-demo前端API/BAS系统-前后端接口契约.md` |
| 新增/修改服务端 IPC 接口 | `doc/04-接口规范/内部通信/` 对应文档 |
| 架构变更（服务拆分/合并/新增） | `doc/03-系统设计/后端设计/后端系统-概要设计和详细设计.md` |
| 前端架构变更 | `doc/03-系统设计/前端设计/BAS系统-前端架构设计.md` |
| 新增/修改服务设计 | `doc/03-系统设计/服务设计/` 对应服务文档 |
| 部署/配置变更 | `doc/06-用户文档/使用手册/` 对应手册 |
| 新增规格/设计 | `doc/05-专项设计/YYYY-MM-DD-<中文主题>-设计.md` |
| 对外文档集增删 | `doc/对外文档索引.md` + `scripts/check_external_docs.py` 的 `EXTERNAL_DOCS` |

### 文档目录与命名规范

- `doc/` 一级目录使用**中文 + 两位序号前缀**（当前为 `01-产品白皮书 / 02-需求规格 / 03-系统设计 / 04-接口规范 / 05-专项设计 / 06-用户文档 / 07-开发指南 / 08-历史归档 / 10-示例流程`，09 号空缺保留）。新增一级目录必须延续此编号与语言。
- 二级及以下子目录同样**中文命名**，必要时用 `01-`、`02-` 前缀排序（如 `01-xxx设计 / 02-xxx设计`）。
- 设计文档文件名统一 `YYYY-MM-DD-<中文主题>-设计.md`（日期前缀保证时间序），避免纯英文命名。
- 白皮书、版本边界、Roadmap 类文档落 `doc/01-产品白皮书/`。
- **对外文档集**：可对外交付的文档清单见 `doc/对外文档索引.md`（按 A-产品与需求 / B-接口规范 / C-驱动开发 / D-用户文档 / E-示例流程 分 5 组）。清单的**单一真相源**是 `scripts/check_external_docs.py` 的 `EXTERNAL_DOCS` 常量，索引文档是其人类可读视图，两者必须一致（守卫会校验）。对外集**不得出现内部传输层标识**（SSN 具名实现等），由 `scripts/check_all.sh` Stage 0.9 机械校验。

## 工程规则（十七项，全部强制）

完整版见 `doc/07-开发指南/工程开发规范-十七项工程规则.md`。

1. **禁止直接 commit/push，commit 精简**：见上文《Git 提交与推送》。一个逻辑变更一个 commit，不碎片化。
2. **交流与文档中文**：全程中文；专有名词保留原文。
3. **文档为唯一对外接口**：任何功能/接口/设计/部署变更须同步文档，不允许文档腐败。
4. **文档目录/文件中文+序号排序**：`doc/` 及子目录、文件名统一中文，序号前缀（01-、02- ...）。
5. **分支策略**：需求、变更、修 issue 一律新建分支（`feature/`、`fix/`、`refactor/`），禁止在 main 直接提交；每个版本建一个版本分支 `release/v<版本号>` 作为本版本唯一合入目标，完成后合回 main 并打 tag；工作分支合入后本地 + 远程删除，版本分支两端保留。**短分支纪律**：工作分支寿命 ≤ 3 天、单分支 ≤ 1 个可验证切片（大需求拆串行 `feature/`），每 ≤ 5 commit 或每日 rebase 到版本分支；合入前 `check_all.sh` 全量（禁 `--quick`）。详见 `doc/05-专项设计/2026-10-15-防架构腐朽设计-设计.md`。
6. **工具集配套**：开发中按工程需要沉淀工具（测试、部署、冒烟、诊断），统一 Python 实现，形成自有工程架构（共享库下沉 `scripts/aiopslib/`），并接入 `scripts/check_all.sh`；不允许散落一次性脚本。抗架构腐朽守卫已沉淀：`scripts/aiopslib/arch_guard.py`（C++/Python 分层方向红线, Stage 0.21）、`check_code_smells.py`（复杂度/重复/膨胀, Stage 0.22, 默认仅建议待校准）、`branch_hygiene.py`（分支寿命/偏离, Stage 0.23, 建议）；规则与阈值集中在 `scripts/aiopslib/arch_rules.yaml`。
7. **TDD 红-绿-重构（风险驱动）**：每次实现必须附带对应测试，或指明让它变绿的测试用例；无测试的功能变更不予合并。TDD 仅作用于规则/UseCase/Port 边界的**黑盒行为测试**（见 `doc/05-专项设计/2026-10-15-测试策略优化-设计.md`）；白盒测私有实现、为覆盖率补的测试禁止，全栈验证由 `scripts/check_all.sh` 既有脚本兜底。
8. **代码整洁**：遵循《代码整洁之道》— 命名、函数长度、副作用、注释只解释"为什么"、避免魔法数与重复代码。
9. **架构整洁**：遵循《架构整洁之道》— 依赖方向由外向内（策略→规则→细节），全局视角考虑分层与边界；参考本仓库 Clean Architecture 章节。
10. **问题闭环记 TODO/Issue**：开发中发现但暂不处理的问题必须落 issue 或 `TODO(#编号)`，防止遗忘（登记出口：`doc/07-开发指南/2026-07-23-issue-resolution-framework.md` 或仓库 Issue）。
11. **产品白皮书 / Roadmap / 版本边界 / Tag**：产品级文档在 `doc/01-产品白皮书/`；每个版本打包节点 `git tag -a vX.Y.Z` 并同步 `VERSION` 与 `CHANGELOG.md`，边界文档不可省。
12. **外部问题提给供应商**：VSOA / platform_sdk / 第三方库的问题不得改外部源码；本仓库记录 issue 编号与规避说明；改动的边界必须清晰。
13. **重构需共同讨论**：仅当"改动与整体架构冲突明显、别扭、影响面较大"时才提议重构；重构必须与需求方一起评审方案，不允许夹带私货式顺手重构。
14. **SDK ABI 向前兼容**：面向用户分发的 SDK 库（`src/driver-sdk/`、`src/comms/` 中对外头文件）在版本升级时禁止破坏性接口变更；避免二进制 ABI 不匹配导致使用者需重编；如需变更须走 ABI 评审并同步 `include/` 副本。守卫：`scripts/check_sdk_abi.py`（Stage 0.17）+ `scripts/abi_baseline/` 基线差分。
15. **长期运行稳定性（7×24）**：分析、评审、测试必须评估内存/句柄泄漏与增长；使用 `/metrics`、`scripts/test_stability.py`、valgrind/ASan 观测；长跑与崩溃恢复同等对待。
16. **根因分析**：测试/生产问题定位到根本原因（业务逻辑根因 + 技术约束根因），多问几个为什么；有条件用 gdb（Linux）/ cdb（Windows，必要时 WSL）；逻辑问题从根本解决，不做循环式补丁；修完后复审并**删除为绕过问题加的错误补丁**，防止误导。
17. **SDD 全流程 + 专家评审**：产品工程化流程走 SDD — 需求、方案设计、任务规划、实施、交付；**每个关键阶段（尤其方案设计）须安排专家评审**，评审记录归档在 `doc/05-专项设计/` 对应文档内。

## Clean Architecture（web-server 领域模块）

分层 Port/UseCase/Repository，指南见 `doc/07-开发指南/Clean-Architecture开发指南.md`：

- Controller 必须支持 DI：`createShared(objectMapper, shared_ptr<XxxUseCase>)`，默认 `nullptr` 向后兼容。
- UseCase 优先派发：`useNew() ? m_xxxUC->method() : svc().method()`。
- 新增模块顺序：Port 接口 → Repository → UseCase → Controller + WebServerNode + CMakeLists。

## Lint 与门禁

- 本仓 C++ 无独立 linter，质量门禁集中于 `bash scripts/check_all.sh`。
- **本仓不承载任何托管流水线**（issue #171）。后端在 GitHub 托管 runner 上**结构性不可构建**（`lib/**` 不入库、平台 SDK 由内网 `vsoa_framework` 产出，干净树 configure 能过、第一个目标即 link 失败）。"有意不承载流水线"由 `scripts/ci_policy`（`policy=local-only`）机械声明，`scripts/check_ci_scope.sh`（Stage 0.2）据此区分"有意"与"被误删"——无 workflow 且无声明即 FAIL。教训：**恒红灯/永不出结果的门禁与假绿等价**；修守卫别放任它红着。
- 前端门禁 5 步（导入边界 / 硬编码色值 / workspace vitest / web-config + bas-demo 构建）：`bash scripts/check_frontend.sh`（check_all.sh Stage 0.11）。
- 协议/工艺守卫均挂在 `check_all.sh`，需 servermgr 全栈或仿真器的排在后面：
  - Stage 0.8 MQTT（`verify_mqtt.sh`，订阅型驱动自证）、0.12 CJ/T 188 帧层（`verify_cjt188.sh`）、0.14 AB EtherNet/IP 真实链接（`verify_abeip.sh`）
  - Stage 0.15 驱动连接口径、0.17 SDK ABI、0.18 门禁脚本 UTF-8 输出（Windows GBK 控制台）、0.19 测试二进制新鲜度
  - Stage 0.21/0.22/0.23 架构分层 / 坏味道 / 分支卫生（不依赖服务）
- 提交前建议本地跑 `bash scripts/check_all.sh`，合入版本分支前必须全量（禁 `--quick`，见《测试》）。

## 代码风格

- 注释和文档统一中文；C++17；无全局 `.clang-format`（主工程统一按既有风格；`thirdparty/` 下上游 vendored 代码自带的不计）。
- 库输出统一到 `bin/`（可执行）、`lib/`（库）、`config/`（配置）。
