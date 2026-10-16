"""HTTP/WebSocket 客户端 — urllib + raw socket + websockets (可选)"""
import urllib.request
import urllib.error
import json
import socket
import base64
import os
import time
import asyncio

# 全站鉴权 (issue #16) 后, API 调用需携带 Bearer token。
# 模块级缓存 token, 登录成功后复用; 401 时自动重新登录重试一次。
_BASE = "http://localhost:8080"
_LOGIN_URL = f"{_BASE}/api/v1/auth/login"
_DEFAULT_USER, _DEFAULT_PASS = "admin", "admin123"
_cached_token: str | None = None


def _get_token() -> str | None:
    """登录获取 token (缓存复用)"""
    global _cached_token
    if _cached_token:
        return _cached_token
    try:
        body = json.dumps({"username": _DEFAULT_USER,
                           "password": _DEFAULT_PASS}).encode()
        req = urllib.request.Request(_LOGIN_URL, data=body, method="POST",
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=5) as r:
            d = json.loads(r.read().decode())
        token = (d.get("data") or {}).get("token") or d.get("token")
        if token:
            _cached_token = token
        return token
    except Exception:
        return None


def _request(url: str, method: str, data: dict | None = None,
             timeout: float = 5.0, _retry: bool = True) -> tuple[int, float]:
    """带 token 的请求 (全站鉴权适配) — 401 时自动重登重试一次"""
    start = time.monotonic()
    try:
        body = json.dumps(data).encode() if data is not None else None
        headers = {"Content-Type": "application/json"}
        token = _get_token()
        if token:
            headers["Authorization"] = f"Bearer {token}"
        req = urllib.request.Request(url, data=body, method=method,
                                     headers=headers)
        resp = urllib.request.urlopen(req, timeout=timeout)
        return (resp.status, time.monotonic() - start)
    except urllib.error.HTTPError as e:
        # 401 = token 失效 (服务重启), 清缓存重登重试一次
        if e.code == 401 and _retry:
            global _cached_token
            _cached_token = None
            return _request(url, method, data, timeout, _retry=False)
        return (e.code, time.monotonic() - start)
    except Exception:
        return (0, time.monotonic() - start)


def http_get(url: str, timeout: float = 5.0) -> tuple[int, float]:
    """GET 请求 (自动带 token), 返回 (status_code, elapsed_seconds)"""
    return _request(url, "GET", None, timeout)


def http_post(url: str, data: dict, timeout: float = 5.0) -> tuple[int, float]:
    """POST 请求 (自动带 token), 返回 (status_code, elapsed_seconds)"""
    return _request(url, "POST", data, timeout)


def http_put(url: str, data: dict, timeout: float = 5.0) -> tuple[int, float]:
    """PUT 请求 (自动带 token), 返回 (status_code, elapsed_seconds)"""
    return _request(url, "PUT", data, timeout)


def http_delete(url: str, timeout: float = 5.0) -> tuple[int, float]:
    """DELETE 请求 (自动带 token), 返回 (status_code, elapsed_seconds)"""
    return _request(url, "DELETE", None, timeout)


def http_post_full(url: str, data: dict, timeout: float = 5.0) -> tuple[int, str]:
    """POST 请求, 返回 (status_code, response_body_str) — 需要读 body 的场景"""
    start = time.monotonic()
    try:
        body = json.dumps(data).encode()
        headers = {"Content-Type": "application/json"}
        token = _get_token()
        if token:
            headers["Authorization"] = f"Bearer {token}"
        req = urllib.request.Request(url, data=body, method="POST",
                                     headers=headers)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return (r.status, r.read().decode())
    except urllib.error.HTTPError as e:
        return (e.code, e.read().decode())
    except Exception as e:
        return (0, str(e))


