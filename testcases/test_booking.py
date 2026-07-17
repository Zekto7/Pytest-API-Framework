"""booking 增删改查全链路用例：数据驱动 + Token fixture 串联 + Allure。

要点：
- 依赖 conftest 的 auth_token（session 级）拿到登录 token，无需每个用例重复登录；
- 用 @pytest.mark.parametrize 读取 data/booking.yaml 多组字段，分别走
  create -> get -> update -> delete 全链路；
- 每个关键步骤包一个 allure.step；断言失败在 except 中 allure.attach 现场后 raise；
- 同组内步骤有强顺序依赖（先建后改再删），保持串行，符合 xdist 不冲突要求。
"""
import allure
import pytest

from api.booking_api import (
    create_booking,
    delete_booking,
    get_booking,
    update_booking,
)
from common.yaml_util import YamlUtil


# 从 YAML 读取全部 booking 数据（顶层 list，每项一个完整 booking body）
CASES = YamlUtil.load_yaml_cases("data/booking.yaml")


@pytest.mark.parametrize("case", CASES)
@pytest.mark.booking
def test_booking_crud(case: dict, auth_token, req_client) -> None:
    """booking 增删改查全链路：创建 → 查询 → 修改 → 删除。"""
    token = auth_token.get_token()
    client = req_client

    # ---------- 1) 创建 booking ----------
    with allure.step("创建 booking POST /booking"):
        create_resp = create_booking(client, token, case)
        try:
            assert create_resp.status_code == 200, f"创建失败: {create_resp.text}"
            booking_id = create_resp.json()["bookingid"]
            allure.attach(
                str(booking_id),
                name="新建 bookingid",
                attachment_type=allure.attachment_type.TEXT,
            )
        except AssertionError as exc:
            allure.attach(str(case), name="请求体", attachment_type=allure.attachment_type.TEXT)
            allure.attach(create_resp.text, name="响应体", attachment_type=allure.attachment_type.TEXT)
            raise exc

    # ---------- 2) 查询 booking ----------
    with allure.step(f"查询 booking GET /booking/{booking_id}"):
        get_resp = get_booking(client, token, booking_id)
        try:
            assert get_resp.status_code == 200, f"查询失败: {get_resp.text}"
        except AssertionError as exc:
            allure.attach(get_resp.text, name="响应体", attachment_type=allure.attachment_type.TEXT)
            raise exc

    # ---------- 3) 修改 booking ----------
    with allure.step(f"修改 booking PUT /booking/{booking_id}"):
        update_resp = update_booking(client, token, booking_id, case)
        try:
            assert update_resp.status_code == 200, f"修改失败: {update_resp.text}"
        except AssertionError as exc:
            allure.attach(update_resp.text, name="响应体", attachment_type=allure.attachment_type.TEXT)
            raise exc

    # ---------- 4) 删除 booking ----------
    with allure.step(f"删除 booking DELETE /booking/{booking_id}"):
        del_resp = delete_booking(client, token, booking_id)
        try:
            # 靶场删除成功返回 201 或 200 均可
            assert del_resp.status_code in (200, 201), f"删除失败: {del_resp.text}"
        except AssertionError as exc:
            allure.attach(del_resp.text, name="响应体", attachment_type=allure.attachment_type.TEXT)
            raise exc
