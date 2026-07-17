"""数据库校验示例用例。

Restful-booker 靶场没有公开数据库，因此这里用 unittest.mock 模拟 DbUtil.query
返回桩数据，示例"接口操作后读库校验"的测试思路：
真实项目中只需把 mock 换成真实 DbUtil(config) 连库即可，断言逻辑完全一致。
"""
import unittest.mock

import pytest

from common.db_util import DbUtil


def test_db_query_via_mock() -> None:
    """用 mock 模拟 DbUtil.query，验证"读库校验"的断言逻辑可用。"""
    cfg = {"host": "127.0.0.1", "port": 3306, "user": "root", "password": "x", "db": "test"}
    db = DbUtil(cfg)

    # 桩数据：模拟"刚创建的 booking 已落库"
    fake_rows = [{"bookingid": 1, "firstname": "Jim", "lastname": "Brown"}]

    # 用 mock 替换 query 方法，避免真实联网/连库
    with unittest.mock.patch.object(DbUtil, "query", return_value=fake_rows) as mock_query:
        result = db.query("SELECT * FROM booking WHERE bookingid = %s", (1,))

    # 断言：mock 被调用、返回数据正确——这就是"操作后读库校验"的核心逻辑
    assert mock_query.called
    assert isinstance(result, list)
    assert result[0]["firstname"] == "Jim"
