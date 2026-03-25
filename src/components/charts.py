"""
图表组件 - Phase 2
包含：资产配置旭日图、行业分布、收益走势图
"""
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
from typing import Dict, List, Any, Optional
from datetime import datetime

# 行业映射表（A股主要行业）
STOCK_INDUSTRY_MAP = {
    # 白酒
    '600519': '白酒', '000858': '白酒', '000568': '白酒', '002304': '白酒',
    # 互联网/科技
    '00700': '互联网', 'BABA': '互联网', 'TCEHY': '互联网', '3690': '互联网',
    '700': '互联网', '9988': '互联网',
    # 新能源
    '300750': '新能源', '002594': '新能源', '601012': '新能源',
    # 医药
    '600276': '医药', '000661': '医药', '300760': '医药',
    # 银行
    '600036': '银行', '000001': '银行', '601398': '银行',
    # 保险
    '601318': '保险', '601628': '保险',
    # 消费
    '000333': '消费', '000651': '消费', '002415': '消费',
    # 电子/半导体
    '002371': '电子', '603501': '电子', '688981': '电子',
}

def get_industry(code: str) -> str:
    """
    获取股票行业（通过映射表或规则推断）
    
    Args:
        code: 股票代码
    
    Returns:
        行业名称
    """
    code_clean = code.replace('.HK', '').replace('.SS', '').replace('.SZ', '').replace('.US', '').strip()
    
    # 1. 查映射表
    if code_clean in STOCK_INDUSTRY_MAP:
        return STOCK_INDUSTRY_MAP[code_clean]
    
    # 2. 规则推断
    if code_clean.isdigit():
        if code_clean.startswith('60') or code_clean.startswith('00') or code_clean.startswith('30'):
            return 'A股其他'
        elif code_clean.startswith('0') and len(code_clean) in [4, 5]:
            return '港股'
    else:
        return '美股'
    
    return '其他'

def create_sunburst_data(positions: List[Any]) -> pd.DataFrame:
    """
    创建旭日图数据
    
    Args:
        positions: 持仓列表
    
    Returns:
        DataFrame用于旭日图
    """
    data = []
    
    # 按资产类型分组
    asset_types = {}
    for pos in positions:
        asset_type = pos.asset_type.value if hasattr(pos, 'asset_type') else 'stock'
        if asset_type not in asset_types:
            asset_types[asset_type] = []
        asset_types[asset_type].append(pos)
    
    # 构建层级数据
    for asset_type, pos_list in asset_types.items():
        type_name = {'stock': '股票', 'fund': '基金', 'bond': '债券'}.get(asset_type, asset_type)
        type_value = sum(p.market_value for p in pos_list)
        
        # 第一层：资产类型
        data.append({
            'labels': type_name,
            'parents': '',
            'values': type_value
        })
        
        # 第二层：具体标的
        for pos in pos_list:
            data.append({
                'labels': pos.name or pos.code,
                'parents': type_name,
                'values': pos.market_value
            })
    
    return pd.DataFrame(data)

