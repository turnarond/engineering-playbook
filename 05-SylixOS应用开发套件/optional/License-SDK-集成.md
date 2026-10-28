# liblicense_sdk — SylixOS License SDK（预编译）

本目录是 CM680 基座的上游授权组件：公开头文件 `sdk/license.h` + 多架构预编译静态库。**没有源码**，`.a` 即 ABI 契约；不要修改二进制或头文件（`license.h` 变更走供应商）。

> 验证边界：本仓库没有 RealEvo/BSP/目标板，下述集成步骤来自 `sdk/license.h`、`Makefile` 与目录事实的静态整理，**未编译、未上板**。确切初始化顺序、必需库组合与授权文件/服务端协议以供应商 License 教培为准。

## 1. 目录与产物

```text
liblicense_sdk/
├── Makefile / config.mk        # RealEvo-IDE 生成；按 TOOLCHAIN_PREFIX 选架构
├── sdk/license.h               # 公开接口（唯一头文件）
├── sdk/smp/build/<ARCH>/Release/
│   ├── liblicense_app.a        # 应用侧
│   ├── liblicense_ko.a         # 内核模块侧
│   ├── liblicense_device.a     # 设备侧（Makefile 会 ar -x 展开）
│   ├── liblicense_asvc.a       # ASVC 辅助库（当前 Makefile 不拷贝）
│   └── sn_register             # 序列号注册工具（当前 Makefile 不拷贝）
├── sdk/amp/c6x/{Debug,Release}/liblicense_app.a
└── sdk/ms-rtos/{armv7m,ck810}/liblicense_device*.a
```

架构映射（`Makefile`）：`aarch64` → `ARM64_GENERIC`；`arm` → `ARM_V7A`；`x86_64` → `X86_64`；`loongarch64` → `LOONGARCH64`；`mips*`/`riscv*`/`ppc`/`sparc`/`csky` 等见 `Makefile:82~110`。`config.mk` 默认 `AMP_CONFIG := no`（SMP 路径）。

## 2. 构建与拷贝

`make` 的 `all` 目标只做两件事：

1. 把 `sdk/$(SDK_PATH)/build/$(LIB_PATH)/Release/` 下的 `liblicense_app.a`、`liblicense_ko.a`、`liblicense_device.a` 拷贝到 `$(OUTDIR)`；
2. 在 `$(OUTDIR)` 执行 `$(AR) -x liblicense_device.a`，把 device 库展开为对象文件。

注意：
- `liblicense_asvc.a` 与 `sn_register` 存在于 Release 目录，但当前 Makefile **未拷贝**；是否需要随交付附带，需向供应商确认。
- `AMP_CONFIG=yes` 时 Makefile 期望 `sdk/amp/build/<ARCH>/Release/`；仓库实际布局是 `sdk/amp/c6x/{Debug,Release}/`，两者不一致（源仓库内部问题清单（不随包提供））。`sdk/ms-rtos/` 是另一套独立布局，不要按 SMP 路径假设。
- 换机后先核对 `config.mk` 的 `SYLIXOS_BASE_PATH`/RealEvo 工程变量，再构建。

## 3. 公开接口（`license.h`）

`license.h` 用宏把函数名重映射到短符号（如 `#define license_validate l1i0`），**链接错误里看到的可能是 `l1i0`/`l1i1`/`l1i2` 等短名**，不要据此判断函数不存在。

| 接口 | 原型/说明 |
|---|---|
| `license_validate` | `int license_validate(char *app_name);` 默认校验（不允许未授权运行），返回 `ERR_OK`/`ERR_FAIL` |
| `license_validate_ex` | `int license_validate_ex(char *app_name, BOOL mod);`（`SYLIXOS` 分支）`mod=TRUE` 表示未找到 license 时是否继续运行 |
| `license_validate_cb` | `void license_validate_cb(VOIDFUNCPTR pfunc, void *args);`（`SYLIXOS` 分支）注册校验回调 |
| `license_validate_entry` | `int license_validate_entry(uint32_t over_time, ASVC_CHIPID_GET func_chip_id_get);` 带超时与 chip ID 回调的校验入口；`over_time` 头注为小时 |
| `lic_raw_hook_install` | `void lic_raw_hook_install(RAW_READ, RAW_WRITE, RAW_TOTALLEN);` 安装原始 license 数据读写/长度回调 |
| `lic_overtime_reminder` | `int lic_overtime_reminder(uint32_t over_time, LIC_OVERTIME_FUNC, void *arg);` 到期前提醒（头注秒） |
| `lic_hardware_chip_auth_init` | `int lic_hardware_chip_auth_init(int chip_type, int channel, bool devtree_flag);` 硬件芯片认证初始化 |
| `lic_asvc_int_handle` | `int lic_asvc_int_handle(unsigned long vector, BOOL preemptive);`（`SYLIXOS`）ASVC 中断处理；`__MS_RTOS__` 为单参数版本 |
| `lic_debug_uart_init` | `uint32_t lic_debug_uart_init(uint32_t baud);` 调试 UART 初始化，返回实际波特率 |
| `lic_device_flag_set` | `void lic_device_flag_set(uint32_t flag);` 标志：`LIC_FLAG_NONE/NOFILE/NOCONNECT/NOPRINT` |
| `lic_device_net_index_set` | `void lic_device_net_index_set(uint32_t index);` 指定授权校验使用的网络设备索引 |
| `license_uart_device_set` | `void license_uart_device_set(char *uart_device, ms_bool_t is_debug_port);`（仅 `__MS_RTOS__`） |

