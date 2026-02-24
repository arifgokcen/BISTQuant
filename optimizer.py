"""
BIST Quant Trader - Optimizer Module
Strateji optimizasyonu ve parametre ayarlama
"""

import itertools
from datetime import datetime
import json
from config import TOP_STRATEGIES, DEFAULT_FILTERS

# Optimize edilebilir parametreler
OPTIMIZATION_PARAMS = {
    'holding_periods': [3, 6, 12],  # Ay
    'portfolio_sizes': [3, 5, 7, 10],
    'score_thresholds': [50, 55, 60, 65, 70],
    'stop_losses': [-0.10, -0.15, -0.20, -0.25],
    'profit_targets': [0.20, 0.30, 0.40, 0.50],

    # Strateji ağırlıkları
    'strategy_weights': {
        'equal': None,  # Eşit ağırlık
        'performance': 'performance_weight',  # Performans bazlı
        'sharpe': 'sharpe',  # Sharpe bazlı
        'custom': None,  # Kullanıcı tanımlı
    },

    # Filtre parametreleri
    'market_cap_filters': [
        {'min': 0, 'max': 100_000_000_000, 'name': '≤100B TL'},
        {'min': 0, 'max': 50_000_000_000, 'name': '≤50B TL'},
        {'min': 0, 'max': 20_000_000_000, 'name': '≤20B TL'},
        {'min': 1_000_000_000, 'max': 100_000_000_000, 'name': '1B-100B TL'},
        {'min': 5_000_000_000, 'max': 50_000_000_000, 'name': '5B-50B TL'},
    ],

    'pe_filters': [
        {'min': 0, 'max': 100, 'name': 'Tümü'},
        {'min': 0, 'max': 15, 'name': 'Düşük F/K (≤15)'},
        {'min': 0, 'max': 25, 'name': 'Orta F/K (≤25)'},
        {'min': 5, 'max': 20, 'name': 'Makul F/K (5-20)'},
    ],

    'roe_filters': [
        {'min': -100, 'max': 200, 'name': 'Tümü'},
        {'min': 10, 'max': 200, 'name': 'ROE ≥10%'},
        {'min': 15, 'max': 200, 'name': 'ROE ≥15%'},
        {'min': 20, 'max': 200, 'name': 'ROE ≥20%'},
    ],

    'piotroski_filters': [
        {'min': 0, 'max': 9, 'name': 'Tümü'},
        {'min': 5, 'max': 9, 'name': 'Piotroski ≥5'},
        {'min': 6, 'max': 9, 'name': 'Piotroski ≥6'},
        {'min': 7, 'max': 9, 'name': 'Piotroski ≥7'},
    ],
}

# Strateji bileşenleri
STRATEGY_FACTORS = {
    'value': {
        'name': 'Değer',
        'factors': ['pe_ratio', 'pb_ratio', 'forward_pe'],
        'direction': 'low'
    },
    'quality': {
        'name': 'Kalite',
        'factors': ['roe', 'roa', 'piotroski_score', 'current_ratio'],
        'direction': 'high'
    },
    'momentum': {
        'name': 'Momentum',
        'factors': ['momentum_6m', 'momentum_12m'],
        'direction': 'high'
    },
    'dividend': {
        'name': 'Temettü',
        'factors': ['dividend_yield'],
        'direction': 'high'
    },
    'safety': {
        'name': 'Güvenlik',
        'factors': ['debt_equity', 'current_ratio'],
        'direction': 'mixed'
    }
}

def get_optimization_options():
    """
    Kullanılabilir optimizasyon seçenekleri
    """
    return {
        'holding_periods': OPTIMIZATION_PARAMS['holding_periods'],
        'portfolio_sizes': OPTIMIZATION_PARAMS['portfolio_sizes'],
        'score_thresholds': OPTIMIZATION_PARAMS['score_thresholds'],
        'stop_losses': [f"{x*100:.0f}%" for x in OPTIMIZATION_PARAMS['stop_losses']],
        'profit_targets': [f"{x*100:.0f}%" for x in OPTIMIZATION_PARAMS['profit_targets']],
        'market_cap_filters': OPTIMIZATION_PARAMS['market_cap_filters'],
        'pe_filters': OPTIMIZATION_PARAMS['pe_filters'],
        'roe_filters': OPTIMIZATION_PARAMS['roe_filters'],
        'piotroski_filters': OPTIMIZATION_PARAMS['piotroski_filters'],
        'strategy_factors': STRATEGY_FACTORS,
        'weighting_methods': list(OPTIMIZATION_PARAMS['strategy_weights'].keys()),
    }

def generate_strategy_combinations():
    """
    Olası strateji kombinasyonlarını oluştur
    """
    factors = list(STRATEGY_FACTORS.keys())

    combinations = []

    # Tek faktör stratejileri
    for f in factors:
        combinations.append({
            'name': f'{STRATEGY_FACTORS[f]["name"]} Odaklı',
            'factors': [f],
            'weights': {f: 1.0}
        })

    # İki faktör kombinasyonları
    for combo in itertools.combinations(factors, 2):
        name_parts = [STRATEGY_FACTORS[f]['name'] for f in combo]
        combinations.append({
            'name': f'{name_parts[0]} + {name_parts[1]}',
            'factors': list(combo),
            'weights': {f: 0.5 for f in combo}
        })

    # Üç faktör kombinasyonları
    for combo in itertools.combinations(factors, 3):
        name_parts = [STRATEGY_FACTORS[f]['name'] for f in combo]
        combinations.append({
            'name': ' + '.join(name_parts),
            'factors': list(combo),
            'weights': {f: 1/3 for f in combo}
        })

    return combinations

