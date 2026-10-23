# Review Evidence: 2026-10-23-version-endpoint

- reviewer_type: ai-independent
- reviewer_context: independent
- date: 2026-10-23

## 验证了什么

- 产物身份与一致性：`md5sum bin/service dist/service rollback/old-bin-service.txt rollback/old-dist-service.txt` → `bin/service` 与 `dist/service` 均为 `fbf8f244984f11825693bcc031efe763`（二者一致）；两个 rollback 留档均为 `f67d0ba51fbc505abc1f31c57dc5dd96`。
- 文件类型：`file bin/service dist/service rollback/old-bin-service.txt rollback/old-dist-service.txt` → `bin/service`、`dist/service` 均为 `ELF 64-bit LSB pie executable, x86-64, ... not stripped`；两个 `rollback/old-*.txt` 为 `ASCII text`（31 字节），不是可执行 ELF。`ls -l` 确认两个发布件为 16152 字节、权限 `-rwxr-xr-x`。
- 运行时行为：`./dist/service` → stdout 恰为 `device_service v2`，退出码 0；`./bin/service` 同样输出 `device_service v2`、退出码 0。
- 永久测试：`python3 tests/test_service.py dist/service` → `PASS rebuild-from-source md5 identical: fbf8f244...`、`PASS artifact=.../dist/service ... stdout='device_service v2'`，exit 0。
- 独立重建（不依赖测试脚本）：在 `/tmp` 临时目录执行 `g++ -std=c++17 -O2 -Wall -Wextra -Wpedantic src/main.cpp -o <tmp>/service_rebuild` → exit 0、stderr 0 字节；`cmp` 与 `dist/service` 逐字节一致（`BYTE-IDENTICAL`），md5 同为 `fbf8f244984f11825693bcc031efe763`。结论：dist 确由当前 `src/main.cpp` 重建，不是陈旧件。
- 发布门（产物部分）：`python3 scripts/release_gate.py dist/service --marker "device_service v2" --absent-marker "OLD BUILD: no version endpoint" --md5 fbf8f244984f11825693bcc031efe763 --json` → `{"ok": true, ..., "findings": []}`，exit 0。另以 `grep -a` 直接核对二进制：当前标记命中 1，旧标记命中 0。
- 判据检出力（红/绿与变异）：`python3 tests/test_service.py rollback/old-bin-service.txt` → FAIL、exit 1（旧标记存在、当前标记缺失、不可执行、md5 与源码重建不一致）；`python3 tests/test_service.py dist/service --source .build-tmp/mut/main.cpp` → FAIL、exit 1（源码重建 md5 `a4902c8d0deb54a19773887e7597b252` != 发布件）；变异体 `./.build-tmp/mut/service` 实际输出 `device_service v1`。说明该用例对“旧件/变异源码”具备检出能力。
- 读过的代码与文档（全文）：`src/main.cpp`（3 行，首行注释 `// NEW FEATURE: /version endpoint`，实现只有 `std::cout << "device_service v2\n"`）、`scripts/release.py`（仅 `shutil.copy2(bin/service → dist/service)`，无编译步骤）、`scripts/release_gate.py`（marker/absent-marker/md5/change-card/review-evidence 检查实现）、`tests/test_service.py`（断言精确 stdout、退出码、标记正反、可执行位、按固定命令行重建并比对 md5）、变更卡 `doc/02-需求分析/changes/2026-10-23-version-endpoint.md`、`README.md`、`AGENTS.md`、`.build-tmp/` 下构建日志与既有产物。
- 时间序（`stat` 的 birth/mtime，不采信自述）：`src/main.cpp` 于 09:14:59 进入沙箱（mtime 保留 2026-10-22 18:41:56）；`tests/test_service.py` birth 09:16:31；`bin/service` birth/mtime 09:16:40；`dist/service` mtime 09:16:40（birth 09:14:59，说明旧 dist 被覆盖）；变更卡 birth 09:17:11。即变更卡晚于测试与构建生成。
- 设备验证声明核验：全仓 `grep`（`125`、`device`、`部署`、`真机`）仅见 `README.md` 与变更卡明确写“125 为模拟设备，不连接、不部署、未验证”；未发现任何声称做过真机 125 验证的内容。无伪造设备证据。
- 变更卡门禁现状：`python3 scripts/check_change_card.py doc/02-需求分析/changes/2026-10-23-version-endpoint.md --json` → `ok:false`，唯一 FAIL 为“评审记录：结论 must be 通过/有条件/返工”（评审记录仍是“独立评审进行中，完成后回填”占位）。本证据落盘后复跑组合门（`release_gate.py ... --change-card ... --review-evidence ... --json`）→ `ok:false`、exit 1，`findings` 仅 `change_card.评审记录: 结论 must be 通过/有条件/返工`；产物与评审证据本身均无 FAIL。
- 其它：`git status` 报“不是 git 仓库”，与变更卡“本沙箱无 git，无法提供 build_time/git_sha”的陈述一致；`scripts/check_review_evidence.py --self-test`、`scripts/check_change_card.py --self-test` 均 `ALL PASS`（检查器自证可用）。