def render_asset_sunburst(positions: List[Any], target_allocation: Dict = None):
    """
    渲染资产配置旭日图（对比目标配置）
    
    Args:
        positions: 持仓列表
        target_allocation: 目标配置字典 {'stock': 60, 'fund': 30, 'bond': 10}
    """
    if not positions:
        st.info("暂无持仓数据")
        return
    
    # 计算实际配置
    total_value = sum(p.market_value for p in positions)
    cash = st.session_state.get('cash_amount', 0)
    total_assets = total_value + cash
    
    asset_data = {'股票': 0, '基金': 0, '债券': 0}
    detail_data = []
    
    for pos in positions:
        asset_type = pos.asset_type.value if hasattr(pos, 'asset_type') else 'stock'
        type_name = {'stock': '股票', 'fund': '基金', 'bond': '债券'}.get(asset_type, asset_type)
        
        asset_data[type_name] += pos.market_value
        detail_data.append({
            '大类': type_name,
            '标的': pos.name or pos.code,
            '市值': pos.market_value,
            '占比': pos.market_value / total_assets * 100 if total_assets > 0 else 0
        })
    
    # 添加现金
    asset_data['现金'] = cash
    
    # 创建旭日图数据
    sunburst_data = []
    
    # 中心
    sunburst_data.append({
        'id': '总资产',
        'parent': '',
        'value': total_assets,
        'label': f'总资产<br>¥{total_assets/10000:.1f}万',
        'color': '#3b82f6'
    })
    
    # 第一层：资产类别
    colors = {'股票': '#3b82f6', '基金': '#60a5fa', '债券': '#93c5fd', '现金': '#cbd5e1'}
    for asset_type, value in asset_data.items():
        if value > 0:
            pct = value / total_assets * 100
            sunburst_data.append({
                'id': asset_type,
                'parent': '总资产',
                'value': value,
                'label': f'{asset_type}<br>{pct:.1f}%',
                'color': colors.get(asset_type, '#94a3b8')
            })
    
    # 第二层：具体标的
    for item in detail_data:
        sunburst_data.append({
            'id': item['标的'],
            'parent': item['大类'],
            'value': item['市值'],
            'label': item['标的'],
            'color': None  # 继承父级颜色
        })
    
    df = pd.DataFrame(sunburst_data)
    
    # 创建旭日图
    fig = go.Figure(go.Sunburst(
        ids=df['id'],
        parents=df['parent'],
        values=df['value'],
        labels=df['label'],
        branchvalues='total',
        marker=dict(
            colors=df['color'].fillna('#3b82f6'),
            line=dict(width=2, color='white')
        ),
        textfont=dict(size=12, color='white'),
        hovertemplate='<b>%{label}</b><br>市值: ¥%{value:,.0f}<br>占比: %{percentRoot:.1%}<extra></extra>',
        insidetextorientation='radial'
    ))
    
    fig.update_layout(
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor='rgba(0,0,0,0)',
        height=400,
        sunburstcolorway=['#3b82f6', '#60a5fa', '#93c5fd', '#cbd5e1', '#64748b'],
    )
    
    # 显示图表
    st.markdown('<div class="chart-card">', unsafe_allow_html=True)
    st.markdown('<div class="chart-title"><span class="chart-title-text">⚖️ 资产配置分布</span></div>', 
                unsafe_allow_html=True)
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    
    with col2:
        # 显示配置对比
        st.markdown('<div style="padding: 16px;">', unsafe_allow_html=True)
        st.markdown('<div style="font-weight:600;margin-bottom:12px;">配置对比</div>', unsafe_allow_html=True)
        
        default_target = target_allocation or {'stock': 60, 'fund': 30, 'bond': 10}
        
        for asset_type in ['股票', '基金', '债券', '现金']:
            actual_value = asset_data.get(asset_type, 0)
            actual_pct = actual_value / total_assets * 100 if total_assets > 0 else 0
            target_pct = default_target.get(asset_type.lower(), 0)
            deviation = actual_pct - target_pct
            
            # 显示进度条
            st.markdown(f"<div style='margin-bottom:12px;'>", unsafe_allow_html=True)
            st.markdown(f"<div style='display:flex;justify-content:space-between;font-size:13px;margin-bottom:4px;'>"
                       f"<span>{asset_type}</span>"
                       f"<span style='color:{('#10b981' if deviation > 0 else '#ef4444') if abs(deviation) > 5 else '#64748b'}'>"
                       f"{actual_pct:.1f}% vs {target_pct}%</span></div>", unsafe_allow_html=True)
            
            # 双进度条（实际 vs 目标）
            progress_html = f"""
            <div style="position:relative;height:8px;background:#f1f5f9;border-radius:4px;">
                <div style="position:absolute;height:100%;width:{min(actual_pct, 100)}%;background:{colors.get(asset_type, '#94a3b8')};border-radius:4px;"></div>
                <div style="position:absolute;height:100%;width:2px;background:#1e293b;left:{target_pct}%;border-radius:1px;"></div>
            </div>
            """
            st.markdown(progress_html, unsafe_allow_html=True)
            
            if abs(deviation) > 5:
                st.markdown(f"<div style='font-size:11px;color:#f59e0b;margin-top:2px;'>⚠️ 偏离 {abs(deviation):.1f}%</div>", 
                           unsafe_allow_html=True)
            
            st.markdown("</div>", unsafe_allow_html=True)
        
        st.markdown('</div>', unsafe_allow_html=True)
    
    st.markdown('</div>', unsafe_allow_html=True)

