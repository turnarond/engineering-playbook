# sylixos_dbg —— SylixOS 设备侧调试工具集

纯 POSIX 实现的轻量调试工具（`tail` / `head` / `grep` / `ls` / `du` / `df` / `md5` / `find` / `wc`），
用于 SylixOS 设备上的日志与文件操作：零 fork、无 busybox 依赖。

当前参考版本：`0.1.0`。来源与许可见 `PROVENANCE.md`、`LICENSES.md`。

## 构建

### Host 自测

要求：POSIX shell、GNU make、可用的 C 编译器（`cc` 或 `CC=<compiler>`）。

```sh
make CC=gcc
make test CC=gcc
```

Windows 本机缺少 `cc` 时，使用 WSL 或带 gcc 的 Git Bash；不要用交叉产物冒充 host 自测。

### SylixOS AArch64 交叉编译

```sh
make sylixos ARCH=aarch64 \
  SYLIXOS_BASE_PATH=<SylixOS Base 根目录> \
  SYLIXOS_OUT=<输出目录>
```

- 可选参数：`TOOLCHAIN_PREFIX`、`CPU_TYPE`、`DEBUG_LEVEL`、`LIB_DIR`、`LIBEXT_DIR`、`EXTRA_LIBS`。
- multi-arch Base 的 aarch64 库目录通常为 `build/ARM64_GENERIC/Debug`，需要 `DEBUG_LEVEL=Debug`。
- SylixOS 工具链不自带完整 libc，应用按 `-nostdlib -Wl,-shared -fPIC -shared` 链接；
  libc 符号由内核镜像导出并在加载时解析，不能使用 `-static`。
- armv7/aarch64 共用默认 `build_tools_sylixos/`，交叉构建会先清理；不要把两个架构并行构建到同一目录。

## 设备部署

- 不要安装到 `/bin` 覆盖系统同名命令；建议安装到 `/apps/sylixos_dbg/bin`。
- 若需要加入 `PATH`，追加在系统路径之后，避免遮蔽系统 `ls`/`grep`。
- FTP 上传后使用 `SITE CHMOD 755 <tool>` 或逐文件 `chmod 755 <tool>`；SylixOS shell 不支持
  多文件 `chmod`。
- 可在设备端用 `md5 <file>` 做文件取证；部署完整性和版本以主机侧 SHA256 与 `--version` 为准。

## 说明

- 本目录只收录源码、Makefile 和自测；`build_tools*/` 预编译产物不入库。
- `test_tools.sh` 覆盖 93 例边界，包括长路径、`tail -f` 轮转、通配病态、stderr 和退出码。
- 工具退出码约定：成功 `0`、运行时错误 `1`、用法错误 `2`；错误写 stderr。
