"""
BIST Quant Trader - Signal Performance Tracker
Hisselerin giriş/çıkış sinyallerine göre performans analizi
"""

import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
import warnings
warnings.filterwarnings('ignore')

# BIST Index compositions
BIST30_TICKERS = [
    'AKBNK', 'ARCLK', 'ASELS', 'BIMAS', 'EKGYO', 'EREGL', 'FROTO', 'GARAN',
    'GUBRF', 'HEKTS', 'ISCTR', 'KCHOL', 'TRMET', 'TRALT', 'KRDMD', 'ODAS',
    'PETKM', 'PGSUS', 'SAHOL', 'SASA', 'SISE', 'TAVHL', 'TCELL', 'THYAO',
    'TKFEN', 'TOASO', 'TTKOM', 'TUPRS', 'VESTL', 'YKBNK'
]

BIST100_EXTRA = [
    'AEFES', 'AFYON', 'AGESA', 'AHGAZ', 'AKFGY', 'AKSA', 'AKSEN', 'ALARK',
    'ALFAS', 'ALGYO', 'ALKIM', 'ANACM', 'AGHOL', 'ANSGR', 'ASUZU', 'AYDEM',
    'BAGFS', 'BASGZ', 'BIENY', 'BRISA', 'BRSAN', 'BRYAT', 'BUCIM', 'CCOLA',
    'CEMAS', 'CEMTS', 'CIMSA', 'CLEBI', 'DOAS', 'DOHOL', 'ECILC', 'EGEEN',
    'ENERY', 'ENKAI', 'ENJSA', 'EUPWR', 'EUREN', 'FENER', 'GENIL', 'GESAN',
    'GOLTS', 'GOODY', 'GRSEL', 'GSDHO', 'GWIND', 'HALKB', 'TRENJ', 'ISGYO',
    'ISMEN', 'IZENR', 'KARSN', 'KARTN', 'KAYSE', 'KCAER', 'KLSER', 'KONTR',
    'KONYA', 'KORDS', 'LOGO', 'MAVI', 'MGROS', 'MPARK', 'NETAS', 'NTGAZ',
    'OTKAR', 'OYAKC', 'PAPIL', 'PEKGY', 'QUAGR', 'SELEC', 'SKBNK', 'SMRTG',
    'SOKM', 'TATGD', 'TKNSA', 'TMSN', 'TRGYO', 'TURSG', 'ULKER', 'VAKBN',
    'VERUS', 'VESBE', 'YEOTK', 'YYLGD', 'ZOREN'
]

BIST100_TICKERS = BIST30_TICKERS + BIST100_EXTRA

# Yan tahta hisseleri (örnek - genişletilebilir)
YILDIZ_PAZAR = BIST30_TICKERS  # BIST Yıldız Pazar ≈ BIST30
ANA_PAZAR = BIST100_EXTRA  # Ana Pazar


def calculate_piotroski_score(info, hist):
    """Basit Piotroski F-Score hesaplama"""
    score = 0

    try:
        # ROA > 0
        if info.get('returnOnAssets', 0) > 0:
            score += 1

        # Operating Cash Flow > 0
        if info.get('operatingCashflow', 0) > 0:
            score += 1

        # ROA increasing (simplified)
        if info.get('returnOnAssets', 0) > 0.05:
            score += 1

        # Cash flow > Net Income (accruals)
        ocf = info.get('operatingCashflow', 0)
        ni = info.get('netIncomeToCommon', 0)
        if ocf > ni:
            score += 1

        # Debt ratio decreasing (simplified - low debt is good)
        if info.get('debtToEquity', 100) < 100:
            score += 1

        # Current ratio increasing (simplified - CR > 1 is good)
        if info.get('currentRatio', 0) > 1:
            score += 1

        # No dilution (simplified)
        score += 1

        # Gross margin (simplified - positive is good)
        if info.get('grossMargins', 0) > 0:
            score += 1

        # Asset turnover (simplified)
        if info.get('returnOnEquity', 0) > 0:
            score += 1

    except:
        score = 5  # Default orta değer

    return score


