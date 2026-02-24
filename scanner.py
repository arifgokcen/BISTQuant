"""
BIST Quant Trader - Scanner Module
Daily scanning and data fetching from Yahoo Finance
"""

import os
import ssl

# Fix SSL certificate errors on Windows
try:
    import certifi
    os.environ['SSL_CERT_FILE'] = certifi.where()
    os.environ['REQUESTS_CA_BUNDLE'] = certifi.where()
except:
    pass

import yfinance as yf
import numpy as np
from datetime import datetime, timedelta
import time
from config import BIST_TICKERS, CONFIG, DEFAULT_FILTERS
import database as db
from strategies import rank_stocks, generate_signals, get_strategy_agreements

def fetch_stock_data(ticker, filters=None, retries=3):
    """Fetch data for a single stock from Yahoo Finance"""
    if filters is None:
        filters = DEFAULT_FILTERS

    for attempt in range(retries):
        try:
            stock = yf.Ticker(ticker)
            info = stock.info

            # Price check
            price = info.get('currentPrice') or info.get('regularMarketPrice') or info.get('previousClose', 0)
            if price == 0:
                return None

            # Apply price filter
            min_price = filters.get('min_price', 0)
            max_price = filters.get('max_price', 10000)
            if price < min_price or price > max_price:
                return None

            # Market cap
            market_cap = info.get('marketCap', 0)
            if market_cap == 0:
                shares = info.get('sharesOutstanding', 0)
                if shares > 0:
                    market_cap = shares * price

            # Apply market cap filter
            min_market_cap = filters.get('min_market_cap', 0)
            max_market_cap = filters.get('max_market_cap', CONFIG.get('max_market_cap', 100_000_000_000))

            if market_cap > 0:
                if market_cap < min_market_cap or market_cap > max_market_cap:
                    return None

            data = {
                'ticker': ticker,
                'name': info.get('shortName', info.get('longName', ticker)),
                'sector': info.get('sector', info.get('industry', 'Bilinmiyor')),
                'price': price,
                'market_cap': market_cap,
            }

            # Valuation metrics
            data['pe_ratio'] = info.get('trailingPE')
            data['forward_pe'] = info.get('forwardPE')
            data['pb_ratio'] = info.get('priceToBook')
            data['dividend_yield'] = info.get('dividendYield')
            if data['dividend_yield']:
                data['dividend_yield'] *= 100

            # Apply PE filter
            if data['pe_ratio']:
                min_pe = filters.get('min_pe', 0)
                max_pe = filters.get('max_pe', 100)
                if data['pe_ratio'] < min_pe or data['pe_ratio'] > max_pe:
                    return None

            # Apply PB filter
            if data['pb_ratio']:
                min_pb = filters.get('min_pb', 0)
                max_pb = filters.get('max_pb', 50)
                if data['pb_ratio'] < min_pb or data['pb_ratio'] > max_pb:
                    return None

            # Profitability metrics
            data['roe'] = info.get('returnOnEquity')
            if data['roe']:
                data['roe'] *= 100

            # Apply ROE filter
            if data['roe']:
                min_roe = filters.get('min_roe', -100)
                max_roe = filters.get('max_roe', 200)
                if data['roe'] < min_roe or data['roe'] > max_roe:
                    return None

            data['roa'] = info.get('returnOnAssets')
            if data['roa']:
                data['roa'] *= 100
            data['net_margin'] = info.get('profitMargins')
            if data['net_margin']:
                data['net_margin'] *= 100

            # Quality metrics
            data['debt_equity'] = info.get('debtToEquity')
            data['current_ratio'] = info.get('currentRatio')

            # Calculate Piotroski score (simplified)
            data['piotroski_score'] = calculate_simplified_piotroski(data, info)

            # Apply Piotroski filter
            min_piotroski = filters.get('min_piotroski', 0)
            max_piotroski = filters.get('max_piotroski', 9)
            if data['piotroski_score'] < min_piotroski or data['piotroski_score'] > max_piotroski:
                return None

            # Momentum (price returns)
            try:
                hist = stock.history(period='1y')
                if not hist.empty and len(hist) > 20:
                    current = hist['Close'].iloc[-1]
                    if len(hist) >= 126:  # ~6 months
                        price_6m = hist['Close'].iloc[-126]
                        data['momentum_6m'] = ((current - price_6m) / price_6m) * 100
                    if len(hist) >= 252:  # ~12 months
                        price_12m = hist['Close'].iloc[-252]
                        data['momentum_12m'] = ((current - price_12m) / price_12m) * 100
                    elif len(hist) >= 200:
                        price_12m = hist['Close'].iloc[0]
                        data['momentum_12m'] = ((current - price_12m) / price_12m) * 100

                    # Volume check
                    if filters.get('min_volume', 0) > 0:
                        avg_volume = hist['Volume'].mean() if 'Volume' in hist else 0
                        if avg_volume < filters['min_volume']:
                            return None
            except:
                pass

            # Sector filter
            if filters.get('sectors') and len(filters['sectors']) > 0:
                if data['sector'] not in filters['sectors']:
                    return None

            # Exclude financials filter
            if filters.get('exclude_financials', False):
                financial_keywords = ['Bank', 'Banka', 'Finance', 'Finans', 'Insurance', 'Sigorta', 'Holding']
                if any(kw.lower() in (data['sector'] or '').lower() for kw in financial_keywords):
                    return None

            return data

        except Exception as e:
            if attempt < retries - 1:
                time.sleep(1)
            continue

    return None

