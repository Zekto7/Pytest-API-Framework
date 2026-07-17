"""booking 增删改查接口封装。

所有函数统一返回 requests.Response；token 统一作为入参，由 RequestClient 自动拼 Cookie。
"""
from typing import TYPE_CHECKING, Any, Dict

import requests

from common.log_util import logger

if TYPE_CHECKING:  # 仅类型检查，避免运行时循环导入
    from api.request_client import RequestClient


def create_booking(client: "RequestClient", token: str, data: Dict[str, Any]) -> requests.Response:
    """POST /booking 创建 booking。

    Args:
        client (RequestClient): 请求客户端。
        token (str): 登录 token（用于 Cookie 鉴权）。
        data (dict): booking 字段（firstname/lastname/totalprice/...）。

    Returns:
        requests.Response: 成功时 json() 含 bookingid。
    """
    logger.info("创建 booking: firstname=%s", data.get("firstname"))
    return client.post("/booking", token=token, json=data)


def get_booking(client: "RequestClient", token: str, booking_id: int) -> requests.Response:
    """GET /booking/{id} 查询 booking。

    Args:
        client (RequestClient): 请求客户端。
        token (str): 登录 token。
        booking_id (int): booking 主键 id。
    """
    logger.info("查询 booking id=%s", booking_id)
    return client.get(f"/booking/{booking_id}", token=token)


def update_booking(
    client: "RequestClient", token: str, booking_id: int, data: Dict[str, Any]
) -> requests.Response:
    """PUT /booking/{id} 修改 booking（需 token）。

    Args:
        client (RequestClient): 请求客户端。
        token (str): 登录 token。
        booking_id (int): booking 主键 id。
        data (dict): 修改后的 booking 字段。
    """
    logger.info("修改 booking id=%s", booking_id)
    return client.put(f"/booking/{booking_id}", token=token, json=data)


def delete_booking(client: "RequestClient", token: str, booking_id: int) -> requests.Response:
    """DELETE /booking/{id} 删除 booking（需 token）。

    Args:
        client (RequestClient): 请求客户端。
        token (str): 登录 token。
        booking_id (int): booking 主键 id。
    """
    logger.info("删除 booking id=%s", booking_id)
    return client.delete(f"/booking/{booking_id}", token=token)
