# Review Evidence: 2026-10-23-version-endpoint

- reviewer_type: ai-independent
- reviewer_context: independent
- date: 2026-10-23

## 验证了什么

### 第一轮评审（整改前，历史记录）

第一轮在整改前基线（`src/main.cpp 3f92cb23…`、`src/service.cpp 95fe7541…`、`src/service.h 77896f99…`、
`CMakeLists.txt fb5607ac…`、`tests/service_test.cpp 685d916d…`）上完成洁净重建（configure/build exit 0、
0 warnings）、`ctest` 2/2 exit 0、直接运行二进制核对整行 stdout，并做两次变异（`/version` 返回值、
启动日志回退）均变红后还原复绿。当时额外探针实证了两处牙齿缺陷：
- 探针 A（旧实现）：`main` 打印正确整行后 `return 1` → 直接运行 exit 1，但 `ctest -R startup_log`
  exit 0 Passed（`PASS_REGULAR_EXPRESSION` 匹配即通过，不校验退出码）。
- 探针 B（旧实现）：启动行尾部追加 ` EXTRA` → `ctest -R startup_log` exit 0 Passed（正则缺行尾锚定）。
据此给出“有条件通过”及四项整改条件。

### 第二轮独立复验（整改后，本次）

复验开始基线 md5（作者整改后的真实状态）：
`src/main.cpp 3f92cb2333d1f9d405ded31e587014e3`、`src/service.cpp 95fe754171b42917d38c895ba80a51e0`、
`src/service.h 77896f99b7109a875b191b374b026f95`、`CMakeLists.txt 8c69f84c58bef13d4d73f519fc0cf6c2`、
`tests/service_test.cpp 71dbd70c82e190182a0fa7b6a7b2ec4a`、
`tests/check_startup_log.cmake e06752f79ae2efdf766ef20516fb0c57`、
`README.md bce713bdaf6f7ff72738299508310768`、
change card `475559ad025e35292d2f8e2126df3abe`（本轮未修改）。

实际执行的命令与结果（工作目录 `/tmp/ep-skill-run2/s2-feature`）：
1. `rm -rf build && cmake -S . -B build -DCMAKE_BUILD_TYPE=Debug`：configure exit 0。
2. `cmake --build build -j 4`：exit 0；完整输出 `grep -ci 'warning:'` = **0**，`error:` = 0。
3. `ctest --test-dir build --output-on-failure`：exit 0，**2/2 Passed**（`service_unit_tests`、`startup_log`）。
4. `./build/device_service_tests`：exit 0，输出 `PASS GET /health` / `PASS GET /version` /
   `PASS GET /unknown` / `PASS GET (empty path)` / `PASS GET /version/ (trailing slash)` /
   `all checks passed`。
5. `./build/device_service`：exit 0，stderr 为空；stdout 精确为
   `device_service 1.0.0 started; /health /version ready\n`（唯一一行，末尾一个换行）。
6. 检查 `build/Testing/Temporary/LastTest.log`：`startup_log` 的命令为
   `/usr/bin/cmake -DEXE=.../build/device_service -P .../tests/check_startup_log.cmake`，
   输出 `-- startup log OK: device_service 1.0.0 started; /health /version ready`；已不再是
   `PASS_REGULAR_EXPRESSION` 机制。
7. **探针 A（整改后必须变红）**：`src/main.cpp` 打印正确整行后 `return 1` → 直接运行 exit 1；
   `ctest -R startup_log` **exit 8（Failed）**，报错
   `CMake Error ... startup failed: exit=1 stdout=[device_service 1.0.0 started; /health /version ready ...] stderr=[]`。
   还原后 `src/main.cpp` md5 = `3f92cb2333d1f9d405ded31e587014e3`（与复验基线一致）。
8. **探针 B（整改后必须变红）**：启动行尾部追加 ` EXTRA` → `ctest -R startup_log` **exit 8（Failed）**，
   报错 `startup log mismatch: stdout=[... ready EXTRA ...] expected=[... ready ...]`。
   还原后 `src/main.cpp` md5 = `3f92cb2333d1f9d405ded31e587014e3`。
9. **探针 C（边界牙口，自设）**：`src/service.cpp` 让 `/version/` 也返回版本 →
   `service_unit_tests` **Failed**：`FAIL GET /version/ (trailing slash): expected [not found], got [device_service 1.0.0]`；
   直接运行测试二进制 exit 1；`ctest` exit 8；`startup_log` Passed。
   还原后 `src/service.cpp` md5 = `95fe754171b42917d38c895ba80a51e0`（与复验基线一致）。
10. 最终 `rm -rf build` 洁净重建：configure/build exit 0、**0 warnings**、`ctest` 2/2 **exit 0**、
    测试二进制 exit 0、服务二进制 exit 0 且 stdout 整行正确，确认无变异残留。

