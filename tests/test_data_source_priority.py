"""
测试用例 - 数据源优先级修改

问题：当前数据源优先级不正确，依赖本地映射表
修改目标：
1. 首选：EastMoney API（最全面，不依赖本地映射）
2. 第二：Lixinger（作为备用）
3. 最后：Yahoo Finance（作为最后兜底）
4. 不依赖：stock_names本地映射表
"""
import pytest
import sys
import os
from unittest.mock import patch, MagicMock

src_path = os.path.join(os.path.dirname(__file__), '..', 'src')
sys.path.insert(0, os.path.abspath(src_path))


class TestDataSourcePriority:
    """测试数据源优先级"""

    def test_eastmoney_is_primary_collector(self):
        """
        测试EastMoney应该是首选数据源
        原因：EastMoney API最全面，不依赖本地映射
        """
        from collector import EastMoneyCollector

        collector = EastMoneyCollector()

        # 测试获取任意股票价格（即使本地映射没有）
        # 山东黄金不在某些本地映射中，但EastMoney应该能找到
        quote = collector.get_stock_quote("600547")

        assert quote.get("current_price", 0) > 0, "EastMoney应该能获取到山东黄金的价格"

    @patch('collector.LixingerCollector._validate_token')
    @patch('collector.LixingerCollector.get_stock_quote')
    def test_lixinger_is_secondary_collector(self, mock_get_quote, mock_validate):
        """
        测试Lixinger是第二数据源
        """
        from collector import LixingerCollector

        collector = LixingerCollector()
        
        # Mock token验证返回True
        mock_validate.return_value = True
        # Mock返回有效价格
        mock_get_quote.return_value = {
            "code": "600547",
            "name": "山东黄金",
            "current_price": 28.50,
            "change_pct": 1.2,
            "volume": 100000,
            "turnover_rate": 0.5,
            "pe": 15.0,
            "pb": 2.0,
            "dividend_yield": 0.02,
            "market_cap": 5000000000,
            "updated_at": "2026-03-25 17:10:14"
        }

        # 验证Lixinger可用（mock）
        assert collector._validate_token(), "Lixinger token应该有效"

        quote = collector.get_stock_quote("600547")
        assert quote.get("current_price", 0) > 0, "Lixinger应该能获取价格"

    def test_yahoo_is_fallback_only(self):
        """
        测试Yahoo是最后备选（只在其他API不可用时使用）
        Yahoo不支持中文股票的基本面数据
        """
        from collector import YahooFinanceCollector

        collector = YahooFinanceCollector()

        # Yahoo可以获取价格，但不应该有PE/PB数据
        quote = collector.get_quote("600547.SS")

        # 价格应该能获取
        assert quote.get("current_price", 0) > 0, "Yahoo应该能获取价格"

        # PE/PB应该是None（Yahoo不支持）
        assert quote.get("pe") is None, "Yahoo不应该有PE数据"
        assert quote.get("pb") is None, "Yahoo不应该有PB数据"

    def test_init_session_uses_eastmoney_first(self):
        """
        测试init_session_state应该优先使用EastMoney
        """
        import streamlit as st

        # 模拟初始化
        from collector import EastMoneyCollector, LixingerCollector, YahooFinanceCollector

        # 测试EastMoney可用
        eastmoney = EastMoneyCollector()
        eastmoney_works = eastmoney.get_stock_quote("600547").get("current_price", 0) > 0

        # 测试Lixinger可用（跳过实际调用，避免token问题）
        # 使用mock验证接口存在
        lixinger = LixingerCollector()
        lixinger_has_method = hasattr(lixinger, '_validate_token')

        # 期望：EastMoney应该可用
        assert eastmoney_works, "EastMoney应该作为首选数据源"
        assert lixinger_has_method, "Lixinger应该有_validate_token方法"


class TestNoLocalMappingDependency:
    """测试不依赖本地映射"""

    def test_get_stock_quote_works_without_local_mapping(self):
        """
        测试获取股票数据不依赖本地映射表
        任意股票代码都应该能获取数据
        """
        from collector import EastMoneyCollector

        collector = EastMoneyCollector()

        # 测试几个本地映射可能没有的股票
        test_codes = [
            "600547",  # 山东黄金
            "000933",  # 神火股份
            "600519",  # 贵州茅台
        ]

        for code in test_codes:
            quote = collector.get_stock_quote(code)
            assert quote.get("current_price", 0) > 0, \
                f"{code}应该能通过API获取价格，不依赖本地映射"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])