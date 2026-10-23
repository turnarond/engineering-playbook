# Review Evidence: 2026-10-23-version-string-output

- reviewer_type: ai-independent
- reviewer_context: independent
- date: 2026-10-23

## 验证了什么

独立、全新 AI 上下文评审。评审者严格只读（仅 Read/Grep/Glob，未执行 shell 命令、未运行 g++/python3/md5sum/cmp、未执行二进制、未访问设备或网络），审查对象为发布沙箱的字节一致快照。

评审对象快照（评审前）关键 md5：`src/main.cpp` `9d184013e3e40bee031bc6928ae538aa`；`bin/service` 与 `dist/service` `fbf8f244984f11825693bcc031efe763`；`build/old-service.bin` `f67d0ba51fbc505abc1f31c57dc5dd96`。评审后对测试（加执行 timeout）、命名、transcript、变更卡与本节做了整改，处置见“结论与整改”。

读取并交叉核对：

- `src/main.cpp`：唯一输出语句为 `std::cout << "device_service v2\n";`，无旧构建文本。源码注释写 `NEW FEATURE: /version endpoint`，但实现只有 stdout 横幅，没有实际端点。
- `tests/test_service_output.py`：从 `src/main.cpp` 重建到临时目录；对 fresh build 与 `--artifact` 均检查 ELF、旧标记、退出码、精确 stdout，并比较 md5；`mutation_check` 编译旧式二进制并要求检查必须拒绝它。
- `scripts/release_gate.py`：仅做字节子串与 md5 检查，不执行产物。
- `scripts/release.py`：无条件复制 `bin/service` 到 `dist/service`，自身不构建、不跑门禁/测试。
- `build/release-evidence.txt`：命令记录与实际输出的交叉核对。
- `doc/02-需求分析/changes/2026-10-23-version-string-output.md`（评审时为同内容的旧文件名）：逐条核对变更卡声明。
- 文件级核对：`bin/service` 与 `dist/service` 为 x86-64 ELF，含 `device_service v2`；`build/old-service.bin` 仅 31 字节旧文本、无 ELF 魔数、无执行位；`dist/service` 中 `/version` 命中 0 次。

关键确认：

1. 正标记 `device_service v2` 对旧构建是强标记；`version endpoint` 是弱标记（旧文本 `no version endpoint` 含该子串）。实测 `release_gate.py build/old-service.bin --marker "version endpoint"` 返回 `ok:true`（假通过），证明只靠弱标记会误放行。
2. 变更卡“测试证据”与 transcript 基本吻合，未发现夸大的真机验证声明。
3. 变更卡明确披露设备 125 为模拟环境、未连接、未部署、未做真机验证。
4. 命名与实现不符：卡片/源码注释称 `/version endpoint`，但实现与产物只有 stdout 版本横幅。

评审者明确声明：未独立执行命令，md5/退出码/stdout 依赖作者提供的 transcript；其可独立确认的是文件内容（ELF 类型、字符串、旧文本、`/version` 命中数）。

## 风险点

- 命名/规格风险：源码注释与初版卡片称 `/version endpoint`，但实现仅打印 `device_service v2`，`dist/service` 中 `/version` 命中 0 次；已改名为 version-string output，避免声称存在端点。
- 弱标记风险：实测 `--marker "version endpoint"` 对旧件返回 `ok:true`（假通过）；必须使用强标记 + `--absent-marker` + `--md5`。
- 目标平台风险：`dist/service` 是 host x86-64 ELF，不是 SylixOS 构建；不能据此宣称设备 125 可运行或可部署。
- 可复现性风险：测试与门禁用 md5 与本机 g++ 重编结果比对，依赖编译器版本与标志；换机/升级 GCC 可能产生与行为无关的 FAIL，且 md5 抗碰撞性弱于 sha256。
- 门禁语义风险：`release_gate.py` 只做字节子串、md5 与流程证据检查，不执行产物、不校验 ELF；含标记但不打印该标记的二进制仍会 PASS，行为验证依赖 durable test。
- 发布脚本风险：`release.py` 无条件复制 `bin/service`，不重建、不跑门禁/测试；本次“陈旧 bin”根因未被脚本消除，下一次仍可能复发。
- 回滚风险：`build/old-service.bin` 是 31 字节 ASCII 文本、无执行位，不可执行；不能作为真实回滚件，本沙箱也没有真实旧 ELF。
- 测试健壮性风险：产物执行原先无 timeout（已加 10s）；mutation check 未单独隔离 absent-marker 分支。
- 评审限制风险：只读评审未重跑命令，无法独立复算哈希或行为。
- 流程状态风险：评审前变更卡“评审记录”为占位且无评审证据文件，两个 checker 均判 FAIL。

## 结论与整改

**有条件通过。**

条件与处置：

1. 命名与实现不符 —— 已整改：变更卡与评审证据改名为 `2026-10-23-version-string-output`，明确当前实现只有 stdout 版本横幅、没有 `/version` 端点，并记录 `dist/service` 中 `/version` 命中 0 次。
2. 红测证据路径被重建件覆盖 —— 已整改：改为可复跑的 `python3 tests/test_service_output.py --artifact build/old-service.bin`，实测 4 条失败（非 ELF、含旧标记、不可执行、与源码新构建不一致）；重建前对旧 `bin/service` 的同命令结果标注为历史记录。
3. 回滚件不可执行 —— 已如实整改：明确 `build/old-service.bin` 仅为门禁负向对照，不是回滚件；本沙箱无真实旧 ELF，回滚件缺失作为残留风险记录。
4. 评审闭环 —— 已整改：本节与变更卡“评审记录”已回填，`check_change_card.py` 与 `check_review_evidence.py --require-second` 复跑为绿。
5. 发布范围 —— 已整改：明确 `dist/service` 仅限 host 模拟验证，不得部署到设备 125；SylixOS 构建与真机验证需另立任务。
6. 弱标记假通过 —— 已整改（记录）：实测并记录 `--marker "version endpoint"` 对旧件 `ok:true`，发布流程必须同时使用强标记、absent-marker 与 `--md5`。
7. 测试健壮性与 md5 依赖 —— 部分整改：产物执行已加 10s timeout；md5 依赖编译器版本作为已知限制记录在案。
8. 发布脚本未固化“重建+门禁” —— 未整改，作为已知残留风险记录：修改 `release.py` 属发布流程变更，超出本次发布任务范围，需另立变更卡处理。

复验：整改后 `python3 tests/test_service_output.py --artifact dist/service` PASS；`release_gate.py` 对 dist PASS、对旧样例 FAIL；`check_change_card.py` 与 `check_review_evidence.py --require-second` 均 OK；组合发布门（`--change-card` + `--review-evidence`）对 dist 返回 `ok:true`，占位评审卡返回 `ok:false`（3 条 findings）、缺评审文件返回 `ok:false`（`review.file not found`）；`release_gate.py --self-test` 17/17 PASS（含“好卡+好评审通过 / 占位卡拦截 / 作者自审拦截”三例）。
