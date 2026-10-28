# MANIFEST — 文件清单与校验和

> 包版本：v1.4（评审候选）  
> 冻结日期：2026-10-27  
> 源码快照：SylixOS 3.9 / 2026-09-24  
> API 基准：1841 条（registry 1814 + manual 27）

> 备注：`副本一致` 表示与源文件逐字节一致；`已脱敏` 表示仅替换了内部引用（如 CLAUDE.md/事实库/设计篇路径），技术内容未改；`本包新增` 表示交付版新写。

| 包内文件 | 源文件 | SHA-256 | 行数 | 备注 |
|---|---|---|---:|---|
| `00-发布说明与交付边界.md` | `-` | `54e1b0f9e0dd50ec88268c24c54e76577950f41c08ed793aadab46c6494431a8` | 60 | 本包新增 |
| `01-总览与编程模型.md` | `docs/04-使用手册/01-API手册-总览与编程模型.md` | `ff841664544e3734d67be0e332a823c78282f06c8a37b56d99119dd357fcf155` | 1004 | 副本一致 |
| `02-线程与调度.md` | `docs/04-使用手册/02-API手册-线程与调度.md` | `832f8d6fa041bf22797aee87ee9465f45435f657452bbc100127100bd3311a9f` | 1022 | 副本一致 |
| `03-同步与IPC.md` | `docs/04-使用手册/03-API手册-同步与IPC.md` | `fce223dc585f144560e03184dc2990b96d3834999ba62359e7a7e073a31dc818` | 923 | 副本一致 |
| `04-内存管理.md` | `docs/04-使用手册/04-API手册-内存管理.md` | `0b9ae8fb0d98abfacc96d5633274ca1ddc8fb5ab323c88d2bf042e1ffa9112b8` | 596 | 副本一致 |
| `05-中断与时间.md` | `docs/04-使用手册/05-API手册-中断与时间.md` | `a470997e066d3a7b45717a8544b5b3ab875fb6d854738a59d601ee972a912eba` | 664 | 副本一致 |
| `06-文件IO与文件系统.md` | `docs/04-使用手册/06-API手册-文件IO与文件系统.md` | `b005de9c93c66832794109c853c9d9b709c6b14110efe4980c9feaf03eab126d` | 1021 | 副本一致 |
| `09-全量速查表.md` | `docs/04-使用手册/09-API手册-全量速查表.md` | `da69991068e73a75b49194373de38bf5335c49e04cd3ed9c8127228e4c50c4fd` | 1992 | 副本一致 |
| `README.md` | `-` | `668c0e1f4ae64a8fe722a1f9c8697552dec5c445b50229f029062fbb853d94da` | 75 | 本包新增 |
| `_internal/DELIVERY-CHECKLIST.md` | `-` | `c95fa3c9cc92b4cfe74a96580ad82f75287b1e3a80e8f6b02744b8a091651f48` | 26 | 本包新增 |
| `optional/07-设备与总线驱动.md` | `docs/04-使用手册/07-API手册-设备与总线驱动.md` | `48b13140b6ed11aa9dbd22c2837c69906c1ecfeb6eb5c37d458844707fbed237` | 1729 | 已脱敏（内部引用替换） |
| `optional/08-进程装载与系统服务.md` | `docs/04-使用手册/08-API手册-进程装载与系统服务.md` | `f3bb1b8ad57912a0d8934a954432ef6141b87b04584d2e2a0e09542199b9d7d1` | 1119 | 已脱敏（内部引用替换） |
| `optional/License-SDK-集成.md` | `liblicense_sdk/README.md` | `f520522141707ca10640d204c57643d991994bd47fcee82fdde23d6f00e516e6` | 91 | 已脱敏（内部引用替换） |
| `optional/兼容层-Linux驱动移植.md` | `libdrv_linux_compat/README.md` | `47aa9cdebc2a0652fe998b58835b264abb69d0d96f20641fd399e71261dc21d1` | 191 | 已脱敏（内部引用替换） |
| `optional/白皮书.md` | `-` | `e3b7584738115df2e1ef52f288b545da291e8fd1ba74f570f2c8ad5802c5deef` | 48 | 本包新增 |
| `samples/01-hello/README.md` | `-` | `255836091a05c24fb5e19aa934a8cf8860d0bd2e873fd63124bccd95ad461b27` | 7 | 本包新增 |
| `samples/02-thread-sem/README.md` | `-` | `a660fcd9e7dccd291ff6702b5988bf9b36b285c36faff176b2f4d3ee5090a969` | 7 | 本包新增 |
| `samples/03-fileio/README.md` | `-` | `8b3b2dcb8670a566ce1712cb2014bd96b28ddb14e02c0fd9b884a27a9bc73b43` | 7 | 本包新增 |
| `samples/README.md` | `-` | `5d12e028c9b99e2d01708d4248d48efb130b09f5124e2b04ca82f44615b6c1bb` | 13 | 本包新增 |

## 冻结校验

- 核心 API 副本与源文件一致：7/7。
- 可选文档已脱敏：4 篇（内部引用替换，技术内容未改）。
- `optional/白皮书.md` 为对外版《基座概览》，不是源内部白皮书副本。
- 包内文件总数（不含 MANIFEST）：19。