头文件只 `#include <stdbool.h>`，但使用了 `BOOL`、`VOIDFUNCPTR`、`uint8_t`、`uint32_t` 等类型。**SylixOS 侧请先包含 SylixOS 公共头（如 `<SylixOS.h>`）并定义 `SYLIXOS`，再包含 `license.h`**；否则 `BOOL`/`VOIDFUNCPTR` 可能未定义。

## 4. 最小集成检查单（静态整理，未验证）

按形态选库：

- **应用侧**：`liblicense_app.a`（+ 需要的 `liblicense_device.a` 展开对象；若使用 ASVC 再加 `liblicense_asvc.a`）。
- **内核模块侧**：`liblicense_ko.a`（+ device/asvc 视形态）。
- **设备/ASVC 侧**：`liblicense_device.a` + `liblicense_asvc.a`；`sn_register` 按供应商流程使用。

建议的调用面（顺序仅为按头文件依赖整理，**以教培为准**）：

1. 应用启动早期安装原始数据回调：`lic_raw_hook_install(read, write, total_len)`（若使用原始 license 存储）。
2. 初始化硬件/芯片认证：`lic_hardware_chip_auth_init(chip_type, channel, devtree_flag)`。
3. 初始化校验入口：`license_validate_entry(over_time_hours, chip_id_get)`。
4. 可选策略：`lic_overtime_reminder(...)`、`lic_device_flag_set(...)`、`lic_device_net_index_set(index)`、`lic_debug_uart_init(baud)`。
5. 在应用/模块入口调用 `license_validate(app_name)` 或 `license_validate_ex(app_name, mod)`，检查返回 `ERR_OK`；失败按产品策略拒绝启动/降级。
6. 若使用 ASVC 中断：在中断服务中调用 `lic_asvc_int_handle(vector, preemptive)`。
7. 若使用校验回调：`license_validate_cb(callback, args)`。

上下文与错误码：头文件只标注了 `ERR_OK`/`ERR_FAIL` 与部分返回“错误码”，**没有给出完整的线程/ISR 约束和错误码集合**；不要把上述顺序当成强制协议，需向供应商确认。

## 5. 已知问题与边界

- `sdk/amp` 与 `sdk/ms-rtos` 的目录布局和 Makefile 的 `amp/build/<ARCH>` 假设不一致；AMP/MS-RTOS 形态未在本仓库验证。
- `liblicense_asvc.a`、`sn_register` 未被 Makefile 拷贝；是否需要随交付附带待确认。
- `license.h` 的类型依赖要求先包含 SylixOS 头；单独包含会编译失败。
- 本仓库无 License 运行环境，未验证授权文件、网络授权、chip ID、`sn_register` 与 ASVC 中断行为。
- 内网教培地址 `http://10.13.95.14:8080/license/` 仅供应商网络可达；外部接收方需向供应商索取等价材料。
- 头注版权/许可条款（含“仅可与 acoinfo 软件产品一同使用”）以 `sdk/license.h` 原文为准；本 README 不构成法律意见。

## 6. 交付给用户时的最小验证

1. `aarch64-sylixos-elf-nm sdk/smp/build/ARM64_GENERIC/Release/liblicense_app.a | grep -E 'l1i0|l1i1|l1i2|l1io'` 确认符号存在（短名来自 `license.h` 重映射）。
2. 按 BSP 工程链接后，确认 `license_validate*` 能解析到库；未解析时先查是否选错形态（app/ko/device）与架构目录。
3. 运行时按教培提供的授权文件/服务端做一次成功与失败用例；本仓库不能替代该验证。
