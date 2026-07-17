"""日志工具：提供全局唯一 logger，按天切割 + 控制台输出。

设计要点：
- 使用 TimedRotatingFileHandler 按天滚动，当天的日志写在 logs/test.log，
  跨天后自动切割为 logs/test_YYYYMMDD.log（保留最近 30 天）；
- 同时输出到控制台，方便本地调试；
- 模块级单例 logger，全项目统一 `from common.log_util import logger`，
  禁止各模块自己 logging.getLogger 新建 logger，避免重复写、难排查。
"""
import logging
import os
from logging.handlers import TimedRotatingFileHandler


class LogUtil:
    """日志工具类。

    Args:
        name (str): logger 名称，默认 "api_test"。
        log_dir (str): 日志目录，默认 "logs"（相对项目根目录）。
    """

    def __init__(self, name: str = "api_test", log_dir: str = "logs") -> None:
        self.name: str = name
        self.log_dir: str = log_dir
        # 项目根目录（Pytest-API-Framework）
        self.root_dir: str = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.logger: logging.Logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)
        # 防止同一 name 的 logger 重复添加 handler（多模块 import 同一单例时）
        if not self.logger.handlers:
            self._init_handlers()

    def get_logger(self) -> logging.Logger:
        """返回配置好的 logger 实例。"""
        return self.logger

    def _init_handlers(self) -> None:
        """初始化文件（按天切割）+ 控制台两个 handler。"""
        fmt = logging.Formatter(
            "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"
        )

        # 1) 文件 handler：当天写 test.log，跨天切割为 test_YYYYMMDD.log
        log_path = os.path.join(self.root_dir, self.log_dir)
        os.makedirs(log_path, exist_ok=True)
        file_handler = TimedRotatingFileHandler(
            filename=os.path.join(log_path, "test.log"),
            when="midnight",  # 每天零点切割
            interval=1,
            backupCount=30,  # 保留最近 30 天
            encoding="utf-8",
        )
        file_handler.suffix = "%Y%m%d"  # 切割后的日期后缀
        # 自定义命名：test.log.20250717 -> test_20250717.log
        file_handler.namer = lambda name: name.replace(".log.", "_") + ".log"
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(fmt)
        self.logger.addHandler(file_handler)

        # 2) 控制台 handler：方便本地实时查看
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(fmt)
        self.logger.addHandler(console_handler)


# 模块级单例：任何地方 from common.log_util import logger 拿到的是同一个 logger
logger: logging.Logger = LogUtil().get_logger()