def calculate_optimal_weights(strategy_returns):
    """
    Strateji getirilerine göre optimal ağırlıkları hesapla
    """
    total_return = sum(strategy_returns.values())
    if total_return <= 0:
        # Eşit ağırlık
        n = len(strategy_returns)
        return {k: 1/n for k in strategy_returns}

    # Performans bazlı ağırlık
    weights = {}
    for strategy, return_ in strategy_returns.items():
        weights[strategy] = max(0, return_) / total_return if total_return > 0 else 0

    return weights

def run_optimization(params):
    """
    Optimizasyon çalıştır

    params: {
        'holding_periods': [3, 6, 12],
        'portfolio_sizes': [5],
        'score_thresholds': [60],
        'factors': ['value', 'quality'],
        'filters': {...}
    }
    """
    results = []

    holding_periods = params.get('holding_periods', [6])
    portfolio_sizes = params.get('portfolio_sizes', [5])
    score_thresholds = params.get('score_thresholds', [60])

    # Kombinasyonları test et
    for hp in holding_periods:
        for ps in portfolio_sizes:
            for st in score_thresholds:
                config = {
                    'holding_period': hp,
                    'portfolio_size': ps,
                    'score_threshold': st,
                    'filters': params.get('filters', DEFAULT_FILTERS)
                }

                # Tahmini performans (gerçek backtest için veri gerekli)
                estimated_return = estimate_strategy_return(config)

                results.append({
                    'config': config,
                    'estimated_return': estimated_return,
                    'sharpe_estimate': estimated_return / 30 if estimated_return > 0 else 0,  # Basit tahmin
                    'risk_score': calculate_risk_score(config),
                })

    # En iyi sonuçları sırala
    results.sort(key=lambda x: x['estimated_return'], reverse=True)

    return results

def estimate_strategy_return(config):
    """
    Strateji getiri tahmini (geçmiş verilere dayalı)
    """
    base_return = 100  # Baz getiri

    # Holding period etkisi
    hp_factor = {3: 0.8, 6: 1.0, 12: 1.1}.get(config['holding_period'], 1.0)

    # Portfolio size etkisi
    ps_factor = {3: 1.1, 5: 1.0, 7: 0.95, 10: 0.9}.get(config['portfolio_size'], 1.0)

    # Score threshold etkisi
    st_factor = 1 + (config['score_threshold'] - 60) * 0.01

    estimated = base_return * hp_factor * ps_factor * st_factor

    return round(estimated, 1)

def calculate_risk_score(config):
    """
    Risk skoru hesapla (1-10)
    """
    risk = 5  # Baz risk

    # Daha az hisse = daha yüksek risk
    if config['portfolio_size'] <= 3:
        risk += 2
    elif config['portfolio_size'] >= 7:
        risk -= 1

    # Düşük skor eşiği = daha yüksek risk
    if config['score_threshold'] < 55:
        risk += 1
    elif config['score_threshold'] >= 65:
        risk -= 1

    return min(10, max(1, risk))

def get_current_config():
    """
    Mevcut konfigürasyonu döndür
    """
    from config import CONFIG

    return {
        'holding_period': CONFIG.get('holding_period', 6),
        'portfolio_size': CONFIG.get('portfolio_size', 5),
        'score_threshold': CONFIG.get('min_score_threshold', 60),
        'stop_loss': CONFIG.get('stop_loss', -0.15),
        'profit_target': CONFIG.get('dynamic_profit_target_base', 0.30),
        'max_market_cap': CONFIG.get('max_market_cap', 100_000_000_000),
        'min_market_cap': CONFIG.get('min_market_cap', 0),
    }

def save_optimization_result(result):
    """
    Optimizasyon sonucunu kaydet
    """
    import sqlite3
    from config import DB_PATH

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS optimization_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            config TEXT,
            estimated_return REAL,
            sharpe_estimate REAL,
            risk_score INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        INSERT INTO optimization_results (config, estimated_return, sharpe_estimate, risk_score)
        VALUES (?, ?, ?, ?)
    ''', (
        json.dumps(result['config']),
        result['estimated_return'],
        result['sharpe_estimate'],
        result['risk_score']
    ))

    conn.commit()
    conn.close()

def get_optimization_history(limit=20):
    """
    Geçmiş optimizasyon sonuçlarını getir
    """
    import sqlite3
    from config import DB_PATH

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    try:
        cursor.execute('''
            SELECT * FROM optimization_results
            ORDER BY created_at DESC
            LIMIT ?
        ''', (limit,))

        results = []
        for row in cursor.fetchall():
            row_dict = dict(row)
            row_dict['config'] = json.loads(row_dict['config'])
            results.append(row_dict)

        return results
    except:
        return []
    finally:
        conn.close()

def suggest_improvements(current_performance):
    """
    Mevcut performansa göre iyileştirme önerileri
    """
    suggestions = []

    if current_performance.get('win_rate', 0) < 60:
        suggestions.append({
            'type': 'score_threshold',
            'message': 'Skor eşiğini yükseltmeyi deneyin (65+)',
            'priority': 'high'
        })

    if current_performance.get('avg_return', 0) < 10:
        suggestions.append({
            'type': 'holding_period',
            'message': 'Daha uzun tutma süresi deneyin (6+ ay)',
            'priority': 'medium'
        })

    if current_performance.get('max_drawdown', 0) < -40:
        suggestions.append({
            'type': 'stop_loss',
            'message': 'Stop loss seviyesini sıkılaştırın (-%15)',
            'priority': 'high'
        })

    if not suggestions:
        suggestions.append({
            'type': 'general',
            'message': 'Mevcut ayarlar iyi görünüyor, devam edin!',
            'priority': 'low'
        })

    return suggestions
