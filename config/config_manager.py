"""配置管理器：根据环境名读取对应的 base_url 与数据库配置。

设计要点：
- 不把环境地址写死在代码里，统一从 config/config.yaml 加载；
- 支持通过 pytest --env=<环境名> 切换环境（注册见 conftest.py）；
- 所有模块统一通过本类拿配置，方便多环境复用与维护。
"""
import os
from typing import Any, Dict

import yaml

from common.log_util import logger


class ConfigManager:
    """配置管理器。

    Args:
        env (str): 环境名称，需与 config.yaml 中 environments 下的 key 一致。
                   默认 "restful-booker"（对应 Restful-booker 靶场）。
    """

    def __init__(self, env: str = "restful-booker") -> None:
        self.env: str = env
        # config.yaml 位于项目根/config/config.yaml
        self.config_path: str = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "config",
            "config.yaml",
        )
        self.config_data: Dict[str, Any] = self._load_config()
        logger.info("ConfigManager 已加载 | 当前环境=%s | 配置文件=%s", env, self.config_path)

    def _load_config(self) -> Dict[str, Any]:
        """读取 config.yaml 全量内容并缓存。"""
        with open(self.config_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    def get_base_url(self) -> str:
        """返回当前环境的 base_url。

        Returns:
            str: 例如 https://restful-booker.herokuapp.com
        """
        env_cfg: Dict[str, Any] = self.config_data.get("environments", {}).get(self.env, {})
        return env_cfg.get("base_url", "")

    def get_db_config(self) -> Dict[str, Any]:
        """返回当前环境的数据库连接配置 dict。

        Returns:
            dict: 含 host/port/user/password/db
        """
        env_cfg: Dict[str, Any] = self.config_data.get("environments", {}).get(self.env, {})
        return env_cfg.get("db", {})

    def get_env(self) -> str:
        """返回当前环境名。"""
        return self.env
