"""
测试用例 - 快速添加持仓（中矿资源问题）

问题：添加中矿资源(600711)失败
根本原因：中矿资源不在本地映射表中，搜索功能可能失败
"""
import pytest
import sys
import os
from unittest.mock import patch, MagicMock

# 添加项目路径
src_path = os.path.join(os.path.dirname(__file__), '..', 'src')
sys.path.insert(0, os.path.abspath(src_path))

from collector import EastMoneyCollector


class TestAddZhongkuang:
    """测试添加中矿资源"""

    def test_stock_names_has_600711(self):
        """
        问题：中矿资源(600711)不在本地映射表中
        预期：本地映射表应该包含常见股票
        """
        from stock_names import STOCK_NAMES, get_stock_code

        # 中矿资源应该在上海A股中
        assert "600711" in STOCK_NAMES, "600711 中矿资源应该添加到本地映射表"

    def test_get_stock_code_zhongkuang(self):
        """
        测试根据名称获取代码
        """
        from stock_names import get_stock_code

        code = get_stock_code("中矿资源")
        assert code == "600711", "中矿资源应该对应600711"

    def test_search_stock_finds_600711(self):
        """
        测试搜索功能能找到中矿资源
        当本地映射表没有时，应该通过API搜索
        """
        collector = EastMoneyCollector()

        def mock_get(*args, **kwargs):
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "Data": [
                    {"SecurityCode": "600711", "SecurityName": "中矿资源"}
                ]
            }
            return mock_response

        with patch.object(collector.session, 'get', side_effect=mock_get):
            results = collector.search_stock("中矿资源")

            assert len(results) > 0
            codes = [r["code"] for r in results]
            assert "600711" in codes


class TestQuickAddWorkflow:
    """测试快速添加工作流"""

    def test_quick_add_workflow_with_new_stock(self):
        """
        测试完整流程：添加不在本地映射的新股票
        """
        # 1. 首先验证代码存在
        from stock_names import get_stock_code
        code = get_stock_code("中矿资源")

        # 如果本地没有，搜索应该能找到
        if not code:
            collector = EastMoneyCollector()

            def mock_get(*args, **kwargs):
                mock_response = MagicMock()
                mock_response.status_code = 200
                mock_response.json.return_value = {
                    "Data": [
                        {"SecurityCode": "600711", "SecurityName": "中矿资源"}
                    ]
                }
                return mock_response

            with patch.object(collector.session, 'get', side_effect=mock_get):
                results = collector.search_stock("中矿资源")
                assert len(results) > 0
                assert results[0]["code"] == "600711"
        else:
            assert code == "600711"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])