def ws_handshake(host: str = "127.0.0.1", port: int = 9000, timeout: float = 3.0) -> bool:
    """WebSocket 101 握手 — 纯 socket, 零依赖"""
    try:
        sock = socket.create_connection((host, port), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (
            f"GET / HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        sock.sendall(req.encode())
        resp = sock.recv(256).decode()
        sock.close()
        return "101" in resp.split("\r\n")[0]
    except Exception:
        return False


async def ws_protocol_test(port: int = 9000,
                           point_ids: list[str] = None) -> dict:
    """
    AUTH → SUBSCRIBE → UNSUBSCRIBE 全协议测试.
    使用项目默认管理员账号 (admin/admin123, init-db.sh 初始化时预设).
    依赖 websockets 库. 返回:
      {"success": bool, "auth": bool, "sub_count": int, "error": str}
    """
    import websockets

    if point_ids is None:
        point_ids = ["AHU-01_Cmd", "AHU-01_Fault"]

    # 获取 token
    code, _ = http_get("http://localhost:8080/health")
    if code != 200:
        return {"success": False, "auth": False, "sub_count": 0,
                "error": "web-server not reachable"}

    try:
        data = json.dumps({"username": "admin", "password": "admin123"}).encode()
        req = urllib.request.Request("http://localhost:8080/api/v1/auth/login",
            data=data, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=5) as http_resp:
            resp = json.loads(http_resp.read())
        token = resp["data"]["token"]
    except Exception as e:
        return {"success": False, "auth": False, "sub_count": 0,
                "error": f"login failed: {e}"}

    result = {"success": False, "auth": False, "sub_count": 0, "error": ""}

    try:
        async with websockets.connect(f"ws://127.0.0.1:{port}",
                                       ping_interval=None, close_timeout=2) as ws:
            # AUTH
            await ws.send(json.dumps({"type": "AUTH", "token": token}))
            msg = json.loads(await asyncio.wait_for(ws.recv(), timeout=5.0))
            if msg.get("type") != "AUTH_ACK" or not msg.get("success"):
                result["error"] = f"AUTH failed: {msg}"
                return result
            result["auth"] = True

            # SUBSCRIBE
            await ws.send(json.dumps({"type": "SUBSCRIBE", "pointIds": point_ids}))
            for _ in range(15):
                try:
                    msg = json.loads(await asyncio.wait_for(ws.recv(), timeout=2.0))
                    if msg.get("type") == "SUBSCRIBE_ACK":
                        result["sub_count"] = msg.get("subscribedCount", 0)
                        break
                    elif msg.get("type") == "ERROR":
                        result["error"] = f"SUBSCRIBE error: {msg.get('message','?')}"
                        return result
                except (TimeoutError, asyncio.TimeoutError):
                    pass
            if result["sub_count"] == 0:
                result["error"] = "SUBSCRIBE_ACK timeout"
                return result

            # UNSUBSCRIBE
            await ws.send(json.dumps({"type": "UNSUBSCRIBE", "pointIds": point_ids}))
            for _ in range(15):
                try:
                    msg = json.loads(await asyncio.wait_for(ws.recv(), timeout=2.0))
                    if msg.get("type") == "UNSUBSCRIBE_ACK":
                        result["success"] = True
                        return result
                    elif msg.get("type") == "ERROR":
                        result["error"] = f"UNSUBSCRIBE error: {msg.get('message','?')}"
                        return result
                except (TimeoutError, asyncio.TimeoutError):
                    pass
            result["error"] = "UNSUBSCRIBE_ACK timeout"
            return result
    except Exception as e:
        result["error"] = str(e)
        return result


# ---- servermgr 管理面 (8082) 凭据 — 单一真相源 admin.token (规格 D3) ----
# 同步义务: manager.json tokenFile 覆盖、相对 home 解析、">=32 字符才合法"
# 三条规则必须与 src/service/servermgr/src/security/{AdminTokenProvider,ManagerConfig}.*
# 同步修改。
_SMGR_BASE = "http://localhost:8082"


def servermgr_token(home_dir: str) -> str | None:
    """读取管理 token; 缺失/非法返回 None (与 AdminTokenProvider::load 同规则)"""
    rel = "config/servermgr/admin.token"
    try:
        with open(os.path.join(home_dir, "config/servermgr/manager.json")) as f:
            j = json.load(f)
        v = j.get("tokenFile")
        if isinstance(v, str) and v:
            rel = v
    except Exception:
        pass  # manager.json 缺失/非法回默认, 同 ManagerConfig::load
    path = rel if os.path.isabs(rel) else os.path.join(home_dir, rel)
    try:
        with open(path) as f:
            tok = f.read().strip()
    except OSError:
        return None
    return tok if len(tok) >= 32 else None


def servermgr_get(home_dir: str, path: str,
                  timeout: float = 5.0) -> tuple[int, float]:
    """带管理 token 的 8082 GET — 返回 (状态码, 耗时秒), 签名对齐 http_get"""
    start = time.monotonic()
    headers = {}
    tok = servermgr_token(home_dir)
    if tok:
        headers["Authorization"] = f"Bearer {tok}"
    req = urllib.request.Request(_SMGR_BASE + path, method="GET", headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return (r.status, time.monotonic() - start)
    except urllib.error.HTTPError as e:
        return (e.code, time.monotonic() - start)
    except Exception:
        return (0, time.monotonic() - start)
