# AGENTS.md

Guidance for AI agents working with this portfolio management codebase.

## Build Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run the application
streamlit run src/app.py

# Run all tests (with coverage)
python -m pytest tests/ -v --cov=src --cov-report=term-missing

# Run tests with coverage report
python -m pytest tests/ -v --cov=src --cov-report=html:coverage_html

# Run a single test file
python -m pytest tests/test_collector.py -v

# Run a specific test class
python -m pytest tests/test_collector.py::TestYahooFinanceCollector -v

# Run a specific test method
python -m pytest tests/test_collector.py::TestYahooFinanceCollector::test_yahoo_has_get_stock_quote_method -v

# Check coverage (must be >= 70%)
python -m pytest tests/ --cov=src --cov-fail-under=70
```

## Lint/Format Commands

```bash
# Check code style (if ruff/black installed)
ruff check src/
ruff format src/

# Or use flake8/pylint
flake8 src/

# Type checking (optional)
mypy src/
```

## Project Structure

```
portfolio_management/
├── src/                    # Main source code
│   ├── app.py             # Streamlit entry point
│   ├── models.py          # Dataclasses: Position, Cash, etc.
│   ├── database.py        # SQLite operations
│   ├── collector.py       # Data fetchers (EastMoney, Yahoo, Lixinger)
│   └── stock_names.py     # Code-to-name mappings
├── tests/                 # Test files
├── data/                  # SQLite database (auto-created)
└── requirements.txt       # Dependencies
```

## Code Style Guidelines

### Imports
- Standard library first, then third-party, then local modules
- Use `from typing import Optional, List, Dict, Any` for type hints
- Local imports use relative or absolute paths with sys.path adjustment

### Naming Conventions
- **snake_case** for functions, variables, file names
- **PascalCase** for classes (Position, AssetType, DailySnapshot)
- **UPPER_CASE** for constants and enums (AssetType.STOCK)
- Private helpers use single underscore prefix: `_fetch_stock_name`

### Type Hints
- Always use type hints for function parameters and return values
- Use `Optional[T]` for nullable values
- Use specific container types: `List[Position]`, `Dict[str, Any]`
- Dataclasses for data models with proper field types

### Docstrings
- Use triple quotes with Chinese descriptions
- Format: Brief description + detailed explanation
- Example:
```python
def get_stock_quote(code: str) -> Dict[str, Any]:
    """
    获取股票行情数据
    
    从东方财富API获取实时行情，包含价格、成交量、技术指标等
    """
```

### Error Handling
- Use try/except with specific exception types
- Always include error messages in Chinese
- Use context managers for database connections (see database.py pattern)
- Log errors with print() for debugging

```python
try:
    result = fetch_data()
except requests.RequestException as e:
    print(f"请求失败: {e}")
    raise
```

### Database Patterns
- Always use `@contextmanager` for connections (see database.py:24-36)
- Auto-commit on success, rollback on failure
- Use parameterized queries to prevent SQL injection

### Testing Patterns
- Use pytest with descriptive class and method names
- Mock external APIs with `unittest.mock.patch`
- Add test file paths to sys.path for imports:
```python
src_path = os.path.join(os.path.dirname(__file__), '..', 'src')
sys.path.insert(0, os.path.abspath(src_path))
```
- Test docstrings explain the problem and expected behavior in Chinese

## Key Conventions

1. **Currency handling**: Always check `currency` field (CNY/HKD/USD)
2. **Stock codes**: 
   - A-shares: 6 digits (000333, 600519)
   - HK stocks: 4-5 digits starting with 0
3. **API fallback**: Implement fallback collectors (EastMoney → Yahoo → Lixinger)
4. **Session state**: Streamlit uses st.session_for persistence
5. **Database path**: Auto-create data/ directory if missing

## TDD Development Rules (MANDATORY)

### Rule 1: Test First
**Golden Rule**: **NEVER write production code before test code.**

```
CORRECT workflow:
1. Write failing test (Red)
2. Write minimal code to pass (Green)  
3. Refactor (Keep Green)
4. Repeat

INCORRECT workflow:
1. Write production code ❌
2. Write test ❌
```

### Rule 2: Test Coverage Requirements
**MANDATORY minimums**:
- New code: **100% coverage** (no exceptions)
- Core logic (finance/database): **100% coverage**
- UI components: **80% coverage** (business logic only)
- Overall project: **≥70% coverage**


**Pre-commit hook**:
```bash
python -m pytest tests/ --cov=src --cov-fail-under=70
# If this fails, CANOT commit
```

### Rule 3: Test Naming Convention
```python
# Format: test_<module>_<scenario>_<expected_result>
def test_calculator_add_two_positive_numbers_returns_sum():
    pass

def test_collector_get_stock_quote_with_invalid_code_raises_error():
    pass

def test_database_add_duplicate_position_updates_existing():
    pass
```

### Rule 4: Test Structure (Arrange-Act-Assert)
```python
def test_example():
    """
    Problem: <what issue does this solve?>
    Scenario: <specific test case>
    Expected: <what should happen>
    """
    # Arrange (Setup)
    mock_data = {...}
    
    # Act (Execute)
    result = function_to_test(mock_data)
    
    # Assert (Validate)
    assert result == expected
```

### Rule 5: Mock External Dependencies
**ALWAYS mock**: APIs, database, file system, network
```python
from unittest.mock import patch, MagicMock, mock_open

@patch('module.requests.get')
def test_api_timeout_handling(mock_get):
    mock_get.side_effect = TimeoutError()
    result = fetch_data()
    assert result == {}  # Graceful degradation
```

### Rule 6: Test Isolation
- Each test must be **independent**
- No shared state between tests
- Use `setup_method`/`teardown_method` for cleanup
- Database tests use **test database** (never production)

### Rule 7: Run Tests Before Commit
```bash
# Required pre-commit check
python -m pytest tests/ -v --cov=src --cov-report=term-missing --cov-fail-under=70

# If coverage < 70% or tests fail → FIX BEFORE COMMIT
```
c -b
## Dependencies

Core: streamlit, pandas, numpy, sqlalchemy, plotly, requests
Optional: pytesseract, Pillow (for OCR), yfinance, pandas-ta

## Environment Variables

```bash
export LIXINGER_TOKEN="your_token"
export EASTMONEY_API_KEY="optional_key"
export TAVILY_API_KEY="for_search_fallback"
```
