"""
BIST Quant Trader - Strategy Engine
Top 10 strategies combined with performance-based weighting
"""

import numpy as np
from config import TOP_STRATEGIES, CONFIG

def normalize_metric(value, all_values, direction='high'):
    """Normalize a metric to 0-100 scale"""
    if value is None or np.isnan(value) if isinstance(value, float) else False:
        return 50  # Neutral value for missing data

    valid_values = [v for v in all_values if v is not None and not (isinstance(v, float) and np.isnan(v))]
    if not valid_values:
        return 50

    # Use percentiles to handle outliers
    min_val = np.percentile(valid_values, 5)
    max_val = np.percentile(valid_values, 95)

    if max_val == min_val:
        return 50

    # Clip value to range
    value = max(min_val, min(value, max_val))

    # Normalize
    normalized = (value - min_val) / (max_val - min_val) * 100

    # Reverse if lower is better
    if direction == 'low':
        normalized = 100 - normalized

    return normalized

def calculate_strategy_score(stock, strategy_weights, all_stocks):
    """Calculate score for a single strategy"""
    score = 0
    total_weight = 0

    for metric, (weight, direction) in strategy_weights.items():
        value = stock.get(metric)
        all_values = [s.get(metric) for s in all_stocks]

        if value is not None:
            normalized = normalize_metric(value, all_values, direction)
            score += normalized * weight
            total_weight += weight

    return score / total_weight if total_weight > 0 else 0

def calculate_composite_score(stock, all_stocks):
    """
    Calculate composite score using all 10 strategies
    weighted by their historical performance
    """
    total_score = 0
    strategy_scores = []

    for strategy in TOP_STRATEGIES:
        # Calculate this strategy's score for the stock
        strat_score = calculate_strategy_score(stock, strategy['weights'], all_stocks)

        # Weight by performance
        weighted_score = strat_score * strategy['performance_weight']
        total_score += weighted_score

        strategy_scores.append({
            'name': strategy['name'],
            'score': round(strat_score, 1),
            'weighted_score': round(weighted_score, 1),
            'weight': strategy['performance_weight'],
        })

    return {
        'composite_score': round(total_score, 1),
        'strategy_scores': strategy_scores,
    }

def get_strategy_agreements(stock, all_stocks, threshold=70):
    """
    Count how many strategies agree this stock is good (score > threshold)
    """
    agreements = 0
    agreeing_strategies = []

    for strategy in TOP_STRATEGIES:
        strat_score = calculate_strategy_score(stock, strategy['weights'], all_stocks)

        if strat_score >= threshold:
            agreements += 1
            agreeing_strategies.append(strategy['name'])

    return {
        'count': agreements,
        'total': len(TOP_STRATEGIES),
        'percentage': round(agreements / len(TOP_STRATEGIES) * 100, 1),
        'strategies': agreeing_strategies,
    }

