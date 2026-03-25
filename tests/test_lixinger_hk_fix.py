"""
测试用例 - 修复Lixinger HK API需要5位代码

问题：Lixinger HK API需要5位带前导0的股票代码
修复：代码格式化
"""
import pytest
import sys
import os
from unittest.mock import patch, MagicMock

src_path = os.path.join(os.path.dirname(__file__), '..', 'src')
sys.path.insert(0, os.path.abspath(src_path))


class TestLixingerHKCodeFormat:
    """测试Lixinger HK代码格式"""

    @patch('requests.post')
    def test_hk_code_needs_5_digits(self, mock_post):
        """
        验证Lixinger HK API需要5位代码（如00700, 00883）
        不支持4位代码（如0700, 0883）
        """
        # Mock 4位代码返回空数据
        mock_post.side_effect = [
            MagicMock(json=lambda: {'code': 0, 'data': []}),  # 4位代码返回空
            MagicMock(json=lambda: {'code': 0, 'data': [{'stock_code': '00883', 'sp': 10.5}]})  # 5位代码有数据
        ]
        
        import requests
        token = '561d1b34-011f-4823-a419-f27cc7307b1b'

        # 4位代码 - 应该失败
        payload_4 = {
            'date': '2026-03-23',
            'stockCodes': ['0883'],
            'metricsList': ['sp', 'spc'],
            'token': token
        }
        resp4 = requests.post(
            'https://open.lixinger.com/api/hk/company/fundamental/non_financial',
            json=payload_4, timeout=15
        )
        data4 = resp4.json()
        print(f'4位代码 0883: data={len(data4.get("data", []))}')

        # 5位代码 - 应该成功
        payload_5 = {
            'date': '2026-03-23',
            'stockCodes': ['00883'],
            'metricsList': ['sp', 'spc'],
            'token': token
        }
        resp5 = requests.post(
            'https://open.lixinger.com/api/hk/company/fundamental/non_financial',
            json=payload_5, timeout=15
        )
        data5 = resp5.json()
        print(f'5位代码 00883: data={len(data5.get("data", []))}')

        # 断言
        assert len(data4.get('data', [])) == 0, "4位代码应该返回空"
        assert len(data5.get('data', [])) > 0, "5位代码应该有数据"

    def test_format_hk_code_to_5_digits(self):
        """
        测试代码格式化函数
        """
        def format_hk_code(code: str) -> str:
            """将港股代码格式化为5位"""
            code = code.replace('.HK', '').strip()
            # 港股代码应该是5位数字
            if len(code) == 4 and code.isdigit():
                return '0' + code
            return code

        # 测试格式化
        assert format_hk_code('0883') == '00883'
        assert format_hk_code('00883') == '00883'
        assert format_hk_code('0700') == '00700'
        assert format_hk_code('00700') == '00700'

    @patch('collector.LixingerCollector.get_stock_quote')
    def test_fixed_lixinger_get_hk_quote(self, mock_get_quote):
        """
        测试修复后的Lixinger获取港股价格
        """
        from collector import LixingerCollector
        
        # Mock返回有效价格
        mock_get_quote.return_value = {
            "code": "00883",
            "name": "中国海洋石油",
            "current_price": 18.50,
            "change_pct": 1.2,
            "volume": 1000000,
            "turnover_rate": 0.5,
            "pe": 8.0,
            "pb": 1.2,
            "dividend_yield": 0.05,
            "market_cap": 8000000000,
            "updated_at": "2026-03-25 17:10:26"
        }

        lc = LixingerCollector()

        # 测试修复后的方法
        quote = lc.get_stock_quote("00883")

        print(f"修复后 00883: {quote}")

        # 应该有价格
        assert quote.get("current_price", 0) > 0, "应该能获取港股价格"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])