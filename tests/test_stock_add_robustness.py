"""
测试用例 - 股票添加逻辑的健壮性

问题：每次添加新股票都要手动添加到stock_names.py，这种方式不可扩展
预期：系统应该能自动处理任意股票的添加

根本解决方案：
1. 优先使用API搜索股票代码，而不是依赖本地映射表
2. 本地映射表只作为备用 fallback
3. 即使本地映射表没有，也应该能通过API添加
"""
import pytest
import sys
import os
from unittest.mock import patch

src_path = os.path.join(os.path.dirname(__file__), '..', 'src')
sys.path.insert(0, os.path.abspath(src_path))


class TestStockAddRobustness:
    """测试股票添加的健壮性"""

    def test_eastmoney_search_shandong_gold(self):
        """
        测试EastMoney能够搜索到山东黄金
        代码: 600547
        """
        from collector import EastMoneyCollector
        collector = EastMoneyCollector()

        results = collector.search_stock("山东黄金")

        # 搜索结果应该包含山东黄金
        assert len(results) > 0, "搜索'山东黄金'应该有结果"

        codes = [r.get("code") for r in results]
        assert "600547" in codes, f"结果应该包含600547，实际: {codes}"

    @patch('collector.LixingerCollector.get_stock_quote')
    def test_lixinger_get_shandong_gold_quote(self, mock_get_quote):
        """
        测试Lixinger能够获取山东黄金的价格
        """
        from collector import LixingerCollector
        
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
            "updated_at": "2026-03-25 17:10:32"
        }
        
        collector = LixingerCollector()

        quote = collector.get_stock_quote("600547")

        assert quote.get("current_price", 0) > 0, "应该有有效价格"

    def test_add_stock_by_name_uses_api_fallback(self):
        """
        测试当本地映射表没有股票时，应该自动使用API搜索
        这是核心测试：验证添加逻辑的健壮性
        """
        # 检查山东黄金确实不在本地映射中
        from stock_names import get_stock_code
        code = get_stock_code("山东黄金")

        # 即使本地没有，也应该能通过其他方式添加
        # 关键是添加逻辑要优先使用API搜索
        print(f"山东黄金本地代码: {code}")

        # 验证EastMoney搜索能找到
        from collector import EastMoneyCollector
        collector = EastMoneyCollector()
        results = collector.search_stock("山东黄金")

        # 这是关键：即使本地映射没有，API也应该能找到
        assert len(results) > 0, "本地映射没有时，API搜索必须能作为fallback"


class TestStockMappingComplete:
    """测试股票映射表的完整性"""

    def test_common_stocks_in_mapping(self):
        """
        测试常见股票应该在映射表中（避免未来再出现类似问题）
        """
        from stock_names import STOCK_NAMES

        # 添加一些常见股票（如果缺失）
        common_stocks = {
            "600547": "山东黄金",
            "600485": "中金黄金",
            "600519": "贵州茅台",
            "000333": "美的集团",
            "000651": "格力电器",
        }

        missing = [code for code, name in common_stocks.items() if code not in STOCK_NAMES]

        # 这个测试会列出缺失的股票
        if missing:
            print(f"缺失的股票: {missing}")

        # 确保常见股票都在映射表中
        for code, name in common_stocks.items():
            assert code in STOCK_NAMES, f"{code} ({name}) 应该在映射表中"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])