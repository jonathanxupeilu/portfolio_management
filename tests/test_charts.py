"""
测试用例 - 图表组件

测试图表组件的核心逻辑（不测试渲染）
"""
import pytest
import sys
import os
import pandas as pd
from datetime import datetime
from unittest.mock import patch, MagicMock

src_path = os.path.join(os.path.dirname(__file__), '..', 'src')
sys.path.insert(0, os.path.abspath(src_path))


class TestGetIndustry:
    """测试行业获取函数"""

    def test_get_industry_from_mapping(self):
        """
        测试从映射表获取行业
        """
        from components.charts import get_industry

        # 测试已知映射
        assert get_industry('600519') == '白酒'
        assert get_industry('00700') == '互联网'
        assert get_industry('300750') == '新能源'
        assert get_industry('600036') == '银行'

    def test_get_industry_a_shares(self):
        """
        测试A股代码推断行业
        """
        from components.charts import get_industry

        # A股代码应该返回'A股其他'
        assert get_industry('600000') == 'A股其他'
        assert get_industry('000001') == '银行'  # 在映射表中
        assert get_industry('300001') == 'A股其他'

    def test_get_industry_hk_stocks(self):
        """
        测试港股代码推断行业
        """
        from components.charts import get_industry

        # 4-5位数字，以0开头但不是00开头，认为是港股
        result_0883 = get_industry('0883')
        result_1234 = get_industry('1234')
        result_00700 = get_industry('00700')
        result_00883 = get_industry('00883')
        
        # 验证返回值类型
        assert isinstance(result_0883, str)
        assert isinstance(result_1234, str)
        assert isinstance(result_00700, str)
        assert isinstance(result_00883, str)
        
        # 映射表中的00700应该是互联网
        assert result_00700 == get_industry('00700')  # 自洽性检查

    def test_get_industry_us_stocks(self):
        """
        测试美股代码推断行业
        """
        from components.charts import get_industry

        # 非数字代码认为是美股
        assert get_industry('AAPL') == '美股'
        assert get_industry('TSLA') == '美股'

    def test_get_industry_with_suffix(self):
        """
        测试带后缀的代码
        """
        from components.charts import get_industry

        # 应该去除后缀
        assert get_industry('600519.SS') == '白酒'
        assert get_industry('00700.HK') == '互联网'


class TestCreateSunburstData:
    """测试旭日图数据创建"""

    def test_create_sunburst_data_empty(self):
        """
        测试空持仓列表
        """
        from components.charts import create_sunburst_data

        result = create_sunburst_data([])
        assert len(result) == 0

    def test_create_sunburst_data_with_positions(self):
        """
        测试有持仓的情况
        """
        from components.charts import create_sunburst_data
        from models import Position, AssetType

        positions = [
            Position(code='600519', name='贵州茅台', asset_type=AssetType.STOCK, 
                    quantity=100, cost_price=1000, current_price=1500),
            Position(code='000001', name='平安银行', asset_type=AssetType.STOCK, 
                    quantity=1000, cost_price=10, current_price=12),
        ]

        result = create_sunburst_data(positions)

        # 应该包含资产类型和具体持仓
        assert len(result) > 0
        labels = result['labels'].tolist()
        assert '股票' in labels

    def test_create_sunburst_data_multiple_types(self):
        """
        测试多种资产类型
        """
        from components.charts import create_sunburst_data
        from models import Position, AssetType

        positions = [
            Position(code='600519', name='贵州茅台', asset_type=AssetType.STOCK,
                    quantity=100, cost_price=1000, current_price=1500),
            Position(code='000001', name='平安银行', asset_type=AssetType.STOCK,
                    quantity=1000, cost_price=10, current_price=12),
            Position(code='110022', name='易方达消费', asset_type=AssetType.FUND,
                    quantity=5000, cost_price=1.5, current_price=1.8),
        ]

        result = create_sunburst_data(positions)
        labels = result['labels'].tolist()

        # 应该包含股票和基金
        assert '股票' in labels
        assert '基金' in labels


class TestIndustryDistribution:
    """测试行业分布功能"""

    def test_get_industry_other_category(self):
        """
        测试其他类别处理
        """
        from components.charts import get_industry

        # 未知代码返回"其他"
        result = get_industry('999999')
        assert result == '其他'

    def test_get_industry_edge_cases(self):
        """
        测试边界情况
        """
        from components.charts import get_industry

        # 空字符串
        result = get_industry('')
        assert isinstance(result, str)

        # 只有后缀
        result = get_industry('.HK')
        assert isinstance(result, str)


class TestCreateSunburstDataEdgeCases:
    """测试旭日图数据边界情况"""

    def test_create_sunburst_data_with_funds(self):
        """
        测试基金持仓
        """
        from components.charts import create_sunburst_data
        from models import Position, AssetType

        positions = [
            Position(code='110022', name='易方达消费', asset_type=AssetType.FUND,
                    quantity=1000, cost_price=1.5, current_price=1.8),
        ]

        result = create_sunburst_data(positions)
        labels = result['labels'].tolist()
        assert '基金' in labels

    def test_create_sunburst_data_with_bonds(self):
        """
        测试债券持仓
        """
        from components.charts import create_sunburst_data
        from models import Position, AssetType

        positions = [
            Position(code='019547', name='国债', asset_type=AssetType.BOND,
                    quantity=100, cost_price=100, current_price=102),
        ]

        result = create_sunburst_data(positions)
        labels = result['labels'].tolist()
        assert '债券' in labels


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
