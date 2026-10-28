# Linux 兼容层使用方法
## 1. Linux 兼容层编译后生成的文件  
Linux 兼容层编译后会生成 liblinuxcompat.a 和 linuxcompat.ko 两个文件。
### 1.1 在 BSP 中使用兼容层
**注意：一定要在 Makefile 里定义 LINUX_COMPAT_INIT_IN_LIB**  
需要在 BSP 的 Makefile 中进行如下配置(**必须使用 -Wl,--whole-archive 包围**)：  

```c
LOCAL_DSYMBOL := \
-DLINUX_COMPAT_INIT_IN_LIB

LOCAL_INC_PATH :=  \
-I"$(WORKSPACE_libdrv_linux_compat)/"      \
-I"$(WORKSPACE_libdrv_linux_compat)/src/"  \
-I"$(WORKSPACE_libdrv_linux_compat)/src/include"

LOCAL_DEPEND_LIB :=    \
-Wl,--whole-archive    \
-llinuxcompat          \
-Wl,--no-whole-archive

LOCAL_DEPEND_LIB_PATH :=  \
-L"$(WORKSPACE_libdrv_linux_compat)/$(Output)"
```
在链接脚本中“C++ 全局对象构造与析构函数表 ”后添加如下内容：

```
/*********************************************************************************************************
    Linux 兼容层
*********************************************************************************************************/

    .thcompators : {
        . = ALIGN(8);
        PROVIDE(th_compators_start = .); 
        
        KEEP (*(.thcompators))
        
        PROVIDE(th_compators_end = .); 
    } > TEXT

    .bhcompators : {
        . = ALIGN(8);
        PROVIDE(bh_compators_start = .); 
        
        KEEP (*(.bhcompators))
        
        PROVIDE(bh_compators_end = .); 
    } > TEXT
```

这样的配置方法可以将兼容层中的所有符号都参与链接。

另外，兼容层为 BSP 提供了两个初始化的 API：

```
INT  API_LinuxCompatLayerThInit(VOID);
INT  API_LinuxCompatLayerBhInit(VOID);
```

请在 BSP 中适当的位置调用，参考代码如下：

```
static PVOID  halBootThread (PVOID  pvBootArg)
{
    ......

    bspBoardPreInit();

    API_LinuxCompatLayerThInit();

#if LW_CFG_SHELL_EN > 0
    halShellInit();
#endif                                                                  /*  LW_CFG_SHELL_EN > 0         */

    ......

    API_LinuxCompatLayerBhInit();

#if LW_CFG_SHELL_EN > 0
    tshellStartup();                                                    /*  执行启动脚本                */
#endif

    ......

    return  (LW_NULL);
}
```

### 1.2 在内核模块中使用兼容层
在内核模块中使用兼容层的时候，不建议直接将兼容层链接到内核模块中，
而是只添加兼容层的头文件路径，使得内核模块的编译可以正常。
需要在内核模块的 Makefile 中进行如下配置：

```c
LOCAL_INC_PATH :=  \
-I"$(WORKSPACE_libdrv_linux_compat)/"      \
-I"$(WORKSPACE_libdrv_linux_compat)/src/"  \
-I"$(WORKSPACE_libdrv_linux_compat)/src/include"
```

实际运行时，可以单独加载兼容层的内核模块。  

```
insmod linuxcompat.ko
```

`linuxcompat.ko` 由本工程构建目标产出（路径以 RealEvo 输出目录为准）；加载需BSP/内核开启模块装载器（`LW_CFG_MODULELOADER_EN>0`）。**静态库链入 BSP 与 `.ko` 动态装载是两种形态，按工程选择其一**；不要把两者同时接进同一镜像。

### 1.3 前置条件与构建产物

- 工具链：`aarch64-sylixos-elf-`（RealEvo 注入 `WORKSPACE_arm64base` 等变量）。
- `config.mk` 中 `SYLIXOS_BASE_PATH` 当前是机器绝对路径（`D:\workspace\IGC3503\Base_ecs_64_3503`）；换机/命令行构建前必须核对或重生成，否则构建直接失败。
- `BUILD_TEST := no`（默认）；设为 `yes` 时编入 `testsuite/`，产物是 SylixOS 目标机上的模块/应用，不是主机侧单元测试。
- 产物：`liblinuxcompat.a`（静态库，BSP 链入）与 `linuxcompat.ko`（可动态装载模块）；两者都依赖 `arm64base` 的 `config.mk` 与 `mktemp/header.mk`。

### 1.4 集成验证与故障排查

初始化成功判据（源码 `src/compat.c`）：
- top half：串口出现 `Linux compatibility layer top half init finished.`（:121）；
- bottom half：出现 `Linux compatibility layer bottom half init finished.`（:145），并注册 shell 命令 `linuxcv`/`dmabufs`（:139~143）；
- 板端执行 `linuxcv` 应打印版本；`dmabufs` 应打印 dma-buf 信息。

最小验证资产：`testsuite/dma-buf/readme` 有逐用例步骤（`dma-buf-*` 的 ko/app 成对用例）；BSP 集成后先跑其中一条，再跑目标驱动。

