CC ?= gcc
CFLAGS = -Wall -Wextra -O2
TOOLS = tail head grep ls du df md5 find wc
OUT = build_tools
all: $(TOOLS:%=$(OUT)/%)
$(OUT)/%: %.c | $(OUT)
	$(CC) $(CFLAGS) -o $@ $<
$(OUT):
	mkdir -p $(OUT)

# ---- SylixOS 交叉编译（2026-09-08 实测固化，详见 task-6-report.md）----
# 产物输出 build_tools_sylixos/：与 host 的 build_tools/ 分离——host make 不会
# 误 exec 交叉 ELF。实测结论：
#   1) 工具链不自带 SylixOS libc（仅 newlib），-static 无静态库可链、不可用；
#      SylixOS libc 符号由内核镜像导出、加载时解析——应用按 SylixOS 标准形态
#      链接 -nostdlib -Wl,-shared -fPIC -shared（与 SylixOS Base 的 ls 命令
#      及 ecsm_sentineld 一致）。
#   2) 头文件与库依赖 SylixOS Base 工程（本机实测路径，可用变量覆盖）。
#   3) armv7/arm64 产物互斥共用 OUT_S：每次交叉构建先清产物目录，防架构切换
#      脏重建；勿用 -j 并行两个架构目标。
SYLIXOS_CC_ARM   ?= /opt/acoinfo/realevo-stream/compiler/arm-sylixos-toolchain/bin/arm-sylixos-eabi-gcc
SYLIXOS_CC_A64   ?= /opt/acoinfo/realevo-stream/compiler/aarch64-sylixos-toolchain/bin/aarch64-sylixos-elf-gcc
SYLIXOS_BASE_ARM ?= /home/yanchaodong/work/acoinfo/base/base_vplc_armv7
SYLIXOS_BASE_A64 ?= /home/yanchaodong/work/acoinfo/base/ecs_base_arm64
OUT_S = build_tools_sylixos
# armv7 库目录（默认 classic 布局；multi_arch base 以 ?= 覆盖为
# libsylixos/build/ARM_A7/<Debug|Release> 形态——同 arm64 块先例）
SYLIXOS_LIBDIR_A7    ?= $(SYLIXOS_BASE_ARM)/libsylixos/Release
SYLIXOS_LIBEXTDIR_A7 ?= $(SYLIXOS_BASE_ARM)/libcextern/Release
SYLIXOS_LIBS    = -lcextern -lvpmpdm -lm -lgcc -lfastlock
SYLIXOS_COMMON  = -Wall -Wextra -O2 -fsigned-char -fno-short-enums -DSYLIXOS

# 构建可复现（2026-10-08 设计 doc/03-设计/2026-10-08-可复现构建-SOURCE_DATE_EPOCH-设计.md）:
# 固化 __DATE__/__TIME__ = 提交时刻; 已设不覆盖; 无 git 则保持未设(墙钟语义)。
SOURCE_DATE_EPOCH ?= $(shell git -C $(CURDIR)/../../.. log -1 --format=%ct 2>/dev/null)
ifneq ($(SOURCE_DATE_EPOCH),)
export SOURCE_DATE_EPOCH
endif

# armv7：generic-armv7-a（FPU disable，flags 同 SylixOS Base Release 构建）
sylixos-armv7: TARGET_CC := $(SYLIXOS_CC_ARM)
sylixos-armv7: TARGET_CFLAGS := $(SYLIXOS_COMMON) -mcpu=generic-armv7-a -mno-unaligned-access -fno-strict-aliasing -fno-omit-frame-pointer
sylixos-armv7: TARGET_INC := -I$(SYLIXOS_BASE_ARM)/libsylixos/SylixOS -I$(SYLIXOS_BASE_ARM)/libsylixos/SylixOS/include -I$(SYLIXOS_BASE_ARM)/libsylixos/SylixOS/include/network
sylixos-armv7: TARGET_LDFLAGS := -nostdlib -Wl,-shared -fPIC -shared -L$(SYLIXOS_LIBDIR_A7) -L$(SYLIXOS_LIBEXTDIR_A7)
# arm64：ARM64_GENERIC（Base 多平台构建，Debug 库目录）
sylixos-arm64: TARGET_CC := $(SYLIXOS_CC_A64)
sylixos-arm64: TARGET_CFLAGS := $(SYLIXOS_COMMON) -mstrict-align -ffixed-x18 -fno-strict-aliasing -fno-omit-frame-pointer
sylixos-arm64: TARGET_INC := -I$(SYLIXOS_BASE_A64)/libsylixos/SylixOS -I$(SYLIXOS_BASE_A64)/libsylixos/SylixOS/include -I$(SYLIXOS_BASE_A64)/libsylixos/SylixOS/include/network
sylixos-arm64: TARGET_LDFLAGS := -nostdlib -Wl,-shared -fPIC -shared -L$(SYLIXOS_BASE_A64)/libsylixos/build/ARM64_GENERIC/Debug -L$(SYLIXOS_BASE_A64)/libcextern/build/ARM64_GENERIC/Debug

sylixos: sylixos-armv7   # 默认 armv7（现场生产主架构）
sylixos-armv7 sylixos-arm64: clean_sylixos $(TOOLS:%=$(OUT_S)/%)

$(OUT_S)/%: %.c | $(OUT_S)
	$(TARGET_CC) $(TARGET_CFLAGS) $(TARGET_INC) $(TARGET_LDFLAGS) $(SYLIXOS_LIBS) -o $@ $<
$(OUT_S):
	mkdir -p $(OUT_S)

clean_sylixos:
	rm -rf $(OUT_S)

clean: clean_sylixos
	rm -rf $(OUT)

.PHONY: all clean clean_sylixos sylixos sylixos-armv7 sylixos-arm64
