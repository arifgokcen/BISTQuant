"""
BIST Quant Trader - Flask Web Application
"""

import os
import ssl

# Fix SSL certificate errors on Windows (especially with Turkish characters in username)
try:
    import certifi
    os.environ['SSL_CERT_FILE'] = certifi.where()
    os.environ['REQUESTS_CA_BUNDLE'] = certifi.where()
except:
    pass

from flask import Flask, render_template, jsonify, request, Response
from datetime import datetime
import threading
import json

import database as db
from scanner import run_daily_scan, get_stock_detail
from strategies import get_strategy_summary, rank_stocks
from config import CONFIG, TOP_STRATEGIES, COLORS, DEFAULT_FILTERS, SECTORS, BIST_TICKERS
import backtest
import optimizer

app = Flask(__name__)

# Global scan state
scan_state = {
    'running': False,
    'progress': 0,
    'total': 0,
    'current_ticker': '',
    'results': None,
}

@app.route('/')
def index():
    """Main dashboard"""
    return render_template('index.html', colors=COLORS)

@app.route('/api/dashboard')
def api_dashboard():
    """Get dashboard data"""
    # Portfolio stats
    stats = db.get_portfolio_stats()

    # Recent performance
    performance = db.get_performance_history(30)

    # Top stocks
    top_stocks = db.get_top_stocks(5)

    # Recent signals
    signals = db.get_recent_signals(7)

    # Last scan
    last_scan = db.get_setting('last_scan_date', 'Henüz tarama yapılmadı')

    # Open positions
    positions = db.get_open_positions()

    return jsonify({
        'stats': stats,
        'performance': performance,
        'top_stocks': top_stocks,
        'signals': signals,
        'last_scan': last_scan,
        'positions': positions,
        'config': CONFIG,
    })

@app.route('/api/scan/start', methods=['POST'])
def api_start_scan():
    """Start daily scan with filters"""
    global scan_state

    if scan_state['running']:
        return jsonify({'error': 'Tarama zaten çalışıyor'}), 400

    # Get filters from request
    filters = request.json.get('filters', {}) if request.json else {}

    def run_scan():
        global scan_state
        scan_state['running'] = True
        scan_state['progress'] = 0

        def progress_callback(current, total, ticker):
            scan_state['progress'] = current
            scan_state['total'] = total
            scan_state['current_ticker'] = ticker

        results = run_daily_scan(progress_callback, filters)
        scan_state['results'] = results
        scan_state['running'] = False

    thread = threading.Thread(target=run_scan)
    thread.start()

    return jsonify({'status': 'started'})

@app.route('/api/scan/status')
def api_scan_status():
    """Get scan status"""
    return jsonify(scan_state)

@app.route('/api/scan/stop', methods=['POST'])
def api_stop_scan():
    """Stop running scan"""
    global scan_state
    scan_state['running'] = False
    scan_state['progress'] = 0
    scan_state['total'] = 0
    scan_state['current_ticker'] = ''
    return jsonify({'status': 'stopped'})

@app.route('/api/stocks')
def api_stocks():
    """Get all stocks"""
    stocks = db.get_all_stocks()
    return jsonify(stocks)

@app.route('/api/stock/<ticker>')
def api_stock_detail(ticker):
    """Get stock detail"""
    stock = get_stock_detail(ticker)
    if stock:
        return jsonify(stock)
    return jsonify({'error': 'Hisse bulunamadı'}), 404

