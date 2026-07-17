"""YAML 工具：集中读取测试数据与配置文件（数据驱动的核心）。

约定：
- load_yaml(path): 读取并返回 dict，一般用于配置类文件；
- load_yaml_cases(path): 读取数据驱动用例，约定 YAML 顶层为 list，
  每项是一个用例 dict；直接返回该 list 供 @pytest.mark.parametrize 使用。
"""
import os
from typing import Any, Dict, List

import yaml


class YamlUtil:
    """YAML 读写工具（全部为静态方法，无需实例化）。"""

    @staticmethod
    def load_yaml(path: str) -> Dict[str, Any]:
        """读取 YAML 文件，返回 dict。

        Args:
            path (str): YAML 文件路径（绝对路径，或相对项目根的路径）。
        """
        abs_path = YamlUtil._resolve_path(path)
        with open(abs_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    @staticmethod
    def load_yaml_cases(path: str) -> List[Dict[str, Any]]:
        """读取数据驱动用例，顶层应为 list，直接返回该 list。

        供 `@pytest.mark.parametrize("case", YamlUtil.load_yaml_cases(...))` 使用，
        用例入参 `case` 即 list 中的一项 dict。

        Args:
            path (str): YAML 用例文件路径（相对项目根或绝对路径）。

        Raises:
            TypeError: 当文件顶层不是 list 时抛出，提醒数据格式写错。
        """
        abs_path = YamlUtil._resolve_path(path)
        with open(abs_path, "r", encoding="utf-8") as f:
            data: Any = yaml.safe_load(f)
        if data is None:
            return []
        if not isinstance(data, list):
            raise TypeError(f"数据驱动文件 {path} 顶层应为 list，实际类型为 {type(data)}")
        return data

    @staticmethod
    def _resolve_path(path: str) -> str:
        """解析路径：绝对路径直接用；相对路径以项目根为基准拼接。"""
        if os.path.isabs(path):
            return path
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        return os.path.join(root, path)
