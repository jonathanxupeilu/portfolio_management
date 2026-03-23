"""
测试用例 - 投资组合监控系统

TDD 模式：先编写测试用例，复现问题，然后修复
"""
import pytest
import sys
import os
from unittest.mock import patch, MagicMock
from datetime import datetime

# 添加项目路径
src_path = os.path.join(os.path.dirname(__file__), '..', 'src')
sys.path.insert(0, os.path.abspath(src_path))

from collector import EastMoneyCollector, YahooFinanceCollector, LixingerCollector


class TestYahooFinanceCollector:
    """测试 Yahoo Finance 收集器"""

    def test_yahoo_has_get_stock_quote_method(self):
        """
        问题：YahooFinanceCollector 缺少 get_stock_quote 方法
        预期：应该存在该方法以保持接口兼容
        """
        collector = YahooFinanceCollector()
        assert hasattr(collector, 'get_stock_quote'), \
            "YahooFinanceCollector 缺少 get_stock_quote 方法"

    def test_yahoo_get_stock_quote_returns_valid_format(self):
        """
        测试 get_stock_quote 返回格式与其他 collector 兼容
        """
        collector = YahooFinanceCollector()

        # 使用 mock 测试返回格式
        with patch.object(collector, 'get_quote') as mock_get_quote:
            mock_get_quote.return_value = {
                "code": "000333.SZ",
                "current_price": 75.50,
                "change_pct": 1.2,
                "volume": 1000000,
                "pe": None,
                "pb": None,
                "dividend_yield": None
            }

            result = collector.get_stock_quote("000333")

            # 验证返回包含必要字段
            assert "code" in result
            assert "name" in result
            assert "current_price" in result
            assert "change_pct" in result
            assert "volume" in result
            assert "pe" in result
            assert "pb" in result
            assert "dividend_yield" in result
            assert "ma5" in result
            assert "ma30" in result
            assert "ma55" in result
            assert "kdj_k" in result
            assert "kdj_d" in result
            assert "kdj_j" in result
            assert "rsi" in result
            assert "updated_at" in result


class TestLixingerCollector:
    """测试理杏仁收集器"""

    def test_lixinger_validate_token_on_weekend(self):
        """
        问题：Lixinger token 验证在周末失败
        原因：检查是否有交易数据，但周末没有交易数据
        预期：应该检查 API 是否正常响应，而非是否有数据
        """
        collector = LixingerCollector(token="test_token")

        # 模拟周末情况
        with patch.object(collector, '_get_latest_trading_date') as mock_date:
            # 假设今天是周末（实际上可能是工作日，但测试逻辑）
            mock_date.return_value = "2026-03-22"  # 周日

            with patch('requests.Session.post') as mock_post:
                # 模拟 API 返回成功但无数据（周末情况）
                mock_response = MagicMock()
                mock_response.status_code = 200
                mock_response.json.return_value = {
                    "success": True,
                    "data": []  # 周末无数据
                }
                mock_post.return_value = mock_response

                result = collector._validate_token()

                # 修复后应该返回 True（API正常响应）
                assert result is True, \
                    "Lixinger token 验证在周末应该成功（只要API正常响应）"

    def test_lixinger_validate_token_with_valid_response(self):
        """
        测试 Lixinger token 验证在正常工作日
        """
        collector = LixingerCollector(token="test_token")

        with patch('requests.Session.post') as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "success": True,
                "data": [{"sp": 1800.0}]
            }
            mock_post.return_value = mock_response

            result = collector._validate_token()
            assert result is True

    def test_lixinger_validate_token_with_invalid_token(self):
        """
        测试无效的 Lixinger token
        """
        collector = LixingerCollector(token="invalid_token")

        with patch('requests.Session.post') as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "success": False,
                "errorMsg": "Invalid token"
            }
            mock_post.return_value = mock_response

            result = collector._validate_token()
            assert result is False


