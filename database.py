"""
BIST Quant Trader - Database Module (SQLite)
"""

import sqlite3
import json
from datetime import datetime, timedelta
from config import DB_PATH

def get_connection():
    """Get database connection"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_database():
    """Initialize database tables"""
    conn = get_connection()
    cursor = conn.cursor()

    # Stocks table - current stock data
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS stocks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT UNIQUE NOT NULL,
            name TEXT,
            sector TEXT,
            price REAL,
            market_cap REAL,
            pe_ratio REAL,
            forward_pe REAL,
            pb_ratio REAL,
            roe REAL,
            roa REAL,
            net_margin REAL,
            debt_equity REAL,
            current_ratio REAL,
            dividend_yield REAL,
            piotroski_score INTEGER,
            momentum_6m REAL,
            momentum_12m REAL,
            composite_score REAL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Portfolio table - current holdings
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS portfolio (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            entry_date DATE NOT NULL,
            entry_price REAL NOT NULL,
            quantity INTEGER DEFAULT 1,
            entry_score REAL,
            current_price REAL,
            current_score REAL,
            unrealized_pnl REAL,
            unrealized_pnl_pct REAL,
            status TEXT DEFAULT 'OPEN',
            exit_date DATE,
            exit_price REAL,
            realized_pnl REAL,
            realized_pnl_pct REAL,
            exit_reason TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Signals table - historical buy/sell signals
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS signals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            signal_type TEXT NOT NULL,
            signal_date DATE NOT NULL,
            price REAL,
            score REAL,
            strategies_agreed INTEGER,
            reason TEXT,
            executed INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Daily scans table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS scans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scan_date DATE NOT NULL,
            stocks_scanned INTEGER,
            signals_generated INTEGER,
            top_picks TEXT,
            benchmark_price REAL,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Performance table - daily portfolio value
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS performance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date DATE UNIQUE NOT NULL,
            portfolio_value REAL,
            cash_value REAL,
            total_value REAL,
            daily_return REAL,
            cumulative_return REAL,
            benchmark_value REAL,
            benchmark_return REAL,
            alpha REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Settings table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    conn.commit()
    conn.close()

    # Set default settings
    set_setting('initial_capital', '100000')
    set_setting('current_cash', '100000')
    set_setting('last_scan_date', '')

def set_setting(key, value):
    """Set a setting value"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR REPLACE INTO settings (key, value, updated_at)
        VALUES (?, ?, ?)
    ''', (key, str(value), datetime.now()))
    conn.commit()
    conn.close()

def get_setting(key, default=None):
    """Get a setting value"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT value FROM settings WHERE key = ?', (key,))
    row = cursor.fetchone()
    conn.close()
    return row['value'] if row else default

def save_stock(stock_data):
    """Save or update stock data"""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
        INSERT OR REPLACE INTO stocks
        (ticker, name, sector, price, market_cap, pe_ratio, forward_pe, pb_ratio,
         roe, roa, net_margin, debt_equity, current_ratio, dividend_yield,
         piotroski_score, momentum_6m, momentum_12m, composite_score, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        stock_data.get('ticker'),
        stock_data.get('name'),
        stock_data.get('sector'),
        stock_data.get('price'),
        stock_data.get('market_cap'),
        stock_data.get('pe_ratio'),
        stock_data.get('forward_pe'),
        stock_data.get('pb_ratio'),
        stock_data.get('roe'),
        stock_data.get('roa'),
        stock_data.get('net_margin'),
        stock_data.get('debt_equity'),
        stock_data.get('current_ratio'),
        stock_data.get('dividend_yield'),
        stock_data.get('piotroski_score'),
        stock_data.get('momentum_6m'),
        stock_data.get('momentum_12m'),
        stock_data.get('composite_score'),
        datetime.now()
    ))

    conn.commit()
    conn.close()

def get_all_stocks():
    """Get all stocks"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM stocks ORDER BY composite_score DESC')
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_top_stocks(limit=5):
    """Get top stocks by composite score"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM stocks ORDER BY composite_score DESC LIMIT ?', (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def add_portfolio_position(ticker, entry_price, quantity, entry_score, notes=''):
    """Add a new portfolio position"""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
        INSERT INTO portfolio (ticker, entry_date, entry_price, quantity, entry_score,
                              current_price, current_score, status, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'OPEN', ?)
    ''', (ticker, datetime.now().date(), entry_price, quantity, entry_score, entry_price, entry_score, notes))

    conn.commit()
    conn.close()

def close_portfolio_position(position_id, exit_price, exit_reason):
    """Close a portfolio position"""
    conn = get_connection()
    cursor = conn.cursor()

    # Get position details
    cursor.execute('SELECT * FROM portfolio WHERE id = ?', (position_id,))
    position = cursor.fetchone()

    if position:
        entry_price = position['entry_price']
        realized_pnl = (exit_price - entry_price) * position['quantity']
        realized_pnl_pct = ((exit_price - entry_price) / entry_price) * 100

        cursor.execute('''
            UPDATE portfolio
            SET status = 'CLOSED', exit_date = ?, exit_price = ?,
                realized_pnl = ?, realized_pnl_pct = ?, exit_reason = ?
            WHERE id = ?
        ''', (datetime.now().date(), exit_price, realized_pnl, realized_pnl_pct, exit_reason, position_id))

    conn.commit()
    conn.close()

