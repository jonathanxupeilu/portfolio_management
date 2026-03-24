"""
数据模型定义
"""
from datetime import datetime
from enum import Enum
from typing import Optional
from dataclasses import dataclass, asdict


class AssetType(str, Enum):
    """资产类型"""
    CASH = "cash"           # 现金
    BOND = "bond"           # 债券
    STOCK = "stock"         # 股票
    FUND = "fund"           # 基金


@dataclass
class Position:
    """持仓记录"""
    id: Optional[int] = None
    asset_type: AssetType = AssetType.STOCK
    code: str = ""           # 股票/基金代码
    name: str = ""           # 名称
    quantity: float = 0.0    # 持有数量
    cost_price: float = 0.0  # 成本价
    current_price: float = 0.0  # 当前价
    purchase_date: str = ""  # 买入日期 YYYY-MM-DD
    
    # 扩展指标（股票/基金）
    pe: Optional[float] = None       # 市盈率
    pb: Optional[float] = None       # 市净率
    dividend_yield: Optional[float] = None  # 股息率
    volume: Optional[float] = None   # 成交量
    turnover_rate: Optional[float] = None  # 换手率
    ma5: Optional[float] = None      # 5日均线
    ma30: Optional[float] = None     # 30日均线
    ma55: Optional[float] = None     # 55日均线
    kdj_k: Optional[float] = None    # KDJ K值
    kdj_d: Optional[float] = None    # KDJ D值
    kdj_j: Optional[float] = None    # KDJ J值
    rsi: Optional[float] = None      # RSI 指标
    
    # 债券专用
    yield_rate: Optional[float] = None   # 收益率
    maturity_date: Optional[str] = None  # 到期日
    
    # 现金专用
    currency: str = "CNY"  # 货币类型 (CNY, HKD, USD)

    created_at: str = ""
    updated_at: str = ""

    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if not self.updated_at:
            self.updated_at = self.created_at

    @property
    def market_value(self) -> float:
        """市值（考虑汇率）"""
        # 延迟导入避免循环依赖
        try:
            from collector import get_hkd_cny_rate
            # 如果是港股，转换为人民币
            if self.currency == "HKD":
                rate = get_hkd_cny_rate()
                return self.quantity * self.current_price * rate
        except ImportError:
            pass
        # 人民币或其他货币直接返回
        return self.quantity * self.current_price
    
    @property
    def cost_total(self) -> float:
        """成本总额"""
        return self.quantity * self.cost_price
    
    @property
    def profit_loss(self) -> float:
        """盈亏金额"""
        return self.market_value - self.cost_total
    
    @property
    def profit_loss_pct(self) -> float:
        """盈亏比例"""
        if self.cost_total == 0:
            return 0.0
        return (self.profit_loss / self.cost_total) * 100


@dataclass
class Cash:
    """现金记录"""
    id: Optional[int] = None
    amount: float = 0.0
    currency: str = "CNY"
    description: str = ""
    created_at: str = ""
    updated_at: str = ""
    
    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if not self.updated_at:
            self.updated_at = self.created_at


@dataclass
class OperationLog:
    """操作日志"""
    id: Optional[int] = None
    asset_code: str = ""
    asset_name: str = ""
    operation: str = ""  # buy, sell, add, reduce
    quantity: float = 0.0
    price: float = 0.0
    amount: float = 0.0  # 交易金额
    notes: str = ""
    created_at: str = ""
    
    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@dataclass
class DailySnapshot:
    """每日快照"""
    id: Optional[int] = None
    date: str = ""  # YYYY-MM-DD
    total_value: float = 0.0  # 总市值
    cash: float = 0.0
    bonds: float = 0.0
    stocks: float = 0.0
    funds: float = 0.0
    created_at: str = ""
    
    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")