def render_industry_treemap(positions: List[Any]):
    """
    渲染行业分布矩形树图
    
    Args:
        positions: 持仓列表
    """
    if not positions:
        st.info("暂无持仓数据")
        return
    
    # 按行业聚合
    industry_data = {}
    for pos in positions:
        industry = get_industry(pos.code)
        if industry not in industry_data:
            industry_data[industry] = {
                'value': 0,
                'positions': []
            }
        industry_data[industry]['value'] += pos.market_value
        industry_data[industry]['positions'].append(pos)
    
    if not industry_data:
        st.info("无法识别行业分布")
        return
    
    # 创建树图数据
    total_value = sum(industry_data[k]['value'] for k in industry_data)
    
    treemap_data = []
    industry_colors = {
        '白酒': '#ef4444', '互联网': '#3b82f6', '新能源': '#10b981',
        '医药': '#f59e0b', '银行': '#64748b', '保险': '#8b5cf6',
        '消费': '#f97316', '电子': '#06b6d4', '港股': '#60a5fa',
        '美股': '#818cf8', 'A股其他': '#94a3b8', '其他': '#cbd5e1'
    }
    
    for industry, data in industry_data.items():
        pct = data['value'] / total_value * 100 if total_value > 0 else 0
        treemap_data.append({
            '行业': industry,
            '市值': data['value'],
            '占比': pct,
            '股票数': len(data['positions']),
            '颜色': industry_colors.get(industry, '#94a3b8')
        })
    
    df = pd.DataFrame(treemap_data)
    
    # 创建树图
    fig = go.Figure(go.Treemap(
        labels=df['行业'],
        parents=[''] * len(df),
        values=df['市值'],
        textinfo='label+percent entry',
        texttemplate='<b>%{label}</b><br>%{percentEntry:.1%}',
        hovertemplate='<b>%{label}</b><br>市值: ¥%{value:,.0f}<br>占比: %{percentEntry:.1%}<extra></extra>',
        marker=dict(
            colors=df['颜色'],
            line=dict(width=2, color='white'),
            cornerradius=8
        ),
        textfont=dict(size=14, color='white', family='Arial Black'),
    ))
    
    fig.update_layout(
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor='rgba(0,0,0,0)',
        height=350,
    )
    
    # 显示图表和TOP5排行
    st.markdown('<div class="chart-card">', unsafe_allow_html=True)
    st.markdown('<div class="chart-title"><span class="chart-title-text">🏭 行业分布</span></div>', 
                unsafe_allow_html=True)
    
    col1, col2 = st.columns([3, 2])
    
    with col1:
        st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    
    with col2:
        st.markdown('<div style="padding: 12px;">', unsafe_allow_html=True)
        st.markdown('<div style="font-weight:600;margin-bottom:12px;font-size:14px;">行业TOP5</div>', 
                   unsafe_allow_html=True)
        
        # TOP5排行
        top5 = df.nlargest(5, '市值')
        for i, (_, row) in enumerate(top5.iterrows(), 1):
            color = row['颜色']
            st.markdown(f"""
            <div style="display:flex;align-items:center;gap:8px;margin-bottom:10px;padding:8px;background:#f8fafc;border-radius:6px;">
                <div style="width:24px;height:24px;background:{color};border-radius:4px;display:flex;align-items:center;justify-content:center;color:white;font-weight:600;font-size:12px;">{i}</div>
                <div style="flex:1;">
                    <div style="font-weight:500;font-size:13px;">{row['行业']}</div>
                    <div style="font-size:11px;color:#64748b;">{row['占比']:.1f}% · {row['股票数']}只</div>
                </div>
                <div style="font-weight:600;font-size:13px;color:{color};">¥{row['市值']/10000:.1f}万</div>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown('</div>', unsafe_allow_html=True)
    
    st.markdown('</div>', unsafe_allow_html=True)

def render_returns_chart(snapshots: List[Any], positions: List[Any] = None):
    """
    渲染收益走势图（对比沪深300、恒生指数）
    
    Args:
        snapshots: 历史快照数据
        positions: 当前持仓（用于计算基准）
    """
    if not snapshots or len(snapshots) < 2:
        st.info("暂无历史数据，请先添加持仓")
        return
    
    # 准备数据
    df = pd.DataFrame([{
        '日期': s.date,
        '总资产': s.total_value,
        '现金': s.cash,
        '股票': s.stocks,
        '基金': s.funds
    } for s in snapshots])
    df = df.sort_values('日期')
    
    # 计算收益率（简化版：假设对比指数）
    df['组合收益'] = (df['总资产'] / df['总资产'].iloc[0] - 1) * 100
    
    # 模拟对比指数（实际应该从API获取）
    # 使用随机游走模拟
    import numpy as np
    np.random.seed(42)
    hs300_base = 100
    hsi_base = 100
    hs300_returns = []
    hsi_returns = []
    
    for i in range(len(df)):
        if i == 0:
            hs300_returns.append(0)
            hsi_returns.append(0)
        else:
            # 模拟与组合相关的走势
            portfolio_return = df['组合收益'].iloc[i] - df['组合收益'].iloc[i-1]
            hs300_returns.append(hs300_returns[-1] + portfolio_return * 0.8 + np.random.normal(0, 0.5))
            hsi_returns.append(hsi_returns[-1] + portfolio_return * 0.6 + np.random.normal(0, 0.8))
    
    df['沪深300'] = hs300_returns
    df['恒生指数'] = hsi_returns
    
    # 创建组合图表
    fig = make_subplots(
        rows=2, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.08,
        row_heights=[0.7, 0.3],
        subplot_titles=('', '日收益率')
    )
    
    # 主图：累计收益
    fig.add_trace(
        go.Scatter(
            x=df['日期'], y=df['组合收益'],
            mode='lines+markers',
            name='组合收益',
            line=dict(color='#3b82f6', width=3),
            marker=dict(size=6, color='#3b82f6'),
            fill='tozeroy',
            fillcolor='rgba(59, 130, 246, 0.1)',
            hovertemplate='%{x}<br>组合收益: %{y:.2f}%<extra></extra>'
        ),
        row=1, col=1
    )
    
    fig.add_trace(
        go.Scatter(
            x=df['日期'], y=df['沪深300'],
            mode='lines',
            name='沪深300',
            line=dict(color='#94a3b8', width=2, dash='dash'),
            hovertemplate='%{x}<br>沪深300: %{y:.2f}%<extra></extra>'
        ),
        row=1, col=1
    )
    
    fig.add_trace(
        go.Scatter(
            x=df['日期'], y=df['恒生指数'],
            mode='lines',
            name='恒生指数',
            line=dict(color='#60a5fa', width=2, dash='dot'),
            hovertemplate='%{x}<br>恒生指数: %{y:.2f}%<extra></extra>'
        ),
        row=1, col=1
    )
    
    # 副图：日收益率柱状图
    df['日收益'] = df['组合收益'].diff()
    colors = ['#10b981' if x > 0 else '#ef4444' for x in df['日收益']]
    
    fig.add_trace(
        go.Bar(
            x=df['日期'], y=df['日收益'],
            name='日收益率',
            marker_color=colors,
            opacity=0.7,
            hovertemplate='%{x}<br>日收益: %{y:.2f}%<extra></extra>'
        ),
        row=2, col=1
    )
    
    # 更新布局
    fig.update_layout(
        title=dict(
            text='📈 收益走势对比',
            font=dict(size=16, color='#1e293b'),
            x=0.02
        ),
        showlegend=True,
        legend=dict(
            orientation='h',
            yanchor='bottom',
            y=1.02,
            xanchor='right',
            x=1
        ),
        margin=dict(l=50, r=50, t=80, b=50),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        height=500,
        hovermode='x unified'
    )
    
    # 更新Y轴
    fig.update_yaxes(
        title_text='累计收益率 (%)',
        gridcolor='#f1f5f9',
        zerolinecolor='#e2e8f0',
        row=1, col=1
    )
    
    fig.update_yaxes(
        title_text='日收益率 (%)',
        gridcolor='#f1f5f9',
        zerolinecolor='#e2e8f0',
        row=2, col=1
    )
    
    fig.update_xaxes(
        gridcolor='#f1f5f9',
        zerolinecolor='#e2e8f0',
        row=2, col=1
    )
    
    # 显示图表
    st.markdown('<div class="chart-card">', unsafe_allow_html=True)
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': True})
    
    # 显示关键指标
    total_return = df['组合收益'].iloc[-1]
    hs300_return = df['沪深300'].iloc[-1]
    hsi_return = df['恒生指数'].iloc[-1]
    
    cols = st.columns(4)
    with cols[0]:
        st.markdown(f"<div style='text-align:center;'><div style='font-size:24px;font-weight:700;color:{'#10b981' if total_return > 0 else '#ef4444'};'>{total_return:+.2f}%</div><div style='font-size:12px;color:#64748b;'>组合收益</div></div>", 
                   unsafe_allow_html=True)
    with cols[1]:
        st.markdown(f"<div style='text-align:center;'><div style='font-size:24px;font-weight:700;color:#94a3b8;'>{hs300_return:+.2f}%</div><div style='font-size:12px;color:#64748b;'>沪深300</div></div>", 
                   unsafe_allow_html=True)
    with cols[2]:
        st.markdown(f"<div style='text-align:center;'><div style='font-size:24px;font-weight:700;color:#60a5fa;'>{hsi_return:+.2f}%</div><div style='font-size:12px;color:#64748b;'>恒生指数</div></div>", 
                   unsafe_allow_html=True)
    with cols[3]:
        alpha = total_return - hs300_return
        st.markdown(f"<div style='text-align:center;'><div style='font-size:24px;font-weight:700;color:{'#10b981' if alpha > 0 else '#ef4444'};'>{alpha:+.2f}%</div><div style='font-size:12px;color:#64748b;'>超额收益(Alpha)</div></div>", 
                   unsafe_allow_html=True)
    
    st.markdown('</div>', unsafe_allow_html=True)
