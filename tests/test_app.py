"""
测试用例 - Streamlit应用主模块

测试app.py中的工具函数和业务逻辑（不测试UI渲染）
"""
import pytest
import sys
import os
from datetime import datetime
from unittest.mock import patch, MagicMock, mock_open

src_path = os.path.join(os.path.dirname(__file__), '..', 'src')
sys.path.insert(0, os.path.abspath(src_path))


class TestIsHKStock:
    """测试港股判断函数"""

    def test_hk_stock_4_digit(self):
        """
        测试4位港股代码
        预期: 返回True
        """
        from app import is_hk_stock
        assert is_hk_stock("0123") is True
        assert is_hk_stock("0883") is True

    def test_hk_stock_5_digit(self):
        """
        测试5位港股代码
        预期: 返回True
        """
        from app import is_hk_stock
        assert is_hk_stock("00700") is True
        assert is_hk_stock("00883") is True

    def test_hk_stock_with_suffix(self):
        """
        测试带.HK后缀的代码
        预期: 去除后缀后判断
        """
        from app import is_hk_stock
        assert is_hk_stock("00700.HK") is True
        assert is_hk_stock("0700.HK") is True

    def test_a_shares_not_hk(self):
        """
        测试A股代码不是港股
        预期: 返回False
        """
        from app import is_hk_stock
        assert is_hk_stock("600519") is False
        assert is_hk_stock("000001") is False
        assert is_hk_stock("300750") is False

    def test_us_stocks_not_hk(self):
        """
        测试美股代码不是港股
        预期: 返回False
        """
        from app import is_hk_stock
        assert is_hk_stock("AAPL") is False
        assert is_hk_stock("TSLA") is False

    def test_invalid_codes(self):
        """
        测试无效代码
        预期: 返回False
        """
        from app import is_hk_stock
        assert is_hk_stock("") is False
        assert is_hk_stock("abc") is False
        assert is_hk_stock("123456") is False  # 6位A股


class TestGetCurrencyForCode:
    """测试货币类型获取函数"""

    def test_hk_stock_currency(self):
        """
        测试港股返回HKD
        预期: 返回"HKD"
        """
        from app import get_currency_for_code
        assert get_currency_for_code("00700") == "HKD"
        assert get_currency_for_code("00883.HK") == "HKD"

    def test_a_shares_currency(self):
        """
        测试A股返回CNY
        预期: 返回"CNY"
        """
        from app import get_currency_for_code
        assert get_currency_for_code("600519") == "CNY"
        assert get_currency_for_code("000001") == "CNY"

    def test_us_stocks_currency(self):
        """
        测试美股返回CNY（默认）
        预期: 返回"CNY"
        """
        from app import get_currency_for_code
        assert get_currency_for_code("AAPL") == "CNY"


class TestFormatNumber:
    """测试数字格式化函数"""

    def test_format_positive_number(self):
        """
        测试正数格式化
        """
        from app import format_number
        assert format_number(1234.56) == "1,234.56"
        assert format_number(1000000) == "1,000,000.00"

    def test_format_with_prefix(self):
        """
        测试带前缀格式化
        """
        from app import format_number
        assert format_number(100, prefix="$") == "$100.00"
        assert format_number(50, prefix="+") == "+50.00"

    def test_format_with_suffix(self):
        """
        测试带后缀格式化
        """
        from app import format_number
        assert format_number(100, suffix="%") == "100.00%"

    def test_format_none(self):
        """
        测试None值处理
        """
        from app import format_number
        assert format_number(None) == "-"


class TestFormatPct:
    """测试百分比格式化函数"""

    def test_format_positive_pct(self):
        """
        测试正百分比
        """
        from app import format_pct
        assert format_pct(5.5) == "+5.50%"

    def test_format_negative_pct(self):
        """
        测试负百分比
        """
        from app import format_pct
        assert format_pct(-3.2) == "-3.20%"

    def test_format_zero_pct(self):
        """
        测试零百分比
        """
        from app import format_pct
        assert format_pct(0) == "+0.00%"

    def test_format_none_pct(self):
        """
        测试None值处理
        """
        from app import format_pct
        assert format_pct(None) == "-"