def calculate_composite_score(ticker, date, hist, info):
    """
    Belirli bir tarih için kompozit skor hesapla
    """
    try:
        # Fiyat verisi al
        if date not in hist.index:
            # En yakın tarihi bul
            available_dates = hist.index[hist.index <= date]
            if len(available_dates) == 0:
                return None
            date = available_dates[-1]

        current_price = hist.loc[date, 'Close']

        # Piotroski skoru (statik - tüm dönem için aynı)
        piotroski = calculate_piotroski_score(info, hist)
        piotroski_score = (piotroski / 9) * 40  # 40 puan max

        # Momentum skoru
        momentum_score = 0
        idx = hist.index.get_loc(date)

        # 1 aylık momentum
        if idx >= 20:
            price_1m = hist.iloc[idx - 20]['Close']
            mom_1m = (current_price - price_1m) / price_1m * 100
            if mom_1m > 10:
                momentum_score += 15
            elif mom_1m > 5:
                momentum_score += 10
            elif mom_1m > 0:
                momentum_score += 5

        # 3 aylık momentum
        if idx >= 60:
            price_3m = hist.iloc[idx - 60]['Close']
            mom_3m = (current_price - price_3m) / price_3m * 100
            if mom_3m > 20:
                momentum_score += 15
            elif mom_3m > 10:
                momentum_score += 10
            elif mom_3m > 0:
                momentum_score += 5

        # RSI skoru
        rsi_score = 0
        if idx >= 14:
            delta = hist['Close'].diff()
            gain = delta.where(delta > 0, 0).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))
            current_rsi = rsi.iloc[idx]

            if 30 <= current_rsi <= 70:
                rsi_score = 15
            elif current_rsi < 30:
                rsi_score = 20  # Oversold - potansiyel alım
            else:
                rsi_score = 5

        # Toplam skor
        total_score = piotroski_score + momentum_score + rsi_score

        return min(100, max(0, total_score))

    except Exception as e:
        return None


def analyze_signal_performance(ticker, start_date, end_date, entry_score=60, exit_score=40,
                               trailing_stop=15, min_holding=5):
    """
    Tek bir hisse için sinyal performans analizi

    Args:
        ticker: Hisse kodu
        start_date: Başlangıç tarihi
        end_date: Bitiş tarihi
        entry_score: Giriş eşiği (≥ bu skor = AL)
        exit_score: Çıkış eşiği (< bu skor = SAT)
        trailing_stop: Zirveden düşüş yüzdesi (% olarak)
        min_holding: Minimum tutma süresi (gün)

    Returns: List of signal cycles with entry/exit info
    """
    if not ticker.endswith('.IS'):
        ticker = ticker + '.IS'

    try:
        stock = yf.Ticker(ticker)
        hist = stock.history(start=start_date, end=end_date)

        if hist.empty or len(hist) < 30:
            return []

        info = stock.info or {}

        # Her gün için skor hesapla
        scores = {}
        for date in hist.index:
            score = calculate_composite_score(ticker, date, hist, info)
            if score is not None:
                scores[date] = score

        if not scores:
            return []

        # Sinyal döngülerini bul
        cycles = []
        in_position = False
        entry_date = None
        entry_price = None
        entry_score_val = None
        peak_price = None
        peak_score = None

        sorted_dates = sorted(scores.keys())

        for date in sorted_dates:
            score = scores[date]
            price = hist.loc[date, 'Close']

            if not in_position:
                # GİRİŞ kontrolü
                if score >= entry_score:
                    in_position = True
                    entry_date = date
                    entry_price = price
                    entry_score_val = score
                    peak_price = price
                    peak_score = score
            else:
                # Pozisyondayız - zirveyi takip et
                if price > peak_price:
                    peak_price = price
                if score > peak_score:
                    peak_score = score

                # Minimum tutma süresi kontrolü
                holding_days = (date - entry_date).days
                if holding_days < min_holding:
                    continue  # Henüz çıkış yapma

                # ÇIKIŞ kontrolü
                exit_triggered = False
                exit_reason = ''

                # Skor düştü
                if score < exit_score:
                    exit_triggered = True
                    exit_reason = f'Skor düştü ({score:.0f} < {exit_score})'

                # Zirveden trailing_stop% düşüş
                if peak_price > 0:
                    drawdown = (peak_price - price) / peak_price * 100
                    if drawdown >= trailing_stop:
                        exit_triggered = True
                        exit_reason = f'Trailing Stop (%{drawdown:.1f} >= %{trailing_stop})'

                if exit_triggered:
                    # Döngüyü kaydet
                    pnl_pct = (price - entry_price) / entry_price * 100
                    holding_days = (date - entry_date).days

                    cycles.append({
                        'ticker': ticker.replace('.IS', ''),
                        'entry_date': entry_date.strftime('%Y-%m-%d'),
                        'entry_price': round(entry_price, 2),
                        'entry_score': round(entry_score_val, 1),
                        'exit_date': date.strftime('%Y-%m-%d'),
                        'exit_price': round(price, 2),
                        'exit_score': round(score, 1),
                        'peak_price': round(peak_price, 2),
                        'peak_score': round(peak_score, 1),
                        'pnl_pct': round(pnl_pct, 2),
                        'holding_days': holding_days,
                        'exit_reason': exit_reason,
                    })

                    # Reset
                    in_position = False
                    entry_date = None
                    entry_price = None
                    entry_score_val = None
                    peak_price = None
                    peak_score = None

        # Hala pozisyondaysak (açık pozisyon)
        if in_position and entry_date is not None:
            last_date = sorted_dates[-1]
            last_price = hist.loc[last_date, 'Close']
            last_score = scores[last_date]
            pnl_pct = (last_price - entry_price) / entry_price * 100
            holding_days = (last_date - entry_date).days

            cycles.append({
                'ticker': ticker.replace('.IS', ''),
                'entry_date': entry_date.strftime('%Y-%m-%d'),
                'entry_price': round(entry_price, 2),
                'entry_score': round(entry_score_val, 1),
                'exit_date': 'AÇIK',
                'exit_price': round(last_price, 2),
                'exit_score': round(last_score, 1),
                'peak_price': round(peak_price, 2),
                'peak_score': round(peak_score, 1),
                'pnl_pct': round(pnl_pct, 2),
                'holding_days': holding_days,
                'exit_reason': 'Pozisyon açık',
                'is_open': True,
            })

        return cycles

    except Exception as e:
        print(f"Error analyzing {ticker}: {e}")
        return []