def generate_signals(stocks_with_scores, open_positions):
    """
    Generate buy/sell signals based on scores and positions
    """
    signals = []

    # Get tickers of open positions
    open_tickers = {p['ticker'] for p in open_positions}

    # Sort by composite score
    sorted_stocks = sorted(stocks_with_scores, key=lambda x: x['composite_score'], reverse=True)

    # BUY signals - top stocks not in portfolio
    buy_candidates = [s for s in sorted_stocks if s['ticker'] not in open_tickers]

    for stock in buy_candidates[:CONFIG['portfolio_size']]:
        if stock['composite_score'] >= CONFIG['min_score_threshold']:
            agreements = get_strategy_agreements(stock, stocks_with_scores)

            signals.append({
                'ticker': stock['ticker'],
                'name': stock.get('name', stock['ticker']),
                'type': 'BUY',
                'price': stock['price'],
                'score': stock['composite_score'],
                'strategies_agreed': agreements['count'],
                'reason': f"Yüksek skor ({stock['composite_score']:.1f}), {agreements['count']}/10 strateji onaylı",
                'priority': 'HIGH' if agreements['count'] >= 7 else 'MEDIUM',
            })

    # SELL signals - check open positions
    for position in open_positions:
        ticker = position['ticker']
        stock = next((s for s in stocks_with_scores if s['ticker'] == ticker), None)

        if stock:
            current_score = stock['composite_score']
            entry_price = position['entry_price']
            current_price = stock['price']
            pnl_pct = (current_price - entry_price) / entry_price

            sell_signal = None

            # Check score threshold
            if current_score < CONFIG['min_score_threshold']:
                sell_signal = {
                    'type': 'SELL',
                    'reason': f"Skor eşiğin altına düştü ({current_score:.1f} < {CONFIG['min_score_threshold']})",
                    'priority': 'HIGH',
                }

            # Check stop-loss
            elif pnl_pct <= CONFIG['stop_loss']:
                sell_signal = {
                    'type': 'SELL',
                    'reason': f"Stop-loss tetiklendi ({pnl_pct*100:.1f}% < {CONFIG['stop_loss']*100}%)",
                    'priority': 'HIGH',
                }

            # Check dynamic profit target
            else:
                dynamic_target = calculate_dynamic_profit_target(stock, position)
                if pnl_pct >= dynamic_target:
                    sell_signal = {
                        'type': 'SELL',
                        'reason': f"Kar hedefine ulaşıldı ({pnl_pct*100:.1f}% >= {dynamic_target*100:.1f}%)",
                        'priority': 'MEDIUM',
                    }

            if sell_signal:
                agreements = get_strategy_agreements(stock, stocks_with_scores)
                signals.append({
                    'ticker': ticker,
                    'name': stock.get('name', ticker),
                    'price': current_price,
                    'score': current_score,
                    'strategies_agreed': agreements['count'],
                    'position_id': position['id'],
                    'entry_price': entry_price,
                    'pnl_pct': round(pnl_pct * 100, 2),
                    **sell_signal,
                })

    return signals

def calculate_dynamic_profit_target(stock, position):
    """
    Calculate dynamic profit target based on:
    - Base target (30%)
    - Score strength bonus
    - Holding period adjustment
    """
    from datetime import datetime

    base_target = CONFIG['dynamic_profit_target_base']

    # Score strength bonus (higher score = higher target)
    score = stock.get('composite_score', 50)
    score_bonus = (score - 50) / 100 * 0.2  # Max +10% bonus

    # Holding period adjustment (longer hold = lower target)
    entry_date = position.get('entry_date')
    if entry_date:
        if isinstance(entry_date, str):
            entry_date = datetime.strptime(entry_date, '%Y-%m-%d').date()
        days_held = (datetime.now().date() - entry_date).days
        months_held = days_held / 30

        # Reduce target by 2% per month after 3 months
        if months_held > 3:
            holding_adjustment = -0.02 * (months_held - 3)
        else:
            holding_adjustment = 0
    else:
        holding_adjustment = 0

    dynamic_target = base_target + score_bonus + holding_adjustment

    # Minimum target of 15%
    return max(dynamic_target, 0.15)

def rank_stocks(stocks_data):
    """
    Rank all stocks by composite score
    Returns stocks with scores and rankings
    """
    # Calculate composite scores for all stocks
    for stock in stocks_data:
        result = calculate_composite_score(stock, stocks_data)
        stock['composite_score'] = result['composite_score']
        stock['strategy_scores'] = result['strategy_scores']

        agreements = get_strategy_agreements(stock, stocks_data)
        stock['strategies_agreed'] = agreements['count']
        stock['agreeing_strategies'] = agreements['strategies']

    # Sort by composite score
    sorted_stocks = sorted(stocks_data, key=lambda x: x['composite_score'], reverse=True)

    # Add rank
    for i, stock in enumerate(sorted_stocks):
        stock['rank'] = i + 1

    return sorted_stocks

def get_strategy_summary():
    """Get summary of all strategies"""
    return [
        {
            'name': s['name'],
            'weight': s['performance_weight'] * 100,
            'backtest_return': s['backtest_return'],
            'sharpe': s['sharpe'],
            'metrics': list(s['weights'].keys()),
        }
        for s in TOP_STRATEGIES
    ]
