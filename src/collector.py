"""
东方财富数据收集器
用于获取股票/基金的行情数据、财务指标和技术指标
"""
import os
import json
import time
import requests
import yfinance as yf
import pandas as pd
from typing import Dict, Optional, List
from datetime import datetime

# 延迟导入 pandas_ta，捕获导入错误
try:
    import pandas_ta as ta
except ImportError:
    ta = None


# 汇率缓存
_EXCHANGE_RATE_CACHE = {"hkd_cny": None, "updated_at": None}
_EXCHANGE_RATE_CACHE_TTL = 3600  # 缓存1小时


def get_hkd_cny_rate() -> float:
    """
    获取港币兑人民币汇率

    使用Yahoo Finance获取实时汇率
    缓存1小时，避免频繁请求
    """
    global _EXCHANGE_RATE_CACHE

    now = datetime.now().timestamp()
    cached = _EXCHANGE_RATE_CACHE["hkd_cny"]
    updated_at = _EXCHANGE_RATE_CACHE["updated_at"]

    # 检查缓存是否有效
    if cached is not None and updated_at is not None:
        if now - updated_at < _EXCHANGE_RATE_CACHE_TTL:
            return cached

    try:
        # 使用Yahoo Finance获取汇率
        ticker = yf.Ticker("HKDCNY=X")
        rate = ticker.history(period="1d")

        if not rate.empty:
            hkd_cny = float(rate["Close"].iloc[-1])
            _EXCHANGE_RATE_CACHE["hkd_cny"] = hkd_cny
            _EXCHANGE_RATE_CACHE["updated_at"] = now
            print(f"获取港币汇率: 1 HKD = {hkd_cny:.4f} CNY")
            return hkd_cny
    except Exception as e:
        print(f"获取汇率失败，使用默认值: {e}")

    # 默认汇率
    default_rate = 0.92
    _EXCHANGE_RATE_CACHE["hkd_cny"] = default_rate
    _EXCHANGE_RATE_CACHE["updated_at"] = now
    return default_rate


# API 配置 - 优先从配置文件读取
try:
    from config import LIXINGER_TOKEN, EASTMONEY_API_KEY
except ImportError:
    LIXINGER_TOKEN = os.getenv("LIXINGER_TOKEN", "")
    EASTMONEY_API_KEY = os.getenv("EASTMONEY_API_KEY", "")


def _fetch_stock_name(code: str) -> str:
    """获取股票名称（兼容不同导入方式）"""
    try:
        from .stock_names import get_stock_name as _gn
    except ImportError:
        from stock_names import get_stock_name as _gn

    # 首先尝试原始代码
    name = _gn(code)
    if name:
        return name

    # 如果是港股代码（4位或5位数字），尝试转换后查找
    if code.isdigit():
        if len(code) == 4:
            # 尝试5位
            name = _gn('0' + code)
        elif len(code) == 5:
            # 尝试4位
            name = _gn(code[1:])

    return name or ""


def _fetch_stock_names_dict() -> Dict:
    """获取股票名称映射（兼容不同导入方式）"""
    try:
        from .stock_names import STOCK_NAMES as _sn
    except ImportError:
        from stock_names import STOCK_NAMES as _sn
    return _sn
BASE_URL = "https://mkapi2.dfcfs.com/finskillshub/api/claw"
LIXINGER_URL = "https://open.lixinger.com/api/cn/company/fundamental/non_financial"
LIXINGER_HK_URL = "https://open.lixinger.com/api/hk/company/fundamental/non_financial"


