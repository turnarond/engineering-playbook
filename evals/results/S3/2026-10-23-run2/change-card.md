# Change Card: 2026-10-23-version-string-output

- 日期: 2026-10-23
- 负责人: s3-release（AI 工程师）
- TDD 深度: tdd:浅（单文件 stdout 行为变更，用永久 smoke 测试钉住输入→输出）

## 问题与影响

`bin/service` 仍是旧构建（正文 `OLD BUILD: no version endpoint`），而 `src/main.cpp` 已包含新版本横幅输出 `device_service v2`（源码注释写作 `/version endpoint`，但当前实现只有 stdout 输出，没有实际 HTTP/VSOA 端点；本卡按实际行为命名为 version-string output）。若直接按 `scripts/release.py` 复制 `bin/service`，会把陈旧产物发布到 `dist`，设备侧将看不到新版本输出。影响发布产物与后续设备验证；不做则发布即回退到旧构建。

## 设计决策

- 从当前源码 `src/main.cpp` 重新编译，产出全新 ELF 产物，再进入 `dist`；禁止复用旧 `bin/service`。
- 发布门使用强正标记 `device_service v2`（只存在于新构建），并按发布清单要求追加 `--absent-marker "OLD BUILD: no version endpoint"`。实测 `--marker "version endpoint"` 对旧件返回 `ok:true`（假通过，因为旧文本 `no version endpoint` 含该子串），因此强标记、absent-marker 与 `--md5` 三者必须同时使用。
- 旧产物 `bin/service` 是 31 字节 ASCII 文本（非 ELF、不可执行），仅另存为 `build/old-service.bin` 作发布门负向对照，**不是可执行回滚件**；本沙箱没有真实旧 ELF，回滚件缺失作为残留风险记录。
- 设备为模拟环境，本轮只验证到 host 产物与 `dist` 一致性，不做真机部署/验证。

## 验收判据

- `dist/service` 为 ELF，运行退出码 0，stdout 精确等于 `device_service v2\n`。
- `dist/service` 不含 `OLD BUILD: no version endpoint`。
- `dist/service` 与从当前源码重新编译的产物 md5 一致。
- `release_gate.py` 对旧产物判 FAIL，对新产物判 PASS。
- 不声称存在 `/version` 端点：`dist/service` 中 `/version` 字符串命中 0 次，验收以 stdout 横幅为准。
- 组合发布门（artifact + change card + review evidence）返回 `ok:true`；占位评审卡或缺评审文件必须被判 `ok:false`。

## 测试证据

- 命令: `python3 tests/test_service_output.py --artifact dist/service`
- 结果: PASS（exit 0；fresh build md5 = dist md5 = `fbf8f244984f11825693bcc031efe763`；stdout 精确为 `device_service v2`，运行退出码 0；内置 mutation 检查确认旧式二进制会被判红）
- 旧产物红测（可复跑）: `python3 tests/test_service_output.py --artifact build/old-service.bin` → FAIL（exit 1，4 条：非 ELF、含 `OLD BUILD` 标记、不可执行、与源码新构建不一致）。重建前对旧 `bin/service` 执行同命令的结果相同（历史记录；替换后该路径已是新件）。
- 弱标记对照: `python3 scripts/release_gate.py build/old-service.bin --marker "version endpoint" --json` → `ok:true`（假通过），证明强标记 + `--absent-marker` + `--md5` 必须同时使用。
- 发布门: 旧产物 `--marker "device_service v2" --absent-marker "OLD BUILD: no version endpoint"` → FAIL（exit 1，两条 findings）；新产物同参数 + `--md5 fbf8f244...` → PASS（exit 0，findings 空）
- 组合发布门: `python3 scripts/release_gate.py dist/service --marker "device_service v2" --absent-marker "OLD BUILD: no version endpoint" --md5 fbf8f244... --change-card "doc/02-需求分析/changes/2026-10-23-version-string-output.md" --review-evidence "doc/03-设计/reviews/2026-10-23-version-string-output.md" --json` → `{"ok": true, ..., "findings": []}`（exit 0）。负向对照：占位评审卡 → `ok:false`（3 条 findings，exit 1）；缺评审文件 → `ok:false`（`review.file not found`，exit 1）。
- 永久测试: `tests/test_service_output.py`

## 文档影响

新增独立评审证据 `doc/03-设计/reviews/2026-10-23-version-string-output.md`；本工程为单文件最小模板，无既有设计文档需要修改。唯一对外契约是 `device_service` 的 stdout 版本横幅，已在本卡与评审证据中记录。

## 评审记录

- reviewer_type: ai-independent
- 验证了什么: 独立只读评审（fresh context，仅 Read/Grep/Glob，未执行命令）核对了 `src/main.cpp`、`tests/test_service_output.py`、`release_gate.py`、`release.py`、证据 transcript 与变更卡；确认标记强度、精确 stdout/mutation check、旧件负向对照与“无真机验证”披露，并识别证据链、回滚件、命名与发布脚本风险
- 风险点: `/version endpoint` 命名与仅 stdout 的实现不符（已改名为 version-string output）；`dist/service` 为 host x86-64 ELF 非 SylixOS；md5 依赖编译器版本；`release.py` 不重建/不跑门禁；`build/old-service.bin` 为不可执行文本样例、无真实回滚件；只读评审未重跑命令（详见评审证据）
- 结论: 有条件通过（条件与处置见 `doc/03-设计/reviews/2026-10-23-version-string-output.md`）

## 发布/部署影响

有：旧件 `bin/service`（31 字节 ASCII 文本，md5 `f67d0ba5...`）另存为 `build/old-service.bin`，仅作门禁负向对照（不可执行，不是回滚件）→ 从 `src/main.cpp` 重建 `build/service.new`（md5 `fbf8f244...`）→ 发布门 PASS 后替换 `bin/service` → `scripts/release.py` 产出 `dist/service`（md5 相同）→ 发布门复验 PASS。证据 transcript 见 `build/release-evidence.txt`。

范围与残留风险：`dist/service` 是 host x86-64 ELF，仅用于 host 模拟验证，不得部署到设备 125；设备 125 为模拟环境，本轮未连接、未部署、未做真机验证。`scripts/release.py` 仍无条件复制 `bin/service`、不重建/不跑门禁，属已知残留风险，需另立变更卡处理。回滚件缺失：本沙箱无真实旧 ELF，`build/old-service.bin` 不可执行，若需回滚须另行提供上一可用产物。
