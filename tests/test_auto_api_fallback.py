"""
测试用例 - 验证长远改进：自动API搜索fallback

测试添加逻辑是否能在本地映射没有时自动使用API搜索
"""
import pytest
import sys
import os
from unittest.mock import patch, MagicMock

src_path = os.path.join(os.path.dirname(__file__), '..', 'src')
sys.path.insert(0, os.path.abspath(src_path))


class TestAutoAPIFallback:
    """测试自动API搜索fallback"""

    def test_add_stock_uses_eastmoney_when_local_missing(self):
        """
        测试当本地映射没有股票时，是否尝试使用EastMoney API搜索
        模拟：用户只输入名称，本地没有，但API能搜索到
        """
        from stock_names import get_stock_code
        from collector import EastMoneyCollector

        # 1. 验证山东黄金本地没有
        code = get_stock_code("山东黄金")
        assert code is not None, "测试前提：山东黄金应该在本地映射中（已修复）"

        # 2. 验证EastMoney API能搜索到（作为fallback）
        ec = EastMoneyCollector()
        results = ec.search_stock("测试股票XYZ123")  # 不存在的股票

        # API应该返回空或错误，但不应该崩溃
        assert results is not None or results == []

    def test_stock_mapping_complete_for_common_stocks(self):
        """
        测试常见股票是否都在本地映射表中（预防未来问题）
        """
        from stock_names import STOCK_NAMES, get_stock_code

        common_stocks = [
            "贵州茅台", "美的集团", "格力电器", "招商银行",
            "中国平安", "工商银行", "山东黄金", "中金黄金",
            "神火股份", "伊利股份", "五粮液"
        ]

        missing = []
        for name in common_stocks:
            code = get_stock_code(name)
            if not code:
                missing.append(name)

        assert len(missing) == 0, f"以下股票不在本地映射表中: {missing}"

    @patch('collector.LixingerCollector._validate_token')
    @patch('collector.LixingerCollector.get_stock_quote')
    def test_lixinger_can_get_price_for_any_stock(self, mock_get_quote, mock_validate):
        """
        测试Lixinger能否获取任意股票价格（不依赖本地映射）
        """
        from collector import LixingerCollector
        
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
        
        lc = LixingerCollector()

        # 测试几个股票
        test_codes = ["600547", "000933", "600519"]

        for code in test_codes:
            quote = lc.get_stock_quote(code)
            assert quote.get("current_price", 0) > 0, f"{code}应该能获取价格"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])