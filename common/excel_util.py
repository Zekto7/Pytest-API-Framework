"""Excel 工具：基于 openpyxl 读取 .xlsx 作为数据驱动数据源（占位）。

说明：本项目主数据驱动用 YAML；此处封装 Excel 读取能力，便于以后从 Excel 批量取数。
首行作为字段名（key），其余每行作为一个 dict 返回，格式与 load_yaml_cases 对齐。
"""
from typing import Any, Dict, List, Optional

from common.log_util import logger


class ExcelUtil:
    """Excel 读取工具（静态方法）。"""

    @staticmethod
    def read_excel(path: str, sheet_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """读取 Excel，首行作为 key，返回 list[dict]。

        Args:
            path (str): .xlsx 文件路径。
            sheet_name (str, optional): 工作表名，默认取第一个（active）。

        Returns:
            list[dict]: 每行一个 dict，无数据时返回空列表。
        """
        from openpyxl import load_workbook

        wb = load_workbook(path, read_only=True, data_only=True)
        ws = wb[sheet_name] if sheet_name else wb.active
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            return []
        headers = [str(h) for h in rows[0]]
        result: List[Dict[str, Any]] = []
        for row in rows[1:]:
            if all(cell is None for cell in row):
                continue  # 跳过空行
            result.append(dict(zip(headers, row)))
        logger.info("读取 Excel %s 共 %d 条", path, len(result))
        return result
