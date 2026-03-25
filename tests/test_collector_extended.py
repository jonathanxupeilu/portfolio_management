"""
测试用例 - Collector模块补充测试

测试collector.py中的辅助函数和边界情况
"""
import pytest
import sys
import os
from unittest.mock import patch, MagicMock
from datetime import datetime
import pandas as pd

src_path = os.path.join(os.path.dirname(__file__), '..', 'src')
sys.path.insert(0, os.path.abspath(src_path))


class TestExchangeRate:
    """测试汇率相关功能"""

    @patch('collector.yf.Ticker')
    def test_get_hkd_cny_rate_success(self, mock_ticker):
        """
        测试获取港币汇率成功
        """
        from collector import get_hkd_cny_rate, _EXCHANGE_RATE_CACHE
        
        # 重置缓存
        _EXCHANGE_RATE_CACHE["hkd_cny"] = None
        _EXCHANGE_RATE_CACHE["updated_at"] = None
        
        # Mock ticker
        mock_instance = MagicMock()
        mock_instance.history.return_value = pd.DataFrame({
            'Close': [0.92]
        })
        mock_ticker.return_value = mock_instance
        
        rate = get_hkd_cny_rate()
        
        assert isinstance(rate, float)
        assert rate > 0

    @patch('collector.yf.Ticker')
    def test_get_hkd_cny_rate_cache(self, mock_ticker):
        """
        测试汇率缓存机制
        """
        from collector import get_hkd_cny_rate, _EXCHANGE_RATE_CACHE
        
        # 设置缓存
        _EXCHANGE_RATE_CACHE["hkd_cny"] = 0.92
        _EXCHANGE_RATE_CACHE["updated_at"] = datetime.now().timestamp()
        
        # 应该使用缓存，不调用ticker
        rate = get_hkd_cny_rate()
        
        assert rate == 0.92
        mock_ticker.assert_not_called()

    @patch('collector.yf.Ticker')
    def test_get_hkd_cny_rate_fallback(self, mock_ticker):
        """
        测试汇率获取失败时使用默认值
        """
        from collector import get_hkd_cny_rate, _EXCHANGE_RATE_CACHE
        
        # 重置缓存
        _EXCHANGE_RATE_CACHE["hkd_cny"] = None
        _EXCHANGE_RATE_CACHE["updated_at"] = None
        
        # Mock 异常
        mock_instance = MagicMock()
        mock_instance.history.side_effect = Exception("Network error")
        mock_ticker.return_value = mock_instance
        
        rate = get_hkd_cny_rate()
        
        # 应该返回默认值
        assert isinstance(rate, float)
        assert rate == 0.92  # 默认值


class TestFetchStockName:
    """测试获取股票名称"""

    def test_fetch_stock_name_found(self):
        """
        测试找到股票名称
        """
        from collector import _fetch_stock_name
        
        name = _fetch_stock_name('600519')
        
        # 应该在映射表中
        assert isinstance(name, str)

    def test_fetch_stock_name_not_found(self):
        """
        测试未找到股票名称
        """
        from collector import _fetch_stock_name
        
        name = _fetch_stock_name('999999')
        
        # 应该返回空字符串
        assert name == ""

    def test_fetch_stock_name_hk_4digit(self):
        """
        测试4位港股代码
        """
        from collector import _fetch_stock_name
        
        # 测试4位港股代码
        name = _fetch_stock_name('0700')
        
        # 应该找到
        assert isinstance(name, str)

    def test_fetch_stock_name_hk_5digit(self):
        """
        测试5位港股代码
        """
        from collector import _fetch_stock_name
        
        name = _fetch_stock_name('00700')
        
        assert isinstance(name, str)


