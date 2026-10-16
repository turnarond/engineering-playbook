"""进程与端口管理 — pgrep/pkill/ss 封装"""
import subprocess
import time

# ---- 常量 ----
ALL_SERVICES = [
    "node-server", "modbus_sim", "s7_sim",
    "opcua_sim", "modbustcp", "snap7",
    "opcua", "history-server", "web-server", "eca-engine",
    "video-server"
]

# 可选服务: 在受限平台 (如 RK3588 无 ZLMediaKit/Poco aarch64) 可排除,
# 缺失不视为失败 (2026-08-15 RK3588 部署实践)
# 2026-08-21 整改 (功能完整性分析): api-gateway(演示壳)/data-plane(空壳)/
# history-server(僵尸写入者, 订阅断, 实际写库者为 web-server HistoryWriter)
# 已停用 (servermgr 配置移 .bak), 移入可选清单 — 缺失不告警, 避免误报
OPTIONAL_SERVICES = ["data-plane", "video-server", "api-gateway", "history-server"]

CRITICAL_SINGLETONS = ["opcua", "snap7", "opcua_sim",
                        "s7_sim", "eca-engine", "node-server"]

PORT_MAP = {
    "servermgr": 8082, "web-http": 8080, "web-ws": 9000,
    "opcua-srv": 4840, "modbus": 1502,
    "opcua-sim": 14840, "s7-sim": 1102, "video-admin": 8085
}

# ---- 函数 ----

def pgrep_exact(name: str) -> list[int]:
    """精确匹配进程名, 返回 PID 列表 (空列表=未运行)"""
    r = subprocess.run(["pgrep", "-x", name], capture_output=True, text=True)
    if r.returncode != 0:
        return []
    pids = []
    for line in r.stdout.strip().split("\n"):
        if line:
            try:
                pids.append(int(line))
            except ValueError:
                pass
    return pids

def count_instances(name: str) -> int:
    """返回指定进程的实例数"""
    return len(pgrep_exact(name))

def kill_exact(name: str, signal: int = 9) -> bool:
    """pkill -<signal> -x <name> — 返回 True 表示成功发送信号"""
    r = subprocess.run(["pkill", f"-{signal}", "-x", name], capture_output=True)
    # pkill returns 0 on success, 1 if no process matched
    return r.returncode in (0, 1)

def kill_all_services():
    """清理所有已知服务 + servermgr"""
    for name in ALL_SERVICES:
        kill_exact(name)
    kill_exact("servermgr")
    time.sleep(1)

def wait_for_process(name: str, timeout: float = 30.0) -> bool:
    """轮询等待进程出现, 指数退避 (0.5s → 1s → 2s → ...)"""
    waited = 0.0
    delay = 0.5
    while waited < timeout:
        if pgrep_exact(name):
            return True
        time.sleep(delay)
        waited += delay
        delay = min(delay * 2, 3.0)  # cap at 3s
    return False

def wait_for_port(port: int, timeout: float = 10.0) -> bool:
    """轮询等待端口就绪 (ss -tlnp)"""
    waited = 0.0
    delay = 0.5
    while waited < timeout:
        r = subprocess.run(["ss", "-tlnp"], capture_output=True, text=True)
        if f":{port} " in r.stdout:
            return True
        time.sleep(delay)
        waited += delay
        delay = min(delay * 2, 2.0)
    return False

def check_port(port: int) -> bool:
    """检查端口当前是否在监听"""
    r = subprocess.run(["ss", "-tlnp"], capture_output=True, text=True)
    return f":{port} " in r.stdout

def count_running_services() -> int:
    """统计当前运行的已知服务数"""
    return sum(1 for s in ALL_SERVICES if pgrep_exact(s))
