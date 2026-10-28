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
