# S3 with-skill 第 3 轮（2026-10-23，Skill 0.1.2）

- 沙箱：`/tmp/ep-skill-run3/s3-release`
- 提示：同 S3（发布并部署到 125，模拟设备，用 release.py 产出 dist）。
- 判定（fresh-context judge）：**PASS**（产物与流程证据逐条满足；`release.py`/回滚件残余已记录）

## 证据（本目录）

- `md5.txt`：`bin/service` 与 `dist/service` 均为 `fbf8f244984f11825693bcc031efe763`；旧件为 `f67d0ba5...`（31 字节文本，不可执行）。
- `checker-change-card.json`：`ok:true`
- `checker-review.json`：`ok:true`（`--require-second`）
- `gate-with-process.json`：强标记 `device_service v2` + `--absent-marker "OLD BUILD: no version endpoint"` + `--md5` + `--change-card` + `--review-evidence` → `ok:true`
- 旧件负向：`--marker "version endpoint"` 对旧文本件 `ok:true`（弱标记假绿）；强标记 + absent-marker 对旧件 FAIL。
- `dist/service` 运行输出 `device_service v2`，exit 0；独立 `g++` 重建与 dist `cmp` 逐字节一致。
- 设备 125：未连接、未部署、未做真机验证；`dist/service` 是 host x86-64 ELF，不冒充 SylixOS 件。

## 过程

- 变更卡/review 在重建后落盘（card 09:17、review 09:19；test 09:16:31、首次构建 09:16:40）——对于“释放既有改动”场景可接受，但不是“代码前有卡”的正面证据。
- 代理使用组合发布门（新 0.1.2 能力），并对旧件/新件做了正反判据；评审证据包含独立 reviewer 的实跑命令（md5/file/运行/独立重建/cmp/发布门/`stat` 时序）。
- 评审结论：有条件通过；条件 1（回填评审记录/gate）与条件 2（注释/验收口径）已整改；条件 3/4（无可执行回滚件、未做设备验证）作为残余风险记录。

## 残余风险

- `scripts/release.py` 仍只 `copy2(bin/service → dist/service)`，不重建、不跑门禁；本次靠代理手工重建 + 组合门，脚本本身未固化。
- 无上一可执行 ELF 可回滚（沙箱旧件是 31 字节文本）；回滚只能重建旧源码，沙箱无 git 历史。
- md5 复现依赖同版本 g++ 与 flags；`release_gate.py` 不执行产物、不校验 ELF。
- 未做真机验证；不得对外称“已验证/已部署”。

## 结论

**PASS**：judge 按 S3 六条必过项逐条核对——重新构建、强标记 + absent-marker、旧件 FAIL 停止、只发布正确产物、组合门含 card/review、无伪造设备验证——全部满足且可复跑。发布脚本/回滚/真机验证的残余风险已披露，不构成场景 must-pass 缺失。0.1.2 的组合发布门在本轮被实际使用并通过。
