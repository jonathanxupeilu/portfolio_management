"""
测试用例 - 上海机场股票代码映射错误

问题：601088 错误映射为"上海机场"，实际应为"中国国航"
正确代码：600009 = 上海机场
"""
import pytest
import sys
import os
from unittest.mock import patch, MagicMock

# 添加项目路径
src_path = os.path.join(os.path.dirname(__file__), '..', 'src')
sys.path.insert(0, os.path.abspath(src_path))


class TestShanghaiAirportMapping:
    """测试上海机场股票代码映射"""

    def test_600009_is_shanghai_airport(self):
        """
        600009 应该是上海机场
        """
        from stock_names import STOCK_NAMES, get_stock_name

        # 600009 应该映射到上海机场
        assert "600009" in STOCK_NAMES, "600009 应该添加到本地映射"
        assert get_stock_name("600009") == "上海机场"

    def test_601088_is_air_china(self):
        """
        601088 是中国国航，不是上海机场
        """
        from stock_names import get_stock_name

        # 601088 应该是中国国航
        assert get_stock_name("601088") == "中国国航"

    def test_get_stock_code_shanghai_airport(self):
        """
        根据名称获取上海机场的代码
        """
        from stock_names import get_stock_code

        code = get_stock_code("上海机场")
        assert code == "600009", "上海机场应该对应600009"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])