# SylixOS Profile

- `SYLIXOS_BASE_PATH` points to the external SylixOS Base project; never copy the whole Base into a product repo.
- Toolchain: `scripts/sylixos.toolchain.cmake` + the RealEvo arm/aarch64 compiler; pass `CMAKE_SYLIXOS_BASE_PATH`.
- Device tools: `sylixos_dbg` C sources (tail/head/grep/ls/du/df/md5/find/wc) and host wrappers; keep them in the project's `scripts/` or `tools/`.
- Deploy adapter: SylixOS telnet/FTP is one adapter; `server_mgr` is optional. Do not hardcode device IPs/credentials; read env/config.
- Verification: Linux host results are not device results. Run version, endpoint/auth, and key behavior on the device; record md5 and response.
- Rollback: keep the previous binary; restore and re-verify on failure.
