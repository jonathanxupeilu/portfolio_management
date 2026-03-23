"""
数据库操作模块
"""
import sqlite3
import os
from datetime import datetime
from typing import List, Optional, Dict, Any
from contextlib import contextmanager

from models import Position, Cash, OperationLog, DailySnapshot, AssetType


DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "portfolio.db")


def get_db_path() -> str:
    """获取数据库路径"""
    db_dir = os.path.dirname(DB_PATH)
    if not os.path.exists(db_dir):
        os.makedirs(db_dir)
    return DB_PATH


@contextmanager
def get_connection():
    """获取数据库连接"""
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def init_database():
    """初始化数据库表"""
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # 持仓表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS positions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                asset_type TEXT NOT NULL,
                code TEXT NOT NULL,
                name TEXT,
                quantity REAL DEFAULT 0,
                cost_price REAL DEFAULT 0,
                current_price REAL DEFAULT 0,
                purchase_date TEXT,
                pe REAL,
                pb REAL,
                dividend_yield REAL,
                volume REAL,
                turnover_rate REAL,
                ma5 REAL,
                ma30 REAL,
                ma55 REAL,
                kdj_k REAL,
                kdj_d REAL,
                kdj_j REAL,
                rsi REAL,
                yield_rate REAL,
                maturity_date TEXT,
                currency TEXT DEFAULT 'CNY',
                created_at TEXT,
                updated_at TEXT,
                UNIQUE(code, asset_type)
            )
        """)
        
        # 现金表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS cash (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                amount REAL DEFAULT 0,
                currency TEXT DEFAULT 'CNY',
                description TEXT,
                created_at TEXT,
                updated_at TEXT
            )
        """)
        
        # 操作日志表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS operation_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                asset_code TEXT,
                asset_name TEXT,
                operation TEXT,
                quantity REAL,
                price REAL,
                amount REAL,
                notes TEXT,
                created_at TEXT
            )
        """)
        
        # 每日快照表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS daily_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT UNIQUE,
                total_value REAL,
                cash REAL,
                bonds REAL,
                stocks REAL,
                funds REAL,
                created_at TEXT
            )
        """)


# ==================== 持仓操作 ====================

def add_position(position: Position) -> int:
    """添加持仓"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO positions 
            (asset_type, code, name, quantity, cost_price, current_price, 
             purchase_date, pe, pb, dividend_yield, volume, turnover_rate,
             ma5, ma30, ma55, kdj_k, kdj_d, kdj_j, rsi, 
             yield_rate, maturity_date, currency, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            position.asset_type.value, position.code, position.name,
            position.quantity, position.cost_price, position.current_price,
            position.purchase_date, position.pe, position.pb, position.dividend_yield,
            position.volume, position.turnover_rate, position.ma5, position.ma30, position.ma55,
            position.kdj_k, position.kdj_d, position.kdj_j, position.rsi,
            position.yield_rate, position.maturity_date, position.currency,
            position.created_at, position.updated_at
        ))
        return cursor.lastrowid


def update_position(position: Position) -> bool:
    """更新持仓"""
    position.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE positions SET
                name = ?, quantity = ?, cost_price = ?, current_price = ?,
                purchase_date = ?, pe = ?, pb = ?, dividend_yield = ?,
                volume = ?, turnover_rate = ?, ma5 = ?, ma30 = ?, ma55 = ?,
                kdj_k = ?, kdj_d = ?, kdj_j = ?, rsi = ?,
                yield_rate = ?, maturity_date = ?, currency = ?, updated_at = ?
            WHERE id = ?
        """, (
            position.name, position.quantity, position.cost_price, position.current_price,
            position.purchase_date, position.pe, position.pb, position.dividend_yield,
            position.volume, position.turnover_rate, position.ma5, position.ma30, position.ma55,
            position.kdj_k, position.kdj_d, position.kdj_j, position.rsi,
            position.yield_rate, position.maturity_date, position.currency,
            position.updated_at, position.id
        ))
        return cursor.rowcount > 0