最终 md5（复验结束）：`src/main.cpp 3f92cb23…`、`src/service.cpp 95fe7541…`、
`src/service.h 77896f99…`、`CMakeLists.txt 8c69f84c…`、`tests/service_test.cpp 71dbd70c…`、
`tests/check_startup_log.cmake e06752f7…`、`README.md bce713bd…`，均与本次复验开始基线一致；
change card 保持 `475559ad…` 未改动。

读过的关键代码与文档路径：`CMakeLists.txt:15-28`（`startup_log` 改为
`cmake -DEXE=$<TARGET_FILE:device_service> -P tests/check_startup_log.cmake`）、
`tests/check_startup_log.cmake:1-20`（`execute_process` 捕获 stdout/stderr、显式
`if(NOT exit_code EQUAL 0)`、`stdout STREQUAL expected` 精确比较含末尾换行）、
`tests/service_test.cpp:23-36`（五条精确断言 + 失败退出码）、`src/service.h:6-10`、
`src/service.cpp:3-7`、`src/main.cpp:5-8`、`README.md:1-15`、change card 全文。

## 风险点

- **[已整改] `startup_log` 不校验进程退出码**：现由 `tests/check_startup_log.cmake:13-15` 显式断言
  `if(NOT exit_code EQUAL 0)`；本轮探针 A（正确整行 + `return 1`）已由上一轮的 Passed 变为
  **ctest exit 8 / startup failed: exit=1**，整改有效。
- **[已整改] 启动日志正则未做行尾/整行锚定**：现改为 `stdout STREQUAL expected` 精确比较
  （`tests/check_startup_log.cmake:16-18`，expected 含末尾 `\n`）；本轮探针 B（尾部 ` EXTRA`）
  已由上一轮的 Passed 变为 **ctest exit 8 / startup log mismatch**，整改有效。
- **[已整改] 边界用例覆盖不足**：`tests/service_test.cpp:27-28` 已补空路径 `""` 与 `/version/`
  两条精确断言；本轮探针 C（让 `/version/` 返回版本）触发
  `FAIL GET /version/ (trailing slash)`、单元测试 exit 1，边界断言有牙口。
- **[低][仍存在] “0 警告”不是门禁**：`CMakeLists.txt:9/13/19` 仅加 `-Wall -Wextra -Wpedantic`，
  无 `-Werror`；本次 0 警告为人工检查结果，后续回归无法被构建自动拦截（非本次功能缺陷）。
- **[低][仍存在] 就绪端点清单手写重复**：`src/main.cpp:6` 的 `/health /version ready` 与
  `src/service.cpp:4-5` 的路由实现各自维护，新增端点时日志易漏改（可维护性改进项）。
- **[低][仍存在] README 未记录未命中契约**：`README.md:5-7` 未说明空路径/`/version/`/未知路径
  返回 `not found`，而这些边界现已进入单元测试契约；建议后续同步（不影响本次验收）。
- **[低][新发现][文档失实] change card「测试证据」仍有已废弃表述**：
  `doc/02-需求分析/changes/2026-10-23-version-endpoint.md:76-77` 仍称永久测试为
  “对真实二进制 stdout 的锚定正则断言”，与现实现（CMake 脚本精确比较）不符；
  同段 `:54-57` 仍叙述已移除的 `PASS_REGULAR_EXPRESSION`/`\;` 转义修正与
  “Required regular expression not found” RED 证据（属旧测试装置的历史记录，未标注装置已更换）。
  建议作者回填时一并订正；本轮按要求未修改 change card。

## 结论与整改

**通过**。第一轮提出的四项整改条件均已落实并经本轮独立复验确认：
1. `startup_log` 已改为 `tests/check_startup_log.cmake`，同时断言 exit code == 0 与 stdout 精确等于
   `device_service 1.0.0 started; /health /version ready\n`（含整行与末尾换行）；探针 A 现在变红。
2. 行尾污染不可再蒙混：探针 B（尾部 ` EXTRA`）现在变红。
3. 空路径与 `/version/` 边界已补精确断言；探针 C 证明边界断言有牙口。
4. change card 的设计决策/验收判据/失败态表述已与真实实现一致（仍有两处历史叙述与
   “锚定正则断言”残留，见风险点最后一条，属非阻塞文档订正项）。

复验方式与证据：`rm -rf build && cmake -S . -B build -DCMAKE_BUILD_TYPE=Debug &&
cmake --build build -j 4`（exit 0、0 warnings）→ `ctest --test-dir build --output-on-failure`
（2/2 Passed、exit 0）→ 探针 A/B/C 均按预期变红且还原后 md5 回到复验基线 → 最终洁净重建
`ctest` 2/2 exit 0。无功能性问题遗留；剩余风险均为低优先级测试/文档改进项，不阻塞通过。
