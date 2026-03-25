"""
自定义CSS样式
保持冷色调主题，优化视觉效果
"""

def get_custom_css():
    """获取全局自定义CSS"""
    return """
    <style>
        /* 全局变量 */
        :root {
            --primary: #3b82f6;
            --primary-dark: #1e40af;
            --primary-light: #60a5fa;
            --primary-lighter: #dbeafe;
            --success: #10b981;
            --success-light: #d1fae5;
            --danger: #ef4444;
            --danger-light: #fee2e2;
            --warning: #f59e0b;
            --warning-light: #fef3c7;
            --bg-primary: #f8fafc;
            --bg-card: #ffffff;
            --bg-elevated: #f1f5f9;
            --border-color: #e2e8f0;
            --text-primary: #1e293b;
            --text-secondary: #64748b;
            --text-muted: #94a3b8;
        }
        
        .stApp { background-color: var(--bg-primary); }
        
        h1 {
            color: var(--text-primary);
            font-weight: 700;
            font-size: 28px;
            margin-bottom: 24px;
        }
        
        h2, h3 {
            color: var(--text-primary);
            font-weight: 600;
        }
        
        section[data-testid="stSidebar"] {
            background-color: var(--bg-card);
            border-right: 1px solid var(--border-color);
        }
        
        .stButton > button {
            background-color: var(--primary);
            color: white;
            border: none;
            border-radius: 8px;
            padding: 8px 16px;
            font-weight: 500;
            transition: all 0.2s ease;
        }
        
        .stButton > button:hover {
            background-color: var(--primary-dark);
            transform: translateY(-1px);
            box-shadow: 0 4px 12px rgba(59, 130, 246, 0.3);
        }
        
        .stSelectbox > div > div {
            background-color: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: 8px;
        }
        
        .stDataFrame {
            border: 1px solid var(--border-color);
            border-radius: 12px;
            overflow: hidden;
        }
        
        .stSuccess {
            background-color: var(--success-light);
            color: #065f46;
            border: 1px solid var(--success);
            border-radius: 8px;
        }
        
        .stError {
            background-color: var(--danger-light);
            color: #991b1b;
            border: 1px solid var(--danger);
            border-radius: 8px;
        }
        
        .stWarning {
            background-color: var(--warning-light);
            color: #92400e;
            border: 1px solid var(--warning);
            border-radius: 8px;
        }
        
        .stInfo {
            background-color: var(--primary-lighter);
            color: #1e40af;
            border: 1px solid var(--primary);
            border-radius: 8px;
        }
        
        hr {
            border-color: var(--border-color);
            margin: 24px 0;
        }
        
        #MainMenu, footer, header { visibility: hidden; }
    </style>
    """

def get_kpi_card_css():
    """获取KPI卡片专用CSS"""
    return """
    <style>
        .kpi-card {
            background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
            border: 1px solid #e2e8f0;
            border-radius: 16px;
            padding: 20px;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
            transition: all 0.3s ease;
            position: relative;
            overflow: hidden;
        }
        
        .kpi-card::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 4px;
            background: linear-gradient(90deg, #3b82f6, #60a5fa);
        }
        
        .kpi-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
        }
        
        .kpi-card.success::before {
            background: linear-gradient(90deg, #10b981, #34d399);
        }
        
        .kpi-card.danger::before {
            background: linear-gradient(90deg, #ef4444, #f87171);
        }
        
        .kpi-card.warning::before {
            background: linear-gradient(90deg, #f59e0b, #fbbf24);
        }
        
        .kpi-title {
            font-size: 13px;
            font-weight: 500;
            color: #64748b;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-bottom: 8px;
        }
        
        .kpi-value {
            font-size: 28px;
            font-weight: 700;
            color: #1e293b;
            margin-bottom: 8px;
            line-height: 1.2;
        }
        
        .kpi-value.positive { color: #10b981; }
        .kpi-value.negative { color: #ef4444; }
        
        .kpi-delta {
            font-size: 14px;
            font-weight: 600;
        }
        
        .kpi-delta.positive { color: #10b981; }
        .kpi-delta.negative { color: #ef4444; }
        
        .kpi-progress {
            margin-top: 12px;
        }
        
        .kpi-progress-bar {
            height: 6px;
            background: #e2e8f0;
            border-radius: 3px;
            overflow: hidden;
        }
        
        .kpi-progress-fill {
            height: 100%;
            background: linear-gradient(90deg, #3b82f6, #60a5fa);
            border-radius: 3px;
            transition: width 0.5s ease;
        }
        
        .kpi-progress-fill.success {
            background: linear-gradient(90deg, #10b981, #34d399);
        }
        
        .kpi-status {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            font-size: 12px;
            font-weight: 600;
            padding: 4px 10px;
            border-radius: 20px;
            margin-top: 8px;
        }
        
        .kpi-status.normal {
            background: #d1fae5;
            color: #065f46;
        }
        
        .kpi-status.warning {
            background: #fef3c7;
            color: #92400e;
        }
        
        .kpi-status.danger {
            background: #fee2e2;
            color: #991b1b;
        }
    </style>
    """

def get_chart_container_css():
    """获取图表容器样式"""
    return """
    <style>
        .chart-card {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 16px;
            padding: 20px;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
            margin-bottom: 20px;
        }
        
        .chart-card:hover {
            box-shadow: 0 4px 16px rgba(0, 0, 0, 0.1);
        }
        
        .chart-title {
            font-size: 16px;
            font-weight: 600;
            color: #1e293b;
            margin-bottom: 16px;
            display: flex;
            align-items: center;
            justify-content: space-between;
        }
        
        .chart-subtitle {
            font-size: 13px;
            color: #64748b;
            font-weight: 400;
        }
        
        .charts-grid {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 20px;
            margin-bottom: 20px;
        }
        
        @media (max-width: 1024px) {
            .charts-grid {
                grid-template-columns: 1fr;
            }
        }
        
        .chart-fullwidth {
            grid-column: 1 / -1;
        }
    </style>
    """
