# 来源记录

- 当前版本：`0.1.0`
- 上游工程：`m580cn`
- 上游提交：`8e8fe01d6ef47474827e3ec3dc1cb111d5f4d41a`（2026-11-09）
- 上游提交说明：`feat(tools): sylixos-dbg 设备调试工具升 0.1.0（吸收第三方 C 工具）`
- 上游来源包：`base_cm680/tools/sylixos-dbg/` 的 `sylixos-dbg-0.1.0-m580cn.zip`
- 本参考目录同步内容：`VERSION`、`Makefile`、`src/`、`tests/`、构建说明
- 未同步内容：m580cn 的 Python 部署工具、状态判据、`DELIVERY`/`SHA256SUMS` 等交付元数据

该目录作为 playbook 的可移植参考实现，不作为产品仓的运行时依赖；产品工程应通过外部路径
（如 `SYLIXOS_DBG_PATH`）引用固定版本，不复制整份源码，也不提交预编译二进制。
