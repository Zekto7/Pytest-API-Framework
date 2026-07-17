"""Token 上下文：在 session 级保存登录获取的 token，供后续接口复用。

Token 全局提取。由 conftest.py 的 auth_token fixture 持有：
登录成功后调用 set_token 写入，后续 booking 等接口从上下文取值拼到请求头，
用例无需关心 token 从哪来、怎么传。
"""
from datetime import datetime, timedelta
from typing import Optional


class TokenContext:
    """Token 上下文：保存并校验 token 有效性。"""

    def __init__(self) -> None:
        self.token: Optional[str] = None
        self.expires_at: Optional[datetime] = None

    def set_token(self, token: str, ttl: int = 3600) -> None:
        """设置 token 并指定有效期（秒）。

        Args:
            token (str): 登录接口返回的 token 字符串。
            ttl (int): 有效期秒数，默认 3600（1 小时）。
        """
        self.token = token
        self.expires_at = datetime.now() + timedelta(seconds=ttl)

    def get_token(self) -> str:
        """返回当前 token（未设置时返回空串，避免用例侧报 None 错误）。"""
        return self.token or ""

    def is_valid(self) -> bool:
        """判断 token 是否非空且未过期。

        Returns:
            bool: 有效为 True，否则 False。
        """
        if not self.token:
            return False
        if self.expires_at is None:
            return False
        return datetime.now() < self.expires_at
