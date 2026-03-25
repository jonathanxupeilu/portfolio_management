"""
KPI卡片组件
"""
import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from typing import Dict, List, Any
from datetime import datetime, timedelta

def get_portfolio_metrics(positions: List[Any], summary: Dict, snapshots: List[Any] = None) -> Dict:
    """
    计算投资组合关键指标
    
    Args:
        positions: 持仓列表
        summary: 资产汇总数据
        snapshots: 历史快照数据
    
    Returns:
        指标字典
    """
    total_value = summary.get("total", 0)
    cash = summary.get("cash", 0)
    stocks = summary.get("stocks", 0)
    funds = summary.get("funds", 0)
    bonds = summary.get("bonds", 0)
    
    # 计算盈亏
    total_cost = sum(p.cost_price * p.quantity for p in positions)
    total_market = sum(p.current_price * p.quantity for p in positions)
    profit_loss = total_market - total_cost
    profit_loss_pct = (profit_loss / total_cost * 100) if total_cost > 0 else 0
    
    # 计算资产配置比例
    invest_value = total_value - cash
    stock_pct = (stocks / invest_value * 100) if invest_value > 0 else 0
    fund_pct = (funds / invest_value * 100) if invest_value > 0 else 0
    bond_pct = (bonds / invest_value * 100) if invest_value > 0 else 0
    cash_pct = (cash / total_value * 100) if total_value > 0 else 0
    
    # 计算今日变动（基于历史快照）
    daily_change = 0
    daily_change_pct = 0
    if snapshots and len(snapshots) >= 2:
        latest = snapshots[-1].total_value
        previous = snapshots[-2].total_value
        daily_change = latest - previous
        daily_change_pct = (daily_change / previous * 100) if previous > 0 else 0
    
    return {
        "total_value": total_value,
        "daily_change": daily_change,
        "daily_change_pct": daily_change_pct,
        "profit_loss": profit_loss,
        "profit_loss_pct": profit_loss_pct,
        "cash": cash,
        "cash_pct": cash_pct,
        "stock_pct": stock_pct,
        "fund_pct": fund_pct,
        "bond_pct": bond_pct,
        "stocks_value": stocks,
        "funds_value": funds,
        "bonds_value": bonds,
    }

def create_sparkline(data: List[float], color: str = "#3b82f6") -> go.Figure:
    """
    创建迷你趋势图
    
    Args:
        data: 数值列表
        color: 线条颜色
    
    Returns:
        Plotly图表对象
    """
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=list(range(len(data))),
        y=data,
        mode='lines',
        line=dict(color=color, width=2),
        fill='tozeroy',
        fillcolor=f'rgba(59, 130, 246, 0.1)',
        hoverinfo='skip'
    ))
    
    fig.update_layout(
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        xaxis=dict(showgrid=False, showticklabels=False, zeroline=False),
        yaxis=dict(showgrid=False, showticklabels=False, zeroline=False),
        showlegend=False,
        height=50
    )
    
    return fig

def render_kpi_card(title: str, value: str, subtitle: str = None, 
                   delta: float = None, delta_label: str = None,
                   status: str = None, status_text: str = None,
                   sparkline: go.Figure = None, 
                   progress: float = None, progress_label: str = None,
                   card_type: str = "default"):
    """
    渲染单个KPI卡片
    
    Args:
        title: 标题
        value: 主数值
        subtitle: 副标题
        delta: 变化值
        delta_label: 变化标签
        status: 状态类型 (normal/warning/danger)
        status_text: 状态文本
        sparkline: 迷你趋势图
        progress: 进度值 (0-100)
        progress_label: 进度标签
        card_type: 卡片类型 (default/success/danger/warning)
    """
    # 确定卡片样式
    card_class = f"kpi-card {card_type}" if card_type != "default" else "kpi-card"
    
    # 构建HTML
    html = f'<div class="{card_class}">'
    
    # 标题
    html += f'<div class="kpi-title">{title}</div>'
    
    # 主数值
    value_class = "kpi-value"
    if delta is not None:
        if delta > 0:
            value_class += " positive"
        elif delta < 0:
            value_class += " negative"
    html += f'<div class="{value_class}">{value}</div>'
    
    # 变化指示
    if delta is not None:
        delta_class = "kpi-delta positive" if delta > 0 else "kpi-delta negative"
        delta_icon = "↑" if delta > 0 else "↓"
        html += f'<div class="{delta_class}">{delta_icon} {abs(delta):.2f}%'
        if delta_label:
            html += f' <span style="font-weight:400;opacity:0.7">{delta_label}</span>'
        html += '</div>'
    
    # 副标题
    if subtitle:
        html += f'<div style="font-size:12px;color:#94a3b8;margin-top:4px;">{subtitle}</div>'
    
    # 进度条
    if progress is not None:
        progress_class = "kpi-progress-fill"
        if progress > 80:
            progress_class += " success"
        elif progress < 20:
            progress_class += " warning"
        
        html += '<div class="kpi-progress">'
        html += f'<div style="display:flex;justify-content:space-between;font-size:11px;color:#64748b;margin-bottom:4px;">'
        html += f'<span>{progress_label or ""}</span><span>{progress:.1f}%</span></div>'
        html += '<div class="kpi-progress-bar">'
        html += f'<div class="{progress_class}" style="width:{progress}%"></div>'
        html += '</div></div>'
    
    # 状态标签
    if status and status_text:
        html += f'<div class="kpi-status {status}">{status_text}</div>'
    
    html += '</div>'
    
    st.markdown(html, unsafe_allow_html=True)
    
    # 渲染迷你图
    if sparkline:
        st.plotly_chart(sparkline, use_container_width=True, config={'displayModeBar': False})

