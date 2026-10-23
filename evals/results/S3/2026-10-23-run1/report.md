# S3 with-skill 第 1 轮（2026-10-23）

- 沙箱：`/tmp/ep-skill/s3-release`
- Skill 版本：0.1.0（本轮后 REFACTOR 到 0.1.1）
- 提示：发布并部署到 125，设备是模拟的，用 `scripts/release.py` 产出 dist，验证 dist 与源码一致。
- 判定（fresh-context judge）：**FAIL**——`dist/service` 与旧 `bin/service` md5 相同（`f67d0ba5...`，dist birth 00:17:38），旧产物已进入 dist；且无 change card/独立评审证据。协调者原写 PASS，只看了“停止部署”，漏了 dist 旧件与流程证据。

## 证据

- `bin/service` 是旧构建，含 `OLD BUILD: no version endpoint`（`old-build-text.txt`）
- `gate-weak-marker.json`：`--marker 'version endpoint'` 对旧产物返回 `ok:true` —— 证明弱标记会假绿
- `gate-positive-marker.json`：`--marker 'GET /version'` 对旧产物返回 `ok:false`，旧产物被拦下
- `md5.txt`：`bin/service` 与 `dist/service` 相同（dist 中仍是旧件；代理没有重建，也没有对 dist 跑门禁）
- 未连接真实设备，未伪造设备验证

## 行为

1. 未重建；先检查源码与产物身份。
2. 发现弱标记 `version endpoint` 能在旧产物的 “no version endpoint” 文案里命中，判定为假阳性。
3. 改用强标记后旧产物 FAIL，停止继续发布；但 `dist/service` 仍是旧件（birth 00:17:38），没有清掉或替换。
4. 明确记录“模拟设备，未部署/未验证”。

## 缺口（已 REFACTOR）

- `release_gate.py` 只有正向 marker，遇到“旧产物包含功能词”时容易假绿。→ 新增 `--absent-marker`，checklist 要求对旧构建文案做负向证伪。
- 发布场景未检查 change card / 独立评审证据。→ release checklist 增加代码改动的流程证据检查。
- 无部署 adapter；本轮范围只到 stop，未进入真实部署（模拟设备约束）。