常见故障：
- **链接失败或初始化静默缺失**：先查 `LINUX_COMPAT_INIT_IN_LIB` 是否定义、`-Wl,--whole-archive` 是否包围、链接脚本是否提供 `.thcompators`/`.bhcompators` 段（缺段的后果见 `源仓库设计参考（不随包提供）` §…）。
- **构建找不到 SylixOS Base**：核对 `config.mk` 的 `SYLIXOS_BASE_PATH`/RealEvo 工程变量，而不是只改 PATH。
- **`insmod linuxcompat.ko` 失败**：查模块装载器门控、`.ko` 产物路径与依赖符号；若静态库已链入，不要重复装载。
- **驱动 probe 成功但设备不工作**：按 §2 已知缺口核对 PCI devres/MSI、I2C/SPI IRQ 来源与 `spi_async` 同步 fallback 语义。

## 2. 当前快照能力面（2026-09-24 同步 origin/main `4bae246`）

本层接口为 Linux 内核风格（`pci_*`/`spi_*`/`i2c_*` 等），不是 SylixOS `API_*` 命名面，因此不逐条进入 `docs/04-使用手册` 族卷；卷 09 速查表只索引 AGM/LinuxCompat 两个 `API_*` 组。下列为本次同步的**增量能力清单**，完整原型以 `src/include/linux/*.h` 为准，演进记录见 `CHANGELOG`：

| 能力组 | 代表接口 | 主要文件 |
|---|---|---|
| PCI devres / BAR 映射 | `pcim_iomap_table`、`pcim_iomap_region`、`pcim_iomap_regions`、`pcim_iounmap`、`pcim_iounmap_region` | `src/kernel/drivers/pci/devres.c`、`src/include/linux/pci.h` |
| PCI MSI/MSI-X 向量 | `pci_alloc_irq_vectors`、`pci_alloc_irq_vectors_affinity`、`pci_irq_vector`、`pci_free_irq_vectors` | `src/kernel/drivers/pci/msi/api.c`、`src/include/linux/pci.h`、`src/include/uapi/linux/pci_regs.h` |
| SPI 主机/设备与传输 | `spi_setup`、`spi_sync`、`spi_sync_locked`、`spi_async`、`spi_write_then_read`、`__spi_register_driver`、`spi_unregister_driver` | `src/spi.c`、`src/include/linux/spi/spi.h`、`src/include/uapi/linux/spi/spi.h` |
| I2C/SMBus 传输与驱动注册 | `i2c_transfer`、`i2c_transfer_buffer_flags`、`i2c_register_driver`、`i2c_del_driver` | `src/i2c.c`、`src/include/linux/i2c.h` |
| workqueue / 延迟工作 | `create_workqueue`/`create_workqueue_nodelay(_ex)`、`destroy_workqueue`、`queue_work`、`queue_delayed_work`、`mod_delayed_work`、`schedule_work`、`cancel_work_sync` | `src/workqueue.c`、`src/include/compat/workqueue.h` |
| timekeeping / 时钟源 | `clocksource`/`timekeeper` 面（jiffies/clocksource 注册与读时） | `src/timekeeping.c`、`src/include/compat/time_ex.h` |
| 字符串与 sysfs 辅助 | `match_string`、`strnstr`、`strscpy`、`strscpy_pad`、`sysfs_streq`、`string_get_size` | `src/string.c`、`src/include/compat/string.h` |
| 设备/任务/用户拷贝头面 | `linux/device.h`、`linux/sched/task_stack.h`、`linux/uio.h` 等 | `src/include/linux/` |

**已知缺口（2026-09-24 源码，使用前必读）**：
- PCI devres/MSI **不是完整 managed API**：`pcim_iounmap_region` 空实现、`pcim_iounmap_regions` 仅声明无定义、`request_region` 空桩；`pci_find_next_ext_capability` 恒返回 0（实现体在 `#if 0`，TODO）；`pci_request_regions`/`pci_release_regions` 为空实现恒成功；`pci_alloc_irq_vectors_affinity` 的 `nvecs` 初始化与 `entries=NULL` 路径存在空指针写风险；`pci_irq_vector` 的 `nr` 边界为 `>` 而非 `>=`。原生 `API_PciCapExtFindNext` 已删除，多段扩展能力遍历能力当前缺失。
- I2C/SPI 的 probe 已改为从设备节点取 IRQ；`spi_async` 仍是同步 fallback（任务上下文，ISR 禁止）；I2C `i2c_transfer` 返回实际消息数，底层 `PX_ERROR` 映射为 `-EIO`。
- sysfs 的 devtype/class 组直接挂设备 kobject，用户可见路径布局与旧版不同；`timespec64` 无条件别名 `timespec`（32 位 time_t 宽度需工程侧确认）。
- `devm_kzalloc`/`devm_krealloc` 在 SylixOS 侧走 `sys_zalloc`/`sys_realloc`，**不经 devres 自动释放**；真正的 devres 注册用 `devm_add_action`（`src/devres.c:711~726`）。
- 原生 `arm64base` I2C 驱动另有远端补丁风险（M 锁创建/B 删除、失败路径泄漏、空指针检查删除），见 `源仓库设计参考（不随包提供）` 坑 15 与根 `源仓库内部问题清单（不随包提供）`。

