"""数据库工具：基于 pymysql 封装常用数据库操作。

说明：Restful-booker 靶场没有公开数据库，因此本类封装的是"真实可连库"的能力，
test_db_mock.py 在无 DB 时通过 unittest.mock 模拟 query 返回桩数据，
示例"操作后读库校验"的测试思路，保证无 DB 环境也能跑通。
"""
from typing import Any, Dict, List, Optional, Tuple

import pymysql

from common.log_util import logger


class DbUtil:
    """数据库操作封装。"""

    def __init__(self, config: Dict[str, Any]) -> None:
        """初始化。

        Args:
            config (dict): 含 host/port/user/password/db 的连接配置。
        """
        self.host: str = config.get("host", "127.0.0.1")
        self.port: int = int(config.get("port", 3306))
        self.user: str = config.get("user", "root")
        self.password: str = config.get("password", "")
        self.db: str = config.get("db", "")
        self.connection: Optional[pymysql.connections.Connection] = None

    def connect(self) -> None:
        """建立数据库连接（懒连接：首次 query/execute 时也会自动调用）。"""
        self.connection = pymysql.connect(
            host=self.host,
            port=self.port,
            user=self.user,
            password=self.password,
            db=self.db,
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor,
        )
        logger.info("数据库连接成功: %s:%s/%s", self.host, self.port, self.db)

    def query(self, sql: str, params: Optional[Tuple] = None) -> List[Dict[str, Any]]:
        """执行查询，返回结果列表（每行一个 dict）。

        Args:
            sql (str): 查询 SQL，占位符用 %s。
            params (tuple, optional): SQL 参数。
        """
        if self.connection is None:
            self.connect()
        with self.connection.cursor() as cursor:  # type: ignore[union-attr]
            cursor.execute(sql, params)
            result = cursor.fetchall()
        logger.info("执行查询: %s | 返回 %d 行", sql, len(result))
        return result

    def execute(self, sql: str, params: Optional[Tuple] = None) -> int:
        """执行写操作（INSERT/UPDATE/DELETE），返回影响行数并提交事务。

        Args:
            sql (str): 写操作 SQL。
            params (tuple, optional): SQL 参数。
        """
        if self.connection is None:
            self.connect()
        with self.connection.cursor() as cursor:  # type: ignore[union-attr]
            affected = cursor.execute(sql, params)
        self.connection.commit()
        logger.info("执行写操作: %s | 影响 %d 行", sql, affected)
        return affected

    def close(self) -> None:
        """关闭连接（建议在 fixture 的 teardown 或 with 语句中调用）。"""
        if self.connection is not None:
            self.connection.close()
            self.connection = None
            logger.info("数据库连接已关闭")
