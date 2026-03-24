"""
测试用例 - 智能股票添加逻辑改进

问题：依赖本地映射表和API搜索，导致频繁失败
改进方案：
1. 用户输入代码 → 直接用代码获取数据（不依赖映射）
2. 用户输入名称 → 依次尝试：本地映射 → EastMoney搜索 → Lixinger
3. 最少需要知道代码或名称之一
"""
import pytest
import sys
import os

src_path = os.path.join(os.path.dirname(__file__), '..', 'src')
sys.path.insert(0, os.path.abspath(src_path))


class TestSmartStockAdd:
    """测试智能股票添加逻辑"""

    def test_add_by_code_works_without_mapping(self):
        """
        测试只输入代码也能添加成功（核心改进）
        即使代码不在本地映射表中，只要能获取价格就添加
        """
        from collector import EastMoneyCollector

        collector = EastMoneyCollector()

        # 洛阳钼业代码：603993
        # 测试只输入代码能否获取数据
        quote = collector.get_stock_quote("603993")

        assert quote.get("current_price", 0) > 0, "应该能获取洛阳钼业的价格"
        assert quote.get("name") or quote.get("current_price"), "应该有价格或名称"

    def test_add_luoyang_molybdenum(self):
        """
        测试添加洛阳钼业
        代码：603993
        """
        from collector import EastMoneyCollector
        from stock_names import get_stock_code, get_stock_name

        # 测试1：本地映射
        code = get_stock_code("洛阳钼业")
        name = get_stock_name("603993")

        print(f"本地映射 - 代码: {code}, 名称: {name}")

        # 测试2：直接用代码获取
        collector = EastMoneyCollector()
        quote = collector.get_stock_quote("603993")

        print(f"API获取 - 价格: {quote.get('current_price')}, 名称: {quote.get('name')}")

        # 核心断言：只要能获取价格就应该能添加
        assert quote.get("current_price", 0) > 0, "应该能获取价格"

    def test_any_code_can_be_added(self):
        """
        测试任意有效股票代码都可以添加
        不依赖本地映射表
        """
        from collector import EastMoneyCollector, LixingerCollector

        ec = EastMoneyCollector()
        lc = LixingerCollector()

        # 测试多个可能不在映射表中的股票
        test_codes = [
            "603993",  # 洛阳钼业
            "600362",  # 江西铜业
            "000831",  # 稀土资源
        ]

        for code in test_codes:
            # 尝试EastMoney
            quote = ec.get_stock_quote(code)
            if quote.get("current_price", 0) > 0:
                print(f"{code}: EastMoney获取成功 - {quote.get('current_price')}")
                continue

            # 尝试Lixinger作为备用
            quote = lc.get_stock_quote(code)
            if quote.get("current_price", 0) > 0:
                print(f"{code}: Lixinger获取成功 - {quote.get('current_price')}")
                continue

            # 如果都失败
            assert False, f"{code} 无法通过任何API获取价格"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])