**兼容性说明**：对外初始化接口 `API_LinuxCompatLayerThInit()`/`API_LinuxCompatLayerBhInit()` 签名未变；上述为增量接口，不改变既有 BSP 集成方式。BSP 仍需按 §1.1 的 `LINUX_COMPAT_INIT_IN_LIB`、`--whole-archive` 与 `.thcompators/.bhcompators` 段约定链接。新增接口的运行态行为需在 RealEvo/BSP 工程侧编译与板级验证；本仓库没有该环境。

## 3. Linux 驱动移植步骤（静态整理，未编译验证）

1. **选参考实现**：显示/GPU 类先读 `src/agm/`（`agmDev.c`、`agmDmabuf.c`、`agmFbDev.c`、`agmGbm.c` 等）；dma-buf 先读 `testsuite/dma-buf/` 的 ko/app 成对用例。
2. **头文件面**：包含 `src/include/linux/*.h` 与 `src/include/compat/*.h`；以头文件为准，不要照搬完整 Linux 内核头。
3. **probe/注册**：Linux 的 bus/driver probe 需换成 SylixOS 的设备树/平台总线/PCI 框架入口；参考 `src/agm/agmDev.c` 的设备注册与 `src/kernel/drivers/pci/` 的 PCI 面。
4. **中断**：IRQ 从设备节点取（SPI/I2C 已改为 devtree 节点），按 SylixOS `API_InterVectorConnect` 安装；不要假定 Linux `request_irq` 语义完整。
5. **workqueue/定时器**：用 `src/workqueue.c` 的兼容面；`spi_async` 仍是同步 fallback，**ISR 禁止**。
6. **资源释放**：devres 不完整（`devm_kzalloc` 不走自动释放），必须显式释放；真正需要自动回收的用 `devm_add_action`。
7. **加载/验证**：静态库链入 BSP 或 `insmod linuxcompat.ko`；跑 `linuxcv`/`dmabufs` 与 `testsuite/dma-buf` 最小用例，再跑目标驱动。失败排查见 §1.4。

## 4. 能力支持度矩阵（使用前先看）

| 能力面 | 入口/头文件 | 状态 | 备注 |
|---|---|---|---|
| regmap | `src/include/linux/regmap.h` | 头文件面存在；语义未在本文逐项展开 | 以头文件/源码为准 |
| devres | `src/devres.c`、`src/include/linux/device.h` | **部分** | `devm_k*` 不经 devres 自动释放；用 `devm_add_action` |
| dma-buf | `src/include/linux/dma-buf.h`、`testsuite/dma-buf/` | 有目标机测试用例 | 先跑用例再移植 |
| I2C | `src/i2c.c`、`src/include/linux/i2c.h` | **部分** | 任务上下文；`i2c_transfer` 返回消息数，`PX_ERROR`→`-EIO` |
| SPI | `src/spi.c`、`src/include/linux/spi/spi.h` | **部分** | `spi_async` 同步 fallback；ISR 禁 |
| PCI | `src/kernel/drivers/pci/` | **部分/空桩** | devres/MSI 缺口见 §2 |
| workqueue | `src/workqueue.c`、`src/include/compat/workqueue.h` | 增量接口 | 任务上下文 |
| timekeeping | `src/timekeeping.c`、`src/include/compat/time_ex.h` | 增量接口 | 运行态需工程侧核 |
| string/sysfs | `src/string.c`、`src/include/compat/string.h` | 辅助函数 | 以头文件为准 |
| idr/genalloc/completion/wait/bitmap/procfs/debugfs/seq_file | `src/include/linux/*.h` | 头文件面存在；本文未逐项语义核证 | 以头文件/源码为准 |
| AGM | `src/agm/` | 111 个 `API_*`，参考实现；无专门语义文档 | 仅卷 09 清单索引 |

> 未列入表中的接口不等于不支持；完整原型以 `src/include/linux/*.h` 与 `src/include/compat/*.h` 为准。表中“部分/空桩”项不要按完整 Linux 语义使用。

## 5. AGM 参考实现入口

`src/agm/` 是仓库内最完整的 Linux 风格驱动参考（显示/GPU 适配）：

- `agmDev.c` / `agmFbDev.c` / `agmFb.c`：设备与 framebuffer 注册；
- `agmDmabuf.c` / `agmGbm.c` / `agmGmm.c`：dma-buf 与图形缓冲；
- `agmBitmap.c` / `agmMode.c` / `agmIdm.c` / `agmVblank.c` / `agmShellCmd.c` / `agmDebug.c`：位图、模式、ID 管理、vblank、shell 与调试。

AGM 的 111 个 `API_*` 只在卷 09 速查表有名称/位置索引，**没有族卷语义条目**；移植时以源码和头文件为准，不要期待手册给出逐接口说明。