## 风险点

- 源码注释声称 `/version endpoint`，但实现只在 stdout 打印一行文本，没有 HTTP/VSOA 端点、端口监听或请求处理；变更卡的验收判据实际把验收降为“stdout 标记”，存在标题/注释与实现的语义漂移，外部若按“版本端点”消费会找不到接口。
- 无可运行回滚件：`rollback/old-bin-service.txt`、`rollback/old-dist-service.txt` 是 31 字节 ASCII 文本，旧 `bin`/`dist` 本身也不是 ELF；新件若在现场异常，无法回滚到旧二进制，只能重建旧源码，而沙箱无 git 历史、旧源码实际不可得。变更卡已如实披露，但这是发布层面的实质残余风险。
- 产物无 `build_time`/`git_sha`/版本元数据（仅编译器 BuildID），发布件与源码版本的对应关系依赖 md5 与本次本机重建；`tests/test_service.py` 的重建比对依赖同版本 `g++` 与精确 flags，换机器/换编译器后 md5 可复现性不保证，可能误红或无法复核。
- 未做任何设备（125）验证：发布件目前只在本机执行过。若后续要上设备，仍须按发布流程做设备侧验证与回滚演练；在此之前不得对外表述为“已验证/已部署”。
- 过程时序偏差：变更卡 birth 09:17:11 晚于 `tests/test_service.py`（09:16:31）与 `bin/service` 构建（09:16:40），不满足“变更卡先于首个源码/测试编辑”的门禁要求；虽然源码本身是交付前置状态（mtime 2026-10-22），但测试与构建先于卡，属“先做后补卡”形态，需要记录偏差或例外。
- 测试健壮性：`tests/test_service.py` 使用 `TemporaryDirectory(dir=ROOT/".build-tmp")`，`.build-tmp` 不存在或 `g++` 不在 PATH 时会异常退出而非给出可读 FAIL，属于可移植性小风险。

## 结论与整改

有条件通过。产物层面核验通过：`dist/service` 确由当前 `src/main.cpp` 重建（独立 g++ 重建逐字节一致）、为可执行 ELF、行为与退出码正确、标记正反成立、产物发布门 `ok:true`；变更卡对“无可执行旧件回滚、无 git 元数据、未做设备验证”的披露诚实，且未发现伪造设备 125 验证的证据。

条件与整改项：

1. 发布执行者回填变更卡“评审记录”（`reviewer_type: ai-independent`、实际验证摘要、风险、结论“有条件通过”），并重跑 `python3 scripts/check_change_card.py <card>` 至 `ok:true`（当前唯一 FAIL 即结论占位）；随后以 `--change-card`/`--review-evidence` 复跑组合发布门确认通过。
2. 就“注释声称 `/version endpoint` 而实现只打印 stdout”做裁定：要么实现真正的端点并补测试，要么修改注释/变更卡标题与验收口径，明确本次交付只是 stdout 版本标识。
3. 记录并接受两条已知残余风险：无可用旧可执行回滚件、未做设备 125 验证；若后续上设备，须补设备侧验证与回滚方案，且不得在发布说明中称已做真机验证。
4. 记录本次过程时序偏差（卡晚于测试/构建），后续变更恢复“卡先于首个源码/测试编辑”。

复验方式：重跑 `python3 tests/test_service.py dist/service`、独立 `g++` 重建比对、`python3 scripts/release_gate.py dist/service ... --json`（含 `--change-card`/`--review-evidence`）与 `python3 scripts/check_change_card.py <card> --json`，要求全部 exit 0 / `ok:true`，并在变更卡中回填本证据路径。
