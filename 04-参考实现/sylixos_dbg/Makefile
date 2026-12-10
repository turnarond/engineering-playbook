# SylixOS 通用调试工具包 —— host 构建/测试与交叉构建入口（m580cn 适配版 0.1.0）。
#
# host:   make test
# 交叉:   make sylixos ARCH=armv7|aarch64 SYLIXOS_BASE_PATH=<SylixOS Base 根目录>
#         可选: TOOLCHAIN_PREFIX / CPU_TYPE / DEBUG_LEVEL / LIB_DIR / LIBEXT_DIR / EXTRA_LIBS
#         ARM64 Base（如 ecs_base_arm64）只有 build/ARM64_GENERIC/Debug ⇒ 传 DEBUG_LEVEL=Debug
#         产物默认 build_tools_sylixos/（本仓 scripts/pkg_manifest.py 打包路径），
#         可用 SYLIXOS_OUT=... 覆盖。
CC ?= gcc
CFLAGS ?= -Wall -Wextra -O2
VERSION := $(shell cat VERSION)
CFLAGS += -DSYLIXOS_DBG_VERSION=\"$(VERSION)\"
TOOLS = tail head grep ls du df md5 find wc
SRC = src
OUT = build_tools
DIST = dist
# 本仓沿用既有打包路径 `build_tools_sylixos/`（scripts/pkg_manifest.py 的单源真值）：
# 交付包默认是 `dist/<arch>/`；此处保留同名变量覆盖能力，同时默认与 m580cn 对齐。
SYLIXOS_OUT ?= build_tools_sylixos

ARCH ?= armv7
ifeq ($(ARCH),armv7)
  ARCH_CFLAGS ?= -mcpu=generic-armv7-a -mno-unaligned-access
  DEFAULT_TOOLCHAIN_PREFIX := arm-sylixos-eabi-
  DEFAULT_CPU_TYPE := ARM_A7
else ifeq ($(ARCH),aarch64)
  ARCH_CFLAGS ?= -mstrict-align -ffixed-x18
  DEFAULT_TOOLCHAIN_PREFIX := aarch64-sylixos-elf-
  DEFAULT_CPU_TYPE := ARM64_GENERIC
else
  $(error 不支持的 ARCH=$(ARCH)；可选 armv7|aarch64)
endif

TOOLCHAIN_PREFIX ?= $(DEFAULT_TOOLCHAIN_PREFIX)
SYLIXOS_CC ?= $(TOOLCHAIN_PREFIX)gcc
SYLIXOS_BASE_PATH ?=
CPU_TYPE ?= $(DEFAULT_CPU_TYPE)
DEBUG_LEVEL ?= Release

SYLIXOS_CFLAGS = -Wall -Wextra -O2 -fsigned-char -fno-short-enums -DSYLIXOS \
	-DSYLIXOS_DBG_VERSION=\"$(VERSION)\" \
	$(ARCH_CFLAGS) -fno-strict-aliasing -fno-omit-frame-pointer
SYLIXOS_LDFLAGS = -nostdlib -Wl,-shared -fPIC -shared
EXTRA_LIBS ?=
SYLIXOS_LIBS = -lcextern -lvpmpdm -lm -lgcc $(EXTRA_LIBS)
SYLIXOS_INC = -I$(SYLIXOS_BASE_PATH)/libsylixos/SylixOS \
	-I$(SYLIXOS_BASE_PATH)/libsylixos/SylixOS/include \
	-I$(SYLIXOS_BASE_PATH)/libsylixos/SylixOS/include/network

# 自动识别 classic（libsylixos/Release）与 multi-arch
# （libsylixos/build/<CPU_TYPE>/<Debug|Release>）两种 Base 布局。
ifeq ($(strip $(LIB_DIR)),)
  ifneq ($(wildcard $(SYLIXOS_BASE_PATH)/libsylixos/build/$(CPU_TYPE)/$(DEBUG_LEVEL)),)
    LIB_DIR := $(SYLIXOS_BASE_PATH)/libsylixos/build/$(CPU_TYPE)/$(DEBUG_LEVEL)
    LIBEXT_DIR ?= $(SYLIXOS_BASE_PATH)/libcextern/build/$(CPU_TYPE)/$(DEBUG_LEVEL)
  else
    LIB_DIR := $(SYLIXOS_BASE_PATH)/libsylixos/Release
    LIBEXT_DIR ?= $(SYLIXOS_BASE_PATH)/libcextern/Release
  endif
endif
LIBEXT_DIR ?= $(SYLIXOS_BASE_PATH)/libcextern/Release

DIST_ARCH = $(SYLIXOS_OUT)

# 可复现构建：优先使用仓库提交时间，找不到则保持未设置。
SOURCE_DATE_EPOCH ?= $(shell git -C $(CURDIR) log -1 --format=%ct 2>/dev/null)
ifneq ($(SOURCE_DATE_EPOCH),)
export SOURCE_DATE_EPOCH
endif

all: $(TOOLS:%=$(OUT)/%)

$(OUT)/%: $(SRC)/%.c $(SRC)/common.h | $(OUT)
	$(CC) $(CFLAGS) -I$(SRC) -o $@ $<

$(OUT):
	mkdir -p $(OUT)

test: all
	bash tests/test_tools.sh

check-sylixos:
	@test -n "$(SYLIXOS_BASE_PATH)" || { \
		echo "错误: 请设置 SYLIXOS_BASE_PATH=<SylixOS Base 根目录>"; exit 1; }
	@test -d "$(SYLIXOS_BASE_PATH)" || { \
		echo "错误: SYLIXOS_BASE_PATH 不存在: $(SYLIXOS_BASE_PATH)"; exit 1; }
	@command -v "$(SYLIXOS_CC)" >/dev/null 2>&1 || { \
		echo "错误: 找不到交叉编译器 $(SYLIXOS_CC)"; \
		echo "     请设置 TOOLCHAIN_PREFIX 或把工具链加入 PATH"; exit 1; }
	@test -d "$(LIB_DIR)" || { \
		echo "错误: 库目录不存在: $(LIB_DIR)"; \
		echo "     请先构建 SylixOS Base，或用 LIB_DIR=... 覆盖"; exit 1; }
	@test -d "$(LIBEXT_DIR)" || { \
		echo "错误: libcextern 库目录不存在: $(LIBEXT_DIR)"; \
		echo "     请用 LIBEXT_DIR=... 覆盖"; exit 1; }

# 本仓默认输出目录两类架构共用（build_tools_sylixos）⇒ 每次交叉构建先清，
# 防切架构后脏重建（对齐旧 Makefile 的既有语义）。
clean-sylixos:
	rm -rf $(SYLIXOS_OUT)

sylixos: check-sylixos clean-sylixos $(TOOLS:%=$(DIST_ARCH)/%)

$(DIST_ARCH)/%: $(SRC)/%.c $(SRC)/common.h | $(DIST_ARCH)
	$(SYLIXOS_CC) $(SYLIXOS_CFLAGS) $(SYLIXOS_INC) $(SYLIXOS_LDFLAGS) \
		-L$(LIB_DIR) -L$(LIBEXT_DIR) -o $@ $< $(SYLIXOS_LIBS)

$(DIST_ARCH):
	mkdir -p $(DIST_ARCH)

clean:
	rm -rf $(OUT) $(DIST) $(SYLIXOS_OUT)

.PHONY: all test sylixos check-sylixos clean
