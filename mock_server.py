"""本地 Mock 服务（仅用 Python 标准库，零三方依赖）。

让 pytest 默认 --env=mock 跑在本地，运行 100% 稳定，
不再依赖外网的 Restful-booker 靶场。真实靶场仍可作为可选
smoke 靶场（pytest --env restful-booker）联网使用。

启动：
    python mock_server.py
默认监听 http://127.0.0.1:5000

实现说明：
    - 仅使用 http.server / json / threading，不引入任何新依赖；
    - 内存存储 BOOKINGS / NEXT_ID / VALID_TOKEN，进程内状态；
    - /auth 登录：admin/password123 -> 200 {"token": VALID_TOKEN}，否则 401；
    - /booking POST：校验 Cookie: token=<VALID_TOKEN>，创建后回显 {"bookingid": id, **body}；
    - /booking/<id> GET/PUT/DELETE：校验 token，对应查/改/删；
    - log_message 覆盖为空，让运行日志干净。
"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, Optional


# 内存存储（本地用，进程内状态，重启即清空）
BOOKINGS: Dict[int, Dict[str, Any]] = {}
NEXT_ID: list = [1]
VALID_TOKEN: str = "mock-admin-token-2026"


def _parse_cookies(headers: Any) -> Dict[str, str]:
    # 从请求的 Cookie 头解析出 {name: value}
    cookie_header = headers.get("Cookie", "")
    cookies: Dict[str, str] = {}
    if not cookie_header:
        return cookies
    for part in cookie_header.split(";"):
        part = part.strip()
        if not part or "=" not in part:
            continue
        name, _, value = part.partition("=")
        cookies[name.strip()] = value.strip()
    return cookies


def _get_token(headers: Any) -> Optional[str]:
    # 从请求头取 token（兼容 Cookie: token=<token> 形态）
    return _parse_cookies(headers).get("token")


class MockHandler(BaseHTTPRequestHandler):
    # 让运行日志干净：覆盖默认的访问日志
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    # 按 Content-Length 读取并解析 JSON 请求体
    def _read_body(self) -> Dict[str, Any]:
        try:
            length = int(self.headers.get("Content-Length", 0) or 0)
        except ValueError:
            length = 0
        raw = self.rfile.read(length) if length > 0 else b""
        if not raw:
            return {}
        try:
            return json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return {}

    # 统一返回 JSON 响应：设 Content-Type 并写 body
    def _send_json(self, code: int, obj: Dict[str, Any]) -> None:
        body = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    # 校验请求是否携带合法 token；不合法则回写 401 并返回 None
    def _require_token(self) -> Optional[str]:
        token = _get_token(self.headers)
        if token != VALID_TOKEN:
            self._send_json(401, {"reason": "unauthorized: invalid or missing token"})
            return None
        return token

    # 从 /booking/<id> 路径提取整数 id；非法时返回 None
    def _extract_id(self) -> Optional[int]:
        prefix = "/booking/"
        if not self.path.startswith(prefix):
            return None
        raw = self.path[len(prefix):].split("/")[0].split("?")[0]
        try:
            return int(raw)
        except ValueError:
            return None

    # POST
    def do_POST(self) -> None:  # noqa: N802
        path = self.path.rstrip("/")
        if path == "/auth":
            self._post_auth()
        elif path == "/booking":
            self._post_booking()
        else:
            self._send_json(404, {"reason": "not found"})

    def _post_auth(self) -> None:
        body = self._read_body()
        if body.get("username") == "admin" and body.get("password") == "password123":
            self._send_json(200, {"token": VALID_TOKEN})
        else:
            self._send_json(401, {"reason": "invalid credentials"})

    def _post_booking(self) -> None:
        if self._require_token() is None:
            return
        body = self._read_body()
        booking_id = NEXT_ID[0]
        NEXT_ID[0] += 1
        BOOKINGS[booking_id] = body
        # 原样回显 body，便于 GET 校验字段一致性
        self._send_json(200, {"bookingid": booking_id, **body})

    # GET
    def do_GET(self) -> None:  # noqa: N802
        if self.path.startswith("/booking/"):
            self._get_booking()
        else:
            self._send_json(404, {"reason": "not found"})

    def _get_booking(self) -> None:
        if self._require_token() is None:
            return
        booking_id = self._extract_id()
        if booking_id is None or booking_id not in BOOKINGS:
            self._send_json(404, {"reason": "booking not found"})
            return
        self._send_json(200, BOOKINGS[booking_id])

    # PUT
    def do_PUT(self) -> None:  # noqa: N802
        if self.path.startswith("/booking/"):
            self._put_booking()
        else:
            self._send_json(404, {"reason": "not found"})

    def _put_booking(self) -> None:
        if self._require_token() is None:
            return
        booking_id = self._extract_id()
        if booking_id is None or booking_id not in BOOKINGS:
            self._send_json(404, {"reason": "booking not found"})
            return
        BOOKINGS[booking_id] = self._read_body()
        self._send_json(200, BOOKINGS[booking_id])

    # DELETE
    def do_DELETE(self) -> None:  # noqa: N802
        if self.path.startswith("/booking/"):
            self._delete_booking()
        else:
            self._send_json(404, {"reason": "not found"})

    def _delete_booking(self) -> None:
        if self._require_token() is None:
            return
        booking_id = self._extract_id()
        if booking_id is None or booking_id not in BOOKINGS:
            self._send_json(404, {"reason": "booking not found"})
            return
        del BOOKINGS[booking_id]
        self._send_json(200, {"reason": "deleted"})


def main() -> None:
    # 启动 mock 服务（默认 127.0.0.1:5000，线程池处理并发请求）
    host = "127.0.0.1"
    port = 5000
    server = ThreadingHTTPServer((host, port), MockHandler)
    print(f"Mock server running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()


if __name__ == "__main__":
    main()
