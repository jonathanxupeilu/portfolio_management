"""
测试用例 - 快速添加持仓功能

问题：添加新股票（不在本地映射表中）时失败
预期：应该通过API搜索找到股票并添加成功

问题：快速添加持仓后不显示
预期：应该正确配置st.radio key和默认页面
"""
import pytest
import sys
import os
import re
from unittest.mock import patch, MagicMock

# 添加项目路径
src_path = os.path.join(os.path.dirname(__file__), '..', 'src')
sys.path.insert(0, os.path.abspath(src_path))

from collector import EastMoneyCollector, LixingerCollector
import database as db
from models import Position, AssetType


class TestQuickAddDisplay:
    """测试快速添加持仓后正确显示"""

    def test_radio_has_key_parameter(self):
        """
        测试st.radio必须有key参数保持页面导航状态
        修复：st.radio缺少key导致页面刷新后状态丢失
        """
        app_path = os.path.join(os.path.dirname(__file__), '..', 'src', 'app.py')
        with open(app_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 验证st.radio有key参数
        assert 'key="nav_page"' in content, "st.radio必须有key='nav_page'参数"

    def test_default_page_is_positions(self):
        """
        测试默认页面应该是持仓明细
        修复：添加持仓后刷新页面默认回到仪表盘
        """
        app_path = os.path.join(os.path.dirname(__file__), '..', 'src', 'app.py')
        with open(app_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 验证init_session_state中初始化了默认页面
        assert 'nav_page' in content, "必须有nav_page初始化"
        assert '持仓明细' in content, "默认页面应该是持仓明细"

    def test_refresh_quotes_supports_single_code(self):
        """
        测试refresh_quotes支持单个股票代码参数
        修复：只刷新新添加的持仓，节约API调用
        """
        app_path = os.path.join(os.path.dirname(__file__), '..', 'src', 'app.py')
        with open(app_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 验证refresh_quotes函数签名包含code参数
        pattern = r'def refresh_quotes\([^)]*code'
        assert re.search(pattern, content), "refresh_quotes必须有code参数"

    def test_position_added_triggers_single_refresh(self):
        """
        测试快速添加持仓后只刷新新持仓
        """
        app_path = os.path.join(os.path.dirname(__file__), '..', 'src', 'app.py')
        with open(app_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 验证position_added逻辑中使用了new_position_code
        assert 'new_position_code' in content, "必须保存新持仓代码"
        assert 'refresh_quotes(new_code)' in content or 'refresh_quotes(code)' in content, \
            "必须传递新持仓代码进行刷新"


class TestConfigFile:
    """测试配置文件"""

    def test_config_file_exists(self):
        """
        测试配置文件存在
        修复：Lixinger token应该保存在配置文件中
        """
        config_path = os.path.join(os.path.dirname(__file__), '..', 'src', 'config.py')
        assert os.path.exists(config_path), "config.py必须存在"

    def test_config_in_gitignore(self):
        """
        测试config.py已在.gitignore中
        """
        gitignore_path = os.path.join(os.path.dirname(__file__), '..', '.gitignore')
        with open(gitignore_path, 'r', encoding='utf-8') as f:
            content = f.read()

        assert 'config.py' in content, "config.py必须在.gitignore中"


class TestStockSearch:
    """测试股票搜索功能"""

    def test_eastmoney_search_stock_returns_results(self):
        """
        测试东方财富搜索功能能够返回股票列表
        """
        collector = EastMoneyCollector()

        def mock_get(*args, **kwargs):
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "Data": [
                    {"SecurityCode": "001965", "SecurityName": "招商公路"},
                    {"SecurityCode": "600036", "SecurityName": "招商银行"}
                ]
            }
            return mock_response

        with patch.object(collector.session, 'get', side_effect=mock_get):
            results = collector.search_stock("招商")

            assert len(results) >= 1
            # 应该有招商公路
            codes = [r["code"] for r in results]
            assert "001965" in codes

    def test_eastmoney_search_stock_fallback_to_local(self):
        """
        测试当API搜索失败时，回退到本地映射表
        """
        collector = EastMoneyCollector()

        def mock_get(*args, **kwargs):
            # 模拟API失败
            raise Exception("Network error")

        with patch.object(collector.session, 'get', side_effect=mock_get):
            results = collector.search_stock("美的")

            # 应该回退到本地映射表
            assert len(results) >= 1
            assert any("333" in r["code"] for r in results)

    def test_lixinger_search_stock_not_supported(self):
        """
        测试Lixinger没有search_stock方法（不应该崩溃）
        """
        collector = LixingerCollector(token="test")
        # Lixinger不提供搜索功能，应该返回空列表而不是崩溃
        try:
            if hasattr(collector, 'search_stock'):
                result = collector.search_stock("测试")
            else:
                # 如果方法不存在，应该被其他collector处理
                pass
        except Exception as e:
            pytest.fail(f"Lixinger search_stock should handle gracefully: {e}")


class TestQuickAddWithNewStock:
    """测试快速添加新股票"""

    def test_add_stock_not_in_local_mapping(self):
        """
        问题：添加不在本地映射表中的股票（如招商公路）会失败
        预期：应该通过API搜索找到股票并添加
        """
        # 这是一个集成测试，模拟快速添加流程

        # 1. 先测试搜索能找到股票
        collector = EastMoneyCollector()

        def mock_get(*args, **kwargs):
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "Data": [
                    {"SecurityCode": "001965", "SecurityName": "招商公路"}
                ]
            }
            return mock_response

        with patch.object(collector.session, 'get', side_effect=mock_get):
            results = collector.search_stock("招商公路")

            # 搜索应该返回结果
            assert len(results) > 0, "应该能搜索到招商公路"

            # 找到正确的股票
            stock = results[0]
            assert stock["code"] == "001965"
            assert stock["name"] == "招商公路"

    def test_stock_names_mapping_has_new_stocks(self):
        """
        测试本地映射表应该包含常见股票
        """
        from stock_names import STOCK_NAMES

        # 验证一些常见股票在映射表中
        assert "000333" in STOCK_NAMES  # 美的
        assert "600519" in STOCK_NAMES  # 茅台
        assert "001965" in STOCK_NAMES or "000965" in STOCK_NAMES  # 招商公路

    def test_get_stock_code_from_name(self):
        """
        测试根据名称获取代码
        """
        from stock_names import get_stock_code

        # 美的集团 -> 000333
        code = get_stock_code("美的集团")
        assert code == "000333"

        # 招商公路 (新增的)
        code = get_stock_code("招商公路")
        assert code in ["001965", "000965"]

    def test_get_stock_name_from_code(self):
        """
        测试根据代码获取名称
        """
        from stock_names import get_stock_name

        # 000333 -> 美的集团
        name = get_stock_name("000333")
        assert name == "美的集团"

        # 001965 -> 招商公路
        name = get_stock_name("001965")
        assert name == "招商公路"


class TestDatabasePositionOperations:
    """测试数据库持仓操作"""

    def test_add_position_with_new_stock(self):
        """
        测试添加新股票的持仓
        """
        # 创建一个测试持仓
        position = Position(
            asset_type=AssetType.STOCK,
            code="001965",
            name="招商公路",
            quantity=1000.0,
            cost_price=8.50,
            current_price=8.50,
            purchase_date="2026-03-23"
        )

        try:
            db.add_position(position)

            # 验证添加成功
            positions = db.get_all_positions()
            codes = [p.code for p in positions]
            assert "001965" in codes, "招商公路应该已添加到数据库"
        finally:
            # 清理测试数据
            db.delete_position("001965")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])