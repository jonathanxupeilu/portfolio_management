"""
测试用例 - 数据库操作

测试数据库模块的CRUD操作
"""
import pytest
import sys
import os
import sqlite3
from datetime import datetime
from unittest.mock import patch, MagicMock

src_path = os.path.join(os.path.dirname(__file__), '..', 'src')
sys.path.insert(0, os.path.abspath(src_path))


class TestDatabaseConnection:
    """测试数据库连接"""

    def test_get_db_path_creates_directory(self):
        """
        测试get_db_path会创建数据目录
        """
        from database import get_db_path
        
        path = get_db_path()
        
        # 应该返回.db文件路径
        assert path.endswith('.db')
        # 目录应该存在
        assert os.path.exists(os.path.dirname(path))

    def test_get_connection_returns_connection(self):
        """
        测试get_connection返回有效的数据库连接
        """
        from database import get_connection
        
        with get_connection() as conn:
            # 应该返回sqlite3连接对象
            assert isinstance(conn, sqlite3.Connection)
            # 应该可以执行查询
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            assert result[0] == 1

    def test_get_connection_rollback_on_error(self):
        """
        测试异常时回滚
        """
        from database import get_connection
        
        try:
            with get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("INSERT INTO positions (code, asset_type) VALUES ('TEST999', 'stock')")
                raise Exception("Test error")
        except Exception:
            pass
        
        # 应该回滚，TEST999不存在
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM positions WHERE code = 'TEST999'")
            assert cursor.fetchone() is None


class TestPositionOperations:
    """测试持仓操作"""

    def test_add_position_success(self):
        """
        测试添加持仓成功
        """
        from database import add_position, get_position_by_code
        from models import Position, AssetType
        
        position = Position(
            asset_type=AssetType.STOCK,
            code='TEST001',
            name='Test Stock',
            quantity=100,
            cost_price=10.0,
            current_price=15.0,
            currency='CNY'
        )
        
        position_id = add_position(position)
        
        # 应该返回正整数ID
        assert isinstance(position_id, int)
        assert position_id > 0
        
        # 应该能查询到
        retrieved = get_position_by_code('TEST001')
        assert retrieved is not None
        assert retrieved.code == 'TEST001'
        assert retrieved.name == 'Test Stock'

    def test_get_position_by_code(self):
        """
        测试根据代码获取持仓
        """
        from database import add_position, get_position_by_code
        from models import Position, AssetType
        
        # 添加测试持仓
        position = Position(
            asset_type=AssetType.STOCK,
            code='TEST002',
            name='Test Stock 2',
            quantity=200,
            cost_price=20.0,
            current_price=25.0
        )
        add_position(position)
        
        # 查询
        result = get_position_by_code('TEST002', AssetType.STOCK)
        assert result is not None
        assert result.code == 'TEST002'
        assert result.asset_type == AssetType.STOCK
        
        # 不存在的代码返回None
        result = get_position_by_code('NOTEXIST999')
        assert result is None

    def test_update_position(self):
        """
        测试更新持仓
        """
        from database import add_position, update_position, get_position_by_code
        from models import Position, AssetType
        
        # 添加
        position = Position(
            asset_type=AssetType.STOCK,
            code='TEST003',
            name='Test Stock 3',
            quantity=100,
            cost_price=10.0,
            current_price=15.0
        )
        add_position(position)
        
        # 更新
        position = get_position_by_code('TEST003')
        position.quantity = 200
        position.current_price = 20.0
        result = update_position(position)
        
        assert result is True
        
        # 验证更新
        updated = get_position_by_code('TEST003')
        assert updated.quantity == 200
        assert updated.current_price == 20.0

    def test_delete_position(self):
        """
        测试删除持仓
        """
        from database import add_position, delete_position, get_position_by_code
        from models import Position, AssetType
        
        # 添加
        position = Position(
            asset_type=AssetType.STOCK,
            code='TEST004',
            name='Test Stock 4',
            quantity=100,
            cost_price=10.0,
            current_price=15.0
        )
        add_position(position)
        
        # 获取ID
        pos = get_position_by_code('TEST004')
        
        # 删除
        result = delete_position(pos.id)
        assert result is True
        
        # 验证已删除
        assert get_position_by_code('TEST004') is None

    def test_get_all_positions(self):
        """
        测试获取所有持仓
        """
        from database import add_position, get_all_positions
        from models import Position, AssetType
        
        # 确保至少有一个持仓
        initial_count = len(get_all_positions())
        
        # 添加新持仓
        position = Position(
            asset_type=AssetType.STOCK,
            code=f'TEST005_{initial_count}',
            name='Test Stock 5',
            quantity=100,
            cost_price=10.0
        )
        add_position(position)
        
        # 获取所有
        positions = get_all_positions()
        assert len(positions) == initial_count + 1
        
        # 验证类型
        for pos in positions:
            assert isinstance(pos, Position)

    def test_get_positions_by_type(self):
        """
        测试根据类型获取持仓
        """
        from database import add_position, get_positions_by_type
        from models import Position, AssetType
        
        # 添加不同类型持仓
        stock = Position(code='TEST_STOCK', name='Stock', asset_type=AssetType.STOCK, quantity=100)
        fund = Position(code='TEST_FUND', name='Fund', asset_type=AssetType.FUND, quantity=1000)
        
        add_position(stock)
        add_position(fund)
        
        # 按类型查询
        stocks = get_positions_by_type(AssetType.STOCK)
        funds = get_positions_by_type(AssetType.FUND)
        
        # 验证
        assert all(p.asset_type == AssetType.STOCK for p in stocks)
        assert all(p.asset_type == AssetType.FUND for p in funds)


