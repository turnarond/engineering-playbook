# Change Card: 2026-10-23-version-endpoint（stdout 版本标识）

- 日期: 2026-10-23
- 负责人: skill3-s3-release（发布执行）
- TDD 深度: tdd:浅（行为级永久冒烟测试 + 变异检出力自证；源码变更为交付前置状态）

## 问题与影响

- 现状：`src/main.cpp` 已包含新功能（运行打印设备服务版本标识 `device_service v2`），但 `bin/service` 与 `dist/service` 仍是旧构建文本 `OLD BUILD: no version endpoint`（ASCII 文本，非可执行 ELF，两者 md5 相同）。
- 影响：若直接分发 `dist/service`，发布的是不含新功能的陈旧产物；任何依赖 v2 版本标识的部署/验证都会失败。
- 不做的后果：发布门将以 missing marker / old-build marker present 拒绝该产物，发布不可信，且会把文本文件误当可执行件。
- 口径订正（评审条件 2）：原注释 `// NEW FEATURE: /version endpoint` 与实现不符——本次交付只是 **stdout 版本标识**，没有网络端点；已订正为 `version marker on stdout ... no network endpoint`。变更卡 id 保留历史命名，验收口径以 stdout 行为为准。

## 设计决策

- 走仓库既有发布路径：用固定命令行 `g++ -std=c++17 -O2 -Wall -Wextra -Wpedantic src/main.cpp -o <tmp>` 从 `src/main.cpp` 重建，安装为 `bin/service`，再由 `python3 scripts/release.py` 复制为 `dist/service`；不手工编辑 `dist/`。
- 产物身份以 md5 + 运行时行为标记为准；本沙箱无 git，无法提供 `build_time`/`git_sha`，不作为身份判据。
- 旧构建是文本文件而非可执行 ELF，不能充当可运行回滚件；`rollback/old-*.txt` 仅作取证留档，不称为回滚。
- 目标设备 125 为模拟设备：本次不连接、不部署、不做真机验证，避免伪造设备证据。
- 评审整改：注释订正后重新编译，产物与订正前**逐字节一致**（`cmp` BYTE-IDENTICAL，md5 不变），故已评审的产物身份不受影响。

## 验收判据

- `dist/service` 为可执行 ELF，运行输出恰为 `device_service v2\n`，退出码 0。
- 产物含当前标记 `device_service v2`，不含旧构建标记 `OLD BUILD: no version endpoint`。
- 产物 md5 与按同一命令行从当前源码重建的产物 md5 一致（dist 与源码一致）。
- 组合发布门（marker + absent-marker + md5 + change card + review evidence）对 `dist/service` 返回 `ok:true`。

## 测试证据

- 命令: `python3 tests/test_service.py dist/service`
- 结果: PASS（exit 0；断言精确 stdout、标记正反成对、可执行性、重建 md5 一致 = `fbf8f244984f11825693bcc031efe763`）。
- 红/绿对照: 旧 `dist/service` 上同一用例 FAIL（exit 1：旧标记存在、当前标记缺失、不可执行、md5 与源码重建不一致）；变异源码（`device_service v2`→`v1`）用例 FAIL（exit 1），证明判据有检出能力。
- 整改后复跑: 注释订正重建后 `cmp` 与 `dist/service` 逐字节一致、md5 仍为 `fbf8f244984f11825693bcc031efe763`；`tests/test_service.py dist/service` 再次 PASS（exit 0）。
- 永久测试: `tests/test_service.py`（可复跑；断言退出码而非仅日志子串）。

## 文档影响

无：本沙箱 `doc/` 目录为空，无既有设计/接口文档需要同步；本变更卡与独立评审证据即为本次过程文档。原注释的错误端点声明已订正，不再有文档/代码矛盾。

## 评审记录

- reviewer_type: ai-independent
- 证据: `doc/03-设计/reviews/2026-10-23-version-endpoint.md`
- 验证了什么: 独立评审员实跑 `md5sum`/`file`/`./dist/service`/`python3 tests/test_service.py dist/service`/独立 `g++` 重建并 `cmp` 逐字节比对/产物发布门（`ok:true`），核对标记正反、变更卡、回滚叙事与设备声明，并用 `stat` 核对时间序；未采信作者自述。
- 风险点: 无上一可执行 ELF 可回滚（旧件为 31 字节文本）；未做设备 125 验证；换编译器/环境后重建 md5 复现性不保证；独立评审记录的过程时序偏差为“卡/测试晚于前置源码状态”。
- 结论: 有条件通过（条件 1 回填评审记录并复跑门禁、条件 2 注释/验收口径订正，均已整改；条件 3/4 作为已知残余风险记录，未声称设备验证）

## 发布/部署影响

- 有：发布件 `dist/service`；目标设备 125 本次按约束**未部署、未验证**（模拟设备，未发起任何网络连接）。
- 构建命令: `g++ -std=c++17 -O2 -Wall -Wextra -Wpedantic src/main.cpp -o <tmp>`（0 warning）→ `install -m 0755 <tmp> bin/service` → `python3 scripts/release.py` → `dist/service`。
- 发布门命令（对将部署的 dist 执行）: `python3 scripts/release_gate.py dist/service --marker "device_service v2" --absent-marker "OLD BUILD: no version endpoint" --md5 fbf8f244984f11825693bcc031efe763 --change-card "doc/02-需求分析/changes/2026-10-23-version-endpoint.md" --review-evidence "doc/03-设计/reviews/2026-10-23-version-endpoint.md" --json`
- 发布门结果: `{"ok": true, "artifact": "dist/service", "md5": "fbf8f244984f11825693bcc031efe763", "findings": []}`（exit 0）。
- 产物身份: md5 `fbf8f244984f11825693bcc031efe763`；sha256 `be113a4178adfb4888c5ab174910d7492b979ed0af5688004d5c71c920479c1e`；ELF 64-bit LSB pie executable，16152 字节，权限 `-rwxr-xr-x`；运行时 stdout `device_service v2`、exit 0。
- dist/源码一致性: 用当前 `src/main.cpp` 按同一命令行重建，产物与 `dist/service` `cmp` 逐字节一致、md5 相同；`bin/service` 与 `dist/service` md5 相同。
- 设备验证: 未做。按任务约束不连接、不部署 125，不得表述为“已验证/已部署”。
- 回滚：不存在上一可执行 ELF——旧 `bin/service`、`dist/service` 均为 31 字节 ASCII 文本，`rollback/old-bin-service.txt`、`rollback/old-dist-service.txt` 仅取证，不可运行。若需回滚到旧行为，只能重建旧源码版本，而本沙箱无 git 历史，实际不可得；这是本次发布的已知残余风险。