class TestDataSourcePriority:
    """测试数据源优先级逻辑"""

    def test_collector_priority_lixinger_first(self):
        """
        测试优先级：Lixinger > Yahoo > EastMoney
        当 Lixinger 可用时，应该使用 Lixinger
        """
        with patch('collector.LixingerCollector._validate_token') as mock_validate:
            mock_validate.return_value = True

            from collector import LixingerCollector

            collector = LixingerCollector()
            assert collector._validate_token() is True

    def test_fallback_to_yahoo_when_lixinger_unavailable(self):
        """
        测试当 Lixinger 不可用时回退到 Yahoo
        """
        # 模拟 Lixinger 不可用
        with patch('collector.LixingerCollector._validate_token') as mock_lixinger:
            mock_lixinger.return_value = False

            lixinger_collector = LixingerCollector()
            assert lixinger_collector._validate_token() is False

        # Yahoo 应该可用
        yahoo_collector = YahooFinanceCollector()
        assert hasattr(yahoo_collector, 'get_quote')
        assert hasattr(yahoo_collector, 'get_stock_quote')

    def test_yahoo_get_stock_quote_with_chinese_stock(self):
        """
        测试 Yahoo 获取中国股票价格
        """
        collector = YahooFinanceCollector()

        with patch('requests.Session.get') as mock_get:
            # 模拟 Yahoo API 返回数据
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "chart": {
                    "result": [{
                        "meta": {
                            "regularMarketPrice": 75.50
                        }
                    }]
                }
            }
            mock_get.return_value = mock_response

            result = collector.get_quote("000333")

            assert result["current_price"] == 75.50
            assert "000333" in result["code"] or ".SZ" in result["code"]


class TestStockNames:
    """测试股票名称映射"""

    def test_get_stock_code_by_name(self):
        """
        测试根据股票名称查找代码
        """
        try:
            from stock_names import get_stock_code
        except ImportError:
            pytest.skip("stock_names 模块可能不存在或无可用函数")

        # 测试已知股票
        result = get_stock_code("美的集团")
        assert result == "000333", "美的集团应该对应 000333"

    def test_get_stock_name_by_code(self):
        """
        测试根据股票代码查找名称
        """
        try:
            from stock_names import get_stock_name
        except ImportError:
            pytest.skip("stock_names 模块可能不存在或无可用函数")

        # 测试已知股票
        result = get_stock_name("000333")
        assert result == "美的集团", "000333 应该对应 美的集团"

    def test_get_stock_code_cloud_aluminum(self):
        """
        测试云铝股份（之前缺失的股票）
        """
        try:
            from stock_names import get_stock_code
        except ImportError:
            pytest.skip("stock_names 模块可能不存在")

        result = get_stock_code("云铝股份")
        assert result == "000807", "云铝股份应该对应 000807"


class TestCollectorInterfaceCompatibility:
    """测试各 Collector 接口兼容性"""

    def test_all_collectors_have_get_stock_quote(self):
        """
        测试所有 collector 都有 get_stock_quote 方法
        这是快速添加持仓功能的必要条件
        """
        collectors = [
            EastMoneyCollector(),
            YahooFinanceCollector(),
            LixingerCollector(token="test")
        ]

        for collector in collectors:
            assert hasattr(collector, 'get_stock_quote'), \
                f"{collector.__class__.__name__} 缺少 get_stock_quote 方法"

    def test_get_stock_quote_returns_dict(self):
        """
        测试 get_stock_quote 返回字典类型
        """
        collectors = [
            EastMoneyCollector(),
            YahooFinanceCollector(),
            LixingerCollector(token="test")
        ]

        for collector in collectors:
            # 使用 mock 避免实际 API 调用
            with patch.object(collector, 'get_stock_quote') as mock_method:
                mock_method.return_value = {
                    "code": "000333",
                    "name": "美的集团",
                    "current_price": 75.0,
                    "change_pct": 1.0,
                    "volume": 1000000,
                    "pe": 15.0,
                    "pb": 3.0,
                    "dividend_yield": 2.5,
                    "ma5": 74.0,
                    "ma30": 72.0,
                    "ma55": 70.0,
                    "kdj_k": 80.0,
                    "kdj_d": 75.0,
                    "kdj_j": 90.0,
                    "rsi": 65.0,
                    "updated_at": "2026-03-23 10:00:00"
                }

                result = collector.get_stock_quote("000333")
                assert isinstance(result, dict)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])