def delete_position(position_id: int) -> bool:
    """删除持仓"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM positions WHERE id = ?", (position_id,))
        return cursor.rowcount > 0


def get_all_positions() -> List[Position]:
    """获取所有持仓"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM positions ORDER BY asset_type, code")
        rows = cursor.fetchall()
        return [Position(**dict(row)) for row in rows]


def get_position_by_code(code: str, asset_type: AssetType = None) -> Optional[Position]:
    """根据代码获取持仓"""
    with get_connection() as conn:
        cursor = conn.cursor()
        if asset_type:
            cursor.execute(
                "SELECT * FROM positions WHERE code = ? AND asset_type = ?",
                (code, asset_type.value)
            )
        else:
            cursor.execute("SELECT * FROM positions WHERE code = ?", (code,))
        row = cursor.fetchone()
        return Position(**dict(row)) if row else None


def get_positions_by_type(asset_type: AssetType) -> List[Position]:
    """根据类型获取持仓"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM positions WHERE asset_type = ? ORDER BY code",
            (asset_type.value,)
        )
        rows = cursor.fetchall()
        return [Position(**dict(row)) for row in rows]


# ==================== 现金操作 ====================

def get_cash(currency: str = "CNY") -> Cash:
    """获取现金余额"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM cash WHERE currency = ?", (currency,))
        row = cursor.fetchone()
        return Cash(**dict(row)) if row else Cash(currency=currency)


def update_cash(cash: Cash) -> bool:
    """更新现金"""
    cash.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO cash (id, amount, currency, description, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (cash.id, cash.amount, cash.currency, cash.description, cash.created_at, cash.updated_at))
        return True


# ==================== 操作日志 ====================

def add_operation_log(log: OperationLog) -> int:
    """添加操作日志"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO operation_logs 
            (asset_code, asset_name, operation, quantity, price, amount, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            log.asset_code, log.asset_name, log.operation,
            log.quantity, log.price, log.amount, log.notes, log.created_at
        ))
        return cursor.lastrowid


def get_operation_logs(limit: int = 50) -> List[OperationLog]:
    """获取操作日志"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM operation_logs ORDER BY created_at DESC LIMIT ?",
            (limit,)
        )
        rows = cursor.fetchall()
        return [OperationLog(**dict(row)) for row in rows]


# ==================== 每日快照 ====================

def save_daily_snapshot(snapshot: DailySnapshot) -> bool:
    """保存每日快照"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO daily_snapshots 
            (date, total_value, cash, bonds, stocks, funds, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            snapshot.date, snapshot.total_value, snapshot.cash,
            snapshot.bonds, snapshot.stocks, snapshot.funds, snapshot.created_at
        ))
        return True


def get_snapshots(days: int = 30) -> List[DailySnapshot]:
    """获取历史快照"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM daily_snapshots 
            ORDER BY date DESC LIMIT ?
        """, (days,))
        rows = cursor.fetchall()
        return [DailySnapshot(**dict(row)) for row in rows]


# ==================== 统计汇总 ====================

def get_portfolio_summary() -> Dict[str, Any]:
    """获取投资组合汇总"""
    positions = get_all_positions()
    cash = get_cash()
    
    summary = {
        "cash": cash.amount,
        "bonds": 0.0,
        "stocks": 0.0,
        "funds": 0.0,
        "total": cash.amount,
        "positions_count": len(positions)
    }
    
    for pos in positions:
        value = pos.market_value
        if pos.asset_type == AssetType.BOND:
            summary["bonds"] += value
        elif pos.asset_type == AssetType.STOCK:
            summary["stocks"] += value
        elif pos.asset_type == AssetType.FUND:
            summary["funds"] += value
        summary["total"] += value
    
    return summary


# 初始化数据库
init_database()