def calculate_simplified_piotroski(data, info):
    """Calculate simplified Piotroski F-Score"""
    score = 0

    # 1. ROA > 0
    if data.get('roa') and data['roa'] > 0:
        score += 1

    # 2. ROE > 0
    if data.get('roe') and data['roe'] > 0:
        score += 1

    # 3. Positive operating cash flow (proxy: positive margins)
    if data.get('net_margin') and data['net_margin'] > 0:
        score += 1

    # 4. Cash flow > Net Income (proxy: operating margin > net margin)
    op_margin = info.get('operatingMargins')
    if op_margin and data.get('net_margin'):
        if op_margin * 100 > data['net_margin']:
            score += 1

    # 5. Lower debt ratio (D/E < 100)
    if data.get('debt_equity') and data['debt_equity'] < 100:
        score += 1

    # 6. Higher current ratio (> 1)
    if data.get('current_ratio') and data['current_ratio'] > 1:
        score += 1

    # 7. No dilution (proxy: always give point for simplicity)
    score += 1

    # 8. Higher gross margin (proxy: positive gross margin)
    gross_margin = info.get('grossMargins')
    if gross_margin and gross_margin > 0:
        score += 1

    # 9. Higher asset turnover (proxy: positive revenue growth)
    rev_growth = info.get('revenueGrowth')
    if rev_growth and rev_growth > 0:
        score += 1

    return score

def fetch_benchmark_price():
    """Fetch XU100 benchmark price"""
    try:
        xu100 = yf.Ticker('XU100.IS')
        info = xu100.info
        return info.get('regularMarketPrice') or info.get('previousClose', 0)
    except:
        return 0

def run_daily_scan(progress_callback=None, filters=None):
    """
    Run daily scan on all BIST stocks with optional filters
    Returns scan results
    """
    if filters is None:
        # Load saved filters or use defaults
        import json
        saved_filters = db.get_setting('scan_filters', '{}')
        try:
            filters = json.loads(saved_filters) if saved_filters else DEFAULT_FILTERS
        except:
            filters = DEFAULT_FILTERS

    results = {
        'status': 'running',
        'stocks_scanned': 0,
        'stocks_valid': 0,
        'stocks_filtered': 0,
        'signals': [],
        'top_picks': [],
        'errors': [],
        'benchmark_price': 0,
        'filters_applied': filters,
    }

    stocks_data = []
    total = len(BIST_TICKERS)

    # Fetch data for each stock
    for i, ticker in enumerate(BIST_TICKERS):
        if progress_callback:
            progress_callback(i + 1, total, ticker.replace('.IS', ''))

        data = fetch_stock_data(ticker, filters)

        if data:
            stocks_data.append(data)
            results['stocks_valid'] += 1
        else:
            results['stocks_filtered'] += 1

        results['stocks_scanned'] += 1

        # Small delay to avoid rate limiting
        if (i + 1) % 50 == 0:
            time.sleep(0.5)

    if not stocks_data:
        results['status'] = 'error'
        results['message'] = 'Hiç hisse verisi alınamadı veya tüm hisseler filtrelendi'
        return results

    # Rank stocks with composite scores
    ranked_stocks = rank_stocks(stocks_data)

    # Save to database
    for stock in ranked_stocks:
        db.save_stock(stock)

    # Get open positions
    open_positions = db.get_open_positions()

    # Update position current values
    for position in open_positions:
        ticker_short = position['ticker'].replace('.IS', '')
        stock = next((s for s in ranked_stocks if s['ticker'].replace('.IS', '') == ticker_short), None)
        if stock:
            db.update_position_current_values(
                position['id'],
                stock['price'],
                stock['composite_score']
            )

    # Generate signals
    signals = generate_signals(ranked_stocks, open_positions)
    results['signals'] = signals

    # Save signals to database
    for signal in signals:
        db.add_signal(
            signal['ticker'],
            signal['type'],
            signal['price'],
            signal['score'],
            signal['strategies_agreed'],
            signal['reason']
        )

    # Top picks
    results['top_picks'] = [
        {
            'ticker': s['ticker'],
            'name': s.get('name', s['ticker']),
            'sector': s.get('sector', ''),
            'price': s['price'],
            'score': s['composite_score'],
            'strategies_agreed': s['strategies_agreed'],
            'rank': s['rank'],
        }
        for s in ranked_stocks[:10]
    ]

    # Benchmark
    results['benchmark_price'] = fetch_benchmark_price()

    # Save scan record
    db.add_scan_record(
        results['stocks_scanned'],
        len(signals),
        [s['ticker'] for s in results['top_picks'][:5]],
        results['benchmark_price']
    )

    # Update last scan date
    db.set_setting('last_scan_date', datetime.now().strftime('%Y-%m-%d %H:%M'))

    # Record performance
    portfolio_value = sum(
        (p.get('current_price') or p['entry_price']) * p['quantity']
        for p in db.get_open_positions()
    )
    cash = float(db.get_setting('current_cash', 100000))
    db.add_performance_record(portfolio_value, cash, results['benchmark_price'])

    results['status'] = 'completed'
    results['message'] = f"{results['stocks_valid']} hisse analiz edildi ({results['stocks_filtered']} filtrelendi), {len(signals)} sinyal üretildi"

    return results

