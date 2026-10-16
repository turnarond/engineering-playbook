"""`conn_type` ↔ `conn_param` 形态契约表（规格 §3/§6 C6，issue #237 #238）。

口径（需求方 2026-10-06 定）：`conn_type` 为 tcpclient/tcpserver/udp/serial 四类介质时，
`conn_param` 由框架 `lwcommunicate` 解析并直接建连，不是透传；只有 `other`(`0`) 才把整串
透传给驱动插件自行解析。所以形态合法性由**两轴**决定：

- 非 0：必须能被 `LWConnDeviceFactory::parseConnParams` 对应分支解析出必需键
  （`src/comms/lwcommunicate/lwconn_device.cpp:257/282/298`）。
- 0：必须匹配该驱动在代码里实际读取的键集/URL 形态（各驱动 file:line 见 `OTHER_FORMS` 注释）。

消费方两处共用本表，避免"两处实现必然漂移"：

- `scripts/check_driver_conn_contract.py`（`check_all.sh` Stage 0.15 的 C6 义务）
- `scripts/dbscan.py` 的 `check_connparam()`（Stage 3 第 9 项；它原先对 `conn_type=0`
  直接 `return True`，即 #237 登记的缺口）

全程静态、纯函数、不读库不读网络，便于在任一平台独立取证。
"""

from __future__ import annotations

CONN_TYPE_OTHER = 0
UDP_PARSER_UNIMPLEMENTED = "udp-parser-unimplemented"

# 框架四类介质的必需键（缺失即建连失败或静默取默认值）
FRAMEWORK_REQUIRED_KEYS: dict[int, tuple[str, ...]] = {
    1: ("ip", "port"),                    # parseTcpClientParams
    2: ("listenip", "listenport"),        # parseTcpServerParams
    4: ("port",),                         # parseSerialParams
}
# tcpclient 还接受裸 `ip:port`（parseTcpClientParams 的格式 2，lwconn_device.cpp:273-279）
FRAMEWORK_BARE_HOST_PORT: frozenset[int] = frozenset({1})
CONN_TYPE_DOMAIN: frozenset[int] = frozenset({0, 1, 2, 3, 4})

# other 侧：驱动名 → 形态。required 取自驱动实际读取的键，注释即证据。
OTHER_FORMS: dict[str, dict] = {
    # modbusdrv.cpp:125-127：ip 取不到即空串、port 取不到即默认 502
    "modbustcp": {"kind": "kv", "required": ("ip", "port")},
    # rtu_conn_params.hpp:59-61：缺/空 serial 直接判失败（InitDevice 返 -1）
    "modbusrtu": {"kind": "kv", "required": ("serial",)},
    # dlt645_conn_params.hpp：serial 缺失/为空即判失败（#231 迁移后证据从此处取，原 `dlt645drv.cpp` 的 find("serial="）手拆已不在）
    "dlt645": {"kind": "kv", "required": ("serial",)},
    # iec104drv.cpp find("ip=")/find("port=")
    "iec104": {"kind": "kv", "required": ("ip", "port")},
    # snap7drv.cpp:315-321：只 strstr(conn_param,"port=")，IP 走 param1
    "snap7": {"kind": "kv", "required": ("port",)},
    # abeipdrv.cpp:114-118：ip/port/slot/timeout_ms
    "abeip": {"kind": "kv", "required": ("ip", "slot")},
    # bacnetipdrv.cpp:722：ip（端口写在值里，如 ip=127.0.0.1:47808）
    "bacnetip": {"kind": "kv", "required": ("ip",)},
    # mqttdrv.cpp:586+：全部可选（broker 地址有编译期默认），但形态必须是 k=v
    "mqtt": {"kind": "kv", "required": ()},
    # hj212 是服务端且自行解析，形态必须是 k=v；必需键未登记（代码里无缺失即失败的键）
    "hj212": {"kind": "kv", "required": ()},
    # opcuadrv.cpp:52-61：整串端点 URL（规格 §3 已豁免此形态，scheme 即校验点）
    "opcua": {"kind": "url", "schemes": ("opc.tcp", "http", "https")},
    # omronfinsdrv.cpp parse_conn：ip 缺失/空即 InitDevice -1（设计 §4，决议 A 新驱动第一天口径）；
    # port/trans/unit 的枚举与范围校验在驱动侧（k=v 形态由 kind 保证）
    "omronfins": {"kind": "kv", "required": ("ip",)},
}


# DB 侧 `t_devices.driver_id` → 本表键。与守卫的生成器登记表分离是有意的：
# `modbusrtu` 只有测试 fixture（driver_id 11 复用 modbustcp 的仿真桥接），没有 DB 在管设备，
# 因此它不出现在这张表里；守卫用自检用例钉"这张表与登记表里 value_source=generator 的
# 条目一致"，防止两处各改一份。
DB_DRIVER_IDS: dict[int, str] = {
    11: "modbustcp", 12: "opcua", 13: "snap7", 14: "iec104", 15: "dlt645",
    16: "bacnetip", 18: "mqtt", 19: "hj212", 20: "abeip", 21: "omronfins",
}


def parse_kv(text: str) -> dict[str, str]:
    """与 `drv_parse_conn_params`（comm_helper.h:178-188）逐字对齐：分号分段，段内第一个
    `=` 之前为键、之后为值；无 `=` 或键为空的段整段忽略。"""
    out: dict[str, str] = {}
    for segment in text.split(";"):
        pos = segment.find("=")
        if pos <= 0:
            continue
        out[segment[:pos]] = segment[pos + 1:]
    return out


def _is_bare_host_port(text: str) -> bool:
    return ("=" not in text and ";" not in text and ":" in text
            and not text.startswith(":") and not text.endswith(":"))


def _missing_keys(pairs: dict[str, str], required: tuple[str, ...]) -> list[str]:
    return [k for k in required if not pairs.get(k)]


def validate_conn_param(conn_type: int, conn_param: str,
                        driver: str | None = None) -> list[str]:
    """返回问题清单，空列表即形态合规。"""
    text = (conn_param or "").strip()
    if conn_type not in CONN_TYPE_DOMAIN:
        return [f"conn-type-out-of-dict:{conn_type}"]

    if conn_type == 3:
        # 框架对 UDP 没有解析分支，任何形态都取不到参数 ⇒ 一律报，不静默放行
        return [UDP_PARSER_UNIMPLEMENTED]

    if conn_type != CONN_TYPE_OTHER:
        required = FRAMEWORK_REQUIRED_KEYS[conn_type]
        pairs = parse_kv(text)
        if not pairs:
            if conn_type in FRAMEWORK_BARE_HOST_PORT and _is_bare_host_port(text):
                return []
            return [f"framework-unparsable:conn_type={conn_type}"]
        missing = _missing_keys(pairs, required)
        return [f"missing-key:{k}" for k in missing]

    form = OTHER_FORMS.get(driver or "")
    if form is None:
        return ["driver-not-registered"]
    if form["kind"] == "url":
        if any(text.startswith(scheme + "://") for scheme in form["schemes"]):
            return []
        return [f"bad-url-scheme:{text[:32]}"]
    pairs = parse_kv(text)
    if not pairs:
        return ["not-key-value-form"]
    return [f"missing-key:{k}" for k in _missing_keys(pairs, form["required"])]