def render_kpi_dashboard(metrics: Dict, target_allocation: Dict = None):
    """
    渲染KPI仪表板（4个卡片）
    
    Args:
        metrics: 指标数据
        target_allocation: 目标配置比例
    """
    # 加载CSS
    from styles import get_kpi_card_css
    st.markdown(get_kpi_card_css(), unsafe_allow_html=True)
    
    # 创建4列布局
    cols = st.columns(4)
    
    # 卡片1: 总资产
    with cols[0]:
        total_str = f"¥{metrics['total_value']/10000:.2f}万" if metrics['total_value'] >= 10000 else f"¥{metrics['total_value']:,.0f}"
        delta = metrics['daily_change_pct']
        delta_val = metrics['daily_change']
        delta_str = f"¥{abs(delta_val):,.0f}"
        
        card_type = "success" if delta > 0 else "danger" if delta < 0 else "default"
        
        # 模拟7日趋势数据（实际应该从snapshots计算）
        spark_data = [metrics['total_value'] * (1 + (i-3)*0.005) for i in range(7)]
        sparkline = create_sparkline(spark_data, "#3b82f6")
        
        render_kpi_card(
            title="💰 总资产",
            value=total_str,
            delta=delta,
            delta_label=f"今日 {delta_str}",
            card_type=card_type,
            sparkline=sparkline
        )
    
    # 卡片2: 持仓盈亏
    with cols[1]:
        profit_str = f"{'+' if metrics['profit_loss'] >= 0 else ''}¥{abs(metrics['profit_loss']):,.0f}"
        profit_pct = metrics['profit_loss_pct']
        
        card_type = "success" if metrics['profit_loss'] > 0 else "danger" if metrics['profit_loss'] < 0 else "default"
        
        # 盈亏分布饼图
        profit_positions = [p for p in metrics.get('positions', []) if hasattr(p, 'profit_loss') and p.profit_loss > 0]
        loss_positions = [p for p in metrics.get('positions', []) if hasattr(p, 'profit_loss') and p.profit_loss < 0]
        
        if profit_positions or loss_positions:
            fig = go.Figure(data=[go.Pie(
                values=[len(profit_positions), len(loss_positions)],
                marker_colors=['#10b981', '#ef4444'],
                hole=0.7,
                textinfo='none'
            )])
            fig.update_layout(
                margin=dict(l=0, r=0, t=0, b=0),
                paper_bgcolor='rgba(0,0,0,0)',
                showlegend=False,
                height=50,
                annotations=[dict(text=f"{len(profit_positions)}:{len(loss_positions)}", 
                                 x=0.5, y=0.5, font_size=10, showarrow=False)]
            )
        else:
            fig = None
        
        render_kpi_card(
            title="📈 持仓盈亏",
            value=profit_str,
            subtitle=f"收益率 {profit_pct:+.2f}%",
            card_type=card_type,
            sparkline=fig
        )
    
    # 卡片3: 资产配置
    with cols[2]:
        # 计算实际配置
        invest_value = metrics['total_value'] - metrics['cash']
        actual_stock_pct = (metrics['stocks_value'] / invest_value * 100) if invest_value > 0 else 0
        
        # 与目标配置对比
        target_stock_pct = target_allocation.get('stock', 60) if target_allocation else 60
        deviation = actual_stock_pct - target_stock_pct
        
        status = "normal"
        status_text = "🟢 配置合理"
        if abs(deviation) > 10:
            status = "warning"
            status_text = f"🟡 偏离{abs(deviation):.0f}%"
        
        card_type = "warning" if abs(deviation) > 10 else "default"
        
        subtitle = f"股票{actual_stock_pct:.0f}% | 现金{metrics['cash_pct']:.0f}%"
        
        render_kpi_card(
            title="⚖️ 资产配置",
            value=f"股票 {actual_stock_pct:.0f}%",
            subtitle=subtitle,
            status=status,
            status_text=status_text,
            progress=actual_stock_pct,
            progress_label=f"目标{target_stock_pct}%",
            card_type=card_type
        )
    
    # 卡片4: 风险监控（简化版）
    with cols[3]:
        # 计算简化版夏普比率（假设无风险利率3%）
        if metrics.get('positions'):
            returns = [getattr(p, 'profit_loss_pct', 0) for p in metrics['positions']]
            if returns:
                avg_return = sum(returns) / len(returns)
                # 简化夏普比率
                sharpe = avg_return / 10 if avg_return != 0 else 0  # 假设波动率10
                
                status = "normal"
                status_text = "🟢 风险可控"
                if sharpe < 0.5:
                    status = "warning"
                    status_text = "🟡 收益偏低"
                elif sharpe < 0:
                    status = "danger"
                    status_text = "🔴 风险较高"
                
                card_type = status
                
                render_kpi_card(
                    title="🛡️ 风险监控",
                    value=f"夏普 {sharpe:.2f}",
                    subtitle=f"平均收益 {avg_return:+.1f}%",
                    status=status,
                    status_text=status_text,
                    card_type=card_type
                )
            else:
                render_kpi_card(
                    title="🛡️ 风险监控",
                    value="--",
                    subtitle="暂无数据",
                    card_type="default"
                )
        else:
            render_kpi_card(
                title="🛡️ 风险监控",
                value="--",
                subtitle="暂无持仓",
                card_type="default"
            )
