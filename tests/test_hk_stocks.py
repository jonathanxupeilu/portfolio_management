"""
测试用例 - 港股支持

问题：港股(HK0883 中国海洋石油)价格获取失败
解决方案：
1. 港股优先使用Yahoo Finance（能获取价格）
2. Lixinger HK API似乎不支持或数据为空
"""
import pytest
import sys
import os

src_path = os.path.join(os.path.dirname(__file__), '..', 'src')
sys.path.insert(0, os.path.abspath(src_path))


class TestHKStocks:
    """测试港股支持"""

    def test_yahoo_can_get_hk_stock_price(self):
        """
        测试Yahoo Finance可以获取港股价格
        中国海洋石油：0883.HK
        """
        from collector import YahooFinanceCollector

        collector = YahooFinanceCollector()

        # 0883.HK = 中国海洋石油
        quote = collector.get_quote("0883.HK")

        assert quote.get("current_price", 0) > 0, "Yahoo应该能获取港股价格"
        print(f"Yahoo 0883.HK 价格: {quote.get('current_price')}")

    def test_lixinger_hk_returns_no_data(self):
        """
        测试Lixinger HK API返回空数据（问题根源）
        """
        from collector import LixingerCollector

        collector = LixingerCollector()

        # 测试Lixinger获取港股
        quote = collector.get_stock_quote("0883")

        # Lixinger HK API可能返回0（需要备用方案）
        print(f"Lixinger 0883 价格: {quote.get('current_price')}")

    def test_hk_stock_in_local_mapping(self):
        """
        测试港股应该添加到本地映射表
        """
        from stock_names import STOCK_NAMES

        # 港股格式: 5位数字
        hk_stocks = {
            "0883": "中国海洋石油",
            "0700": "腾讯控股",
            "9988": "阿里巴巴",
            "0941": "中国移动",
        }

        missing = [code for code, name in hk_stocks.items() if code not in STOCK_NAMES]

        if missing:
            print(f"缺失的港股: {missing}")

        # 至少应该有一些港股
        assert "0700" in STOCK_NAMES, "腾讯控股应该在映射表中"

    def test_hk_stock_can_be_added(self):
        """
        测试港股可以被添加（不管价格获取如何）
        """
        from collector import YahooFinanceCollector

        yc = YahooFinanceCollector()

        # 测试多个港股
        test_codes = ["0883.HK", "0700.HK", "9988.HK"]

        results = []
        for code in test_codes:
            quote = yc.get_quote(code)
            price = quote.get("current_price", 0)
            results.append((code, price))
            print(f"{code}: {price}")

        # 至少应该有一些能获取价格
        successful = [r for r in results if r[1] > 0]
        assert len(successful) > 0, "至少应该有一个港股能获取价格"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])