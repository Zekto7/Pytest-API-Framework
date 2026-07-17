"""随机造数工具：为测试生成随机字符串 / 数字 / booking 测试数据。

用途：当不想手写死测试数据时，用随机数据也能覆盖接口字段校验。
"""
import random
import string
from typing import Any, Dict


class RandomUtil:
    """随机数据生成工具（全部为静态方法）。"""

    @staticmethod
    def random_string(length: int = 8) -> str:
        """生成指定长度的随机字母数字串。

        Args:
            length (int): 字符串长度，默认 8。
        """
        chars = string.ascii_letters + string.digits
        return "".join(random.choices(chars, k=length))

    @staticmethod
    def random_int(min_v: int = 1, max_v: int = 9999) -> int:
        """生成 [min_v, max_v] 闭区间内的随机整数。

        Args:
            min_v (int): 下界，默认 1。
            max_v (int): 上界，默认 9999。
        """
        return random.randint(min_v, max_v)

    @staticmethod
    def random_booking_data() -> Dict[str, Any]:
        """生成一组随机 booking 测试数据。

        返回结构与 restful-booker 创建 booking 的 body 完全一致，
        可直接作为 create_booking 的 data 入参。

        Returns:
            dict: 含 firstname/lastname/totalprice/depositpaid/bookingdates/additionalneeds
        """
        firstnames = ["Jim", "Kou", "Alice", "Bob", "Coco"]
        lastnames = ["Brown", "Dou", "Smith", "Lee", "Wang"]
        return {
            "firstname": random.choice(firstnames),
            "lastname": random.choice(lastnames),
            "totalprice": RandomUtil.random_int(100, 9999),
            "depositpaid": random.choice([True, False]),
            "bookingdates": {
                "checkin": "2025-01-01",
                "checkout": "2025-01-05",
            },
            "additionalneeds": random.choice(["Breakfast", "Lunch", "Dinner", "None"]),
        }
