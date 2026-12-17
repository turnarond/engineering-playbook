# SylixOS Profile

- `SYLIXOS_BASE_PATH` points to the external SylixOS Base project; never copy the whole Base into a product repo.
- Toolchain: `scripts/sylixos.toolchain.cmake` + the RealEvo arm/aarch64 compiler; pass `CMAKE_SYLIXOS_BASE_PATH`.
- Device tools: `sylixos_dbg` C sources (tail/head/grep/ls/du/df/md5/find/wc) and host wrappers; keep them in the project's `scripts/` or `tools/`.
- Deploy adapter: SylixOS telnet/FTP is one adapter; `server_mgr` is optional. Do not hardcode device IPs/credentials; read env/config.
- Verification: Linux host results are not device results. Run version, endpoint/auth, and key behavior on the device; record md5 and response.
- Rollback: keep the previous binary; restore and re-verify on failure.

## 实战规则增补（2026-10-28，来自 SylixOS 工程现场）

- **链接期同名符号静默遮蔽**：工具链在 `CMAKE_EXE_LINKER_FLAGS` 注入
  `-Wl,--allow-multiple-definition`——同名的非静态符号（如两个 GLOB 收编的 `.cc` 各自定义的
  handler 注册函数）**不报错**，按链接序静默取先者。表现为"代码在、能编译、符号在二进制里，
  功能整个不生效"。新增注册函数前先 `nm` 查重；怀疑"改了不生效"时用 `addr2line`
  确认生效定义落在哪个 `.cc`。
- **验证工具自身可用性（抗假绿）**：LTO fat 对象会让 `nm` 输出为空——守卫/断言脚本若未自证，
  会把"读不到符号"误判为"无重复/全绿"。先 `--self-test` 钉判据，再扫真实代码。
- **设备部署（真机实战）**：二进制与共享库**成对同步**（缺库即加载失败、服务启动即死）；
  换二进制优先"替换文件 + 重启设备"，不要依赖服务管理器的 stop/start（可能卡死）；
  FTP `mv`/`cp` 覆盖已存在文件会交互询问 Y/N——先删目标再移动。

## 板级实机规则（2026-11-28 ACU3000 现场验证）

- **启动介质变更必须先备份可恢复**：替换 `/boot/boot.bin`、`/boot/boot.dtb` 前，
  同时保留板端备份（如 `/boot/*.pre-<变更号>`）和主机副本；记录两份 SHA256、源镜像
  构建时间/补丁集合、回滚方式。替换后必须重启，并用 `/proc/version`、`/dev/dri`
  等节点确认实际加载的是新镜像；离线构建或文件复制成功都不能替代这一确认。
- **不要假设 POSIX 用户态完整**：现场镜像可能没有 `/bin/sh`，`fork()` 可能返回 `ENOSYS`，
  Python `subprocess` 可能报 `Invalid variable`。需要子进程时优先使用 `posix_spawn`；
  证据记录器应做成自包含 C 程序或明确的最小命令集，不要依赖 shell 脚本。
- **板端 shell 能力按现场实测**：`chmod` 可能只接受数字模式且一次一个文件；`cp` 覆盖
  已存在文件会询问 `(Y/N)`；可能没有 `sha256sum`。部署脚本逐文件设置权限，完整性用
  主机侧 SHA256 + FTP 回读校验；不要凭上传成功宣称板端校验通过。
- **区分 VFS 拒绝与驱动失败**：字符设备的 `mmap` 可能在 `fstat` 阶段被 SylixOS VFS
  以 `EBADF` 拒绝，驱动 mmap 根本没有执行。用户态 fail-closed 可以作为安全判据，
  但“驱动 mmap 返回什么”必须另列一条，在能到达驱动的镜像/harness 上验证。
- **mmap 不可用时禁止返回 `ENOSYS`**：SylixOS VFS 把驱动 mmap 的 `ENOSYS` 当成
  “驱动未实现”，会继续建立通用映射，造成本应失败的映射成功。fail-closed 驱动应返回
  `EOPNOTSUPP`（或其他非 `ENOSYS` 错误）；测试必须确认 `MAP_FAILED` 且没有映射。
- **实机证据最小集**：镜像构建号/时间、boot 与测试程序 SHA256、命令原文、原始输出、
  退出码、运行前后设备节点、`dmesg` 中无 Oops/BUG/panic/abort；缺少任何一项时只能标
  `UNAVAILABLE`，不得回填 PASS。
- **安装调试工具不遮蔽系统命令**：`sylixos_dbg` 等工具安装到独立目录（如
  `/apps/sylixos_dbg/bin`），不要把同名 `ls`/`grep` 放进 `/bin`；如需加入 `PATH`，
  追加在系统路径之后并记录。

## 板端探针、重启与测试 seam（2026-12-14，012 `.224/.177`）

- **响应后复核实例**：discovery/端口/RPC 有响应后，继续观察同一 PID、端口、supervisor/
  launcher 与 `openplc.exit`；出现 PID 变化、进程消失或 supervisor restart 即判失败
  （规则 39）。记录板卡 IP、型号/OS、接口与端口，跨板不互相外推。
- **多网口组播绑源**：主机有多个 IPv4 接口时必须 `bind` 源地址并设置 `IP_MULTICAST_IF`，
  记录源 IP；否则包可能从另一网卡发出造成假超时（规则 40）。`13201` 是 UDP，TCP
  connect 失败不代表 discovery 不可用。
- **停/启前清理陈旧锁**：停止后残留的 `supervisor.lock`/`openplc.pid`/`supervisor.pause`
  会让 supervisor 不启动或重启失败；启动前清理并记下旧 PID。旧 `supervisor.lock` 是
  本机实测问题（首次启动 13200 不上，清理后成功）。
- **板端 shell 能力**：`ls -l` 不可用，用 `ll`；没有 `&&`/`nohup`/`tail`；FTP 覆盖先
  `rm` 再 `mv`；命令逐条发送并保存原始响应。
- **测试 seam 标注**：`activate_program` 等本地激活入口绕过 deploy job 与
  `apps/.versions.json`；用后必须记录并与生产路径区分，测后恢复原应用并验证 symbols
  （规则 41）。客户端主动丢包/模拟故障同样标注，不得写成真实网络丢包或旧 IDE 实机。
- **版本身份**：`version.txt` 可能仍是旧 rc4 元数据；验收身份以被测二进制 md5 为准，
  并在证据中写明该差异，直到正式发布流程更新元数据。