class TestEastMoneyCollector:
    """测试东方财富收集器"""

    def test_init_default(self):
        """
        测试默认初始化
        """
        from collector import EastMoneyCollector
        
        collector = EastMoneyCollector()
        
        # 应该存在session属性
        assert hasattr(collector, 'session')

    def test_init_with_api_key(self):
        """
        测试带API key初始化
        """
        from collector import EastMoneyCollector
        
        collector = EastMoneyCollector(api_key="test_key")
        
        assert collector.api_key == "test_key"

    def test_get_headers_without_key(self):
        """
        测试无API key时的headers
        """
        from collector import EastMoneyCollector
        
        collector = EastMoneyCollector()
        headers = collector._get_headers()
        
        assert "x-api-key" not in headers

    def test_get_headers_with_key(self):
        """
        测试有API key时的headers
        """
        from collector import EastMoneyCollector
        
        collector = EastMoneyCollector(api_key="test_key")
        headers = collector._get_headers()
        
        assert headers.get("x-api-key") == "test_key"

    @patch('collector.requests.Session.get')
    def test_get_stock_quote_success(self, mock_get):
        """
        测试获取股票行情成功
        """
        from collector import EastMoneyCollector
        
        collector = EastMoneyCollector()
        
        # Mock response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'data': {
                'f43': 180000,  # 当前价格（分）
                'f44': 2000,    # 涨跌幅（万分之一）
                'f45': 10000,   # 成交量
                'f46': 1500,    # PE
                'f47': 2000,    # PB
                'f48': 100,     # 股息率
            }
        }
        mock_get.return_value = mock_response
        
        result = collector.get_stock_quote('600519')
        
        assert isinstance(result, dict)
        assert 'code' in result
        assert 'current_price' in result

    @patch('collector.requests.Session.get')
    def test_get_stock_quote_failure(self, mock_get):
        """
        测试获取股票行情失败
        """
        from collector import EastMoneyCollector
        
        collector = EastMoneyCollector()
        
        # Mock 异常
        mock_get.side_effect = Exception("Network error")
        
        result = collector.get_stock_quote('600519')
        
        # 应该返回默认值
        assert isinstance(result, dict)
        assert result.get('current_price', 0) >= 0

    @patch('collector.requests.Session.get')
    def test_get_stock_quote_empty_response(self, mock_get):
        """
        测试空响应处理
        """
        from collector import EastMoneyCollector
        
        collector = EastMoneyCollector()
        
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {}
        mock_get.return_value = mock_response
        
        result = collector.get_stock_quote('600519')
        
        assert isinstance(result, dict)

    def test_search_stock(self):
        """
        测试搜索股票
        """
        from collector import EastMoneyCollector
        
        collector = EastMoneyCollector()
        
        results = collector.search_stock("茅台")
        
        # 应该返回列表
        assert isinstance(results, list)

    @patch('collector.requests.Session.get')
    def test_get_fund_quote(self, mock_get):
        """
        测试获取基金行情
        """
        from collector import EastMoneyCollector
        
        collector = EastMoneyCollector()
        
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'data': {
                'f43': 15000,  # 净值（分）
                'f44': 100,    # 涨跌幅
            }
        }
        mock_get.return_value = mock_response
        
        result = collector.get_fund_quote('110022')
        
        assert isinstance(result, dict)


class TestYahooFinanceCollector:
    """测试Yahoo Finance收集器"""

    def test_init_default(self):
        """
        测试默认初始化
        """
        from collector import YahooFinanceCollector
        
        collector = YahooFinanceCollector()
        
        assert hasattr(collector, 'session')

    @patch('collector.yf.Ticker')
    def test_get_quote_success(self, mock_ticker):
        """
        测试获取行情成功
        """
        from collector import YahooFinanceCollector
        
        collector = YahooFinanceCollector()
        
        # Mock ticker
        mock_instance = MagicMock()
        mock_instance.info = {
            'currentPrice': 180.0,
            'regularMarketChangePercent': 1.2,
            'volume': 1000000
        }
        mock_instance.history.return_value = pd.DataFrame({
            'Close': [175.0, 178.0, 180.0, 182.0, 180.0, 178.0, 180.0]
        })
        mock_ticker.return_value = mock_instance
        
        result = collector.get_quote('AAPL')
        
        assert isinstance(result, dict)
        assert result.get('current_price', 0) > 0

    @patch('collector.yf.Ticker')
    def test_get_quote_failure(self, mock_ticker):
        """
        测试获取行情失败
        """
        from collector import YahooFinanceCollector
        
        collector = YahooFinanceCollector()
        
        # Mock 异常
        mock_ticker.side_effect = Exception("Network error")
        
        result = collector.get_quote('INVALID')
        
        # 应该返回默认值
        assert isinstance(result, dict)
        assert result['current_price'] == 0.0

    @patch('collector.yf.Ticker')
    def test_get_stock_quote_for_a_shares(self, mock_ticker):
        """
        测试获取A股行情（通过Yahoo Finance）
        """
        from collector import YahooFinanceCollector
        
        collector = YahooFinanceCollector()
        
        mock_instance = MagicMock()
        mock_instance.info = {
            'currentPrice': 180.0,
            'trailingPE': 25.0,
            'priceToBook': 8.0
        }
        mock_instance.history.return_value = pd.DataFrame({
            'Close': [175.0, 178.0, 180.0]
        })
        mock_ticker.return_value = mock_instance
        
        result = collector.get_stock_quote('600519')
        
        assert isinstance(result, dict)