def run_signal_backtest(tickers, start_date, end_date, entry_score=60, exit_score=40,
                        trailing_stop=15, min_holding=5, progress_callback=None):
    """
    Çoklu hisse için sinyal backtest

    Args:
        tickers: List of tickers or 'BIST30', 'BIST100', 'YILDIZ', 'ANA'
        start_date: Başlangıç tarihi (YYYY-MM-DD)
        end_date: Bitiş tarihi (YYYY-MM-DD)
        entry_score: Giriş eşiği
        exit_score: Çıkış eşiği
        trailing_stop: Trailing stop yüzdesi
        min_holding: Minimum tutma süresi (gün)
        progress_callback: İlerleme callback fonksiyonu

    Returns:
        Dict with all cycles and statistics
    """
    # Ticker listesini belirle
    if isinstance(tickers, str):
        if tickers.upper() == 'BIST30':
            ticker_list = BIST30_TICKERS
        elif tickers.upper() == 'BIST100':
            ticker_list = BIST100_TICKERS
        elif tickers.upper() == 'YILDIZ':
            ticker_list = YILDIZ_PAZAR
        elif tickers.upper() == 'ANA':
            ticker_list = ANA_PAZAR
        else:
            ticker_list = [tickers]
    else:
        ticker_list = tickers

    all_cycles = []
    total = len(ticker_list)
    completed = 0

    # Paralel işlem
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {
            executor.submit(
                analyze_signal_performance,
                ticker, start_date, end_date, entry_score, exit_score, trailing_stop, min_holding
            ): ticker for ticker in ticker_list
        }

        for future in as_completed(futures):
            ticker = futures[future]
            completed += 1

            if progress_callback:
                progress_callback(completed, total, ticker)

            try:
                cycles = future.result()
                all_cycles.extend(cycles)
            except Exception as e:
                print(f"Error with {ticker}: {e}")

    # İstatistikleri hesapla
    closed_cycles = [c for c in all_cycles if not c.get('is_open', False)]

    total_trades = len(closed_cycles)
    winning_trades = len([c for c in closed_cycles if c['pnl_pct'] > 0])
    losing_trades = total_trades - winning_trades

    total_return = sum(c['pnl_pct'] for c in closed_cycles)
    avg_return = total_return / total_trades if total_trades > 0 else 0

    avg_holding = sum(c['holding_days'] for c in closed_cycles) / total_trades if total_trades > 0 else 0

    win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0

    # En iyi/kötü trade'ler
    sorted_cycles = sorted(closed_cycles, key=lambda x: x['pnl_pct'], reverse=True)
    best_trades = sorted_cycles[:10]
    worst_trades = sorted_cycles[-10:][::-1]

    # Hisse bazlı özet
    ticker_summary = {}
    for cycle in all_cycles:
        t = cycle['ticker']
        if t not in ticker_summary:
            ticker_summary[t] = {
                'ticker': t,
                'total_signals': 0,
                'winning': 0,
                'total_return': 0,
                'avg_holding': 0,
            }
        ticker_summary[t]['total_signals'] += 1
        if cycle['pnl_pct'] > 0:
            ticker_summary[t]['winning'] += 1
        ticker_summary[t]['total_return'] += cycle['pnl_pct']
        ticker_summary[t]['avg_holding'] += cycle['holding_days']

    # Ortalama hesapla
    for t in ticker_summary:
        if ticker_summary[t]['total_signals'] > 0:
            ticker_summary[t]['avg_return'] = round(
                ticker_summary[t]['total_return'] / ticker_summary[t]['total_signals'], 2
            )
            ticker_summary[t]['avg_holding'] = round(
                ticker_summary[t]['avg_holding'] / ticker_summary[t]['total_signals'], 0
            )
            ticker_summary[t]['win_rate'] = round(
                ticker_summary[t]['winning'] / ticker_summary[t]['total_signals'] * 100, 1
            )

    return {
        'cycles': all_cycles,
        'stats': {
            'total_signals': len(all_cycles),
            'closed_signals': total_trades,
            'open_signals': len(all_cycles) - total_trades,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'win_rate': round(win_rate, 1),
            'total_return': round(total_return, 2),
            'avg_return': round(avg_return, 2),
            'avg_holding_days': round(avg_holding, 1),
        },
        'best_trades': best_trades,
        'worst_trades': worst_trades,
        'ticker_summary': list(ticker_summary.values()),
        'parameters': {
            'entry_score': entry_score,
            'exit_score': exit_score,
            'trailing_stop': trailing_stop,
            'min_holding': min_holding,
            'start_date': start_date,
            'end_date': end_date,
            'tickers_count': len(ticker_list),
        }
    }


