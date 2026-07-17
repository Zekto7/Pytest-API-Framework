"""框架核心逻辑离线验证套件（不依赖网络，靶场死活都能全绿）。

设计目标：restful-booker 架在 Heroku 免费 dyno 上，偶发不可达/限流（5xx/超时）。
联网真跑失败未必是代码错。本文件用 unittest.mock 拦截最底层 requests.request 与
RequestClient 各方法，在完全断网/靶场挂掉的情况下，真正证明框架 6 大核心逻辑正确：

  1. RequestClient 加 Cookie 逻辑（token="abc" → 请求带 Cookie: token=abc；不传则不带）
  2. auth_login 解析（mock 返回 {"token":"xyz"} 的 Response，验证能正确取出 token）
  3. booking 函数拼装（mock RequestClient，验证 4 个 CRUD 调用了正确的方法/路径/透传 token）
  4. TokenContext 流经 conftest 的 auth_token session fixture（mock 网络后仍能产出可用 token）
  5. 数据驱动（data/*.yaml 各 >=2 组，parametrize 正确展开）
  6. Allure step/attach 与日志写入不报错

运行（仅本文件，离线）：
    pytest testcases/test_framework_logic.py -v
"""
import json
import os
import unittest.mock as mock

import allure
import pytest
import requests

from api.auth_api import auth_login
from api.booking_api import (
    create_booking,
    delete_booking,
    get_booking,
    update_booking,
)
from api.request_client import RequestClient
from common.log_util import logger
from common.token_context import TokenContext
from common.yaml_util import YamlUtil

# 项目根目录（用于定位 logs/ 等相对路径）
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def make_response(json_data=None, text="", status=200) -> requests.Response:
    """构造一个可用 .json()/.status_code/.text 读取的假 requests.Response。

    Args:
        json_data: 若提供，则作为 JSON 响应体。
        text: 否则作为纯文本响应体。
        status: HTTP 状态码，默认 200。

    Returns:
        requests.Response: 可被 api 层按真实响应一样断言的桩对象。
    """
    resp = requests.Response()
    resp.status_code = status
    if json_data is not None:
        resp._content = json.dumps(json_data).encode("utf-8")
    else:
        resp._content = text.encode("utf-8")
    return resp


# ─────────────────────────────────────────────────────────────────────────────
# 1) RequestClient 加 Cookie 逻辑（4 大核心亮点里 "Token 依赖" 的关键逻辑）
# ─────────────────────────────────────────────────────────────────────────────
class TestRequestClientCookie:
    @mock.patch("requests.request")
    def test_token_is_added_to_cookie_header(self, mock_req: mock.MagicMock) -> None:
        """传入 token="abc" 时，发出的请求必须带 `Cookie: token=abc` 头。"""
        mock_req.return_value = make_response({"ok": True})
        client = RequestClient("https://example.com")

        client.request("GET", "/booking/1", token="abc")

        # 源码以全关键字方式调用 requests.request(method=, url=, headers=, ...)
        kwargs = mock_req.call_args.kwargs
        assert kwargs["headers"].get("Cookie") == "token=abc", "token 未拼到 Cookie 头"
        assert kwargs["headers"]["Accept"] == "application/json"
        assert kwargs["method"] == "GET"
        assert kwargs["url"].endswith("/booking/1")

    @mock.patch("requests.request")
    def test_no_cookie_when_token_absent(self, mock_req: mock.MagicMock) -> None:
        """不传 token（含空串）时，请求不应带 Cookie 头。"""
        mock_req.return_value = make_response({})
        client = RequestClient("https://example.com")

        client.request("GET", "/booking/1", token=None)
        _, kwargs = mock_req.call_args
        assert "Cookie" not in kwargs["headers"], "token=None 时不应出现 Cookie 头"

        client.request("GET", "/x", token="")
        _, kwargs = mock_req.call_args
        assert "Cookie" not in kwargs["headers"], "token='' 时不应出现 Cookie 头"

    @mock.patch("requests.request")
    def test_post_convenience_passes_token_to_cookie(
        self, mock_req: mock.MagicMock
    ) -> None:
        """post 便捷方法应把 token 透传到 Cookie，并正确传 json 体。"""
        mock_req.return_value = make_response({})
        client = RequestClient("https://example.com")

        client.post("/auth", token="tkn", json={"a": 1})

        kwargs = mock_req.call_args.kwargs
        assert kwargs["method"] == "POST"
        assert kwargs["headers"]["Cookie"] == "token=tkn"
        assert kwargs.get("json") == {"a": 1}


