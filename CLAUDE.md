# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Portfolio Management** (投资组合监控报表) - A Streamlit-based web application for investment portfolio tracking, analytics, and management. Supports Chinese A-shares, funds, and bonds with real-time data from EastMoney (东方财富) API.

## Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run the application
streamlit run src/app.py

# Access at http://localhost:8501
```

## Environment Variables

```bash
# Optional: EastMoney API key (free tier works without it)
export EASTMONEY_API_KEY="your_api_key"

# Optional: MiaoXiang self-select stock API key
export MX_APIKEY="your_api_key"

# Optional: Tavily API for stock name search fallback
export TAVILY_API_KEY="your_api_key"

# Recommended: Lixinger API token (provides more accurate fundamental data)
# Get your token from https://www.lixinger.com/
export LIXINGER_TOKEN="your_token_here"
```

## Architecture

### Core Modules

| File | Purpose |
|------|---------|
| `src/app.py` | Main Streamlit app with 4 pages: Dashboard, Positions, Operation Log, Import |
| `src/models.py` | Data classes: `Position`, `Cash`, `OperationLog`, `DailySnapshot`, `AssetType` enum |
| `src/database.py` | SQLite CRUD operations using context manager pattern |
| `src/collector.py` | `EastMoneyCollector` for stock/fund quotes; `YahooFinanceCollector` as backup |
| `src/mx_selfselect.py` | MiaoXiang self-select stock management (requires API key) |
| `src/stock_names.py` | Local stock code-to-name mapping fallback |

### Database

- SQLite at `data/portfolio.db`
- Tables: `positions`, `cash`, `operation_logs`, `daily_snapshots`

### Data Flow

1. **Import**: Users add positions via sidebar, CSV upload, or EastMoney API fetch
2. **Storage**: Positions stored in SQLite with extended metrics (PE, PB, KDJ, RSI, etc.)
3. **Refresh**: Real-time quotes fetched via `collector.get_stock_quote()`
4. **Display**: Dashboard shows portfolio summary with pie charts (asset allocation) and line charts (P&L trends)

## Key Features

- **Dashboard**: Total assets, cash, stock/fund market value, asset allocation pie chart, 30-day P&L trend
- **Positions**: Stock/fund/bond tabs with extended metrics (PE, PB, dividend yield, volume, turnover, MA5/30/55, KDJ, RSI), operations (add/reduce/sell)
- **Operation Log**: Tracks all buy/sell/add/reduce transactions
- **Import**: Three methods - EastMoney API fetch, CSV import, manual entry