def run_signal_optimization(tickers, start_date, end_date,
                            entry_range=(50, 75, 5),
                            exit_range=(30, 50, 5),
                            trailing_range=(10, 25, 5),
                            progress_callback=None):
    """
    Sinyal parametreleri için grid search optimizasyonu

    Args:
        tickers: Hisse grubu
        start_date, end_date: Tarih aralığı
        entry_range: (min, max, step) giriş skoru aralığı
        exit_range: (min, max, step) çıkış skoru aralığı
        trailing_range: (min, max, step) trailing stop aralığı
        progress_callback: İlerleme callback

    Returns:
        Tüm kombinasyonların sonuçları, en iyiden en kötüye sıralı
    """
    import itertools

    # Kombinasyonları oluştur
    entry_values = list(range(entry_range[0], entry_range[1] + 1, entry_range[2]))
    exit_values = list(range(exit_range[0], exit_range[1] + 1, exit_range[2]))
    trailing_values = list(range(trailing_range[0], trailing_range[1] + 1, trailing_range[2]))

    # Geçerli kombinasyonlar (entry > exit)
    combinations = [
        (e, x, t) for e, x, t in itertools.product(entry_values, exit_values, trailing_values)
        if e > x  # Giriş skoru çıkış skorundan büyük olmalı
    ]

    total = len(combinations)
    results = []

    for i, (entry, exit_s, trail) in enumerate(combinations):
        if progress_callback:
            progress_callback(i + 1, total, f"Giriş:{entry} Çıkış:{exit_s} Trail:{trail}%")

        try:
            result = run_signal_backtest(
                tickers=tickers,
                start_date=start_date,
                end_date=end_date,
                entry_score=entry,
                exit_score=exit_s,
                trailing_stop=trail,
                min_holding=5,
                progress_callback=None  # Alt backtest için progress yok
            )

            stats = result['stats']
            results.append({
                'entry_score': entry,
                'exit_score': exit_s,
                'trailing_stop': trail,
                'total_signals': stats['total_signals'],
                'win_rate': stats['win_rate'],
                'total_return': stats['total_return'],
                'avg_return': stats['avg_return'],
                'avg_holding': stats['avg_holding_days'],
            })
        except Exception as e:
            print(f"Error with {entry}/{exit_s}/{trail}: {e}")

    # Toplam getiriye göre sırala
    results.sort(key=lambda x: x['total_return'], reverse=True)

    return {
        'results': results,
        'best': results[0] if results else None,
        'total_combinations': total,
    }


# Test
if __name__ == '__main__':
    result = run_signal_backtest(
        'BIST30',
        '2024-01-01',
        '2025-01-01',
        entry_score=60,
        exit_score=40
    )
    print(f"Total signals: {result['stats']['total_signals']}")
    print(f"Win rate: {result['stats']['win_rate']}%")
    print(f"Avg return: {result['stats']['avg_return']}%")
