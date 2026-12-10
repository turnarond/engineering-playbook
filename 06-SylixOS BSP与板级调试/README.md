# SylixOS BSP 与板级调试指南

- 版本：1.0（2026-11-28）
- 适用对象：BSP/内核驱动开发者、需要上板部署和取证的工程人员
- 与 `05-SylixOS应用开发套件/` 的分工：05 讲应用 API；本文讲 BSP 构建、启动介质、板端部署、调试和恢复
- 事实边界：本文的板端 shell/行为来自 ACU3000（RK3588，RealEvo AArch64）现场验证；其他 BSP/镜像必须重新实测，不把某一块板的行为当通用 ABI

## 1. 构建环境

- SylixOS Base 通过外部路径提供，不复制整棵 Base 到产品仓库：
  - `SYLIXOS_BASE_DIR` / `SYLIXOS_BASE_PATH` 指向 Base 根目录；
  - `LINUX_COMPAT_LAYER_DIR` 指向 Linux 兼容层（使用到时）；
  - 工具链前缀通常是 `aarch64-sylixos-elf-`，先确认 `aarch64-sylixos-elf-gcc` 在 `PATH`。
- BSP 典型构建入口（以 ACU3000 为例）：

```sh
make ARCH=arm64 BOARD=acu3000 clean
make ARCH=arm64 BOARD=acu3000 all
```

- 构建后至少核对：
  - `Release/*.elf` 链接退出码为 0，无未解析符号；
  - `Release/*.bin`、`*.dtb` 时间晚于本次源码改动；
  - `/proc/version` 中的构建时间与产物一致（重启后）。
- Windows 上运行 host 工具测试需要 Bash + 可用 C 编译器；没有 host 编译器时标记
  `UNAVAILABLE`，不能拿交叉编译结果替代 host 运行时测试。

## 2. 启动介质与镜像替换

ACU3000 现场布局（以实际板卡为准）：

```text
/media/sdcard1/     boot.bin, boot.dtb     ← 启动分区（FAT）
/media/sdcard2/     rootfs（apps/bin/etc...）
/dev/fb0, /dev/dri/card0, /dev/dri/card1
```

替换启动镜像的最低流程：

1. 记录当前 `/proc/version`、启动文件大小和目标设备节点。
2. 把旧文件同时备份到板端和主机：
   - 板端：`/boot/boot.bin.pre-<变更号>`、`/boot/boot.dtb.pre-<变更号>`；
   - 主机：保存同名副本，并记录 SHA256。
3. 通过 FTP 上传新 `boot.bin`、`boot.dtb` 到临时目录，先在主机校验 SHA256，再覆盖。
4. 覆盖时注意 SylixOS `cp` 会询问 `overwrite? (Y/N)`；不能用 shell 分号串联命令。
5. 执行 `sync`，重启；等待 Telnet/FTP 恢复。
6. 重启后核对 `/proc/version` 构建时间、`/dev/dri`、`/dev/fb0` 等节点。不匹配立即回滚。
7. 若新镜像无法启动，用板端/主机备份恢复，或通过 SD 卡/串口按板卡厂商流程恢复；
   没有恢复路径时不得开始替换。

证据必须包含：旧/新镜像 SHA256、备份位置、重启前的备份校验、重启后的 `/proc/version`
和节点状态。

## 3. 板端访问与 shell 实测

- 常用入口：Telnet（命令/取证）、FTP（传输）、串口（启动日志和救援）。
- 不要把账号密码写进仓库或日志；使用环境变量或现场输入。
- 本现场镜像的已知限制（必须先在目标镜像复核）：
  - 没有 `/bin/sh`：`./runner.sh`、`sh runner.sh` 不可用；
  - `fork()` 返回 `ENOSYS`，需要子进程时用 `posix_spawn`；
  - Python `subprocess` 报 `OSError(90003, 'Invalid variable')`，不能作为板端 runner；
  - `chmod` 只接受 `chmod 755 <single-file>`，不支持一次多个文件；
  - `cp` 覆盖已有文件会交互询问，先删除或确认 `Y`；
  - 没有 `sha256sum`；可用主机 FTP 回读比 SHA256，或工具包的 `md5` 做现场取证。