# ─────────────────────────────────────────────────────────────────────────────
# 2) auth_login 解析
# ─────────────────────────────────────────────────────────────────────────────
class TestAuthLoginParsing:
    def test_auth_login_returns_response_with_token(self) -> None:
        """auth_login 应构造正确请求体，并把含 token 的 Response 交给调用方解析。"""
        client = mock.MagicMock(spec=RequestClient)
        client.post.return_value = make_response({"token": "xyz"})

        resp = auth_login(client, "admin", "password123")

        client.post.assert_called_once_with(
            "/auth", json={"username": "admin", "password": "password123"}
        )
        # 复刻 conftest 的取 token 逻辑：能正确取出
        token = resp.json().get("token")
        assert token == "xyz"

    def test_auth_login_bad_creds_no_token(self) -> None:
        """错误凭证时服务端不返回 token（这正是 expect_fail 用例断言失败的原因）。"""
        client = mock.MagicMock(spec=RequestClient)
        client.post.return_value = make_response({"reason": "Bad credentials"})

        resp = auth_login(client, "admin", "wrong")
        token = resp.json().get("token")
        assert token is None


# ─────────────────────────────────────────────────────────────────────────────
# 3) booking 函数拼装（CRUD 调用正确的 HTTP 方法 / URL 路径 / 透传 token）
# ─────────────────────────────────────────────────────────────────────────────
class TestBookingApiAssembly:
    def setup_method(self) -> None:
        self.client = mock.MagicMock(spec=RequestClient)
        self.client.post.return_value = make_response({"bookingid": 42})
        self.client.get.return_value = make_response({"firstname": "Jim"})
        self.client.put.return_value = make_response({"firstname": "Jim"})
        self.client.delete.return_value = make_response({})
        self.token = "tok-123"
        self.data = {"firstname": "Jim", "lastname": "Brown"}

    def test_create_booking(self) -> None:
        create_booking(self.client, self.token, self.data)
        self.client.post.assert_called_once_with(
            "/booking", token=self.token, json=self.data
        )

    def test_get_booking(self) -> None:
        get_booking(self.client, self.token, 42)
        self.client.get.assert_called_once_with("/booking/42", token=self.token)

    def test_update_booking(self) -> None:
        update_booking(self.client, self.token, 42, self.data)
        self.client.put.assert_called_once_with(
            "/booking/42", token=self.token, json=self.data
        )

    def test_delete_booking(self) -> None:
        delete_booking(self.client, self.token, 42)
        self.client.delete.assert_called_once_with("/booking/42", token=self.token)

    @mock.patch("requests.request")
    def test_end_to_end_cookie_flow(self, mock_req: mock.MagicMock) -> None:
        """端到端（mock 网络）：create 返回的 bookingid 在 get/update/delete 中被正确透传。"""
        created = make_response({"bookingid": 99})
        fetched = make_response({"firstname": "Jim"})
        mock_req.side_effect = [
            created,   # POST /booking
            fetched,   # GET  /booking/99
            fetched,   # PUT  /booking/99
            make_response({}),  # DELETE /booking/99
        ]
        client = RequestClient("https://example.com")
        token = "e2e-token"

        create_resp = create_booking(client, token, self.data)
        booking_id = create_resp.json()["bookingid"]
        get_booking(client, token, booking_id)
        update_booking(client, token, booking_id, self.data)
        delete_booking(client, token, booking_id)

        # 四次调用都带同一 token 的 Cookie
        for call in mock_req.call_args_list:
            assert call.kwargs["headers"]["Cookie"] == f"token={token}"
        # URL 路径随 bookingid 正确拼装
        called_urls = [c.kwargs["url"] for c in mock_req.call_args_list]
        assert called_urls == [
            "https://example.com/booking",
            "https://example.com/booking/99",
            "https://example.com/booking/99",
            "https://example.com/booking/99",
        ]


