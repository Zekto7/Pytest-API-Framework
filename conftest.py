"""全局 conftest：串联日志 / 配置 / Token 上下文（枢纽层）。

职责：
1. 注册 pytest --env 选项（默认 mock），支持多环境切换；
2. session 级 fixture 初始化 logger 与 ConfigManager；
3. auth_token（scope=session）fixture：登录一次 → 提取 token 存入 TokenContext → return；
   后续 booking 用例从 TokenContext 取 token，xdist 下每个 worker 独立互不冲突。

说明：pytest-xdist 下每个 worker 有独立 session，auth_token 各自登录一次，安全隔离。
"""
import os
import sys

import pytest

# 把项目根加入 sys.path，确保 api / common / config 可被 import
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from api.auth_api import auth_login  # noqa: E402
from api.request_client import RequestClient  # noqa: E402
from common.log_util import logger  # noqa: E402
from common.token_context import TokenContext  # noqa: E402
from config.config_manager import ConfigManager  # noqa: E402


def pytest_addoption(parser: pytest.Parser) -> None:
    """注册命令行参数 --env，用于切换环境。"""
    parser.addoption(
        "--env",
        action="store",
        default="mock",
        help="指定运行环境，对应 config.yaml 中 environments 的 key（默认 mock：本地零依赖服务，100% 稳定）",
    )


@pytest.fixture(scope="session")
def env(request: pytest.FixtureRequest) -> str:
    """返回当前运行环境名。"""
    return str(request.config.getoption("--env"))


@pytest.fixture(scope="session")
def config(env: str) -> ConfigManager:
    """session 级配置管理器，按环境加载配置。"""
    logger.info("conftest: 初始化 ConfigManager，环境=%s", env)
    return ConfigManager(env)


@pytest.fixture(scope="session")
def req_client(config: ConfigManager) -> RequestClient:
    """session 级 HTTP 客户端，基于当前环境 base_url 构造。"""
    logger.info("conftest: 初始化 RequestClient，base_url=%s", config.get_base_url())
    return RequestClient(config.get_base_url())


@pytest.fixture(scope="session")
def auth_token(req_client: RequestClient, env: str) -> TokenContext:
    """session 级登录 fixture：登录一次并提取 token 存入 TokenContext。

    返回 TokenContext 供用例取 token；pytest-xdist 下每个 worker 独立执行。
    """
    import allure

    ctx = TokenContext()
    # 默认登录账号与 config.yaml / data/auth.yaml 的正确组保持一致
    username = "admin"
    password = "password123"
    with allure.step("session 级登录获取 token POST /auth"):
        resp = auth_login(req_client, username, password)
        assert resp.status_code == 200, f"登录失败: {resp.text}"
        token = resp.json().get("token")
        assert token, f"未获取到 token: {resp.text}"
        ctx.set_token(token)
        logger.info("登录成功，token 已写入 TokenContext（环境=%s）", env)
    return ctx
