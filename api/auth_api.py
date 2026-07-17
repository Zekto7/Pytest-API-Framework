"""登录接口封装。

所有 api 层函数一律返回 requests.Response，用例只负责断言。
"""
from typing import TYPE_CHECKING, Dict

import requests

from common.log_util import logger

if TYPE_CHECKING:  # 仅类型检查，避免运行时循环导入
    from api.request_client import RequestClient


def auth_login(client: "RequestClient", username: str, password: str) -> requests.Response:
    """POST /auth 登录，返回 requests.Response。

    Args:
        client (RequestClient): 请求客户端实例。
        username (str): 登录用户名。
        password (str): 登录密码。

    Returns:
        requests.Response: 响应对象，成功时 json() 含 {"token": "xxx"}。
    """
    body: Dict[str, str] = {"username": username, "password": password}
    logger.info("登录请求: username=%s", username)
    resp = client.post("/auth", json=body)
    return resp
