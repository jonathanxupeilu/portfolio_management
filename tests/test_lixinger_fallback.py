"""
测试用例 - Lixinger API 数据回退问题

问题：2026-03-23 当天API返回空数据，导致无法获取股票价格
预期：应该自动回退到上一个交易日（2026-03-20）
"""
import pytest
import sys
import os
from unittest.mock import patch, MagicMock
from datetime import datetime

# 添加项目路径
src_path = os.path.join(os.path.dirname(__file__), '..', 'src')
sys.path.insert(0, os.path.abspath(src_path))

from collector import LixingerCollector


class TestLixingerFallbackToPreviousTradingDay:
    """测试 Lixinger 回退到上一个交易日"""

    def test_get_stock_quote_when_today_data_empty(self):
        """
        问题：当天的数据为空（如收盘后未生成数据）
        预期：应该回退到上一个交易日获取数据
        """
        collector = LixingerCollector(token="test_token")

        # 先验证token返回True，避免在测试中去调用API验证token
        collector._valid_token = True

        # Mock _fetch_stock_data 来模拟回退行为
        with patch.object(collector, '_fetch_stock_data') as mock_fetch:
            # 第一次返回空，第二次有数据
            mock_fetch.side_effect = [
                [],  # 第一次返回空
                [{"stockCode": "000651", "sp": 35.50, "spc": 1.2}]  # 第二次有数据
            ]

            result = collector.get_stock_quote("000651")

            # 应该返回上一个交易日的价格
            assert result["current_price"] == 35.50, \
                "当天数据为空时应回退到上一个交易日的价格"

    def test_get_stock_quote_multiple_retries_until_data_found(self):
        """
        测试多次回退直到找到有数据的日期
        可能连续几天都是节假日
        """
        collector = LixingerCollector(token="test_token")
        collector._valid_token = True  # 跳过token验证

        with patch.object(collector, '_fetch_stock_data') as mock_fetch:
            # 前两次返回空，第3次有数据
            mock_fetch.side_effect = [
                [],
                [],
                [{"stockCode": "000651", "sp": 36.00, "spc": 1.5}]
            ]

            result = collector.get_stock_quote("000651")

            # 应该回退3次后找到数据
            assert mock_fetch.call_count == 3
            assert result["current_price"] == 36.00

    def test_get_stock_quote_all_dates_empty(self):
        """
        测试所有日期都无数据时的处理
        应该返回默认值而非抛出异常
        """
        collector = LixingerCollector(token="test_token")

        def mock_post(*args, **kwargs):
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "success": True,
                "data": []
            }
            return mock_response

        with patch('requests.Session.post', side_effect=mock_post):
            # 应该返回默认空值而不崩溃
            result = collector.get_stock_quote("000651")

            assert result["current_price"] == 0.0
            assert result["code"] == "000651"

    def test_get_stock_quote_with_valid_data(self):
        """
        测试有数据时正常工作
        """
        collector = LixingerCollector(token="test_token")
        collector._valid_token = True  # 跳过token验证

        with patch.object(collector, '_fetch_stock_data') as mock_fetch:
            mock_fetch.return_value = [{
                "stockCode": "000651",
                "sp": 38.50,
                "spc": 2.1,
                "pe_ttm": 18.5,
                "pb": 3.2,
                "dyr": 0.021,
                "mc": 2800000000000,
                "tv": 85000000,
                "to_r": 0.015
            }]

            result = collector.get_stock_quote("000651")

            assert result["current_price"] == 38.50
            assert result["pe"] == 18.5
            assert result["pb"] == 3.2
            # dividend_yield should be in percentage (0.021 * 100 = 2.1)
            assert result["dividend_yield"] == 2.1

    def test_get_latest_trading_date_method_exists(self):
        """
        验证 _get_latest_trading_date 方法存在
        """
        collector = LixingerCollector()
        assert hasattr(collector, '_get_latest_trading_date')

        # 测试返回的是工作日
        date_str = collector._get_latest_trading_date()
        from datetime import datetime
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        assert dt.weekday() < 5  # 0-4 是周一到周五


class TestLixingerTokenValidation:
    """测试 Lixinger Token 验证"""

    def test_validate_token_checks_api_response(self):
        """
        问题：原逻辑检查是否有数据，周末会失败
        修复：应该检查 API 是否正常响应
        """
        collector = LixingerCollector(token="test_token")

        def mock_post(*args, **kwargs):
            mock_response = MagicMock()
            mock_response.status_code = 200
            # 周末返回空数据但API正常
            mock_response.json.return_value = {
                "success": True,
                "data": []
            }
            return mock_response

        with patch.object(collector.session, 'post', side_effect=mock_post):
            # 修复后应该返回 True（API正常响应）
            result = collector._validate_token()
            assert result is True, "API正常响应时应通过验证"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])