"""
妙想自选股管理模块
基于东方财富通行证账户数据
"""
import os
import requests
from typing import List, Dict, Optional


MX_API_KEY = os.getenv("MX_APIKEY", "")
BASE_URL = "https://mkapi2.dfcfs.com/finskillshub/api/claw"


class MxSelfSelect:
    """妙想自选股管理"""
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key or MX_API_KEY
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
    
    def _get_headers(self) -> Dict:
        """获取请求头"""
        headers = {}
        if self.api_key:
            headers["apikey"] = self.api_key
        return headers
    
    def get_self_select(self) -> Dict:
        """
        查询自选股列表
        
        Returns:
            自选股列表数据
        """
        url = f"{BASE_URL}/self-select/get"
        
        try:
            response = self.session.post(
                url,
                headers=self._get_headers(),
                json={},
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                return self._parse_get_result(data)
            else:
                return {
                    "success": False,
                    "error": f"请求失败: {response.status_code}",
                    "data": []
                }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "data": []
            }
    
    def _parse_get_result(self, data: Dict) -> Dict:
        """解析查询结果"""
        result = {
            "success": False,
            "data": [],
            "error": None
        }
        
        # 检查状态
        if data.get("status") == 0 or data.get("code") == 0:
            result["success"] = True
            
            # 提取股票列表
            if "data" in data and "allResults" in data["data"]:
                result_obj = data["data"]["allResults"]
                if "result" in result_obj:
                    data_list = result_obj["result"].get("dataList", [])
                    
                    for item in data_list:
                        stock = {
                            "code": item.get("SECURITY_CODE", ""),
                            "name": item.get("SECURITY_SHORT_NAME", ""),
                            "market": item.get("MARKET_SHORT_NAME", ""),
                            "price": item.get("NEWEST_PRICE", 0),
                            "change_pct": item.get("CHG", 0),
                            "turnover_rate": item.get("010000_TURNOVER_RATE...", 0),
                            "pe": item.get("010000_PE_D...", None),
                            "pb": item.get("010000_PB...", None),
                        }
                        result["data"].append(stock)
        else:
            result["error"] = data.get("message", "未知错误")
        
        return result
    
    def add_stock(self, stock_name: str) -> Dict:
        """
        添加股票到自选股
        
        Args:
            stock_name: 股票名称或代码
            
        Returns:
            操作结果
        """
        url = f"{BASE_URL}/self-select/manage"
        
        query = f"把{stock_name}加入自选"
        
        try:
            response = self.session.post(
                url,
                headers=self._get_headers(),
                json={"query": query},
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                return self._parse_manage_result(data)
            else:
                return {
                    "success": False,
                    "error": f"请求失败: {response.status_code}"
                }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def remove_stock(self, stock_name: str) -> Dict:
        """
        从自选股删除股票
        
        Args:
            stock_name: 股票名称或代码
            
        Returns:
            操作结果
        """
        url = f"{BASE_URL}/self-select/manage"
        
        query = f"把{stock_name}从自选删除"
        
        try:
            response = self.session.post(
                url,
                headers=self._get_headers(),
                json={"query": query},
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                return self._parse_manage_result(data)
            else:
                return {
                    "success": False,
                    "error": f"请求失败: {response.status_code}"
                }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def _parse_manage_result(self, data: Dict) -> Dict:
        """解析操作结果"""
        result = {
            "success": False,
            "message": ""
        }
        
        if data.get("status") == 0 or data.get("code") == 0:
            result["success"] = True
            result["message"] = data.get("message", "操作成功")
        else:
            result["message"] = data.get("message", "操作失败")
        
        return result


# 默认实例
_default_instance = None


def get_instance(api_key: str = None) -> MxSelfSelect:
    """获取默认实例"""
    global _default_instance
    if _default_instance is None:
        _default_instance = MxSelfSelect(api_key)
    return _default_instance


# 便捷函数
def get(api_key: str = None) -> Dict:
    """查询自选股列表"""
    return get_instance(api_key).get_self_select()


def add(stock_name: str, api_key: str = None) -> Dict:
    """添加股票到自选"""
    return get_instance(api_key).add_stock(stock_name)


def remove(stock_name: str, api_key: str = None) -> Dict:
    """从自选删除股票"""
    return get_instance(api_key).remove_stock(stock_name)


if __name__ == "__main__":
    # 测试
    import json
    
    # 设置 API Key
    api_key = os.getenv("MX_APIKEY", "")
    
    if api_key:
        mx = MxSelfSelect(api_key)
        
        # 查询自选股
        print("=== 查询自选股 ===")
        result = mx.get_self_select()
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("请设置 MX_APIKEY 环境变量")
        print("export MX_APIKEY=\"your_api_key\"")