def get_open_positions():
    """Get all open portfolio positions"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM portfolio WHERE status = 'OPEN' ORDER BY entry_date DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_closed_positions():
    """Get all closed portfolio positions"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM portfolio WHERE status = 'CLOSED' ORDER BY exit_date DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def update_position_current_values(position_id, current_price, current_score):
    """Update current price and score for a position"""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('SELECT entry_price, quantity FROM portfolio WHERE id = ?', (position_id,))
    position = cursor.fetchone()

    if position:
        unrealized_pnl = (current_price - position['entry_price']) * position['quantity']
        unrealized_pnl_pct = ((current_price - position['entry_price']) / position['entry_price']) * 100

        cursor.execute('''
            UPDATE portfolio
            SET current_price = ?, current_score = ?, unrealized_pnl = ?, unrealized_pnl_pct = ?
            WHERE id = ?
        ''', (current_price, current_score, unrealized_pnl, unrealized_pnl_pct, position_id))

    conn.commit()
    conn.close()

def add_signal(ticker, signal_type, price, score, strategies_agreed, reason):
    """Add a new signal"""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
        INSERT INTO signals (ticker, signal_type, signal_date, price, score, strategies_agreed, reason)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (ticker, signal_type, datetime.now().date(), price, score, strategies_agreed, reason))

    conn.commit()
    conn.close()

def get_recent_signals(days=30):
    """Get recent signals"""
    conn = get_connection()
    cursor = conn.cursor()

    cutoff_date = (datetime.now() - timedelta(days=days)).date()
    cursor.execute('''
        SELECT * FROM signals
        WHERE signal_date >= ?
        ORDER BY signal_date DESC, created_at DESC
    ''', (cutoff_date,))

    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def add_scan_record(stocks_scanned, signals_generated, top_picks, benchmark_price):
    """Add a scan record"""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
        INSERT INTO scans (scan_date, stocks_scanned, signals_generated, top_picks, benchmark_price)
        VALUES (?, ?, ?, ?, ?)
    ''', (datetime.now().date(), stocks_scanned, signals_generated, json.dumps(top_picks), benchmark_price))

    conn.commit()
    conn.close()

    set_setting('last_scan_date', datetime.now().strftime('%Y-%m-%d %H:%M'))

def add_performance_record(portfolio_value, cash_value, benchmark_value):
    """Add daily performance record"""
    conn = get_connection()
    cursor = conn.cursor()

    total_value = portfolio_value + cash_value

    # Get previous day's record
    cursor.execute('SELECT * FROM performance ORDER BY date DESC LIMIT 1')
    prev = cursor.fetchone()

    if prev:
        daily_return = ((total_value - prev['total_value']) / prev['total_value']) * 100
        initial = float(get_setting('initial_capital', 100000))
        cumulative_return = ((total_value - initial) / initial) * 100
        benchmark_return = ((benchmark_value - prev['benchmark_value']) / prev['benchmark_value']) * 100 if prev['benchmark_value'] else 0
        alpha = daily_return - benchmark_return
    else:
        daily_return = 0
        cumulative_return = 0
        benchmark_return = 0
        alpha = 0

    cursor.execute('''
        INSERT OR REPLACE INTO performance
        (date, portfolio_value, cash_value, total_value, daily_return, cumulative_return,
         benchmark_value, benchmark_return, alpha)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (datetime.now().date(), portfolio_value, cash_value, total_value,
          daily_return, cumulative_return, benchmark_value, benchmark_return, alpha))

    conn.commit()
    conn.close()

def get_performance_history(days=365):
    """Get performance history"""
    conn = get_connection()
    cursor = conn.cursor()

    cutoff_date = (datetime.now() - timedelta(days=days)).date()
    cursor.execute('''
        SELECT * FROM performance
        WHERE date >= ?
        ORDER BY date ASC
    ''', (cutoff_date,))

    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_portfolio_stats():
    """Get portfolio statistics"""
    conn = get_connection()
    cursor = conn.cursor()

    # Open positions stats
    cursor.execute('''
        SELECT
            COUNT(*) as open_positions,
            SUM(current_price * quantity) as total_value,
            SUM(unrealized_pnl) as total_unrealized_pnl,
            AVG(unrealized_pnl_pct) as avg_unrealized_pnl_pct
        FROM portfolio WHERE status = 'OPEN'
    ''')
    open_stats = dict(cursor.fetchone())

    # Closed positions stats
    cursor.execute('''
        SELECT
            COUNT(*) as closed_positions,
            SUM(realized_pnl) as total_realized_pnl,
            AVG(realized_pnl_pct) as avg_realized_pnl_pct,
            SUM(CASE WHEN realized_pnl > 0 THEN 1 ELSE 0 END) as winning_trades,
            SUM(CASE WHEN realized_pnl <= 0 THEN 1 ELSE 0 END) as losing_trades
        FROM portfolio WHERE status = 'CLOSED'
    ''')
    closed_stats = dict(cursor.fetchone())

    conn.close()

    # Calculate win rate
    total_closed = closed_stats['closed_positions'] or 0
    winning = closed_stats['winning_trades'] or 0
    win_rate = (winning / total_closed * 100) if total_closed > 0 else 0

    return {
        **open_stats,
        **closed_stats,
        'win_rate': win_rate
    }

def get_sector_distribution():
    """Get portfolio sector distribution"""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
        SELECT s.sector, SUM(p.current_price * p.quantity) as value
        FROM portfolio p
        JOIN stocks s ON p.ticker = s.ticker
        WHERE p.status = 'OPEN'
        GROUP BY s.sector
        ORDER BY value DESC
    ''')

    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

# Initialize database on import (with error handling)
try:
    init_database()
except Exception as e:
    print(f"Database initialization warning: {e}")
