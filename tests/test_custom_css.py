"""
测试用例 - 自定义CSS样式

测试CSS生成逻辑
"""
import pytest
import sys
import os

src_path = os.path.join(os.path.dirname(__file__), '..', 'src')
sys.path.insert(0, os.path.abspath(src_path))


class TestCustomCSS:
    """测试自定义CSS"""

    def test_get_custom_css_returns_string(self):
        """
        测试get_custom_css返回字符串
        """
        from styles.custom_css import get_custom_css

        css = get_custom_css()

        assert isinstance(css, str)
        assert len(css) > 0

    def test_get_custom_css_contains_root_variables(self):
        """
        测试CSS包含根变量
        """
        from styles.custom_css import get_custom_css

        css = get_custom_css()

        # 应该包含CSS变量定义
        assert ':root' in css
        assert '--primary' in css
        assert '--success' in css
        assert '--danger' in css

    def test_get_custom_css_contains_primary_color(self):
        """
        测试包含主色调
        """
        from styles.custom_css import get_custom_css

        css = get_custom_css()

        # 冷色调主题的主色
        assert '#3b82f6' in css or '#1e40af' in css or '#60a5fa' in css

    def test_get_custom_css_contains_layout_styles(self):
        """
        测试包含布局样式
        """
        from styles.custom_css import get_custom_css

        css = get_custom_css()

        # 应该包含布局相关样式
        assert '.stApp' in css or 'stApp' in css
        assert 'background-color' in css

    def test_get_custom_css_contains_button_styles(self):
        """
        测试包含按钮样式
        """
        from styles.custom_css import get_custom_css

        css = get_custom_css()

        # 应该包含按钮样式
        assert '.stButton' in css or 'button' in css.lower()

    def test_get_custom_css_contains_card_styles(self):
        """
        测试包含卡片样式
        """
        from styles.custom_css import get_custom_css

        css = get_custom_css()

        # 应该包含卡片相关样式
        assert 'card' in css.lower() or 'border-radius' in css


class TestGetKpiCardCss:
    """测试KPI卡片CSS"""

    def test_get_kpi_card_css_returns_string(self):
        """
        测试返回字符串
        """
        from styles.custom_css import get_kpi_card_css

        css = get_kpi_card_css()

        assert isinstance(css, str)
        assert len(css) > 0

    def test_get_kpi_card_css_contains_card_class(self):
        """
        测试包含KPI卡片类
        """
        from styles.custom_css import get_kpi_card_css

        css = get_kpi_card_css()

        assert '.kpi-card' in css or 'kpi-card' in css


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
