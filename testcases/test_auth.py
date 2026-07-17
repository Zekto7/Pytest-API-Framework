"""登录接口测试用例：数据驱动 + token 提取 + Allure 报告。

要点：
- 用 @pytest.mark.parametrize 读取 data/auth.yaml 中多组账号，零代码改数据即可扩用例；
- 登录、断言各包一个 allure.step；
- 断言失败时，在 except 中 allure.attach 请求/响应体后 raise，便于报告里看现场；
- 错误账号（expect_fail: true）标记为 xfail，既验证"失败用例 + attach"，
  又保证整条用例链在 CI 中仍判定为"预期失败"而不红。
"""
import allure
import pytest

from api.auth_api import auth_login
from api.request_client import RequestClient
from common.yaml_util import YamlUtil


# 从 YAML 读取全部登录用例（顶层 list，每项一个 dict）
CASES = YamlUtil.load_yaml_cases("data/auth.yaml")
# 对标记 expect_fail 的用例包上 xfail，验证失败用例 + attach 且不影响整条链路
PARAMS = [
    pytest.param(
        case,
        marks=pytest.mark.xfail(reason="验证失败用例 + allure.attach", strict=False),
    )
    if case.get("expect_fail")
    else case
    for case in CASES
]


@pytest.mark.parametrize("case", PARAMS)
@pytest.mark.smoke
def test_auth_login(case: dict) -> None:
    """数据驱动登录：每组账号独立验证登录与 token 提取。"""
    from config.config_manager import ConfigManager

    env = case.get("env", "restful-booker")
    client = RequestClient(ConfigManager(env).get_base_url())

    username = case["username"]
    password = case["password"]

    with allure.step("发送登录请求 POST /auth"):
        resp = auth_login(client, username, password)

    with allure.step("断言登录成功并提取 token"):
        try:
            assert resp.status_code == 200, f"期望状态码 200，实际 {resp.status_code}"
            body = resp.json()
            assert "token" in body, f"响应未包含 token: {body}"
            allure.attach(
                str(body.get("token")),
                name="提取到的 token",
                attachment_type=allure.attachment_type.TEXT,
            )
        except AssertionError as exc:
            # 失败时把现场附到报告，方便排查
            allure.attach(
                f"username={username}, password={password}",
                name="请求数据",
                attachment_type=allure.attachment_type.TEXT,
            )
            allure.attach(
                resp.text,
                name="响应体",
                attachment_type=allure.attachment_type.TEXT,
            )
            raise exc
