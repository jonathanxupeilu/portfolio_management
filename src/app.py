"""
投资组合监控报表 - Streamlit 应用
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
from typing import List, Dict
import requests

from models import Position, Cash, AssetType, OperationLog, DailySnapshot
import database as db
from collector import get_collector, EastMoneyCollector, LixingerCollector


def is_hk_stock(code: str) -> bool:
    """判断是否为港股"""
    code_clean = code.replace('.HK', '').strip()
    # 港股：4位或5位数字（以0开头如00883, 0700）
    return code_clean.isdigit() and len(code_clean) in [4, 5] and code_clean.startswith('0')


def get_currency_for_code(code: str) -> str:
    """根据股票代码获取货币类型"""
    if is_hk_stock(code):
        return "HKD"
    return "CNY"


def search_stock_name(code: str) -> str:
    """通过网络搜索获取股票名称"""
    import re
    
    # 清理代码
    code_clean = code.replace('.HK', '').replace('.SS', '').replace('.SZ', '').strip()
    
    # 判断市场
    if code_clean.isdigit():
        if code_clean.startswith('6') or (len(code_clean) == 6 and int(code_clean) >= 600000):
            market = 'A股'
        elif len(code_clean) == 5:
            market = '港股'
        elif len(code_clean) == 6:
            market = '港股'
        else:
            market = 'A股'
    else:
        market = '美股'
    
    # 搜索查询
    query = f"{market} {code_clean} 股票名称"
    
    try:
        # 使用 Tavily 搜索
        import os
        tavily_key = os.getenv("TAVILY_API_KEY", "")
        if not tavily_key:
            # 尝试从环境变量获取
            tavily_key = os.environ.get("TAVILY_API_KEY", "")
        
        if tavily_key:
            url = "https://api.tavily.com/search"
            headers = {"Content-Type": "application/json"}
            data = {"query": query, "api_key": tavily_key, "max_results": 3}
            response = requests.post(url, json=data, headers=headers, timeout=15)
            if response.status_code == 200:
                result = response.json()
                for item in result.get('results', []):
                    title = item.get('title', '')
                    # 提取括号中的代码和名称
                    match = re.search(r'([^\(（]+)[（(]\d+[）)]', title)
                    if match:
                        name = match.group(1).strip()
                        return name
    except Exception as e:
        print(f"搜索失败: {e}")
    
    # 使用本地映射表作为备用
    from stock_names import get_stock_name
    return get_stock_name(code)

# 页面配置
st.set_page_config(
    page_title="投资组合监控",
    page_icon="📊",
    layout="wide"
)

# 冷色调主题 - 简约风格
st.markdown("""
<style>
    :root {
        --primary: #3b82f6;
        --bg: #f8fafc;
        --card-bg: #ffffff;
        --text: #1e293b;
        --text-light: #64748b;
        --border: #e2e8f0;
    }
    .stApp { background-color: var(--bg); }
    div[data-testid="stMetric"] {
        background-color: var(--card-bg);
        border: 1px solid var(--border);
        border-radius: 8px;
        padding: 16px 20px;
    }
    div[data-testid="stMetric"] label { color: var(--text-light); font-size: 13px; }
    div[data-testid="stMetric"] div[data-testid="stMetricValue"] { color: var(--text); font-size: 22px; font-weight: 600; }
    section[data-testid="stSidebar"] { background-color: var(--card-bg); border-right: 1px solid var(--border); }
    .stButton > button { background-color: var(--primary); color: white; border: none; border-radius: 6px; }
    .stDataFrame { border: 1px solid var(--border); border-radius: 8px; }
    .stSuccess { background-color: #ecfdf5; color: #065f46; }
    .stError { background-color: #fef2f2; color: #991b1b; }
    .stWarning { background-color: #fffbeb; color: #92400e; }
    .stInfo { background-color: #eff6ff; color: #1e40af; }
    .profit { color: #10b981; }
    .loss { color: #ef4444; }
</style>
""", unsafe_allow_html=True)


def init_session_state():
    """初始化会话状态"""
    # 初始化页面导航状态
    if "nav_page" not in st.session_state:
        st.session_state.nav_page = "持仓明细"  # 默认显示持仓明细页面

    if "collector" not in st.session_state:
        # 优先级: Lixinger > EastMoney > Yahoo Finance
        # EastMoney优先于Yahoo因为EastMoney有PE/PB等基本面数据
        from collector import LixingerCollector, EastMoneyCollector, YahooFinanceCollector
        import os

        # 测试Lixinger (首选)
        lixinger_collector = LixingerCollector()
        if lixinger_collector._validate_token():
            st.session_state.collector = lixinger_collector
            print("[OK] Using Lixinger API")
            return

        # 测试EastMoney (备用1 - 有PE/PB数据)
        eastmoney_collector = EastMoneyCollector()
        test_quote = eastmoney_collector.get_stock_quote("000333")
        if test_quote.get("current_price", 0) > 0:
            st.session_state.collector = eastmoney_collector
            print("[OK] Using EastMoney API")
            return

        # 测试Yahoo Finance (备用2 - 无PE/PB数据)
        yahoo_collector = YahooFinanceCollector()
        test_quote = yahoo_collector.get_quote("000333")
        if test_quote.get("current_price", 0) > 0:
            st.session_state.collector = yahoo_collector
            print("[OK] Using Yahoo Finance (fallback)")
            return

        # 如果都不可用，使用EastMoney（让用户看到错误信息）
        st.session_state.collector = eastmoney_collector
        print("[WARNING] All data sources unavailable")


def format_number(num: float, prefix: str = "", suffix: str = "") -> str:
    """格式化数字"""
    if num is None:
        return "-"
    return f"{prefix}{num:,.2f}{suffix}"


def format_pct(num: float) -> str:
    """格式化百分比"""
    if num is None:
        return "-"
    return f"{num:+.2f}%"


# ==================== 侧边栏 ====================

def render_sidebar():
    """渲染侧边栏"""
    st.sidebar.title("📊 投资组合")
    
    # 刷新按钮
    if st.sidebar.button("🔄 刷新数据"):
        st.rerun()
    
    st.sidebar.markdown("---")
    
    # 快速操作 - 添加持仓
    st.sidebar.subheader("快速操作")
    st.sidebar.write("添加持仓")

    col1, col2 = st.sidebar.columns(2)
    with col1:
        asset_type = st.selectbox(
            "资产类型",
            options=[AssetType.STOCK, AssetType.FUND, AssetType.BOND],
            format_func=lambda x: {"stock": "股票", "fund": "基金", "bond": "债券"}[x.value],
            key="add_asset_type"
        )
    with col2:
        pass

    code = st.sidebar.text_input("股票代码", key="add_code")
    name = st.sidebar.text_input("股票名称", key="add_name")
    quantity = st.sidebar.number_input("持仓数量", min_value=0.0, step=100.0, key="add_quantity")
    cost_price = st.sidebar.number_input("成本价(留空自动获取)", min_value=0.0, step=0.01, key="add_cost_price")

    if st.sidebar.button("添加持仓", key="add_button"):
        # 允许用股票代码或股票名称添加
        if not (code or name):
            st.sidebar.error("请填写股票代码或股票名称")
        elif quantity <= 0:
            st.sidebar.error("请填写持仓数量")
        else:
            # 处理股票代码和名称
            actual_code = code.strip() if code else ""
            actual_name = name.strip() if name.strip() else ""

            # ====== 智能股票识别逻辑 ======
            # 核心原则：只要有代码，就能添加（不强制要求名称）

            if actual_code and not actual_name:
                # 有代码没有名称，尝试从本地映射获取名称
                from stock_names import get_stock_name
                actual_name = get_stock_name(actual_code)
                # 如果本地也没有，从API获取
                if not actual_name:
                    try:
                        quote = st.session_state.collector.get_stock_quote(actual_code)
                        actual_name = quote.get("name", "")
                    except:
                        pass
                # 即使名称为空，只要有代码就可以继续

            if not actual_code and actual_name:
                # 有名称没有代码，尝试本地映射
                from stock_names import get_stock_code
                actual_code = get_stock_code(actual_name)
                if not actual_code:
                    # 本地映射没有，尝试API搜索
                    try:
                        from collector import EastMoneyCollector
                        search_results = EastMoneyCollector().search_stock(actual_name)
                        if search_results and len(search_results) > 0:
                            actual_code = search_results[0].get("code", "")
                            actual_name = search_results[0].get("name", actual_name)
                            st.sidebar.info(f"已通过API自动识别: {actual_name} ({actual_code})")
                    except:
                        pass
                # 如果仍然没有代码，提示用户但允许手动输入价格继续

            # 如果没有填入成本价，尝试获取实时价格
            if cost_price <= 0 and actual_code:
                try:
                    quote = st.session_state.collector.get_stock_quote(actual_code)
                    cost_price = quote.get("current_price", 0)
                    # 如果名称为空，用API返回的名称
                    if not actual_name and quote.get("name"):
                        actual_name = quote.get("name", "")
                    if cost_price <= 0:
                        st.sidebar.warning(f"无法自动获取价格，请手动输入成本价")
                except Exception as e:
                    st.sidebar.warning(f"无法获取实时价格，请手动输入")

            if cost_price > 0:
                position = Position(
                    asset_type=asset_type,
                    code=actual_code or "",
                    name=actual_name or "",
                    quantity=quantity,
                    cost_price=cost_price,
                    current_price=cost_price,
                    purchase_date=datetime.now().strftime("%Y-%m-%d"),
                    currency=get_currency_for_code(actual_code or "")
                )
                db.add_position(position)
                st.session_state.position_added = True
                st.session_state.new_position_code = actual_code  # 保存新持仓代码用于只刷新该股票
                st.sidebar.success(f"已添加 {actual_name or actual_code}")
    
    # 现金管理
    st.sidebar.markdown("---")
    st.sidebar.subheader("💰 现金管理")
    
    cash = db.get_cash()
    with st.sidebar.form("cash_form"):
        new_cash = st.number_input("现金余额", value=cash.amount, min_value=0.0)
        if st.form_submit_button("更新现金"):
            cash.amount = new_cash
            db.update_cash(cash)
            st.success("现金已更新")
            st.rerun()


# ==================== 主页 ====================

def render_dashboard():
    """渲染仪表盘"""
    st.title("投资组合监控")
    
    # 获取汇总数据
    summary = db.get_portfolio_summary()
    positions = db.get_all_positions()
    
    # 顶部指标卡
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("总资产", format_number(summary["total"], "¥"))
    with col2:
        st.metric("现金", format_number(summary["cash"], "¥"))
    with col3:
        st.metric("股票市值", format_number(summary["stocks"], "¥"))
    with col4:
        st.metric("基金市值", format_number(summary["funds"], "¥"))
    
    # 资产配置饼图
    st.subheader("资产配置")
    
    asset_data = {
        "类型": ["现金", "债券", "股票", "基金"],
        "金额": [summary["cash"], summary["bonds"], summary["stocks"], summary["funds"]]
    }
    
    if sum(asset_data["金额"]) > 0:
        fig_pie = px.pie(
            asset_data,
            values="金额",
            names="类型",
            title="资产配置比例",
            color_discrete_sequence=['#60a5fa', '#34d399', '#818cf8', '#f472b6']
        )
        fig_pie.update_traces(textposition='inside', textinfo='percent+label')
        st.plotly_chart(fig_pie, use_container_width=True)
    
    # 收益曲线图
    st.subheader("收益走势")
    snapshots = db.get_snapshots(30)
    
    if snapshots:
        df_snapshots = pd.DataFrame([
            {
                "日期": s.date,
                "总资产": s.total_value,
                "现金": s.cash,
                "股票": s.stocks,
                "基金": s.funds
            }
            for s in snapshots
        ])
        df_snapshots = df_snapshots.sort_values("日期")
        
        fig_line = px.line(
            df_snapshots,
            x="日期",
            y="总资产",
            title="总资产变化",
            markers=True
        )
        fig_line.update_traces(line_color="#3b82f6", line_width=2)
        fig_line.update_layout(
            font=dict(family="sans-serif", size=12),
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=True, gridcolor='#e2e8f0')
        )
        st.plotly_chart(fig_line, use_container_width=True)
    else:
        st.info("暂无历史数据，请先添加持仓")


def render_positions():
    """渲染持仓列表"""
    st.title("持仓明细")

    # 检测侧边栏是否添加了新持仓
    if st.session_state.get("position_added"):
        # 清除标记
        st.session_state.pop("position_added", None)
        # 获取新持仓代码
        new_code = st.session_state.pop("new_position_code", None)
        # 只刷新新添加的持仓，节约API调用
        refresh_quotes(new_code)
        # 刷新页面以显示新数据
        st.rerun()

    # 刷新行情按钮
    col1, col2 = st.columns([1, 5])
    with col1:
        if st.button("🔄 刷新行情"):
            refresh_quotes()
            st.rerun()  # 强制刷新页面以显示更新后的数据
    
    # 获取所有持仓
    positions = db.get_all_positions()
    
    if not positions:
        st.info("暂无持仓，请从侧边栏添加")
        return
    
    # 按类型分组显示
    tabs = st.tabs(["股票", "基金", "债券"])
    
    # 股票
    with tabs[0]:
        stock_positions = [p for p in positions if p.asset_type == AssetType.STOCK]
        render_position_table(stock_positions, "stock")
    
    # 基金
    with tabs[1]:
        fund_positions = [p for p in positions if p.asset_type == AssetType.FUND]
        render_position_table(fund_positions, "fund")
    
    # 债券
    with tabs[2]:
        bond_positions = [p for p in positions if p.asset_type == AssetType.BOND]
        render_position_table(bond_positions, "bond")


def render_position_table(positions: List[Position], asset_type: str):
    """渲染持仓表格"""
    if not positions:
        st.info("暂无持仓")
        return

    # 构建表格数据
    data = []
    for pos in positions:
        row = {
            "代码": pos.code,
            "名称": pos.name,
            "数量": int(pos.quantity),
            "成本价": f"{pos.cost_price:.2f}",
            "当前价": f"{pos.current_price:.2f}",
            "市值": f"{int(pos.market_value):,}",
            "盈亏金额": f"{int(pos.profit_loss):,}",
            "盈亏比例": f"{pos.profit_loss_pct:+.2f}%",
        }

        # 股票/基金扩展指标
        if asset_type in ["stock", "fund"]:
            row.update({
                "PE": str(int(pos.pe)) if pos.pe else "",
                "PB": str(int(pos.pb)) if pos.pb else "",
                "股息率": f"{pos.dividend_yield:.2f}" if pos.dividend_yield else "",
                "成交量": str(int(pos.volume)) if pos.volume else "",
                "换手率": f"{pos.turnover_rate:.2f}" if pos.turnover_rate else "",
                "MA5": f"{pos.ma5:.2f}" if pos.ma5 else "",
                "MA30": f"{pos.ma30:.2f}" if pos.ma30 else "",
                "KDJ": f"K:{pos.kdj_k:.1f} D:{pos.kdj_d:.1f} J:{pos.kdj_j:.1f}" if pos.kdj_k else "",
                "RSI": f"{pos.rsi:.1f}" if pos.rsi else "",
            })

        # 债券扩展指标
        if asset_type == "bond":
            row.update({
                "收益率": f"{pos.yield_rate:.2f}%" if pos.yield_rate else "-",
                "到期日": pos.maturity_date or "-",
            })

        data.append(row)

    df = pd.DataFrame(data)

    # 显示表格
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )
    
    # 操作按钮
    st.write("### 操作")
    cols = st.columns(4)
    
    # 选择持仓进行操作
    selected_code = st.selectbox("选择持仓", [p.code for p in positions])
    
    col1, col2, col3 = st.columns(3)
    with col1:
        with st.form("add_form"):
            st.write("加仓")
            add_qty = st.number_input("加仓数量", min_value=0.0, step=100.0)
            add_price = st.number_input("加仓价格", min_value=0.0, step=0.01)
            if st.form_submit_button("确认加仓"):
                do_operation(selected_code, "add", add_qty, add_price)
    
    with col2:
        with st.form("reduce_form"):
            st.write("减仓")
            reduce_qty = st.number_input("减仓数量", min_value=0.0, step=100.0)
            reduce_price = st.number_input("减仓价格", min_value=0.0, step=0.01)
            if st.form_submit_button("确认减仓"):
                do_operation(selected_code, "reduce", reduce_qty, reduce_price)
    
    with col3:
        with st.form("sell_form"):
            st.write("卖出")
            sell_qty = st.number_input("卖出数量", min_value=0.0, step=100.0)
            sell_price = st.number_input("卖出价格", min_value=0.0, step=0.01)
            if st.form_submit_button("确认卖出"):
                do_operation(selected_code, "sell", sell_qty, sell_price)


def refresh_quotes(code: str = None):
    """
    刷新行情数据和技术指标

    Args:
        code: 可选，只刷新指定股票代码。不传则刷新所有持仓。
    """
    from collector import TechnicalIndicator

    try:
        if code:
            # 只刷新指定股票
            positions = [p for p in db.get_all_positions() if p.code == code]
            if not positions:
                print(f"未找到持仓: {code}")
                return
        else:
            # 刷新所有持仓
            positions = db.get_all_positions()

        if not positions:
            st.warning("暂无持仓需要刷新")
            return

        collector = st.session_state.collector

        # 单个持仓时不显示进度条
        if len(positions) == 1:
            pos = positions[0]
            try:
                if pos.asset_type == AssetType.STOCK:
                    quote = collector.get_stock_quote(pos.code)
                    if quote and quote.get("current_price", 0) > 0:
                        pos.current_price = quote.get("current_price", pos.current_price)
                        pos.pe = quote.get("pe")
                        pos.pb = quote.get("pb")
                        pos.dividend_yield = quote.get("dividend_yield")
                        pos.volume = quote.get("volume")
                        pos.turnover_rate = quote.get("turnover_rate")

                        # 技术指标
                        try:
                            indicators = TechnicalIndicator.get_indicators(pos.code)
                            pos.ma5 = indicators.get("ma5")
                            pos.ma30 = indicators.get("ma10")
                            pos.ma55 = indicators.get("ma20")
                            pos.rsi = indicators.get("rsi")
                            pos.kdj_k = indicators.get("kdj_k")
                            pos.kdj_d = indicators.get("kdj_d")
                            pos.kdj_j = indicators.get("kdj_j")
                        except Exception as e:
                            print(f"计算技术指标失败 {pos.code}: {e}")

                elif pos.asset_type == AssetType.FUND:
                    quote = collector.get_fund_quote(pos.code)
                    if quote and quote.get("current_price", 0) > 0:
                        pos.current_price = quote.get("current_price", pos.current_price)

                db.update_position(pos)
                print(f"刷新成功: {pos.code}")

            except Exception as e:
                print(f"刷新 {pos.code} 失败: {e}")

        else:
            # 多个持仓时显示进度条
            progress_bar = st.progress(0)
            status_text = st.empty()
            total = len(positions)

            success_count = 0
            error_count = 0

            for i, pos in enumerate(positions):
                try:
                    status_text.text(f"正在刷新 {pos.code} ({i+1}/{total})...")

                    if pos.asset_type == AssetType.STOCK:
                        quote = collector.get_stock_quote(pos.code)
                        if quote and quote.get("current_price", 0) > 0:
                            pos.current_price = quote.get("current_price", pos.current_price)
                            pos.pe = quote.get("pe")
                            pos.pb = quote.get("pb")
                            pos.dividend_yield = quote.get("dividend_yield")
                            pos.volume = quote.get("volume")
                            pos.turnover_rate = quote.get("turnover_rate")

                            try:
                                indicators = TechnicalIndicator.get_indicators(pos.code)
                                pos.ma5 = indicators.get("ma5")
                                pos.ma30 = indicators.get("ma10")
                                pos.ma55 = indicators.get("ma20")
                                pos.rsi = indicators.get("rsi")
                                pos.kdj_k = indicators.get("kdj_k")
                                pos.kdj_d = indicators.get("kdj_d")
                                pos.kdj_j = indicators.get("kdj_j")
                            except Exception as e:
                                print(f"计算技术指标失败 {pos.code}: {e}")

                    elif pos.asset_type == AssetType.FUND:
                        quote = collector.get_fund_quote(pos.code)
                        if quote and quote.get("current_price", 0) > 0:
                            pos.current_price = quote.get("current_price", pos.current_price)

                    db.update_position(pos)
                    success_count += 1

                except Exception as e:
                    print(f"刷新 {pos.code} 失败: {e}")
                    error_count += 1

                progress_bar.progress((i + 1) / total)

            status_text.empty()

            if success_count > 0:
                st.success(f"成功刷新 {success_count} 个持仓")
            if error_count > 0:
                st.warning(f"{error_count} 个持仓刷新失败")

    except Exception as e:
        st.error(f"刷新行情失败: {str(e)}")
        print(f"刷新行情失败: {e}")


def do_operation(code: str, operation: str, quantity: float, price: float):
    """执行操作"""
    if quantity <= 0 or price <= 0:
        st.error("数量和价格必须大于0")
        return
    
    positions = db.get_all_positions()
    position = next((p for p in positions if p.code == code), None)
    
    if not position:
        st.error("未找到持仓")
        return
    
    amount = quantity * price
    
    if operation == "add":
        # 加仓
        new_qty = position.quantity + quantity
        new_cost = (position.cost_price * position.quantity + amount) / new_qty
        position.quantity = new_qty
        position.cost_price = new_cost
        db.update_position(position)
        
        # 记录日志
        log = OperationLog(
            asset_code=code,
            asset_name=position.name,
            operation="加仓",
            quantity=quantity,
            price=price,
            amount=amount
        )
        db.add_operation_log(log)
        st.success(f"已加仓 {quantity} 股，成本价更新为 {new_cost:.2f}")
        
    elif operation == "reduce":
        # 减仓
        if quantity > position.quantity:
            st.error("数量不足")
            return
        position.quantity -= quantity
        db.update_position(position)
        
        # 记录日志
        log = OperationLog(
            asset_code=code,
            asset_name=position.name,
            operation="减仓",
            quantity=quantity,
            price=price,
            amount=amount
        )
        db.add_operation_log(log)
        st.success(f"已减仓 {quantity} 股")
        
    elif operation == "sell":
        # 卖出（清仓）
        if quantity > position.quantity:
            st.error("数量不足")
            return
        
        # 更新现金
        cash = db.get_cash()
        cash.amount += amount
        db.update_cash(cash)
        
        # 删除或减少持仓
        position.quantity -= quantity
        if position.quantity <= 0:
            db.delete_position(position.id)
        else:
            db.update_position(position)
        
        # 记录日志
        log = OperationLog(
            asset_code=code,
            asset_name=position.name,
            operation="卖出",
            quantity=quantity,
            price=price,
            amount=amount
        )
        db.add_operation_log(log)
        st.success(f"已卖出 {quantity} 股，获得 ¥{amount:.2f}")
    
    st.rerun()


def render_operation_log():
    """渲染操作日志"""
    st.title("操作日志")
    
    logs = db.get_operation_logs(50)
    
    if not logs:
        st.info("暂无操作记录")
        return
    
    data = [
        {
            "时间": log.created_at,
            "代码": log.asset_code,
            "名称": log.asset_name,
            "操作": log.operation,
            "数量": log.quantity,
            "价格": log.price,
            "金额": log.amount,
            "备注": log.notes
        }
        for log in logs
    ]
    
    df = pd.DataFrame(data)
    st.dataframe(df, use_container_width=True, hide_index=True)


def parse_ocr_result(text: str) -> list:
    """解析OCR识别结果，提取股票代码和数量"""
    import re
    results = []
    lines = text.split('\n')
    
    # 策略1: 每行查找 6位代码 + 数量
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # 匹配 6位股票代码
        code_match = re.search(r'(\d{6})', line)
        if code_match:
            code = code_match.group(1)
            
            # 跳过明显不是股票的6位数字（如日期、金额）
            if code.startswith('20') and len(code) == 6:  # 可能是日期
                continue
            
            # 在这一行找数量（通常是较大的数字，100-1000000）
            numbers = re.findall(r'(\d{1,3}(?:,\d{3})*(?:\.\d+)?)', line)
            for num_str in numbers:
                num = float(num_str.replace(',', ''))
                # 合理数量范围
                if 100 <= num <= 1000000:
                    results.append({"code": code, "quantity": num})
                    break
    
    # 策略2: 查找"代码"或"股票"关键词附近的数字
    if not results:
        for i, line in enumerate(lines):
            if '代码' in line or '股票' in line or '持仓' in line:
                # 检查相邻行
                for j in range(max(0, i-1), min(len(lines), i+3)):
                    other_line = lines[j]
                    code_match = re.search(r'(\d{6})', other_line)
                    if code_match:
                        code = code_match.group(1)
                        # 找数量
                        nums = re.findall(r'(\d{3,7})', other_line.replace(',', ''))
                        for num_str in nums:
                            try:
                                num = int(num_str)
                                if 100 <= num <= 1000000:
                                    results.append({"code": code, "quantity": float(num)})
                            except:
                                pass
    
    # 去重
    seen = set()
    unique_results = []
    for r in results:
        key = r['code']
        if key not in seen:
            seen.add(key)
            unique_results.append(r)
    
    return unique_results


def render_upload():
    """渲染截图上传"""
    st.title("导入持仓")

    # 提供三种导入方式
    tab1, tab2, tab3 = st.tabs(["🔍 从东方财富获取", "📁 CSV导入", "➕ 手动添加"])

    # ===== 方式1: 从东方财富获取 =====
    with tab1:
        st.write("输入股票代码，系统自动获取实时行情和财务数据")

        col1, col2 = st.columns(2)
        with col1:
            stock_codes = st.text_area("股票代码（每行一个）", 
                placeholder="600519\n000858\nTSLA\n0700.HK",
                key="stock_codes_input")
        with col2:
            quantity = st.number_input("持仓股数/份额", min_value=1.0, value=100.0, step=100.0, key="qty_input")
            initial_cost = st.number_input("成本价（填入则使用，否则用现价）", min_value=0.0, value=0.0, step=1.0, key="cost_input")

        if st.button("获取并添加", key="btn_fetch"):
            if stock_codes:
                codes = [c.strip() for c in stock_codes.split('\n') if c.strip()]
                collector = st.session_state.collector
                added = 0
                errors = []

                for code in codes:
                    try:
                        # 获取行情
                        quote = collector.get_stock_quote(code)
                        
                        # 如果没有名称，尝试网络搜索
                        name = quote.get('name', '')
                        if not name:
                            name = search_stock_name(code)

                        cost = initial_cost if initial_cost > 0 else quote.get('current_price', 0)
                        
                        # 如果获取不到实时价格（API 失败返回 0），用成本价作为当前价
                        api_price = quote.get('current_price', 0)
                        if api_price <= 0:
                            api_price = cost

                        position = Position(
                            asset_type=AssetType.STOCK,
                            code=code,
                            name=name,
                            quantity=quantity,
                            cost_price=cost,
                            current_price=api_price,
                            pe=quote.get('pe'),
                            pb=quote.get('pb'),
                            dividend_yield=quote.get('dividend_yield'),
                            volume=quote.get('volume'),
                            turnover_rate=quote.get('turnover_rate'),
                            purchase_date=datetime.now().strftime("%Y-%m-%d"),
                            currency=get_currency_for_code(code)
                        )
                        db.add_position(position)
                        added += 1
                    except Exception as e:
                        errors.append(f"{code}: {str(e)}")
                
                if added > 0:
                    st.success(f"已添加 {added} 只股票")
                    st.rerun()
                if errors:
                    st.error(f"部分失败: {errors}")

    # ===== 方式2: CSV导入 =====
    with tab2:
        st.write("导入 CSV 文件（需包含 code, quantity, cost_price 列）")
        
        uploaded_file = st.file_uploader("选择 CSV 文件", type=["csv"])
        
        if uploaded_file:
            import pandas as pd
            try:
                df = pd.read_csv(uploaded_file)
                st.write("预览数据：")
                st.dataframe(df.head())
                
                if st.button("确认导入"):
                    added = 0
                    for _, row in df.iterrows():
                        if 'code' in row and 'quantity' in row:
                            position = Position(
                                asset_type=AssetType.STOCK,
                                code=str(row['code']),
                                name=row.get('name', ''),
                                quantity=float(row.get('quantity', 0)),
                                cost_price=float(row.get('cost_price', 0)),
                                current_price=float(row.get('cost_price', 0)),
                                purchase_date=datetime.now().strftime("%Y-%m-%d"),
                                currency=get_currency_for_code(str(row['code']))
                            )
                            db.add_position(position)
                            added += 1
                    
                    st.success(f"已导入 {added} 条记录")
                    if added > 0:
                        st.rerun()
            except Exception as e:
                st.error(f"导入失败: {str(e)}")

    # ===== 方式3: 手动添加 =====
    with tab3:
        st.write("手动添加单只股票")
        
        with st.form("manual_add_single"):
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                code = st.text_input("股票代码")
            with col2:
                name = st.text_input("名称")
            with col3:
                qty = st.number_input("持仓股数/份额", min_value=1.0, value=100.0, step=100.0)
            with col4:
                cost = st.number_input("成本价", min_value=0.0, value=0.0, step=1.0)
            
            if st.form_submit_button("添加"):
                if code and qty > 0:
                    # 如果没有填入成本价，获取实时价格
                    if cost <= 0:
                        try:
                            quote = st.session_state.collector.get_stock_quote(code)
                            cost = quote.get("current_price", 0)
                            if cost <= 0:
                                st.error(f"无法获取 {code} 的实时价格，请手动输入成本价")
                                return
                            # 使用获取到的股票名称
                            if not name and quote.get("name"):
                                name = quote.get("name")
                        except Exception as e:
                            st.error(f"获取 {code} 价格失败: {e}")
                            return

                    position = Position(
                        asset_type=AssetType.STOCK,
                        code=code,
                        name=name,
                        quantity=qty,
                        cost_price=cost,
                        current_price=cost,
                        purchase_date=datetime.now().strftime("%Y-%m-%d"),
                        currency=get_currency_for_code(code)
                    )
                    db.add_position(position)
                    st.success(f"已添加 {name or code}")
                    st.rerun()


# ==================== 主程序 ====================

def main():
    """主程序"""
    init_session_state()

    # 侧边栏
    render_sidebar()

    # 页面导航
    page = st.radio(
        "导航",
        ["仪表盘", "持仓明细", "操作日志", "导入持仓"],
        horizontal=True,
        key="nav_page"  # 保持页面导航状态
    )

    if page == "仪表盘":
        render_dashboard()
    elif page == "持仓明细":
        render_positions()
    elif page == "操作日志":
        render_operation_log()
    elif page == "导入持仓":
        render_upload()


if __name__ == "__main__":
    main()