class TestSearchStockName:
    """测试股票名称搜索功能"""

    @patch('app.requests.post')
    @patch.dict(os.environ, {'TAVILY_API_KEY': 'test_key'})
    def test_search_from_tavily_success(self, mock_post):
        """
        测试从Tavily搜索成功
        """
        from app import search_stock_name

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'results': [{'title': '贵州茅台(600519)股票行情'}]
        }
        mock_post.return_value = mock_response

        result = search_stock_name("600519")
        assert result == "贵州茅台"

    @patch('app.requests.post')
    @patch.dict(os.environ, {'TAVILY_API_KEY': ''})
    def test_search_fallback_to_local(self, mock_post):
        """
        测试Tavily失败时回退到本地映射
        """
        from app import search_stock_name

        result = search_stock_name("600519")
        # 应该从本地映射表获取
        assert isinstance(result, str)

    @patch('app.requests.post')
    @patch.dict(os.environ, {'TAVILY_API_KEY': 'test_key'})
    def test_search_tavily_api_error(self, mock_post):
        """
        测试Tavily API错误处理
        """
        from app import search_stock_name

        mock_post.side_effect = Exception("API Error")
        result = search_stock_name("600519")
        # 应该回退到本地映射
        assert isinstance(result, str)


class TestParseOCRResult:
    """测试OCR解析功能"""

    def test_parse_simple_stock_line(self):
        """
        测试解析简单的股票代码行
        """
        from app import parse_ocr_result

        text = "600519 贵州茅台 1000股"
        result = parse_ocr_result(text)
        assert len(result) > 0
        assert result[0]['code'] == '600519'

    def test_parse_multiple_stocks(self):
        """
        测试解析多行持仓
        """
        from app import parse_ocr_result

        text = """600519 贵州茅台 500股
000001 平安银行 1000股
00700 腾讯控股 200股"""
        result = parse_ocr_result(text)
        codes = [r['code'] for r in result]
        assert '600519' in codes

    def test_parse_with_comma_numbers(self):
        """
        测试解析带逗号的数字
        """
        from app import parse_ocr_result

        text = "600519 1,000股"
        result = parse_ocr_result(text)
        assert len(result) > 0

    def test_parse_mixed_with_date_and_stock(self):
        """
        测试同时包含日期和股票代码
        应该提取有效的股票代码
        """
        from app import parse_ocr_result

        # 日期和股票代码分开在两行
        text = """202401 持仓明细
600519 贵州茅台 1000股"""
        result = parse_ocr_result(text)
        codes = [r['code'] for r in result]
        # 600519应该被提取
        assert '600519' in codes

    def test_parse_empty_text(self):
        """
        测试空文本处理
        """
        from app import parse_ocr_result

        result = parse_ocr_result("")
        assert result == []