@app.route('/api/stock/<ticker>/history')
def api_stock_history(ticker):
    """Get stock price history for charts"""
    import yfinance as yf
    from datetime import datetime, timedelta

    # Ensure .IS suffix
    if not ticker.endswith('.IS'):
        ticker = ticker + '.IS'

    try:
        stock = yf.Ticker(ticker)

        # Get 1 year of daily data
        end_date = datetime.now()
        start_date = end_date - timedelta(days=365)
        hist = stock.history(start=start_date, end=end_date)

        if hist.empty:
            return jsonify({'error': 'Veri bulunamadı'}), 404

        # Format price data for chart
        prices = []
        for date, row in hist.iterrows():
            prices.append({
                'date': date.strftime('%Y-%m-%d'),
                'open': round(row['Open'], 2),
                'high': round(row['High'], 2),
                'low': round(row['Low'], 2),
                'close': round(row['Close'], 2),
                'volume': int(row['Volume'])
            })

        # Calculate technical indicators
        closes = hist['Close'].values

        # Moving averages
        ma20 = hist['Close'].rolling(window=20).mean().fillna(0).tolist()
        ma50 = hist['Close'].rolling(window=50).mean().fillna(0).tolist()
        ma200 = hist['Close'].rolling(window=200).mean().fillna(0).tolist()

        # RSI
        delta = hist['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        rsi = (100 - (100 / (1 + rs))).fillna(50).tolist()

        # Performance metrics
        current_price = closes[-1]
        price_1w = closes[-5] if len(closes) > 5 else closes[0]
        price_1m = closes[-22] if len(closes) > 22 else closes[0]
        price_3m = closes[-66] if len(closes) > 66 else closes[0]
        price_1y = closes[0]

        performance = {
            'week': round((current_price - price_1w) / price_1w * 100, 2),
            'month': round((current_price - price_1m) / price_1m * 100, 2),
            'quarter': round((current_price - price_3m) / price_3m * 100, 2),
            'year': round((current_price - price_1y) / price_1y * 100, 2)
        }

        # Support/Resistance levels
        high_52w = max(closes)
        low_52w = min(closes)

        # Calculate Technical Score (0-100)
        technical_score = 50  # Base score

        # RSI contribution (30 points max)
        current_rsi = rsi[-1] if rsi else 50
        if 40 <= current_rsi <= 60:
            technical_score += 15  # Neutral zone
        elif 30 <= current_rsi < 40:
            technical_score += 25  # Oversold, potential buy
        elif current_rsi < 30:
            technical_score += 30  # Very oversold, strong buy signal
        elif 60 < current_rsi <= 70:
            technical_score += 10  # Getting overbought
        else:
            technical_score += 0  # Overbought

        # MA relationship (20 points max)
        current_ma20 = ma20[-1] if ma20 else current_price
        current_ma50 = ma50[-1] if ma50 else current_price
        if current_price > current_ma20 > 0:
            technical_score += 10  # Above MA20
        if current_price > current_ma50 > 0:
            technical_score += 10  # Above MA50

        # Momentum contribution (based on performance, 20 points max)
        month_perf = performance['month']
        if month_perf > 10:
            technical_score += 20
        elif month_perf > 5:
            technical_score += 15
        elif month_perf > 0:
            technical_score += 10
        elif month_perf > -5:
            technical_score += 5

        # Trend strength (10 points max) - MA20 > MA50 indicates uptrend
        if current_ma20 > current_ma50 > 0:
            technical_score += 10

        # Cap at 100
        technical_score = min(100, max(0, technical_score))

        return jsonify({
            'prices': prices,
            'ma20': ma20[-len(prices):],
            'ma50': ma50[-len(prices):],
            'ma200': ma200[-len(prices):],
            'rsi': rsi[-len(prices):],
            'performance': performance,
            'high_52w': round(high_52w, 2),
            'low_52w': round(low_52w, 2),
            'current': round(current_price, 2),
            'technical_score': round(technical_score)
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/stock/<ticker>/score-history')
def api_stock_score_history(ticker):
    """Get historical scores for a stock - shows how score changed over time"""
    import yfinance as yf
    from datetime import datetime, timedelta
    import numpy as np
    import pandas as pd

    # Get signal settings from query parameters
    entry_threshold = request.args.get('entry_threshold', 60, type=int)
    exit_threshold = request.args.get('exit_threshold', 40, type=int)
    trailing_stop = request.args.get('trailing_stop', 15, type=int)
    min_holding = request.args.get('min_holding', 5, type=int)
    smart_money_filter = request.args.get('smart_money_filter', 'false').lower() == 'true'

    # Ensure .IS suffix
    if not ticker.endswith('.IS'):
        ticker = ticker + '.IS'

    try:
        stock = yf.Ticker(ticker)
        info = stock.info or {}

        # Get 3 years of daily data for comprehensive signal history
        end_date = datetime.now()
        start_date = end_date - timedelta(days=365*3)  # 3 years
        hist = stock.history(start=start_date, end=end_date)

        if hist.empty:
            return jsonify({'error': 'Veri bulunamadı'}), 404

        # Pre-calculate indicators for the entire period
        closes = hist['Close']
        highs = hist['High']
        lows = hist['Low']
        volumes = hist['Volume']

        # Moving averages
        ma20 = closes.rolling(window=20).mean()
        ma50 = closes.rolling(window=50).mean()

        # === SMART MONEY INDICATORS ===
        # 1. Volume ratio (current volume / 20-day average)
        vol_ma20 = volumes.rolling(window=20).mean()
        volume_ratio = volumes / vol_ma20

        # 2. Accumulation/Distribution indicator
        # AD = ((Close - Low) - (High - Close)) / (High - Low) * Volume
        # Measures if closing near high (accumulation) or low (distribution)
        clv = ((closes - lows) - (highs - closes)) / (highs - lows + 0.0001)  # Close Location Value
        ad_raw = clv * volumes
        ad_line = ad_raw.rolling(window=20).mean()  # Smoothed A/D

        # 3. Relative Strength vs BIST100 (XU100)
        try:
            xu100 = yf.Ticker("XU100.IS")
            xu100_hist = xu100.history(start=start_date, end=end_date)
            xu100_returns = xu100_hist['Close'].pct_change(periods=20) * 100  # 20-day return
            stock_returns = closes.pct_change(periods=20) * 100
            # Align indices
            relative_strength = stock_returns - xu100_returns.reindex(stock_returns.index, method='ffill')
        except:
            relative_strength = pd.Series(0, index=closes.index)

        # 4. Trend alignment score
        # Price > MA20 > MA50 = strong uptrend

        # RSI
        delta = closes.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))

        # Momentum (1-month and 3-month returns)
        mom_1m = closes.pct_change(periods=22) * 100
        mom_3m = closes.pct_change(periods=66) * 100

        # Piotroski base score (simplified - use fixed value from info)
        piotroski_score = 5  # Default
        try:
            if info.get('returnOnAssets', 0) > 0: piotroski_score += 1
            if info.get('operatingCashflow', 0) > 0: piotroski_score += 1
            if info.get('debtToEquity', 100) < 100: piotroski_score += 1
            if info.get('currentRatio', 0) > 1: piotroski_score += 1
        except:
            pass
        piotroski_normalized = (piotroski_score / 9) * 40  # 40 points max

        # Calculate score for each day - start from day 20 (minimum for MA20)
        score_history = []
        dates = []

        for i, date in enumerate(hist.index):
            if i < 20:  # Need at least 20 days for MA20
                continue

            # Base score from Piotroski (static)
            total_score = piotroski_normalized

            # Momentum score (30 points max) - use available data
            momentum_score = 0
            m1 = mom_1m.iloc[i] if i >= 22 and not np.isnan(mom_1m.iloc[i]) else 0
            m3 = mom_3m.iloc[i] if i >= 66 and not np.isnan(mom_3m.iloc[i]) else m1 * 1.5  # estimate

            if m1 > 10: momentum_score += 15
            elif m1 > 5: momentum_score += 10
            elif m1 > 0: momentum_score += 5

            if m3 > 20: momentum_score += 15
            elif m3 > 10: momentum_score += 10
            elif m3 > 0: momentum_score += 5

            total_score += momentum_score

            # RSI score (20 points max)
            rsi_val = rsi.iloc[i] if not np.isnan(rsi.iloc[i]) else 50
            if 30 <= rsi_val <= 70:
                total_score += 15
            elif rsi_val < 30:
                total_score += 20  # Oversold
            else:
                total_score += 5

            # MA score (10 points max)
            price = closes.iloc[i]
            ma20_val = ma20.iloc[i] if not np.isnan(ma20.iloc[i]) else price
            ma50_val = ma50.iloc[i] if i >= 50 and not np.isnan(ma50.iloc[i]) else price

            if price > ma20_val > 0:
                total_score += 5
            if price > ma50_val > 0:
                total_score += 5

            # Cap at 100
            total_score = min(100, max(0, total_score))

            dates.append(date.strftime('%Y-%m-%d'))
            score_history.append(round(total_score, 1))

        # Calculate signal history (entry/exit points) using settings from query params
        signals = []
        smart_money_stats = {'filtered': 0, 'passed': 0}  # Track filter effectiveness
        in_position = False
        entry_date = None
        entry_price = None
        entry_score = None
        peak_price = None  # For trailing stop
        entry_day_index = None
        entry_smart_money = None  # Track smart money conditions at entry

        for i, (date, score) in enumerate(zip(dates, score_history)):
            hist_idx = i + 20  # offset by start index
            price = closes.iloc[hist_idx]

            # Calculate smart money conditions for this day (convert to native Python bool for JSON serialization)
            sm_volume_ok = bool(volume_ratio.iloc[hist_idx] > 1.5) if hist_idx < len(volume_ratio) else False
            sm_ad_ok = bool(ad_line.iloc[hist_idx] > 0) if hist_idx < len(ad_line) and not np.isnan(ad_line.iloc[hist_idx]) else False
            sm_rs_ok = bool(relative_strength.iloc[hist_idx] > 0) if hist_idx < len(relative_strength) and not np.isnan(relative_strength.iloc[hist_idx]) else True
            sm_trend_ok = bool(price > ma20.iloc[hist_idx] and ma20.iloc[hist_idx] > ma50.iloc[hist_idx]) if hist_idx < len(ma20) and hist_idx < len(ma50) and not np.isnan(ma20.iloc[hist_idx]) and not np.isnan(ma50.iloc[hist_idx]) else False

            # Smart money score (0-4)
            sm_score = int(sum([sm_volume_ok, sm_ad_ok, sm_rs_ok, sm_trend_ok]))
            sm_passed = bool(sm_score >= 3)  # Need at least 3 out of 4 conditions

            if not in_position and score >= entry_threshold:
                # Check smart money filter if enabled
                if smart_money_filter:
                    if not sm_passed:
                        smart_money_stats['filtered'] += 1
                        continue  # Skip this entry signal
                    smart_money_stats['passed'] += 1

                # Entry signal
                in_position = True
                entry_date = date
                entry_price = price
                entry_score = score
                peak_price = price
                entry_day_index = i
                entry_smart_money = {
                    'volume_ok': sm_volume_ok,
                    'ad_ok': sm_ad_ok,
                    'rs_ok': sm_rs_ok,
                    'trend_ok': sm_trend_ok,
                    'score': sm_score
                }
            elif in_position:
                # Update peak price for trailing stop
                if price > peak_price:
                    peak_price = price

                # Calculate holding days
                holding_days = i - entry_day_index

                # Check exit conditions (only after min_holding period)
                should_exit = False
                exit_reason = ''

                if holding_days >= min_holding:
                    # Check score-based exit
                    if score < exit_threshold:
                        should_exit = True
                        exit_reason = 'score'
                    # Check trailing stop
                    elif trailing_stop > 0 and peak_price > 0:
                        drawdown = ((peak_price - price) / peak_price) * 100
                        if drawdown >= trailing_stop:
                            should_exit = True
                            exit_reason = 'trailing_stop'

                if should_exit:
                    exit_price = price
                    returns = ((exit_price - entry_price) / entry_price) * 100
                    actual_holding = (datetime.strptime(date, '%Y-%m-%d') - datetime.strptime(entry_date, '%Y-%m-%d')).days

                    signals.append({
                        'entry_date': entry_date,
                        'entry_price': float(round(entry_price, 2)),
                        'entry_score': float(entry_score),
                        'exit_date': date,
                        'exit_price': float(round(exit_price, 2)),
                        'exit_score': float(score),
                        'returns': float(round(returns, 2)),
                        'holding_days': int(actual_holding),
                        'exit_reason': exit_reason,
                        'smart_money': entry_smart_money
                    })
                    in_position = False
                    entry_date = None
                    peak_price = None
                    entry_smart_money = None

        # If still in position, add current state
        current_position = None
        if in_position and entry_date:
            current_price = closes.iloc[-1]
            current_returns = ((current_price - entry_price) / entry_price) * 100
            holding_days = (datetime.now() - datetime.strptime(entry_date, '%Y-%m-%d')).days
            current_position = {
                'entry_date': entry_date,
                'entry_price': float(round(entry_price, 2)),
                'entry_score': float(entry_score),
                'current_price': float(round(current_price, 2)),
                'current_score': float(score_history[-1]) if score_history else 0,
                'returns': float(round(current_returns, 2)),
                'holding_days': int(holding_days),
                'status': 'active',
                'smart_money': entry_smart_money
            }

        # Calculate signal statistics
        if signals:
            winning = [s for s in signals if s['returns'] > 0]
            win_rate = (len(winning) / len(signals)) * 100
            avg_return = sum(s['returns'] for s in signals) / len(signals)
            avg_holding = sum(s['holding_days'] for s in signals) / len(signals)
            best_trade = max(signals, key=lambda x: x['returns'])
            worst_trade = min(signals, key=lambda x: x['returns'])
        else:
            win_rate = 0
            avg_return = 0
            avg_holding = 0
            best_trade = None
            worst_trade = None

        return jsonify({
            'ticker': ticker.replace('.IS', ''),
            'dates': dates,
            'scores': [float(s) for s in score_history],
            'current_score': float(score_history[-1]) if score_history else 0,
            'min_score': float(min(score_history)) if score_history else 0,
            'max_score': float(max(score_history)) if score_history else 0,
            'avg_score': float(round(sum(score_history) / len(score_history), 1)) if score_history else 0,
            'signals': signals,
            'current_position': current_position,
            'stats': {
                'total_signals': int(len(signals)),
                'win_rate': float(round(win_rate, 1)),
                'avg_return': float(round(avg_return, 2)),
                'avg_holding_days': float(round(avg_holding, 1)),
                'best_trade': best_trade,
                'worst_trade': worst_trade
            },
            'settings_used': {
                'entry_threshold': int(entry_threshold),
                'exit_threshold': int(exit_threshold),
                'trailing_stop': int(trailing_stop),
                'min_holding': int(min_holding),
                'smart_money_filter': bool(smart_money_filter)
            },
            'smart_money_stats': smart_money_stats if smart_money_filter else None
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/signals')
def api_signals():
    """Get all signals"""
    days = request.args.get('days', 30, type=int)
    signals = db.get_recent_signals(days)
    return jsonify(signals)

@app.route('/api/portfolio')
def api_portfolio():
    """Get portfolio"""
    open_positions = db.get_open_positions()
    closed_positions = db.get_closed_positions()
    stats = db.get_portfolio_stats()
    sectors = db.get_sector_distribution()

    return jsonify({
        'open': open_positions,
        'closed': closed_positions,
        'stats': stats,
        'sectors': sectors,
    })

# ==================== SIGNAL PERFORMANCE TRACKING ====================
# Global variable for signal backtest progress
signal_backtest_status = {
    'running': False,
    'progress': 0,
    'total': 0,
    'current_ticker': '',
    'results': None
}

@app.route('/api/signals/backtest', methods=['POST'])
def api_signal_backtest():
    """Start signal performance backtest"""
    import signal_tracker
    from datetime import datetime

    global signal_backtest_status

    if signal_backtest_status['running']:
        return jsonify({'error': 'Backtest zaten çalışıyor'}), 400

    data = request.json
    tickers = data.get('tickers', 'BIST30')  # BIST30, BIST100, YILDIZ, ANA, or list
    start_date = data.get('start_date', '2023-01-01')
    end_date = data.get('end_date', datetime.now().strftime('%Y-%m-%d'))
    entry_score = data.get('entry_score', 60)
    exit_score = data.get('exit_score', 40)
    trailing_stop = data.get('trailing_stop', 15)
    min_holding = data.get('min_holding', 5)

    def progress_callback(completed, total, ticker):
        signal_backtest_status['progress'] = completed
        signal_backtest_status['total'] = total
        signal_backtest_status['current_ticker'] = ticker

    def run_backtest():
        global signal_backtest_status
        signal_backtest_status['running'] = True
        signal_backtest_status['progress'] = 0
        signal_backtest_status['results'] = None

        try:
            results = signal_tracker.run_signal_backtest(
                tickers=tickers,
                start_date=start_date,
                end_date=end_date,
                entry_score=entry_score,
                exit_score=exit_score,
                trailing_stop=trailing_stop,
                min_holding=min_holding,
                progress_callback=progress_callback
            )
            signal_backtest_status['results'] = results
        except Exception as e:
            signal_backtest_status['results'] = {'error': str(e)}
        finally:
            signal_backtest_status['running'] = False

    # Run in background thread
    thread = threading.Thread(target=run_backtest)
    thread.start()

    return jsonify({'status': 'started'})

@app.route('/api/signals/backtest/status')
def api_signal_backtest_status():
    """Get signal backtest status"""
    return jsonify({
        'running': signal_backtest_status['running'],
        'progress': signal_backtest_status['progress'],
        'total': signal_backtest_status['total'],
        'current_ticker': signal_backtest_status['current_ticker'],
    })

@app.route('/api/signals/backtest/results')
def api_signal_backtest_results():
    """Get signal backtest results"""
    if signal_backtest_status['running']:
        return jsonify({'status': 'running'})

    if signal_backtest_status['results']:
        return jsonify(signal_backtest_status['results'])

    return jsonify({'status': 'no_results'})

@app.route('/api/signals/backtest/stop', methods=['POST'])
def api_signal_backtest_stop():
    """Stop running backtest"""
    global signal_backtest_status
    signal_backtest_status['running'] = False
    signal_backtest_status['progress'] = 0
    signal_backtest_status['total'] = 0
    signal_backtest_status['current_ticker'] = ''
    return jsonify({'status': 'stopped'})

@app.route('/api/signals/analyze/<ticker>')
def api_signal_analyze_ticker(ticker):
    """Analyze signals for a single ticker"""
    import signal_tracker
    from datetime import datetime, timedelta

    start_date = request.args.get('start_date', (datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d'))
    end_date = request.args.get('end_date', datetime.now().strftime('%Y-%m-%d'))
    entry_score = request.args.get('entry_score', 60, type=int)
    exit_score = request.args.get('exit_score', 40, type=int)

    cycles = signal_tracker.analyze_signal_performance(
        ticker, start_date, end_date, entry_score, exit_score
    )

    # Calculate stats
    closed = [c for c in cycles if not c.get('is_open', False)]
    total = len(closed)
    winning = len([c for c in closed if c['pnl_pct'] > 0])
    total_return = sum(c['pnl_pct'] for c in closed)

    return jsonify({
        'ticker': ticker.replace('.IS', ''),
        'cycles': cycles,
        'stats': {
            'total_signals': len(cycles),
            'closed_signals': total,
            'winning': winning,
            'losing': total - winning,
            'win_rate': round(winning / total * 100, 1) if total > 0 else 0,
            'total_return': round(total_return, 2),
            'avg_return': round(total_return / total, 2) if total > 0 else 0,
        }
    })

@app.route('/api/signals/export')
def api_signals_export():
    """Export signal backtest results to CSV"""
    import io
    import csv

    if not signal_backtest_status['results'] or 'cycles' not in signal_backtest_status['results']:
        return jsonify({'error': 'No results to export'}), 400

    cycles = signal_backtest_status['results']['cycles']

    output = io.StringIO()
    writer = csv.writer(output)

    # Header
    writer.writerow(['Hisse', 'Giriş Tarihi', 'Giriş Fiyatı', 'Giriş Skoru',
                     'Çıkış Tarihi', 'Çıkış Fiyatı', 'Çıkış Skoru',
                     'Zirve Fiyat', 'Zirve Skor', 'Getiri %', 'Tutma Süresi', 'Çıkış Nedeni'])

    for c in cycles:
        writer.writerow([
            c.get('ticker', ''),
            c.get('entry_date', ''),
            c.get('entry_price', 0),
            c.get('entry_score', 0),
            c.get('exit_date', ''),
            c.get('exit_price', 0),
            c.get('exit_score', 0),
            c.get('peak_price', 0),
            c.get('peak_score', 0),
            c.get('pnl_pct', 0),
            c.get('holding_days', 0),
            c.get('exit_reason', '')
        ])

    output.seek(0)
    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': f'attachment; filename=sinyal_analizi_{datetime.now().strftime("%Y%m%d")}.csv'}
    )

# Signal Optimization
signal_opt_status = {
    'running': False,
    'progress': 0,
    'total': 0,
    'current_params': '',
    'results': None
}

@app.route('/api/signals/optimize', methods=['POST'])
def api_signal_optimize():
    """Start signal parameter optimization"""
    import signal_tracker
    from datetime import datetime

    global signal_opt_status

    if signal_opt_status['running']:
        return jsonify({'error': 'Optimizasyon zaten çalışıyor'}), 400

    data = request.json
    tickers = data.get('tickers', 'BIST30')
    start_date = data.get('start_date', '2023-01-01')
    end_date = data.get('end_date', datetime.now().strftime('%Y-%m-%d'))

    entry_range = (
        data.get('entry_min', 50),
        data.get('entry_max', 75),
        data.get('entry_step', 5)
    )
    exit_range = (
        data.get('exit_min', 30),
        data.get('exit_max', 50),
        data.get('exit_step', 5)
    )
    trailing_range = (
        data.get('trailing_min', 10),
        data.get('trailing_max', 25),
        data.get('trailing_step', 5)
    )

    def progress_callback(completed, total, params):
        signal_opt_status['progress'] = completed
        signal_opt_status['total'] = total
        signal_opt_status['current_params'] = params

    def run_optimization():
        global signal_opt_status
        signal_opt_status['running'] = True
        signal_opt_status['progress'] = 0
        signal_opt_status['results'] = None

        try:
            results = signal_tracker.run_signal_optimization(
                tickers=tickers,
                start_date=start_date,
                end_date=end_date,
                entry_range=entry_range,
                exit_range=exit_range,
                trailing_range=trailing_range,
                progress_callback=progress_callback
            )
            signal_opt_status['results'] = results
        except Exception as e:
            signal_opt_status['results'] = {'error': str(e)}
        finally:
            signal_opt_status['running'] = False

    thread = threading.Thread(target=run_optimization)
    thread.start()

    return jsonify({'status': 'started'})

@app.route('/api/signals/optimize/status')
def api_signal_optimize_status():
    """Get signal optimization status"""
    return jsonify({
        'running': signal_opt_status['running'],
        'progress': signal_opt_status['progress'],
        'total': signal_opt_status['total'],
        'current_params': signal_opt_status['current_params'],
    })

@app.route('/api/signals/optimize/results')
def api_signal_optimize_results():
    """Get signal optimization results"""
    if signal_opt_status['running']:
        return jsonify({'status': 'running'})

    if signal_opt_status['results']:
        return jsonify(signal_opt_status['results'])

    return jsonify({'status': 'no_results'})

@app.route('/api/signals/optimize/stop', methods=['POST'])
def api_signal_optimize_stop():
    """Stop running optimization"""
    global signal_opt_status
    signal_opt_status['running'] = False
    signal_opt_status['progress'] = 0
    signal_opt_status['total'] = 0
    return jsonify({'status': 'stopped'})

@app.route('/api/portfolio/add', methods=['POST'])
def api_add_position():
    """Add portfolio position"""
    data = request.json

    ticker = data.get('ticker')
    price = data.get('price', 0)
    quantity = data.get('quantity', 1)
    score = data.get('score', 0)
    notes = data.get('notes', '')

    db.add_portfolio_position(ticker, price, quantity, score, notes)

    return jsonify({'status': 'success'})

@app.route('/api/portfolio/close', methods=['POST'])
def api_close_position():
    """Close portfolio position"""
    data = request.json

    position_id = data.get('position_id')
    exit_price = data.get('exit_price')
    exit_reason = data.get('exit_reason', 'Manual')

    db.close_portfolio_position(position_id, exit_price, exit_reason)

    return jsonify({'status': 'success'})

@app.route('/api/performance')
def api_performance():
    """Get performance history"""
    days = request.args.get('days', 365, type=int)
    performance = db.get_performance_history(days)
    return jsonify(performance)

@app.route('/api/strategies')
def api_strategies():
    """Get strategies summary with detailed info"""
    strategies = backtest.get_strategy_performance()
    return jsonify(strategies)

# ==================== BACKTEST ENDPOINTS ====================

@app.route('/api/backtest/signals')
def api_backtest_signals():
    """Get signal backtest results"""
    days = request.args.get('days', 365, type=int)
    results = backtest.get_signal_backtest(days)
    return jsonify(results)

@app.route('/api/backtest/summary')
def api_backtest_summary():
    """Get backtest summary statistics"""
    days = request.args.get('days', 365, type=int)
    summary = backtest.get_backtest_summary(days)
    return jsonify(summary)

@app.route('/api/backtest/monthly')
def api_backtest_monthly():
    """Get monthly performance"""
    days = request.args.get('days', 365, type=int)
    monthly = backtest.get_monthly_performance(days)
    return jsonify(monthly)

@app.route('/api/backtest/tickers')
def api_backtest_tickers():
    """Get ticker performance"""
    days = request.args.get('days', 365, type=int)
    tickers = backtest.get_ticker_performance(days)
    return jsonify(tickers)

@app.route('/api/backtest/trades')
def api_backtest_trades():
    """Get detailed trade history"""
    days = request.args.get('days', 365, type=int)
    limit = request.args.get('limit', 100, type=int)
    trades = backtest.get_backtest_trades(days, limit)
    return jsonify(trades)

# ==================== HISTORICAL BACKTEST ENDPOINTS ====================

@app.route('/api/backtest/run', methods=['POST'])
def api_backtest_run():
    """Run historical backtest with custom parameters"""
    if backtest.backtest_state['running']:
        return jsonify({'error': 'Backtest zaten çalışıyor'}), 400

    params = request.json or {}

    def run_bt():
        backtest.run_backtest_async(params)

    thread = threading.Thread(target=run_bt)
    thread.start()

    return jsonify({'status': 'started'})

@app.route('/api/backtest/status')
def api_backtest_status():
    """Get backtest status"""
    status = backtest.get_backtest_status()
    return jsonify(status)

@app.route('/api/backtest/results')
def api_backtest_results():
    """Get backtest results"""
    results = backtest.get_backtest_results()
    if results:
        return jsonify(results)
    return jsonify({'error': 'Henüz backtest sonucu yok'})

@app.route('/api/backtest/stop', methods=['POST'])
def api_backtest_stop():
    """Stop running backtest"""
    backtest.backtest_state['running'] = False
    return jsonify({'status': 'stopped'})


# ==================== GRID SEARCH OPTIMIZATION ENDPOINTS ====================

@app.route('/api/backtest/optimize/run', methods=['POST'])
def api_backtest_optimize_run():
    """Run grid search optimization for backtest parameters"""
    params = request.json or {}

    # Start optimization in background thread
    import threading
    thread = threading.Thread(
        target=backtest.run_optimization_async,
        args=(params,)
    )
    thread.daemon = True
    thread.start()

    return jsonify({'status': 'started'})


@app.route('/api/backtest/optimize/status')
def api_backtest_optimize_status():
    """Get optimization status"""
    status = backtest.get_optimization_status()
    return jsonify(status)


@app.route('/api/backtest/optimize/results')
def api_backtest_optimize_results():
    """Get optimization results"""
    results = backtest.get_optimization_results()
    if results:
        return jsonify(results)
    return jsonify({'error': 'Henüz optimizasyon sonucu yok'})

@app.route('/api/backtest/optimize/stop', methods=['POST'])
def api_backtest_optimize_stop():
    """Stop running optimization"""
    backtest.optimizer_state['running'] = False
    return jsonify({'status': 'stopped'})


# ==================== STRATEGY OPTIMIZATION ENDPOINTS ====================

@app.route('/api/optimize/options')
def api_optimize_options():
    """Get optimization options"""
    options = optimizer.get_optimization_options()
    return jsonify(options)

@app.route('/api/optimize/run', methods=['POST'])
def api_optimize_run():
    """Run optimization"""
    params = request.json or {}
    results = optimizer.run_optimization(params)

    # Save best result
    if results:
        optimizer.save_optimization_result(results[0])

    return jsonify({
        'results': results[:20],  # Top 20
        'total_tested': len(results),
    })

@app.route('/api/optimize/history')
def api_optimize_history():
    """Get optimization history"""
    history = optimizer.get_optimization_history()
    return jsonify(history)

@app.route('/api/optimize/suggestions')
def api_optimize_suggestions():
    """Get improvement suggestions"""
    # Get current performance
    summary = backtest.get_backtest_summary(365)
    suggestions = optimizer.suggest_improvements(summary)
    return jsonify(suggestions)

@app.route('/api/optimize/current')
def api_optimize_current():
    """Get current configuration"""
    config = optimizer.get_current_config()
    return jsonify(config)

@app.route('/api/optimize/strategies')
def api_optimize_strategies():
    """Get strategy combinations"""
    combinations = optimizer.generate_strategy_combinations()
    return jsonify(combinations)

# ==================== FILTER ENDPOINTS ====================

@app.route('/api/filters')
def api_filters():
    """Get available filters"""
    return jsonify({
        'default': DEFAULT_FILTERS,
        'sectors': list(SECTORS.keys()),
        'total_tickers': len(BIST_TICKERS),
    })

@app.route('/api/filters/save', methods=['POST'])
def api_filters_save():
    """Save filter settings"""
    data = request.json
    db.set_setting('scan_filters', json.dumps(data))
    return jsonify({'status': 'success'})

@app.route('/api/filters/load')
def api_filters_load():
    """Load saved filter settings"""
    filters_json = db.get_setting('scan_filters', '{}')
    try:
        filters = json.loads(filters_json)
    except:
        filters = DEFAULT_FILTERS
    return jsonify(filters)

# ==================== SETTINGS ENDPOINTS ====================

@app.route('/api/settings', methods=['GET', 'POST'])
def api_settings():
    """Get/Set settings"""
    if request.method == 'POST':
        data = request.json
        for key, value in data.items():
            db.set_setting(key, value)
        return jsonify({'status': 'success'})

    return jsonify({
        'initial_capital': db.get_setting('initial_capital', '100000'),
        'current_cash': db.get_setting('current_cash', '100000'),
        'last_scan_date': db.get_setting('last_scan_date', ''),
        'holding_period': db.get_setting('holding_period', str(CONFIG['holding_period'])),
        'portfolio_size': db.get_setting('portfolio_size', str(CONFIG['portfolio_size'])),
        'score_threshold': db.get_setting('score_threshold', str(CONFIG['min_score_threshold'])),
        'stop_loss': db.get_setting('stop_loss', str(CONFIG['stop_loss'])),
        'profit_target': db.get_setting('profit_target', str(CONFIG['dynamic_profit_target_base'])),
    })

@app.route('/api/export/excel')
def api_export_excel():
    """Export to Excel"""
    import pandas as pd
    from io import BytesIO
    from flask import send_file

    # Get data
    stocks = db.get_all_stocks()
    positions = db.get_open_positions()
    closed = db.get_closed_positions()
    signals = db.get_recent_signals(90)
    performance = db.get_performance_history(365)
    backtest_results = backtest.get_signal_backtest(365)

    # Create Excel file
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        if stocks:
            pd.DataFrame(stocks).to_excel(writer, sheet_name='Hisseler', index=False)
        if positions:
            pd.DataFrame(positions).to_excel(writer, sheet_name='Açık Pozisyonlar', index=False)
        if closed:
            pd.DataFrame(closed).to_excel(writer, sheet_name='Kapalı Pozisyonlar', index=False)
        if signals:
            pd.DataFrame(signals).to_excel(writer, sheet_name='Sinyaller', index=False)
        if performance:
            pd.DataFrame(performance).to_excel(writer, sheet_name='Performans', index=False)
        if backtest_results:
            pd.DataFrame(backtest_results).to_excel(writer, sheet_name='Backtest', index=False)

        # Add strategies
        strategies = backtest.get_strategy_performance()
        if strategies:
            pd.DataFrame(strategies).to_excel(writer, sheet_name='Stratejiler', index=False)

    output.seek(0)

    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=f'BISTQuant_Export_{datetime.now().strftime("%Y%m%d")}.xlsx'
    )

@app.route('/api/info')
def api_info():
    """Get system info"""
    return jsonify({
        'version': '5.0',
        'total_tickers': len(BIST_TICKERS),
        'strategies_count': len(TOP_STRATEGIES),
        'last_update': datetime.now().isoformat(),
    })

@app.route('/api/shutdown', methods=['POST'])
def api_shutdown():
    """Shutdown the server"""
    import os
    import signal

    def shutdown():
        os.kill(os.getpid(), signal.SIGTERM)

    thread = threading.Thread(target=shutdown)
    thread.start()

    return jsonify({'status': 'shutting down'})

def run_app(host='0.0.0.0', port=5001, debug=False):
    """Run the Flask application"""
    import webbrowser
    import threading
    import os

    print(f"\n🚀 BISTQuant v15.0 çalışıyor!")
    print(f"📍 Tarayıcıda aç: http://localhost:{port}")
    print(f"⏹️  Durdurmak için: Ctrl+C\n")

    # Auto-open browser (only in main process, not reloader)
    if not debug or os.environ.get('WERKZEUG_RUN_MAIN') == 'true':
        def open_browser():
            import time
            time.sleep(1.5)  # Wait for server to start
            webbrowser.open(f'http://localhost:{port}')
        threading.Thread(target=open_browser, daemon=True).start()

    app.run(host=host, port=port, debug=debug, threaded=True)

if __name__ == '__main__':
    run_app(debug=True)
