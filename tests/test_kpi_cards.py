"""
测试用例 - KPI卡片组件

测试KPI卡片组件的核心逻辑（不测试UI渲染）
"""
import pytest
import sys
import os
from unittest.mock import MagicMock, patch
from datetime import datetime

src_path = os.path.join(os.path.dirname(__file__), '..', 'src')
sys.path.insert(0, os.path.abspath(src_path))

from components.kpi_cards import (
    get_portfolio_metrics,
    create_sparkline
)


class TestGetPortfolioMetrics:
    """测试投资组合指标计算"""

    def test_calculates_total_value_correctly(self):
        """
        测试总资产计算正确
        """
        # 准备
        mock_positions = [
            MagicMock(quantity=100, cost_price=50, current_price=60, asset_type=MagicMock(value='stock')),
            MagicMock(quantity=200, cost_price=30, current_price=25, asset_type=MagicMock(value='stock'))
        ]
        summary = {"total": 16000, "cash": 2000, "stocks": 12000, "funds": 2000, "bonds": 0}

        # 执行
        result = get_portfolio_metrics(mock_positions, summary)

        # 验证
        assert result["total_value"] == 16000
        assert result["cash"] == 2000
        assert result["stocks_value"] == 12000

    def test_calculates_profit_loss_correctly(self):
        """
        测试盈亏计算正确（混合持仓）
        """
        # 准备
        mock_positions = [
            MagicMock(quantity=100, cost_price=50, current_price=60, market_value=6000,
                     profit_loss=1000, profit_loss_pct=20.0, asset_type=MagicMock(value='stock')),
            MagicMock(quantity=200, cost_price=30, current_price=25, market_value=5000,
                     profit_loss=-1000, profit_loss_pct=-16.67, asset_type=MagicMock(value='stock'))
        ]
        summary = {"total": 13000, "cash": 2000, "stocks": 11000, "funds": 0, "bonds": 0}

        # 执行
        result = get_portfolio_metrics(mock_positions, summary, [])

        # 验证
        assert result["profit_loss"] == 0  # 盈亏抵消
        assert abs(result["profit_loss_pct"]) < 0.01  # 收益率接近0

    def test_handles_empty_positions(self):
        """
        测试空持仓列表处理
        """
        # 准备
        positions = []
        summary = {"total": 10000, "cash": 10000, "stocks": 0, "funds": 0, "bonds": 0}

        # 执行
        result = get_portfolio_metrics(positions, summary)

        # 验证
        assert result["total_value"] == 10000
        assert result["profit_loss"] == 0
        assert result["profit_loss_pct"] == 0

    def test_calculates_daily_change(self):
        """
        测试日变动计算
        """
        from models import DailySnapshot

        mock_positions = [
            MagicMock(quantity=100, cost_price=50, current_price=60),
        ]
        summary = {"total": 10000, "cash": 4000, "stocks": 6000, "funds": 0, "bonds": 0}

        # 创建两个快照
        snapshots = [
            DailySnapshot(date="2024-01-01", total_value=9500, cash=4000, stocks=5500, funds=0, bonds=0),
            DailySnapshot(date="2024-01-02", total_value=10000, cash=4000, stocks=6000, funds=0, bonds=0),
        ]

        result = get_portfolio_metrics(mock_positions, summary, snapshots)

        # 验证日变动
        assert result["daily_change"] == 500
        assert result["daily_change_pct"] == 500 / 9500 * 100

    def test_calculates_asset_allocation(self):
        """
        测试资产配置比例计算
        """
        mock_positions = []
        summary = {"total": 20000, "cash": 5000, "stocks": 12000, "funds": 2000, "bonds": 1000}

        result = get_portfolio_metrics(mock_positions, summary)

        # 验证配置比例
        assert result["cash_pct"] == 25.0  # 5000/20000
        assert result["stock_pct"] == 80.0  # 12000/15000
        assert abs(result["fund_pct"] - 13.33) < 0.01  # 2000/15000, 允许浮点误差


class TestCreateSparkline:
    """测试迷你趋势图生成"""

    def test_creates_valid_figure(self):
        """
        测试生成有效的plotly图表
        """
        # 准备
        data = [100, 102, 101, 105, 103, 108, 110]

        # 执行
        fig = create_sparkline(data)

        # 验证
        assert fig is not None
        assert hasattr(fig, 'data')
        assert len(fig.data) == 1

    def test_handles_single_value(self):
        """
        测试单数据点处理
        """
        # 准备
        data = [100]

        # 执行
        fig = create_sparkline(data, color="#ef4444")

        # 验证
        assert fig is not None

    def test_handles_empty_data(self):
        """
        测试空数据处理
        """
        data = []

        fig = create_sparkline(data)

        assert fig is not None
        assert len(fig.data) == 1

    def test_custom_color(self):
        """
        测试自定义颜色
        """
        data = [100, 105, 110]
        custom_color = "#ff0000"

        fig = create_sparkline(data, color=custom_color)

        assert fig is not None
        # 验证颜色设置
        assert fig.data[0].line.color == custom_color


class TestGetPortfolioMetricsEdgeCases:
    """测试边界情况"""

    def test_zero_total_value(self):
        """
        测试总资产为0的情况
        """
        mock_positions = []
        summary = {"total": 0, "cash": 0, "stocks": 0, "funds": 0, "bonds": 0}

        result = get_portfolio_metrics(mock_positions, summary)

        assert result["cash_pct"] == 0
        assert result["stock_pct"] == 0

    def test_zero_invest_value(self):
        """
        测试投资金额为0的情况
        """
        mock_positions = []
        summary = {"total": 1000, "cash": 1000, "stocks": 0, "funds": 0, "bonds": 0}

        result = get_portfolio_metrics(mock_positions, summary)

        assert result["stock_pct"] == 0
        assert result["fund_pct"] == 0

    def test_single_snapshot(self):
        """
        测试只有一个快照的情况（无法计算日变动）
        """
        from models import DailySnapshot

        mock_positions = []
        summary = {"total": 10000, "cash": 10000, "stocks": 0, "funds": 0, "bonds": 0}
        snapshots = [
            DailySnapshot(date="2024-01-01", total_value=10000, cash=10000, stocks=0, funds=0, bonds=0),
        ]

        result = get_portfolio_metrics(mock_positions, summary, snapshots)

        assert result["daily_change"] == 0
        assert result["daily_change_pct"] == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