def get_stock_detail(ticker):
    """Get detailed data for a single stock"""
    # First check database
    conn = db.get_connection()
    cursor = conn.cursor()

    # Try with and without .IS suffix
    cursor.execute('SELECT * FROM stocks WHERE ticker = ? OR ticker = ?',
                   (ticker, ticker + '.IS'))
    row = cursor.fetchone()
    conn.close()

    if row:
        stock_data = dict(row)

        # Get strategy agreements
        all_stocks = db.get_all_stocks()
        agreements = get_strategy_agreements(stock_data, all_stocks)
        stock_data['agreements'] = agreements

        # Calculate Valuation Score (0-100)
        valuation_score = 50  # Base score

        # P/E contribution (25 points max) - Lower is better
        pe = stock_data.get('pe_ratio', 0) or 0
        if 0 < pe <= 8:
            valuation_score += 25  # Very cheap
        elif 8 < pe <= 12:
            valuation_score += 20  # Cheap
        elif 12 < pe <= 18:
            valuation_score += 15  # Fair
        elif 18 < pe <= 25:
            valuation_score += 10  # Slightly expensive
        elif pe > 25:
            valuation_score += 0   # Expensive

        # P/B contribution (25 points max) - Lower is better
        pb = stock_data.get('pb_ratio', 0) or 0
        if 0 < pb <= 1:
            valuation_score += 25  # Very cheap (below book value)
        elif 1 < pb <= 2:
            valuation_score += 20  # Cheap
        elif 2 < pb <= 3:
            valuation_score += 15  # Fair
        elif 3 < pb <= 5:
            valuation_score += 10  # Slightly expensive
        elif pb > 5:
            valuation_score += 0   # Expensive

        # ROE contribution (15 points max) - Higher is better
        roe = stock_data.get('roe', 0) or 0
        if roe >= 25:
            valuation_score += 15
        elif roe >= 15:
            valuation_score += 12
        elif roe >= 10:
            valuation_score += 8
        elif roe >= 5:
            valuation_score += 4

        # ROA contribution (10 points max) - Higher is better
        roa = stock_data.get('roa', 0) or 0
        if roa >= 15:
            valuation_score += 10
        elif roa >= 10:
            valuation_score += 8
        elif roa >= 5:
            valuation_score += 5
        elif roa >= 2:
            valuation_score += 2

        # Piotroski bonus (5 points max)
        piotroski = stock_data.get('piotroski_score', 0) or 0
        if piotroski >= 7:
            valuation_score += 5
        elif piotroski >= 5:
            valuation_score += 3

        # Cap at 100
        stock_data['valuation_score'] = min(100, max(0, valuation_score))

        return stock_data

    return None

def get_ticker_count():
    """Get total ticker count"""
    return len(BIST_TICKERS)
