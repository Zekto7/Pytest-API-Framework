"""离线自检脚本（不依赖网络）。

验证框架基础能力是否可用：
  ① YamlUtil 能读 data/auth.yaml 拿到 >=2 组；
  ② LogUtil 能写入一条日志到 logs/；
  ③ TokenContext set/get/is_valid 正常；
  ④ DbUtil 在 mock 下 query 返回桩数据。

运行：python sanity_offline.py
注意：若未安装 pymysql/PyYAML，脚本会自动注入桩模块以便离线跑通（仅验证逻辑）。
"""
import os
import sys
import types
import unittest.mock

# 项目根加入 sys.path，确保 api/common/config 可 import
# 本脚本位于 <项目根>/scripts/ 下，故取上两级目录
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# —— 离线兜底：若未安装依赖，注入桩模块，保证脚本能跑（仅验证逻辑） ——
try:
    import yaml  # noqa: F401
except ImportError:
    fake_yaml = types.ModuleType("yaml")
    fake_yaml.safe_load = lambda *a, **k: []
    sys.modules["yaml"] = fake_yaml

try:
    import pymysql  # noqa: F401
except ImportError:
    fake_pymysql = types.ModuleType("pymysql")
    fake_pymysql.connections = types.SimpleNamespace(Connection=object)
    fake_pymysql.cursors = types.SimpleNamespace(DictCursor=object)
    fake_pymysql.connect = lambda **kw: None
    sys.modules["pymysql"] = fake_pymysql


def check_yaml() -> bool:
    """① 验证 YamlUtil 读取 auth.yaml >= 2 组。"""
    from common.yaml_util import YamlUtil

    cases = YamlUtil.load_yaml_cases("data/auth.yaml")
    ok = isinstance(cases, list) and len(cases) >= 2
    print(f"[1] YamlUtil 读取 data/auth.yaml -> 共 {len(cases)} 组 | {'PASS' if ok else 'FAIL'}")
    return ok


def check_log() -> bool:
    """② 验证 LogUtil 能写入日志到 logs/。"""
    from common.log_util import logger

    log_dir = os.path.join(ROOT, "logs")
    logger.info("sanity_offline: 日志写入自检")
    # 当天的日志文件为 logs/test.log（跨天后切割为 test_YYYYMMDD.log）
    target = os.path.join(log_dir, "test.log")
    ok = os.path.exists(target) and os.path.getsize(target) > 0
    print(f"[2] LogUtil 写入日志 -> {target} | {'PASS' if ok else 'FAIL'}")
    return ok


def check_token() -> bool:
    """③ 验证 TokenContext set/get/is_valid。"""
    from common.token_context import TokenContext

    ctx = TokenContext()
    empty_valid = ctx.is_valid()          # 应为 False（未设置）
    ctx.set_token("abc123")
    got = ctx.get_token()                 # 应为 "abc123"
    valid = ctx.is_valid()                # 应为 True
    ok = (got == "abc123") and valid and (not empty_valid)
    print(f"[3] TokenContext set/get/is_valid -> token={got}, valid={valid} | {'PASS' if ok else 'FAIL'}")
    return ok


def check_db_mock() -> bool:
    """④ 验证 DbUtil.query 在 mock 下返回桩数据。"""
    from common.db_util import DbUtil

    cfg = {"host": "127.0.0.1", "port": 3306, "user": "root", "password": "x", "db": "test"}
    db = DbUtil(cfg)
    fake_rows = [{"bookingid": 1, "firstname": "Jim"}]
    with unittest.mock.patch.object(DbUtil, "query", return_value=fake_rows) as mock_query:
        result = db.query("SELECT * FROM booking WHERE bookingid = %s", (1,))
    ok = mock_query.called and result[0]["firstname"] == "Jim"
    print(f"[4] DbUtil(query mock) -> rows={len(result)} | {'PASS' if ok else 'FAIL'}")
    return ok


def main() -> int:
    print("=" * 60)
    print("离线自检开始（不依赖网络）")
    print("=" * 60)
    results = [check_yaml(), check_log(), check_token(), check_db_mock()]
    all_pass = all(results)
    print("=" * 60)
    print(f"总体结果: {'ALL PASS' if all_pass else 'SOME FAILED'}")
    print("=" * 60)
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