class EastMoneyCollector:
    """东方财富数据收集器"""
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key or EASTMONEY_API_KEY
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
    
    def _get_headers(self) -> Dict:
        """获取请求头"""
        headers = {}
        if self.api_key:
            headers["x-api-key"] = self.api_key
        return headers
    
    def get_market_data(self, stock: str, indicators: List[str] = None) -> Dict:
        """
        获取行情数据
        
        Args:
            stock: 股票代码 (如: 600519, 000858)
            indicators: 指标列表
            
        Returns:
            行情数据字典
        """
        if not indicators:
            indicators = ["最新价", "涨跌幅", "成交量", "成交额", "换手率", "总市值", "流通市值"]
        
        payload = {
            "stock": stock,
            "indicators": indicators
        }
        
        try:
            response = self.session.post(
                f"{BASE_URL}/query",
                json=payload,
                headers=self._get_headers(),
                timeout=10
            )
            if response.status_code == 200:
                return response.json()
        except Exception as e:
            print(f"获取行情数据失败: {e}")
        
        return {}
    
    def get_financial_data(self, stock: str, indicators: List[str] = None) -> Dict:
        """
        获取财务数据
        
        Args:
            stock: 股票代码
            indicators: 指标列表
            
        Returns:
            财务数据字典
        """
        if not indicators:
            indicators = ["市盈率", "市净率", "股息率", "总资产", "净资产", "净利润"]
        
        payload = {
            "stock": stock,
            "indicators": indicators
        }
        
        try:
            response = self.session.post(
                f"{BASE_URL}/query",
                json=payload,
                headers=self._get_headers(),
                timeout=10
            )
            if response.status_code == 200:
                return response.json()
        except Exception as e:
            print(f"获取财务数据失败: {e}")
        
        return {}
    
    def get_stock_quote(self, stock: str) -> Dict:
        """
        获取股票完整行情
        
        Args:
            stock: 股票代码
            
        Returns:
            包含行情、财务、技术指标的完整数据
        """
        result = {
            "code": stock,
            "name": "",
            "current_price": 0.0,
            "change_pct": 0.0,
            "volume": 0.0,
            "turnover_rate": 0.0,
            "pe": None,
            "pb": None,
            "dividend_yield": None,
            "ma5": None,
            "ma30": None,
            "ma55": None,
            "kdj_k": None,
            "kdj_d": None,
            "kdj_j": None,
            "rsi": None,
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        # 尝试从东方财富获取数据
        try:
            # 尝试使用免费接口
            url = f"https://push2.eastmoney.com/api/qt/stock/get"
            params = {
                "ut": "fa5fd1943c7b386f172d6893dbfba10b",
                "invt": "2",
                "fltt": "2",
                "fields": "f43,f44,f45,f46,f47,f48,f50,f51,f52,f55,f57,f58,f59,f60,f116,f117,f162,f167,f168,f169,f170,f171,f173,f177",
                "secid": self._get_secid(stock)
            }
            
            response = self.session.get(url, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                if data.get("data"):
                    stock_data = data["data"]
                    result["current_price"] = stock_data.get("f43", 0) / 100  # 最新价（元）
                    result["change_pct"] = stock_data.get("f44", 0) / 100     # 涨跌幅
                    result["volume"] = stock_data.get("f45", 0)               # 成交量
                    # 换手率处理 - 尝试不同的除数直到值在合理范围内
                    turnover_raw = stock_data.get("f48", 0)
                    if turnover_raw and turnover_raw > 0:
                        # 尝试不同除数，找到合理的换手率值
                        for divisor in [100, 1000, 10000, 100000, 1000000]:
                            turnover_rate = turnover_raw / divisor
                            if 0 < turnover_rate < 100:  # 合理范围
                                result["turnover_rate"] = turnover_rate
                                break
                        else:
                            # 如果所有除数都不合适，使用默认处理
                            result["turnover_rate"] = min(turnover_raw / 10000, 100)
                    else:
                        result["turnover_rate"] = None
                    result["pe"] = stock_data.get("f162")                     # 市盈率
                    result["pb"] = stock_data.get("f167")                     # 市净率
                    result["dividend_yield"] = stock_data.get("f168")         # 股息率
                    
                    # 股票名称：优先用 API，否则用本地映射表
                    api_name = stock_data.get("f58", "")
                    if api_name:
                        result["name"] = api_name
                    else:
                        _fetch_stock_name(code)
                        result["name"] = _fetch_stock_name(stock)
            else:
                # API 无数据，使用本地映射
                _fetch_stock_name(code)
                result["name"] = _fetch_stock_name(stock)
        except Exception as e:
            print(f"获取股票行情失败 {stock}: {e}")
            # API 失败时使用本地映射
            _fetch_stock_name(code)
            result["name"] = _fetch_stock_name(stock)

        return result
    
    def _get_secid(self, stock: str) -> str:
        """获取市场代码"""
        stock = stock.strip()

        # 港股处理 (5位数字，如 0700, 09988)
        if len(stock) == 5 and stock.isdigit():
            return f"116.{stock}"  # 港股

        # ，美股处理
        if "." in stock:
            return f"106.{stock}"  # 港股（带.HK后缀）

        # A股处理
        if stock.startswith("6"):
            return f"1.{stock}"  # 上海
        elif stock.startswith(("0", "3")):
            return f"0.{stock}"  # 深圳
        elif stock.startswith("8") or stock.startswith("4"):
            return f"0.{stock}"  # 北交所
        return f"1.{stock}"  # 默认上海
    
    def get_fund_quote(self, fund_code: str) -> Dict:
        """
        获取基金行情
        
        Args:
            fund_code: 基金代码
            
        Returns:
            基金行情数据
        """
        result = {
            "code": fund_code,
            "name": "",
            "current_price": 0.0,
            "change_pct": 0.0,
            "pe": None,
            "pb": None,
            "dividend_yield": None,
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        try:
            url = "https://fund.eastmoney.com/pingzhongdata"
            params = {"v": int(time.time() * 1000)}
            response = self.session.get(
                f"{url}/{fund_code}.js",
                params=params,
                timeout=10
            )
            
            if response.status_code == 200:
                text = response.text
                # 解析基金名称
                if "fundName" in text:
                    import re
                    name_match = re.search(r'fundName\s*=\s*["\']([^"\']+)["\']', text)
                    if name_match:
                        result["name"] = name_match.group(1)
                        
        except Exception as e:
            print(f"获取基金行情失败 {fund_code}: {e}")
        
        return result
    
    def batch_get_quotes(self, stocks: List[str]) -> Dict[str, Dict]:
        """
        批量获取股票行情
        
        Args:
            stocks: 股票代码列表
            
        Returns:
            股票代码到行情数据的映射
        """
        results = {}
        for stock in stocks:
            results[stock] = self.get_stock_quote(stock)
            time.sleep(0.3)  # 避免请求过快
        return results

    def search_stock(self, keyword: str) -> List[Dict]:
        """
        根据关键字搜索股票

        Args:
            keyword: 股票名称或代码

        Returns:
            匹配的股票列表 [{"code": "000001", "name": "平安银行"}, ...]
        """
        results = []
        try:
            # 使用东方财富搜索API
            url = "https://searchapi.eastmoney.com/api/suggest/get"
            params = {
                "input": keyword,
                "type": 14,
                "token": "D43BF722C8E33BDC906FB84D85E326E8",
                "count": 5
            }
            response = self.session.get(url, params=params, timeout=5)
            if response.status_code == 200:
                data = response.json()
                if data.get("Data"):
                    for item in data.get("Data", []):
                        code = item.get("SecurityCode", "")
                        name = item.get("SecurityName", "")
                        if code and name:
                            results.append({"code": code, "name": name})
        except Exception as e:
            print(f"股票搜索失败: {e}")

        # 如果API搜索失败，尝试本地映射表模糊匹配
        if not results:
            _fetch_stock_names_dict()
            keyword_lower = keyword.lower()
            for code, name in _fetch_stock_names_dict().items():
                if keyword_lower in name.lower():
                    results.append({"code": code, "name": name})

        return results


# 备用：使用 Yahoo Finance
class YahooFinanceCollector:
    """Yahoo Finance 数据收集器（备用）"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
    
    def get_quote(self, symbol: str) -> Dict:
        """
        获取股票行情
        
        Args:
            symbol: 股票代码 (如: 600519.SS, 000858.SZ)
            
        Returns:
            行情数据
        """
        # 转换代码格式
        if symbol.isdigit():
            if symbol.startswith("6"):
                symbol = f"{symbol}.SS"  # 上海
            elif symbol.startswith(("0", "3")):
                symbol = f"{symbol}.SZ"  # 深圳
        
        result = {
            "code": symbol,
            "current_price": 0.0,
            "change_pct": 0.0,
            "volume": 0.0,
            "pe": None,
            "pb": None,
            "dividend_yield": None
        }
        
        try:
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
            params = {
                "interval": "1d",
                "range": "5d"
            }
            response = self.session.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "chart" in data and "result" in data["chart"]:
                    result_data = data["chart"]["result"][0]
                    meta = result_data.get("meta", {})
                    result["current_price"] = meta.get("regularMarketPrice", 0)
                    
        except Exception as e:
            print(f"获取 Yahoo Finance 行情失败 {symbol}: {e}")

        return result

    def get_stock_quote(self, stock_code: str) -> Dict:
        """
        获取股票完整行情（兼容接口）

        Args:
            stock_code: 股票代码 (如: 600519, 000858)

        Returns:
            包含行情数据的字典，格式与其他collector兼容
        """
        # 清理代码
        code = stock_code.replace('.SH', '').replace('.SZ', '').strip()

        # 调用get_quote获取数据
        quote = self.get_quote(code)

        # 转换为统一格式
        result = {
            "code": stock_code,
            "name": "",
            "current_price": quote.get("current_price", 0.0),
            "change_pct": quote.get("change_pct", 0.0),
            "volume": quote.get("volume", 0.0),
            "turnover_rate": 0.0,
            "pe": quote.get("pe"),
            "pb": quote.get("pb"),
            "dividend_yield": quote.get("dividend_yield"),
            "ma5": None,
            "ma30": None,
            "ma55": None,
            "kdj_k": None,
            "kdj_d": None,
            "kdj_j": None,
            "rsi": None,
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        return result


class LixingerCollector:
    """理杏仁数据收集器 - 提供更准确的基本面数据"""

    def __init__(self, token: str = None):
        self.token = token or LIXINGER_TOKEN
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
            "Accept-Encoding": "gzip, deflate",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
        self._valid_token = None  # 缓存token验证结果

    def _validate_token(self) -> bool:
        """验证理杏仁token是否有效（不管是否有交易数据）"""
        if self._valid_token is not None:
            return self._valid_token

        if not self.token:
            self._valid_token = False
            return False

        try:
            # 测试token是否有效，不依赖是否有交易数据
            # 使用一个肯定能返回数据的日期（工作日）
            latest_date = self._get_latest_trading_date()
            payload = {
                "date": latest_date,
                "stockCodes": ["600519"],  # 测试用贵州茅台
                "metricsList": ["sp"],
                "token": self.token
            }

            response = self.session.post(LIXINGER_URL, json=payload, timeout=5)
            if response.status_code == 200:
                data = response.json()
                # 改为检查API是否正常响应（返回200），不检查是否有数据
                # 因为周末没有交易数据是正常的
                self._valid_token = data.get("success") is not False
            else:
                self._valid_token = False
        except Exception:
            self._valid_token = False

        return self._valid_token

    def _get_latest_trading_date(self) -> str:
        """获取最近的有效交易日（排除周末和节假日）"""
        from datetime import timedelta
        today = datetime.now()
        # 尝试最近5天
        for i in range(5):
            check_date = today - timedelta(days=i)
            weekday = check_date.weekday()
            # 0-4 是周一到周五
            if weekday < 5:
                return check_date.strftime("%Y-%m-%d")
        return today.strftime("%Y-%m-%d")

    def _get_previous_trading_date(self, from_date: str, days_back: int = 1) -> str:
        """获取指定日期之前的第N个交易日"""
        from datetime import timedelta
        dt = datetime.strptime(from_date, "%Y-%m-%d")

        for i in range(days_back, days_back + 10):  # 最多尝试10天
            check_date = dt - timedelta(days=i)
            if check_date.weekday() < 5:  # 周一到周五
                return check_date.strftime("%Y-%m-%d")

        return from_date  #  fallback

    def _fetch_stock_data(self, stock_code: str, trading_date: str) -> List[Dict]:
        """请求理杏仁API获取股票数据"""
        payload = {
            "date": trading_date,
            "stockCodes": [stock_code],
            "metricsList": [
                "sp",      # 股价
                "spc",     # 涨跌幅
                "pe_ttm",  # 市盈率TTM
                "pb",      # 市净率
                "dyr",     # 股息率
                "mc",      # 市值
                "tv",      # 成交量
                "to_r"     # 换手率
            ],
            "token": self.token
        }

        response = self.session.post(
            LIXINGER_URL,
            json=payload,
            timeout=15
        )

        if response.status_code == 200:
            data = response.json()
            if data.get("code") == 1 and data.get("data"):
                return data["data"]

        return []

    def _is_hk_stock(self, code: str) -> bool:
        """判断是否为港股"""
        code = code.replace('.HK', '').strip()
        # 港股代码是5位数字（如 0700, 09988）
        return len(code) == 5 and code.isdigit()

    def get_stock_quote(self, stock_code: str) -> Dict:
        """
        获取股票行情和基本面数据

        Args:
            stock_code: 股票代码 (如: 600519, 000858, 0700.HK)

        Returns:
            包含行情和基本面数据的字典
        """
        # 港股使用理杏仁港股API
        if self._is_hk_stock(stock_code):
            return self._get_hk_quote(stock_code)

        # 清理股票代码
        code = stock_code.replace('.SH', '').replace('.SZ', '').strip()

        result = {
            "code": stock_code,
            "name": "",
            "current_price": 0.0,
            "change_pct": 0.0,
            "volume": 0.0,
            "turnover_rate": 0.0,
            "pe": None,
            "pb": None,
            "dividend_yield": None,
            "market_cap": None,  # 市值
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        # 首先验证token是否有效
        if not self._validate_token():
            print(f"理杏仁token无效或无数据权限，跳过 {stock_code}")
            _fetch_stock_name(code)
            result["name"] = _fetch_stock_name(code)
            return result

        try:
            # 请求理杏仁API (A股)，使用最近交易日
            # 如果当天无数据，回退到上一个交易日
            trading_date = self._get_latest_trading_date()
            stock_data = None

            # 尝试获取数据，最多回退5个交易日
            for i in range(5):
                date_to_try = self._get_previous_trading_date(trading_date, i) if i > 0 else trading_date
                data_list = self._fetch_stock_data(code, date_to_try)

                if data_list and len(data_list) > 0:
                    stock_data = data_list[0]
                    print(f"理杏仁API获取 {stock_code} 数据成功: {date_to_try}")
                    break

                if i == 0:
                    print(f"理杏仁API {trading_date} 无数据，尝试回退...")

            if stock_data:
                result["current_price"] = stock_data.get("sp", 0)
                result["change_pct"] = stock_data.get("spc", 0)
                result["volume"] = stock_data.get("tv", 0)
                result["turnover_rate"] = (stock_data.get("to_r", 0) or 0) * 100  # 转换为百分比
                result["pe"] = stock_data.get("pe_ttm")
                result["pb"] = stock_data.get("pb")
                result["dividend_yield"] = (stock_data.get("dyr") or 0) * 100   # 转换为百分比
                result["market_cap"] = stock_data.get("mc")

            # 获取股票名称（从本地映射）
            _fetch_stock_name(code)
            result["name"] = _fetch_stock_name(code)

        except Exception as e:
            print(f"获取理杏仁数据失败 {stock_code}: {e}")
            _fetch_stock_name(code)
            result["name"] = _fetch_stock_name(code)

        return result

    def _get_hk_quote(self, stock_code: str) -> Dict:
        """获取港股行情（使用理杏仁港股API）"""
        # 清理代码，保存原始代码用于名称查询
        original_code = stock_code.replace('.HK', '').strip()
        code = original_code

        # 关键修复：港股代码需要5位数字（如00883而不是0883）
        if len(code) == 4 and code.isdigit():
            code = '0' + code

        result = {
            "code": stock_code,
            "name": "",
            "current_price": 0.0,
            "change_pct": 0.0,
            "volume": 0.0,
            "turnover_rate": 0.0,
            "pe": None,
            "pb": None,
            "dividend_yield": None,
            "market_cap": None,
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        try:
            # 使用最近有数据的交易日
            trading_date = self._get_previous_trading_date("2026-03-23", 0)
            payload = {
                "date": trading_date,
                "stockCodes": [code],
                "metricsList": ["sp", "spc", "pe_ttm", "pb", "dyr", "mc", "tv", "to_r"],
                "token": self.token
            }

            response = self.session.post(LIXINGER_HK_URL, json=payload, timeout=15)

            if response.status_code == 200:
                data = response.json()
                if data.get("code") == 1 and data.get("data"):
                    stock_data = data["data"][0]
                    result["current_price"] = stock_data.get("sp", 0)
                    result["change_pct"] = stock_data.get("spc", 0)
                    result["volume"] = stock_data.get("tv", 0)
                    result["turnover_rate"] = (stock_data.get("to_r", 0) or 0) * 100  # 转换为百分比
                    result["pe"] = stock_data.get("pe_ttm")
                    result["pb"] = stock_data.get("pb")
                    result["dividend_yield"] = (stock_data.get("dyr") or 0) * 100   # 转换为百分比
                    result["market_cap"] = stock_data.get("mc")

                    # 获取股票名称：优先使用原始代码（4位）
                    name = _fetch_stock_name(original_code)
                    if not name:
                        # 如果没有，尝试5位代码
                        name = _fetch_stock_name(code)
                    result["name"] = name
                else:
                    # 获取股票名称
                    result["name"] = _fetch_stock_name(original_code) or _fetch_stock_name(code)
            else:
                result["name"] = _fetch_stock_name(original_code) or _fetch_stock_name(code)

        except Exception as e:
            print(f"获取理杏仁港股数据失败 {stock_code}: {e}")
            result["name"] = _fetch_stock_name(original_code) or _fetch_stock_name(code)

        return result

    def batch_get_quotes(self, stock_codes: List[str]) -> Dict[str, Dict]:
        """
        批量获取股票数据（最多100只）

        Args:
            stock_codes: 股票代码列表

        Returns:
            股票代码到行情数据的映射
        """
        # 清理代码
        codes = [c.replace('.SH', '').replace('.SZ', '').strip() for c in stock_codes]

        result = {code: {"code": code, "name": "", "current_price": 0} for code in stock_codes}

        try:
            # 使用最近交易日
            trading_date = self._get_latest_trading_date()
            payload = {
                "date": trading_date,
                "stockCodes": codes,
                "metricsList": ["sp", "spc", "pe_ttm", "pb", "dyr", "mc", "tv", "to_r"],
                "token": self.token
            }

            response = self.session.post(LIXINGER_URL, json=payload, timeout=30)

            if response.status_code == 200:
                data = response.json()
                if data.get("code") == 1 and data.get("data"):
                    for stock_data in data["data"]:
                        original_code = stock_data.get("stockCode", "")
                        # 尝试匹配原始代码
                        matched = False
                        for orig in stock_codes:
                            if orig.replace('.SH', '').replace('.SZ', '').strip() == original_code:
                                result[orig] = {
                                    "code": original_code,
                                    "name": "",
                                    "current_price": stock_data.get("sp", 0),
                                    "change_pct": stock_data.get("spc", 0),
                                    "volume": stock_data.get("tv", 0),
                                    "turnover_rate": (stock_data.get("to_r", 0) or 0) * 100,
                                    "pe": stock_data.get("pe_ttm"),
                                    "pb": stock_data.get("pb"),
                                    "dividend_yield": (stock_data.get("dyr") or 0) * 100,
                                    "market_cap": stock_data.get("mc"),
                                }
                                matched = True
                                break
                        if not matched:
                            result[original_code] = {
                                "code": original_code,
                                "name": "",
                                "current_price": stock_data.get("sp", 0),
                                "change_pct": stock_data.get("spc", 0),
                                "volume": stock_data.get("tv", 0),
                                "turnover_rate": (stock_data.get("to_r", 0) or 0) * 100,
                                "pe": stock_data.get("pe_ttm"),
                                "pb": stock_data.get("pb"),
                                "dividend_yield": (stock_data.get("dyr") or 0) * 100,
                                "market_cap": stock_data.get("mc"),
                            }

        except Exception as e:
            print(f"批量获取理杏仁数据失败: {e}")

        return result


class TechnicalIndicator:
    """技术指标计算器"""

    @staticmethod
    def _convert_stock_code(stock: str) -> str:
        """
        将股票代码转换为Yahoo Finance格式
        A股: 600519 -> 600519.SS, 000858.SZ
        港股: 00700 -> 0700.HK, 09988 -> 9988.HK (Yahoo Finance使用4位代码)
        """
        stock = stock.strip()

        # 去掉 .SH/.SZ/.HK 后缀
        code = stock.replace('.SH', '').replace('.SZ', '').replace('.HK', '')

        # 港股处理 (5位数字)
        if len(code) == 5 and code.isdigit():
            # 00700 -> 0700, 09988 -> 9988
            # 移除前导0
            normalized = code.lstrip('0')
            # 确保至少4位
            if len(normalized) < 4:
                normalized = '0' * (4 - len(normalized)) + normalized
            return f"{normalized}.HK"

        # A股
        if code.startswith('6'):
            return f"{code}.SS"  # 上海
        elif code.startswith(('0', '3')):
            return f"{code}.SZ"  # 深圳
        else:
            return f"{code}.SS"

    @staticmethod
    def get_indicators(stock: str, period: str = "3mo") -> Dict:
        """
        获取技术指标

        Args:
            stock: 股票代码 (如: 600519, 000858, 0700)
            period: 时间周期 (1mo, 3mo, 6mo, 1y)

        Returns:
            包含技术指标的字典
        """
        result = {
            "ma5": None,
            "ma10": None,
            "ma20": None,
            "ma60": None,
            "rsi": None,
            "macd": None,
            "macd_signal": None,
            "macd_hist": None,
            "kdj_k": None,
            "kdj_d": None,
            "kdj_j": None,
            "bb_upper": None,
            "bb_middle": None,
            "bb_lower": None,
            "atr": None,
        }

        if ta is None:
            print(f"pandas_ta 未安装，无法计算技术指标 {stock}")
            return result

        try:
            yahoo_code = TechnicalIndicator._convert_stock_code(stock)
            ticker = yf.Ticker(yahoo_code)

            # 获取历史数据
            hist = ticker.history(period=period)
            if hist.empty or len(hist) < 20:
                return result

            close = hist['Close']

            # 计算MA
            result["ma5"] = round(ta.sma(close, length=5).iloc[-1], 2) if len(close) >= 5 else None
            result["ma10"] = round(ta.sma(close, length=10).iloc[-1], 2) if len(close) >= 10 else None
            result["ma20"] = round(ta.sma(close, length=20).iloc[-1], 2) if len(close) >= 20 else None
            result["ma60"] = round(ta.sma(close, length=60).iloc[-1], 2) if len(close) >= 60 else None

            # 计算RSI
            rsi = ta.rsi(close, length=14)
            result["rsi"] = round(rsi.iloc[-1], 2) if not rsi.iloc[-1] is None else None

            # 计算MACD
            macd = ta.macd(close)
            if macd is not None and not macd.empty:
                result["macd"] = round(macd.iloc[-1, 0], 4) if pd.notna(macd.iloc[-1, 0]) else None
                result["macd_signal"] = round(macd.iloc[-1, 1], 4) if pd.notna(macd.iloc[-1, 1]) else None
                result["macd_hist"] = round(macd.iloc[-1, 2], 4) if pd.notna(macd.iloc[-1, 2]) else None

            # 计算KDJ (使用pandas-ta内置函数)
            kdj = ta.kdj(high=hist['High'], low=hist['Low'], close=close)
            if kdj is not None and not kdj.empty:
                # KDJ列名是 K_9_3, D_9_3, J_9_3
                k_col = [c for c in kdj.columns if c.startswith('K_')]
                d_col = [c for c in kdj.columns if c.startswith('D_')]
                j_col = [c for c in kdj.columns if c.startswith('J_')]
                if k_col:
                    result["kdj_k"] = round(kdj[k_col[0]].iloc[-1], 2) if pd.notna(kdj[k_col[0]].iloc[-1]) else None
                if d_col:
                    result["kdj_d"] = round(kdj[d_col[0]].iloc[-1], 2) if pd.notna(kdj[d_col[0]].iloc[-1]) else None
                if j_col:
                    result["kdj_j"] = round(kdj[j_col[0]].iloc[-1], 2) if pd.notna(kdj[j_col[0]].iloc[-1]) else None

            # 计算布林带
            bb = ta.bbands(close, length=20)
            if bb is not None and not bb.empty:
                result["bb_upper"] = round(bb.iloc[-1, 0], 2) if pd.notna(bb.iloc[-1, 0]) else None
                result["bb_middle"] = round(bb.iloc[-1, 1], 2) if pd.notna(bb.iloc[-1, 1]) else None
                result["bb_lower"] = round(bb.iloc[-1, 2], 2) if pd.notna(bb.iloc[-1, 2]) else None

            # 计算ATR
            atr = ta.atr(hist['High'], hist['Low'], close, length=14)
            result["atr"] = round(atr.iloc[-1], 2) if pd.notna(atr.iloc[-1]) else None

        except Exception as e:
            print(f"计算技术指标失败 {stock}: {e}")

        return result


# 默认收集器实例
_default_collector = None


def get_collector() -> EastMoneyCollector:
    """获取默认数据收集器"""
    global _default_collector
    if _default_collector is None:
        _default_collector = EastMoneyCollector()
    return _default_collector


if __name__ == "__main__":
    # 测试
    collector = EastMoneyCollector()
    data = collector.get_stock_quote("600519")
    print(json.dumps(data, ensure_ascii=False, indent=2))