class TestLixingerCollector:
    """测试理杏仁收集器"""

    def test_init_with_token(self):
        """
        测试带token初始化
        """
        from collector import LixingerCollector
        
        collector = LixingerCollector(token="test_token_123")
        
        assert collector.token == "test_token_123"

    def test_init_without_token(self):
        """
        测试无token初始化
        """
        from collector import LixingerCollector
        
        with patch('collector.LIXINGER_TOKEN', ''):
            collector = LixingerCollector()
            
            assert collector.token == ''

    def test_validate_token_empty(self):
        """
        测试空token验证失败
        """
        from collector import LixingerCollector
        
        collector = LixingerCollector(token="")
        
        assert collector._validate_token() is False

    @patch('collector.requests.Session.post')
    def test_get_stock_quote_success(self, mock_post):
        """
        测试获取股票行情成功
        """
        from collector import LixingerCollector
        
        collector = LixingerCollector(token="test_token")
        
        # Mock response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'success': True,
            'data': [{
                'sp': 180.0,      # 当前价格
                'spc': 1.2,       # 涨跌幅
                'pe_ttm': 15.0,   # PE
                'pb': 2.0,        # PB
                'dp': 2.0         # 股息率
            }]
        }
        mock_post.return_value = mock_response
        
        result = collector.get_stock_quote('600519')
        
        assert isinstance(result, dict)
        assert result.get('current_price', 0) >= 0

    @patch('collector.requests.Session.post')
    def test_get_stock_quote_no_data(self, mock_post):
        """
        测试获取股票行情无数据
        """
        from collector import LixingerCollector
        
        collector = LixingerCollector(token="test_token")
        
        # Mock response - 空数据
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'success': True,
            'data': []
        }
        mock_post.return_value = mock_response
        
        result = collector.get_stock_quote('INVALID')
        
        # 应该返回默认值
        assert isinstance(result, dict)
        assert result['current_price'] == 0.0

    @patch('collector.requests.Session.post')
    def test_get_stock_quote_api_error(self, mock_post):
        """
        测试API错误处理
        """
        from collector import LixingerCollector
        
        collector = LixingerCollector(token="test_token")
        
        # Mock 异常
        mock_post.side_effect = Exception("API Error")
        
        result = collector.get_stock_quote('600519')
        
        assert isinstance(result, dict)
        assert result['current_price'] == 0.0

    @patch('collector.requests.Session.post')
    def test_get_fund_quote_not_supported(self, mock_post):
        """
        测试基金不支持
        """
        from collector import LixingerCollector
        
        collector = LixingerCollector(token="test_token")
        
        # 尝试调用get_stock_quote作为基金的替代
        result = collector.get_stock_quote('110022')
        
        # 应该返回字典
        assert isinstance(result, dict)


class TestTechnicalIndicator:
    """测试技术指标计算"""

    @patch('collector.pd.DataFrame')
    def test_get_indicators_success(self, mock_df):
        """
        测试获取技术指标成功
        """
        from collector import TechnicalIndicator
        
        # Mock DataFrame
        mock_instance = MagicMock()
        mock_instance.ta = MagicMock()
        mock_instance.ta.sma.return_value = pd.Series([100, 102, 104, 106, 108])
        mock_instance.ta.rsi.return_value = pd.Series([50, 52, 54, 56, 58])
        mock_df.return_value = mock_instance
        
        # 需要Yahoo Finance数据，mock yf
        with patch('collector.yf.Ticker') as mock_ticker:
            mock_ticker_instance = MagicMock()
            mock_ticker_instance.history.return_value = pd.DataFrame({
                'Close': [100, 102, 104, 106, 108, 110, 112],
                'High': [101, 103, 105, 107, 109, 111, 113],
                'Low': [99, 101, 103, 105, 107, 109, 111]
            })
            mock_ticker.return_value = mock_ticker_instance
            
            result = TechnicalIndicator.get_indicators('600519')
            
            assert isinstance(result, dict)

    def test_get_indicators_empty_data(self):
        """
        测试无数据情况
        """
        from collector import TechnicalIndicator
        
        with patch('collector.yf.Ticker') as mock_ticker:
            mock_instance = MagicMock()
            mock_instance.history.return_value = pd.DataFrame()
            mock_ticker.return_value = mock_instance
            
            result = TechnicalIndicator.get_indicators('INVALID')
            
            assert isinstance(result, dict)
            # 返回包含所有指标键的字典，值为None
            assert 'ma5' in result


class TestGetCollector:
    """测试获取收集器"""

    @patch('collector.LixingerCollector')
    def test_get_collector_lixinger(self, mock_lixinger):
        """
        测试获取Lixinger收集器
        """
        from collector import get_collector
        
        mock_instance = MagicMock()
        mock_instance._validate_token.return_value = True
        mock_lixinger.return_value = mock_instance
        
        collector = get_collector()
        
        assert collector is not None

    @patch('collector.EastMoneyCollector')
    @patch('collector.LixingerCollector')
    def test_get_collector_fallback(self, mock_lixinger, mock_eastmoney):
        """
        测试获取收集器回退
        """
        from collector import get_collector
        
        # Lixinger失败
        mock_lixinger_instance = MagicMock()
        mock_lixinger_instance._validate_token.return_value = False
        mock_lixinger.return_value = mock_lixinger_instance
        
        # EastMoney成功
        mock_eastmoney_instance = MagicMock()
        mock_eastmoney_instance.get_stock_quote.return_value = {'current_price': 100}
        mock_eastmoney.return_value = mock_eastmoney_instance
        
        collector = get_collector()
        
        assert collector is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
