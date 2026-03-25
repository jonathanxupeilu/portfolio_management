"""
测试用例 - 妙想自选股管理模块

测试mx_selfselect.py中的功能
"""
import pytest
import sys
import os
from unittest.mock import patch, MagicMock

src_path = os.path.join(os.path.dirname(__file__), '..', 'src')
sys.path.insert(0, os.path.abspath(src_path))


class TestMxSelfSelect:
    """测试妙想自选股管理"""

    def test_init_default(self):
        """
        测试默认初始化
        """
        from mx_selfselect import MxSelfSelect
        
        mx = MxSelfSelect()
        
        assert hasattr(mx, 'session')
        assert hasattr(mx, 'api_key')

    def test_init_with_api_key(self):
        """
        测试带API key初始化
        """
        from mx_selfselect import MxSelfSelect
        
        mx = MxSelfSelect(api_key="test_key")
        
        assert mx.api_key == "test_key"

    def test_get_headers_without_key(self):
        """
        测试无API key时的headers
        """
        from mx_selfselect import MxSelfSelect
        
        mx = MxSelfSelect()
        headers = mx._get_headers()
        
        assert "apikey" not in headers

    def test_get_headers_with_key(self):
        """
        测试有API key时的headers
        """
        from mx_selfselect import MxSelfSelect
        
        mx = MxSelfSelect(api_key="test_key")
        headers = mx._get_headers()
        
        assert headers.get("apikey") == "test_key"

    @patch('mx_selfselect.requests.Session.post')
    def test_get_self_select_success(self, mock_post):
        """
        测试获取自选股成功
        """
        from mx_selfselect import MxSelfSelect
        
        mx = MxSelfSelect(api_key="test_key")
        
        # Mock response - 注意API返回格式
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'status': 0,  # 成功状态
            'data': {
                'allResults': {
                    'result': {
                        'dataList': [
                            {'SECURITY_CODE': '600519', 'SECURITY_SHORT_NAME': '贵州茅台', 'MARKET_SHORT_NAME': 'SH'},
                            {'SECURITY_CODE': '000001', 'SECURITY_SHORT_NAME': '平安银行', 'MARKET_SHORT_NAME': 'SZ'}
                        ]
                    }
                }
            }
        }
        mock_post.return_value = mock_response
        
        result = mx.get_self_select()
        
        assert isinstance(result, dict)
        assert result.get('success') is True
        assert len(result.get('data', [])) == 2

    @patch('mx_selfselect.requests.Session.post')
    def test_get_self_select_failure(self, mock_post):
        """
        测试获取自选股失败
        """
        from mx_selfselect import MxSelfSelect
        
        mx = MxSelfSelect(api_key="test_key")
        
        # Mock 异常
        mock_post.side_effect = Exception("Network error")
        
        result = mx.get_self_select()
        
        # 应该返回空字典或错误信息
        assert isinstance(result, dict)

    @patch('mx_selfselect.requests.Session.post')
    def test_get_self_select_empty_response(self, mock_post):
        """
        测试空响应
        """
        from mx_selfselect import MxSelfSelect
        
        mx = MxSelfSelect(api_key="test_key")
        
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {}
        mock_post.return_value = mock_response
        
        result = mx.get_self_select()
        
        assert isinstance(result, dict)

    @patch('mx_selfselect.requests.Session.post')
    def test_add_stock_success(self, mock_post):
        """
        测试添加自选股成功
        """
        from mx_selfselect import MxSelfSelect
        
        mx = MxSelfSelect(api_key="test_key")
        
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'status': 0,
            'message': '添加成功'
        }
        mock_post.return_value = mock_response
        
        result = mx.add_stock('贵州茅台')
        
        assert isinstance(result, dict)
        assert result.get('success') is True

    @patch('mx_selfselect.requests.Session.post')
    def test_add_stock_failure(self, mock_post):
        """
        测试添加自选股失败
        """
        from mx_selfselect import MxSelfSelect
        
        mx = MxSelfSelect(api_key="test_key")
        
        mock_post.side_effect = Exception("Network error")
        
        result = mx.add_stock('贵州茅台')
        
        assert isinstance(result, dict)

    @patch('mx_selfselect.requests.Session.post')
    def test_remove_stock_success(self, mock_post):
        """
        测试删除自选股成功
        """
        from mx_selfselect import MxSelfSelect
        
        mx = MxSelfSelect(api_key="test_key")
        
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'status': 0,
            'message': '删除成功'
        }
        mock_post.return_value = mock_response
        
        result = mx.remove_stock('贵州茅台')
        
        assert isinstance(result, dict)
        assert result.get('success') is True

    @patch('mx_selfselect.requests.Session.post')
    def test_remove_stock_failure(self, mock_post):
        """
        测试删除自选股失败
        """
        from mx_selfselect import MxSelfSelect
        
        mx = MxSelfSelect(api_key="test_key")
        
        mock_post.side_effect = Exception("Network error")
        
        result = mx.remove_stock('贵州茅台')
        
        assert isinstance(result, dict)


class TestMxSelfSelectEdgeCases:
    """测试边界情况"""

    def test_empty_api_key(self):
        """
        测试空API key
        """
        from mx_selfselect import MxSelfSelect
        
        mx = MxSelfSelect(api_key="")
        
        assert mx.api_key == ""

    @patch.dict(os.environ, {'MX_APIKEY': 'env_key'})
    def test_api_key_from_env(self):
        """
        测试从环境变量读取API key
        """
        from mx_selfselect import MxSelfSelect, MX_API_KEY
        
        # 重新导入以获取环境变量
        import importlib
        import mx_selfselect
        importlib.reload(mx_selfselect)
        
        mx = mx_selfselect.MxSelfSelect()
        
        # 应该使用环境变量中的key
        assert mx.api_key == 'env_key'


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
