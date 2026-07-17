"""HTTP 请求客户端：封装 requests，自动拼 token 到 Cookie 头。

关键约定：
- restful-booker 的写操作把 token 当作名为 token 的 cookie 传递，
  因此当 token 非空时统一自动添加 `Cookie: token=<token>`，对上层用例透明；
- api 层所有函数统一返回 requests.Response，用例只断言 status_code / json()；
- 若靶场改版鉴权形态，只需改本文件一处即可。
"""
from typing import Any, Dict, Optional

import requests

from common.log_util import logger


class RequestClient:
    """封装 requests 的 HTTP 客户端。"""

    def __init__(self, base_url: str, timeout: int = 10) -> None:
        """初始化。

        Args:
            base_url (str): 环境基础地址，例如 https://restful-booker.herokuapp.com
            timeout (int): 请求超时秒数，默认 10。
        """
        self.base_url: str = base_url.rstrip("/")
        self.timeout: int = timeout

    def request(
        self,
        method: str,
        path: str,
        token: Optional[str] = None,
        json: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        data: Any = None,
    ) -> requests.Response:
        """发送一次 HTTP 请求，token 非空时自动拼 Cookie 头。

        Args:
            method (str): HTTP 方法，如 GET/POST/PUT/DELETE。
            path (str): 接口路径，如 /booking、/auth。
            token (str, optional): 登录 token，非空时加入 Cookie: token=<token>。
            json (dict, optional): JSON 请求体。
            params (dict, optional): URL 查询参数。
            data: 原始请求体（与 json 二选一）。

        Returns:
            requests.Response: 原始响应对象。
        """
        url = f"{self.base_url}/{path.lstrip('/')}"
        headers: Dict[str, str] = {"Accept": "application/json"}
        if token:
            headers["Cookie"] = f"token={token}"

        logger.info(
            "请求 >> %s %s | 带token=%s | body=%s",
            method.upper(),
            url,
            bool(token),
            json,
        )
        resp = requests.request(
            method=method,
            url=url,
            headers=headers,
            json=json,
            params=params,
            data=data,
            timeout=self.timeout,
        )
        logger.info("响应 << %s %s -> 状态码 %s", method.upper(), url, resp.status_code)
        return resp

    def get(self, path: str, token: Optional[str] = None, **kw: Any) -> requests.Response:
        """GET 请求。"""
        return self.request("GET", path, token=token, **kw)

    def post(self, path: str, token: Optional[str] = None, **kw: Any) -> requests.Response:
        """POST 请求。"""
        return self.request("POST", path, token=token, **kw)

    def put(self, path: str, token: Optional[str] = None, **kw: Any) -> requests.Response:
        """PUT 请求。"""
        return self.request("PUT", path, token=token, **kw)

    def delete(self, path: str, token: Optional[str] = None, **kw: Any) -> requests.Response:
        """DELETE 请求。"""
        return self.request("DELETE", path, token=token, **kw)