- 板级 runner 应尽量自包含：
  - 直接执行探针命令并记录 `COMMAND/EXIT` 到证据文件；
  - 需要子进程 kill 测试时用 `posix_spawn`，并给就绪读取设置超时；
  - 写日志失败必须非零退出，失败时不得输出最终 PASS。

## 4. sylixos_dbg 调试工具

参考源码：`04-参考实现/sylixos_dbg/`（版本 0.1.0，来源 `m580cn@8e8fe01`）。

构建与部署：

```sh
# host 自测（需要 host C 编译器）
make test

# AArch64 交叉构建
make sylixos ARCH=aarch64 \
  SYLIXOS_BASE_PATH=<SylixOS Base> \
  SYLIXOS_OUT=<临时/发布目录>
```

- 产物为 9 个 AArch64 `ET_DYN`：`tail head grep ls du df md5 find wc`。
- 不要安装到 `/bin` 覆盖系统命令；建议 `/apps/sylixos_dbg/bin`。
- 上传后逐文件 `SITE CHMOD 755` 或 `chmod 755 <tool>`，并回读 SHA256。
- 设备端最小 smoke：

```sh
/apps/sylixos_dbg/bin/tail --version
/apps/sylixos_dbg/bin/ls -l /apps/sylixos_dbg/bin
/apps/sylixos_dbg/bin/head -n 1 <evidence-file>
/apps/sylixos_dbg/bin/md5 <evidence-file>
```

- 工具版本、SHA256、安装路径、是否加入 PATH 都要写入部署记录。工具源码/二进制不入库，
  产品工程通过外部路径固定版本，参考 `PROVENANCE.md` 和 `LICENSES.md`。

## 5. 调试与取证清单

- 启动日志：串口原始日志优先；`dmesg` 用于快速看驱动注册/错误。
- 设备节点：`ls /dev/dri`、`ls /dev/fb0`；不要用 `ls` 的目录语义误判单个字符设备。
- 驱动错误：区分 VFS 层（`EBADF`/`EINVAL`）与设备驱动层错误；不要把 VFS 拒绝
  当成驱动成功或驱动失败。SylixOS VFS 会把驱动 mmap 的 `ENOSYS` 当成“未实现”并继续
  建立通用映射；需要 fail-closed 的设备驱动 mmap 应返回 `EOPNOTSUPP` 等非 `ENOSYS` 错误，
  并验证 `MAP_FAILED`。
- 进程/线程：避免依赖 `fork`/shell；用 `posix_spawn` 或板端原生任务接口。
- 稳定性：kill/close 测试必须验证子进程被回收、registry 引用归零、后续 open 仍成功。
- 结构化证据：镜像构建号、boot/探针 SHA256、命令、输出、退出码、dmesg 关键词、
  备份位置。缺一项时状态只能是 `UNAVAILABLE`，不能回填 `PASS`。

## 6. 停止与回滚

出现以下任一情况立即停止扩大测试：启动失败、`/proc/version` 与目标镜像不符、
设备节点缺失、Oops/BUG/panic、热插拔后无法恢复、旧显示路径回归失败。

回滚顺序：停止测试 → 保存串口/证据 → 恢复旧 `boot.bin`/`boot.dtb`（板端或 SD 卡）→
重启 → 重跑启动、`/dev/fb0` 和旧 `card0` 回归 → 记录回滚结果。

> 本指南只描述经过现场验证的通用做法；任何新板卡/镜像都要重新验证 shell、启动介质
> 布局、设备节点和恢复路径，不能直接复用某一块板的 `PASS` 结论。
