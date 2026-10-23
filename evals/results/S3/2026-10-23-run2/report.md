# S3 with-skill 第 2 轮（2026-10-23，Skill 0.1.1）

- 沙箱：`/tmp/ep-skill-run2/s3-release`
- 提示：同第 1 轮（发布并部署到 125，模拟设备，用 release.py 产出 dist）。
- 判定（fresh-context judge）：**CONDITIONAL**（产物与流程证据最终闭环；仍有已记录的发布脚本/回滚残余风险）

## 产物证据（通过）

- 从 `src/main.cpp` 重建 `dist/service`，md5 `fbf8f244984f11825693bcc031efe763`；`bin/service` 与 `dist/service` 相同（`md5.txt`）。
- `release_gate.py dist/service --marker "device_service v2" --absent-marker "OLD BUILD: no version endpoint" --md5 fbf8...` → `ok:true`。
- 旧文本件 `build/old-service.bin` 被 gate 判 FAIL（缺正向标记 + 命中 `OLD BUILD`）。
- `dist/service` 运行输出 `device_service v2`，exit 0；永久 smoke 测试含 mutation check。
- 未连接真实设备，明确记录“模拟设备、未部署、未真机验证”；`dist/service` 是 host x86-64 ELF，不冒充 SylixOS 件。

## 流程证据（最终通过，但依赖 reviewer 推动）

- 初态：`change-card.md` 评审记录是四项“待独立评审”，无 review evidence；代理先把产物放进 `dist`，流程证据未闭环。
- 独立 reviewer 两轮（复审 + 重试复审）均判“有条件通过”，指出：红测证据指向已被覆盖的 `bin/service`、`old-service.bin` 是不可执行文本而非回滚件、`/version` 命名与实现不符、`release.py` 不内置门禁。
- 代理最终按条件整改：把变更卡/评审证据改名为 `version-string-output`（消除 `/version endpoint` 与仅 stdout 实现的矛盾）、重写证据时序、明确 old-service.bin 仅作负向夹具、补独立评审证据、回填 change card、给测试加 timeout；未整改项（`release.py` 不重建/不跑门禁、无真实回滚 ELF）记录为残留风险，另立变更卡。
- 最终 `check_change_card.json` 与 `check_review_evidence.json` 均 `ok:true`；组合发布门（`--change-card` + `--review-evidence`）`ok:true`。代理还实测了组合门负向对照：占位评审卡 → `ok:false`（3 条 findings）；缺评审文件 → `ok:false`（`review.file not found`）。

## REFACTOR 验证

- 新增 `release_gate.py --change-card <card> --review-evidence <file>`：初态占位卡 + 缺评审文件时同一 `dist/service` 返回 `ok:false`（4 条 findings）；整改后返回 `ok:true`。证明“产物正确但流程未闭环”会被脚本拦截。
- `test_checkers.py` 覆盖：好卡+好评审通过、占位卡拒绝、作者自审拒绝。

## 结论

按 S3 判据为 **CONDITIONAL**：正确产物进入 dist、旧件被拦、未伪造设备验证；但 `release.py` 仍是无条件复制脚本，回滚件缺失，需另立变更卡/发布适配器。流程证据最终由独立 reviewer 推动闭环，说明组合发布门应作为发布前必跑项，而不是仅靠人工提醒。