class TestDoOperation:
    """测试操作执行函数"""

    @patch('app.st')
    @patch('app.db')
    def test_add_operation(self, mock_db, mock_st):
        """
        测试加仓操作
        """
        from app import do_operation
        from models import Position, AssetType

        mock_position = Position(
            id=1,
            code="600519",
            name="贵州茅台",
            asset_type=AssetType.STOCK,
            quantity=100,
            cost_price=1000.0,
            current_price=1500.0
        )
        mock_db.get_all_positions.return_value = [mock_position]

        do_operation("600519", "add", 50, 1200)

        # 验证数据库更新
        mock_db.update_position.assert_called_once()
        mock_db.add_operation_log.assert_called_once()

    @patch('app.st')
    @patch('app.db')
    def test_reduce_operation(self, mock_db, mock_st):
        """
        测试减仓操作
        """
        from app import do_operation
        from models import Position, AssetType

        mock_position = Position(
            id=1,
            code="600519",
            name="贵州茅台",
            asset_type=AssetType.STOCK,
            quantity=100,
            cost_price=1000.0,
            current_price=1500.0
        )
        mock_db.get_all_positions.return_value = [mock_position]

        do_operation("600519", "reduce", 50, 1500)

        mock_db.update_position.assert_called_once()

    @patch('app.st')
    @patch('app.db')
    def test_sell_operation(self, mock_db, mock_st):
        """
        测试卖出操作
        """
        from app import do_operation
        from models import Position, AssetType, Cash

        mock_position = Position(
            id=1,
            code="600519",
            name="贵州茅台",
            asset_type=AssetType.STOCK,
            quantity=100,
            cost_price=1000.0,
            current_price=1500.0
        )
        mock_db.get_all_positions.return_value = [mock_position]
        mock_db.get_cash.return_value = Cash(amount=10000.0)

        do_operation("600519", "sell", 100, 1500)

        # 验证现金更新和持仓删除
        mock_db.update_cash.assert_called_once()
        mock_db.delete_position.assert_called_once()

    @patch('app.st')
    def test_invalid_quantity(self, mock_st):
        """
        测试无效数量处理
        """
        from app import do_operation

        do_operation("600519", "add", 0, 100)
        mock_st.error.assert_called_with("数量和价格必须大于0")


class TestRefreshQuotes:
    """测试刷新行情功能"""

    @patch('app.st')
    @patch('app.db')
    @patch('collector.TechnicalIndicator')
    def test_refresh_single_stock(self, mock_ti, mock_db, mock_st):
        """
        测试刷新单个股票
        """
        from app import refresh_quotes
        from models import Position, AssetType

        # 创建模拟的session_state
        mock_session_state = MagicMock()
        mock_st.session_state = mock_session_state

        mock_position = Position(
            id=1,
            code="600519",
            name="贵州茅台",
            asset_type=AssetType.STOCK,
            quantity=100,
            cost_price=1000.0,
            current_price=1500.0
        )
        mock_db.get_all_positions.return_value = [mock_position]

        # Mock collector
        mock_collector = MagicMock()
        mock_collector.get_stock_quote.return_value = {
            'current_price': 1600.0,
            'pe': 25.0,
            'pb': 8.0
        }
        mock_session_state.collector = mock_collector

        mock_ti.get_indicators.return_value = {
            'ma5': 1550.0,
            'rsi': 60.0
        }

        refresh_quotes("600519")

        # 验证位置更新
        mock_db.update_position.assert_called_once()

    @patch('app.st')
    @patch('app.db')
    def test_refresh_empty_positions(self, mock_db, mock_st):
        """
        测试无持仓时的处理
        """
        from app import refresh_quotes

        mock_db.get_all_positions.return_value = []

        refresh_quotes()

        mock_st.warning.assert_called_with("暂无持仓需要刷新")


class TestInitSessionState:
    """测试会话状态初始化"""

    @patch('app.st')
    def test_init_default_page(self, mock_st):
        """
        测试默认页面设置
        """
        from app import init_session_state

        # 使用MagicMock模拟session_state
        mock_session_state = MagicMock()
        mock_st.session_state = mock_session_state

        init_session_state()

        # 验证nav_page被设置为默认值
        assert mock_session_state.nav_page == "持仓明细"

    @patch('app.st')
    @patch('collector.LixingerCollector')
    def test_init_with_lixinger(self, mock_lixinger, mock_st):
        """
        测试使用Lixinger作为数据源
        """
        from app import init_session_state

        # 使用MagicMock模拟session_state
        mock_session_state = MagicMock()
        mock_st.session_state = mock_session_state

        mock_collector = MagicMock()
        mock_collector._validate_token.return_value = True
        mock_lixinger.return_value = mock_collector

        init_session_state()

        # 验证collector被设置为Lixinger
        assert mock_session_state.collector == mock_collector


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
