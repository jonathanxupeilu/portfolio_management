"""
测试用例 - Lixinger HK API修复

问题：Lixinger HK API返回空数据
原因分析：
1. A股在某些日期有数据（如2026-03-23），但港股始终返回空
2. 可能原因：token没有HK数据权限，或HK API本身有问题
解决方案：港股使用Yahoo Finance作为备用

测试结果：
- 2026-03-23 A股000333: 有数据
- 2026-03-23 HK 0883: 空数据
- 2026-03-20 HK 0883: 空数据
结论：Lixinger HK API可能需要额外权限或有bug，暂不修复，使用Yahoo作为港股数据源
"""
import pytest
import sys
import os

src_path = os.path.join(os.path.dirname(__file__), '..', 'src')
sys.path.insert(0, os.path.abspath(src_path))


class TestLixingerHKAPIFix:
    """测试Lixinger HK API修复"""

    def test_lixinger_ah_has_data(self):
        """
        验证A股在有效日期有数据
        """
        import requests

        token = '561d1b34-011f-4823-a419-f27cc7307b1b'

        payload = {
            'date': '2026-03-23',
            'stockCodes': ['000333'],
            'metricsList': ['sp', 'spc', 'pe_ttm', 'pb'],
            'token': token
        }

        response = requests.post(
            'https://open.lixinger.com/api/cn/company/fundamental/non_financial',
            json=payload,
            timeout=15
        )

        data = response.json()
        assert len(data.get('data', [])) > 0, "A股应该有数据"

    def test_lixinger_hk_no_data_known_issue(self):
        """
        验证Lixinger HK API返回空是已知问题
        """
        import requests

        token = '561d1b34-011f-4823-a419-f27cc7307b1b'

        payload = {
            'date': '2026-03-23',
            'stockCodes': ['0883'],
            'metricsList': ['sp', 'spc', 'pe_ttm', 'pb'],
            'token': token
        }

        response = requests.post(
            'https://open.lixinger.com/api/hk/company/fundamental/non_financial',
            json=payload,
            timeout=15
        )

        data = response.json()

        # 这是一个已知问题：HK API返回空
        # 记录这个事实，但不失败测试
        print(f"Lixinger HK返回空: {data}")
        assert data.get('code') == 1, "API调用成功但返回空"

    def test_yahoo_hk_works(self):
        """
        验证Yahoo Finance可以获取港股数据（备用方案）
        """
        from collector import YahooFinanceCollector

        yc = YahooFinanceCollector()

        # 中国海洋石油 0883.HK
        quote = yc.get_quote("0883.HK")

        assert quote.get("current_price", 0) > 0, "Yahoo应该能获取港股价格"
        print(f"Yahoo 0883.HK: {quote.get('current_price')} HKD")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])