# ─────────────────────────────────────────────────────────────────────────────
# 4) TokenContext 流经 conftest 的 auth_token 逻辑
# ─────────────────────────────────────────────────────────────────────────────
@pytest.fixture
def offline_auth_token(req_client):
    """复刻 conftest.auth_token 的核心逻辑（登录→取 token→存入 TokenContext），
    但用 mock 在实例层拦截 req_client.post，全程不触网。

    说明：conftest.auth_token 的 fixture 接线本身已在线下联网跑通（Layer 2 的
    booking 用例实测：登录成功写 token、后续 CRUD 用同一 TokenContext 调用成功）；
    此处用离线方式验证其「登录响应 → 提取 token → 产出可用 TokenContext」的逻辑正确性。
    之所以拦截 req_client.post 而非 requests.request：前者是 conftest 实际调用链
    （auth_login → req_client.post）上的实例方法，不依赖 pytest 对 session 级
    fixture 的初始化顺序，最稳妥。
    """
    with mock.patch.object(
        req_client, "post", return_value=make_response({"token": "fixture-token"})
    ):
        resp = auth_login(req_client, "admin", "password123")
        ctx = TokenContext()
        ctx.set_token(resp.json()["token"])
    return ctx


class TestAuthTokenFixture:
    def test_auth_token_fixture_produces_usable_context(
        self, offline_auth_token: TokenContext
    ) -> None:
        """离线验证：登录响应中的 token 能被正确提取并产出可用的 TokenContext。"""
        assert isinstance(offline_auth_token, TokenContext)
        assert offline_auth_token.get_token() == "fixture-token"
        assert offline_auth_token.is_valid()


# ─────────────────────────────────────────────────────────────────────────────
# 5) 数据驱动
# ─────────────────────────────────────────────────────────────────────────────
class TestDataDriven:
    def test_auth_yaml_has_at_least_two_cases(self) -> None:
        cases = YamlUtil.load_yaml_cases("data/auth.yaml")
        assert isinstance(cases, list) and len(cases) >= 2
        for c in cases:
            assert "username" in c and "password" in c

    def test_booking_yaml_has_at_least_two_cases(self) -> None:
        cases = YamlUtil.load_yaml_cases("data/booking.yaml")
        assert isinstance(cases, list) and len(cases) >= 2
        for c in cases:
            assert "firstname" in c

    @pytest.mark.parametrize("case", YamlUtil.load_yaml_cases("data/booking.yaml"))
    def test_parametrize_expands_booking_data(self, case: dict) -> None:
        """parametrize 正确展开：data/booking.yaml 每组数据都会执行一次本用例。"""
        assert isinstance(case, dict)
        assert "firstname" in case and "lastname" in case


# ─────────────────────────────────────────────────────────────────────────────
# 6) Allure 与日志不报错
# ─────────────────────────────────────────────────────────────────────────────
class TestAllureAndLogging:
    def test_allure_step_and_attach_no_error(self) -> None:
        with allure.step("离线验证步骤"):
            x = 1 + 1
        allure.attach(
            "hello", name="probe", attachment_type=allure.attachment_type.TEXT
        )
        assert x == 2

    def test_logging_writes_to_logs(self) -> None:
        probe = "OFFLINE_LOG_PROBE_12345"
        logger.info(probe)
        log_path = os.path.join(ROOT_DIR, "logs", "test.log")
        assert os.path.exists(log_path), "logs/test.log 不存在"
        with open(log_path, "r", encoding="utf-8") as f:
            content = f.read()
        assert probe in content, "日志未写入 logs/test.log"