class TestCashOperations:
    """测试现金操作"""

    def test_get_cash_default(self):
        """
        测试获取现金（默认CNY）
        """
        from database import get_cash
        from models import Cash
        
        cash = get_cash('CNY')
        assert isinstance(cash, Cash)
        assert cash.currency == 'CNY'

    def test_update_cash(self):
        """
        测试更新现金
        """
        from database import update_cash, get_cash
        from models import Cash
        
        cash = Cash(amount=10000.0, currency='CNY')
        result = update_cash(cash)
        
        assert result is True
        
        # 验证
        updated = get_cash('CNY')
        assert updated.amount == 10000.0


class TestOperationLog:
    """测试操作日志"""

    def test_add_operation_log(self):
        """
        测试添加操作日志
        """
        from database import add_operation_log, get_operation_logs
        from models import OperationLog
        
        log = OperationLog(
            asset_code='TEST_LOG',
            asset_name='Test Log',
            operation='BUY',
            quantity=100,
            price=10.0,
            amount=1000.0,
            notes='Test note',
            created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )
        
        log_id = add_operation_log(log)
        assert isinstance(log_id, int)
        assert log_id > 0

    def test_get_operation_logs(self):
        """
        测试获取操作日志
        """
        from database import get_operation_logs
        from models import OperationLog
        
        logs = get_operation_logs(limit=10)
        
        assert isinstance(logs, list)
        # 返回的日志数量不超过限制
        assert len(logs) <= 10
        # 验证类型
        for log in logs:
            assert isinstance(log, OperationLog)


class TestDailySnapshot:
    """测试每日快照"""

    def test_save_daily_snapshot(self):
        """
        测试保存每日快照
        """
        from database import save_daily_snapshot
        from models import DailySnapshot
        
        snapshot = DailySnapshot(
            date=datetime.now().strftime("%Y-%m-%d"),
            total_value=100000.0,
            cash=50000.0,
            bonds=10000.0,
            stocks=30000.0,
            funds=10000.0
        )
        
        result = save_daily_snapshot(snapshot)
        assert result is True

    def test_get_snapshots(self):
        """
        测试获取历史快照
        """
        from database import get_snapshots
        from models import DailySnapshot
        
        snapshots = get_snapshots(days=30)
        
        assert isinstance(snapshots, list)
        # 返回的快照数量不超过限制
        assert len(snapshots) <= 30
        # 验证类型
        for snapshot in snapshots:
            assert isinstance(snapshot, DailySnapshot)


class TestPortfolioSummary:
    """测试投资组合汇总"""

    def test_get_portfolio_summary_structure(self):
        """
        测试汇总数据结构
        """
        from database import get_portfolio_summary
        
        summary = get_portfolio_summary()
        
        # 应该包含必要字段
        assert 'cash' in summary
        assert 'bonds' in summary
        assert 'stocks' in summary
        assert 'funds' in summary
        assert 'total' in summary
        assert 'positions_count' in summary
        
        # 数值应该非负
        assert summary['cash'] >= 0
        assert summary['bonds'] >= 0
        assert summary['stocks'] >= 0
        assert summary['funds'] >= 0
        assert summary['total'] >= 0
        assert summary['positions_count'] >= 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
