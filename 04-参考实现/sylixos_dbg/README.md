# sylixos_dbg —— SylixOS 设备侧调试工具集

纯 POSIX 实现的轻量调试工具（`head` / `tail` / `grep` / `ls` / `du` / `df` / `md5` / `find` / `wc`），
用于 SylixOS 设备上的日志与文件操作：零 fork、无 busybox 依赖。

## 构建

- **host（本机自测）**：`make` → `build_tools/`
- **SylixOS 交叉编译**：`make aarch64` / `make armv7` → `build_tools_sylixos/`
  - 默认工具链与 SylixOS Base 路径见 Makefile，可用 `SYLIXOS_BASE_A64` / `SYLIXOS_BASE_ARM` 等变量覆盖；
  - 关键约束（Makefile 注释详述）：SylixOS 工具链不带完整 libc（仅 newlib，`-static` 不可用）——
    应用按 SylixOS 标准形态 `-nostdlib -Wl,-shared -fPIC -shared` 链接，libc 符号由内核镜像导出、
    加载时解析；
  - armv7/arm64 产物**互斥共用** `build_tools_sylixos/`：切换架构前先清产物目录，勿并行两个架构目标。
- **自测**：`./test_tools.sh`（覆盖各工具边界用例）

## 说明

- 本目录收录**源码**（`.c` + Makefile + 自测脚本）；`build_tools*/` 预编译产物**不入库**
  （二进制不入 git），按需本地构建。
- 来源：本组织工程 `src/tools/sylixos_dbg/`（2026-10 抽取）。
