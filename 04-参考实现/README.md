# 参考实现：自动化守卫

源自源工程 `scripts/`，拷到新仓 `scripts/` 后按需适配。均为纯 Python（除标注外不依赖构建 / 服务），符合"门禁 Stage 可证伪"口径。

## 目录
| 文件 | 作用 | 运行 |
|---|---|---|
| `aiopslib/arch_guard.py` | C++ `#include` 图 + Python import 图**分层方向**红线（Domain/UseCase/Port/Adapter 反向依赖、循环） | `python3 aiopslib/arch_guard.py --self-test` / 无参真实扫描 |
| `aiopslib/check_code_smells.py` | 圈复杂度 / 函数行数 / 文件行数 / 重复代码坏味道门禁（默认建议级） | `python3 aiopslib/check_code_smells.py` |
| `aiopslib/branch_hygiene.py` | 工作分支寿命 / 相对版本分支偏离 commit 数 | `python3 aiopslib/branch_hygiene.py` |
| `aiopslib/arch_rules.yaml` | ring 映射 + 禁止边(硬/警告) + 坏味道阈值集中配置 | 按你的分层目录改这里 |
| `aiopslib/checks.py` `report.py` 等 | 公共工具库（上述守卫依赖） | — |
| `aiopslib/tests/` | 判据自证单测（`--self-test` 的底层用例） | `python3 aiopslib/tests/test_arch_guard.py` |
| `check_driver_skeleton.py` | 驱动侧骨架守卫（drvkit.h 批1，判据 S1–S4） | 依赖 drvkit 规格与存量豁免清单，按仓适配 |
| `check_sdk_abi.py` + `sdk_abi_rules.py` | 对外 SDK/驱动 ABI 接口面守卫（FAIL/DECLARE/PASS 三档 + 双副本） | 依赖 `scripts/abi_baseline/*.abi.txt`（未随本仓提供，需在新仓建基线） |
| `sylixos_dbg/` | SylixOS 设备侧调试工具集 **0.1.0 源码**（`src/` 9 工具 + Makefile + 93 例自测 + 来源/许可记录） | `make test`（host）/ `make sylixos ARCH=aarch64 SYLIXOS_BASE_PATH=...`（交叉）→ 见其 README；预编译产物不入库 |

## 适配要点
1. **ring 映射**：`arch_rules.yaml` 把目录映射到 Clean Architecture 同心圆；新仓按自己的分层目录名改。
2. **判据自证 + 真实扫描分工**：每个守卫先 `--self-test`（钉判据表本身，防"判据被改坏却恒绿"），再无参扫真实代码——这是抗假绿的关键，别只挂后者。
3. **UTF-8 重配置**：在 Windows / 非 UTF-8 locale 下，脚本须显式把 stdout/stderr 重配为 UTF-8，否则中文输出报错造成假红（源仓 Stage 0.18 曾因此恒红，已修）。
4. **默认建议 → 硬 FAIL 的节奏**：既有大代码库先让守卫只报告（exit 0），经规则13 评审校准阈值 / 收口遗留后，再开 `--strict` 转阻断，避免一上线就恒红。
5. `check_sdk_abi.py` / `check_driver_skeleton.py` 依赖源仓特定基线 / 规格，作为**范式参考**；`arch_guard` / `check_code_smells` / `branch_hygiene` 可直接跑。

## 接入门禁
参照 `03-可移植模板/ENGINEERING-PLAYBOOK.md` §4 的 `gate.sh` 骨架，把上述守卫作为 Stage 挂进本地门禁链；Stage 编号避开已占用（源仓驱动骨架占 0.21、架构守卫占 0.22 / 0.23 / 0.24）。
