"""
BIST Quant Trader - Comprehensive Backtest Engine
Historical backtesting with configurable date ranges and detailed analytics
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

import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import json
import time
import threading

from config import BIST_TICKERS, TOP_STRATEGIES, CONFIG, BIST_30, BIST_50, BIST_100, SECTORS


def to_naive_timestamp(dt):
    """Convert any datetime to timezone-naive pandas Timestamp"""
    ts = pd.Timestamp(dt)
    if ts.tz is not None:
        ts = ts.tz_localize(None)
    return ts


def filter_df_by_date(df, date):
    """Filter dataframe by date, handling timezone issues"""
    if df.empty:
        return df
    # Ensure date is timezone-naive
    date = to_naive_timestamp(date)
    # Ensure index is timezone-naive
    if df.index.tz is not None:
        df = df.copy()
        df.index = df.index.tz_localize(None)
    return df[df.index <= date]


class BacktestEngine:
    """
    Comprehensive backtesting engine for BIST quantitative trading strategies
    """

    def __init__(self,
                 start_date: str,
                 end_date: str,
                 initial_capital: float = 100000,
                 portfolio_size: int = 5,
                 holding_period_months: int = 6,
                 stop_loss: float = -0.15,
                 take_profit: float = 0.30,
                 transaction_cost: float = 0.001,
                 min_score: float = 70,
                 tickers: List[str] = None,
                 rebalance_frequency: str = 'monthly',
                 use_trailing_stop: bool = False,
                 trailing_stop_pct: float = 0.10,
                 trailing_stop_activation: float = 0.20,
                 use_dynamic_exit: bool = True,
                 exit_score_threshold: float = 40,
                 aggressive_rotation: bool = False,
                 min_volume: float = 0,
                 smart_money_filter: bool = False,
                 relative_strength_filter: bool = False):
        """
        Initialize backtest engine

        Args:
            start_date: Backtest start date (YYYY-MM-DD)
            end_date: Backtest end date (YYYY-MM-DD)
            initial_capital: Starting capital in TL
            portfolio_size: Maximum number of positions
            holding_period_months: Default holding period
            stop_loss: Stop loss percentage (negative)
            take_profit: Take profit percentage
            transaction_cost: Transaction cost percentage
            min_score: Minimum composite score for entry
            tickers: List of tickers to test (default: all BIST tickers)
            rebalance_frequency: 'weekly', 'monthly', 'quarterly'
            use_trailing_stop: Enable trailing stop loss
            trailing_stop_pct: Trailing stop percentage (e.g., 0.10 = 10%)
            trailing_stop_activation: Profit threshold to activate trailing stop (e.g., 0.20 = 20%)
            use_dynamic_exit: Enable score-based dynamic exit
            exit_score_threshold: Exit if score falls below this threshold
            aggressive_rotation: Always rotate to highest scoring stocks at rebalance
            min_volume: Minimum average daily volume in TL (0 = no filter)
        """
        self.start_date = pd.to_datetime(start_date)
        self.end_date = pd.to_datetime(end_date)
        self.initial_capital = initial_capital
        self.portfolio_size = portfolio_size
        self.holding_period_months = holding_period_months
        self.stop_loss = stop_loss
        self.take_profit = take_profit
        self.transaction_cost = transaction_cost
        self.min_score = min_score
        self.tickers = tickers or BIST_TICKERS[:100]  # Limit for performance
        self.rebalance_frequency = rebalance_frequency

        # Dynamic exit parameters
        self.use_trailing_stop = use_trailing_stop
        self.trailing_stop_pct = trailing_stop_pct
        self.trailing_stop_activation = trailing_stop_activation
        self.use_dynamic_exit = use_dynamic_exit
        self.exit_score_threshold = exit_score_threshold
        self.aggressive_rotation = aggressive_rotation
        self.min_volume = min_volume
        self.smart_money_filter = smart_money_filter
        self.relative_strength_filter = relative_strength_filter

        # State
        self.cash = initial_capital
        self.positions = {}  # ticker -> {entry_price, entry_date, quantity, entry_score}
        self.closed_trades = []
        self.portfolio_history = []
        self.signals_history = []
        self.price_data = {}
        self.fundamental_cache = {}
        self.benchmark_data = None  # XU100 data

        # Progress tracking
        self.progress = 0
        self.status = "idle"
        self.current_ticker = ""

    def download_data(self, progress_callback=None) -> bool:
        """Download historical price data for all tickers"""
        self.status = "downloading"
        total = len(self.tickers)

        # Extend date range for calculations
        data_start = self.start_date - timedelta(days=400)  # Extra data for indicators

        successful_downloads = []
        failed_downloads = []

        for i, ticker in enumerate(self.tickers):
            self.current_ticker = ticker
            self.progress = int((i / total) * 30)  # 0-30% for download

            if progress_callback:
                progress_callback(self.progress, f"Veri indiriliyor: {ticker}")

            try:
                stock = yf.Ticker(ticker)
                df = stock.history(start=data_start, end=self.end_date + timedelta(days=1))

                if len(df) > 50:  # Minimum data requirement
                    # Remove timezone info to avoid comparison issues
                    if df.index.tz is not None:
                        df.index = df.index.tz_localize(None)
                    self.price_data[ticker] = df
                    successful_downloads.append(ticker)
                else:
                    failed_downloads.append(f"{ticker}(az veri:{len(df)})")

            except Exception as e:
                failed_downloads.append(f"{ticker}(hata:{str(e)[:30]})")
                continue

        print(f"Başarılı: {len(successful_downloads)}, Başarısız: {len(failed_downloads)}")
        if failed_downloads[:5]:
            print(f"Başarısız örnekler: {failed_downloads[:5]}")

            # Rate limiting
            if i % 10 == 0:
                time.sleep(0.3)

        # Download XU100 benchmark data
        try:
            if progress_callback:
                progress_callback(29, "XU100 benchmark indiriliyor...")
            xu100 = yf.Ticker('XU100.IS')
            benchmark_df = xu100.history(start=data_start, end=self.end_date + timedelta(days=1))
            if len(benchmark_df) > 50:
                if benchmark_df.index.tz is not None:
                    benchmark_df.index = benchmark_df.index.tz_localize(None)
                self.benchmark_data = benchmark_df
        except Exception as e:
            print(f"XU100 indirilemedi: {e}")

        return len(self.price_data) > 0

    def calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate technical indicators for a stock"""
        df = df.copy()

        # Moving averages
        df['SMA_20'] = df['Close'].rolling(window=20).mean()
        df['SMA_50'] = df['Close'].rolling(window=50).mean()
        df['SMA_200'] = df['Close'].rolling(window=200).mean()

        # RSI
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))

        # MACD
        exp1 = df['Close'].ewm(span=12, adjust=False).mean()
        exp2 = df['Close'].ewm(span=26, adjust=False).mean()
        df['MACD'] = exp1 - exp2
        df['MACD_Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()

        # Bollinger Bands
        df['BB_Middle'] = df['Close'].rolling(window=20).mean()
        bb_std = df['Close'].rolling(window=20).std()
        df['BB_Upper'] = df['BB_Middle'] + (bb_std * 2)
        df['BB_Lower'] = df['BB_Middle'] - (bb_std * 2)

        # Momentum
        df['Momentum_12M'] = df['Close'].pct_change(periods=252)
        df['Momentum_6M'] = df['Close'].pct_change(periods=126)
        df['Momentum_3M'] = df['Close'].pct_change(periods=63)
        df['Momentum_1M'] = df['Close'].pct_change(periods=21)

        # Volatility
        df['Volatility'] = df['Close'].pct_change().rolling(window=20).std() * np.sqrt(252)

        # Volume indicators
        df['Volume_SMA'] = df['Volume'].rolling(window=20).mean()
        df['Volume_Ratio'] = df['Volume'] / df['Volume_SMA']

        # 52-week high/low
        df['High_52W'] = df['High'].rolling(window=252).max()
        df['Low_52W'] = df['Low'].rolling(window=252).min()
        df['Pct_From_High'] = (df['Close'] - df['High_52W']) / df['High_52W']

        # ATR for volatility filter
        df['TR'] = np.maximum(
            df['High'] - df['Low'],
            np.maximum(
                abs(df['High'] - df['Close'].shift(1)),
                abs(df['Low'] - df['Close'].shift(1))
            )
        )
        df['ATR'] = df['TR'].rolling(window=14).mean()
        df['ATR_Pct'] = df['ATR'] / df['Close'] * 100

        # EMA for trend filter
        df['EMA_20'] = df['Close'].ewm(span=20, adjust=False).mean()
        df['EMA_50'] = df['Close'].ewm(span=50, adjust=False).mean()
        df['EMA_200'] = df['Close'].ewm(span=200, adjust=False).mean()

        return df

    def check_market_regime(self, date: pd.Timestamp) -> bool:
        """
        Check if market is in uptrend (XU100 above 50 and 200 day MA)
        Returns True if market is favorable for buying
        """
        if self.benchmark_data is None:
            return True  # No benchmark data, assume favorable

        df = filter_df_by_date(self.benchmark_data, date)
        if len(df) < 200:
            return True

        try:
            current_price = df['Close'].iloc[-1]
            sma_50 = df['Close'].rolling(50).mean().iloc[-1]
            sma_200 = df['Close'].rolling(200).mean().iloc[-1]

            # Market is in uptrend if XU100 > SMA50 > SMA200
            return current_price > sma_50 and sma_50 > sma_200
        except:
            return True

    def check_trend_confirmation(self, df: pd.DataFrame) -> bool:
        """
        Multi-timeframe trend confirmation
        Returns True if EMA20 > EMA50 > EMA200 (strong uptrend)
        """
        if len(df) < 200:
            return False

        try:
            df = self.calculate_indicators(df)
            current = df.iloc[-1]

            ema_20 = current.get('EMA_20', 0)
            ema_50 = current.get('EMA_50', 0)
            ema_200 = current.get('EMA_200', 0)
            price = current['Close']

            # Perfect trend alignment: Price > EMA20 > EMA50 > EMA200
            return price > ema_20 > ema_50 > ema_200
        except:
            return False

    def check_volatility_filter(self, df: pd.DataFrame) -> bool:
        """
        ATR-based volatility filter
        Returns True if volatility is in optimal range (not too high, not too low)
        """
        if len(df) < 30:
            return False

        try:
            df = self.calculate_indicators(df)
            atr_pct = df['ATR_Pct'].iloc[-1]

            if pd.isna(atr_pct):
                return True

            # Optimal volatility: 1% - 5% ATR
            # Too low = dead stock, too high = dangerous
            return 1.0 <= atr_pct <= 5.0
        except:
            return True

    def check_relative_strength(self, ticker: str, date: pd.Timestamp) -> bool:
        """
        Check if stock is outperforming XU100
        Returns True if stock's 3-month return > XU100's 3-month return
        """
        if self.benchmark_data is None or ticker not in self.price_data:
            return True

        try:
            # Get stock data
            stock_df = filter_df_by_date(self.price_data[ticker], date)
            benchmark_df = filter_df_by_date(self.benchmark_data, date)

            if len(stock_df) < 63 or len(benchmark_df) < 63:
                return True

            # 3-month returns
            stock_return = (stock_df['Close'].iloc[-1] / stock_df['Close'].iloc[-63] - 1) * 100
            benchmark_return = (benchmark_df['Close'].iloc[-1] / benchmark_df['Close'].iloc[-63] - 1) * 100

            # Stock should outperform benchmark
            return stock_return > benchmark_return
        except:
            return True

    def check_volume_trend(self, df: pd.DataFrame) -> bool:
        """
        Check if volume is trending up on positive days
        Returns True if volume is healthy (rising on up days)
        """
        if len(df) < 30:
            return False

        try:
            recent = df.tail(20)

            # Calculate up days and down days volume
            up_days = recent[recent['Close'] > recent['Open']]
            down_days = recent[recent['Close'] <= recent['Open']]

            if len(up_days) < 3 or len(down_days) < 3:
                return True

            avg_up_volume = up_days['Volume'].mean()
            avg_down_volume = down_days['Volume'].mean()

            # Healthy volume: more volume on up days than down days
            return avg_up_volume > avg_down_volume * 1.1
        except:
            return True

    def check_seasonality(self, date: pd.Timestamp) -> bool:
        """
        Avoid historically weak months for BIST
        Returns True if month is favorable for buying
        """
        # Historically weak months for BIST
        weak_months = [5, 8, 9]  # May, August, September tend to be weak

        return date.month not in weak_months

    def apply_advanced_filters(self, ticker: str, date: pd.Timestamp, df: pd.DataFrame) -> Tuple[bool, Dict]:
        """
        Apply enabled filters
        Returns (passed, filter_results)
        """
        filter_results = {
            'relative_strength': None
        }

        # Relative Strength Filter - XU100'den güçlü hisseler
        if self.relative_strength_filter:
            filter_results['relative_strength'] = self.check_relative_strength(ticker, date)
            if not filter_results['relative_strength']:
                return False, filter_results

        return True, filter_results

    def calculate_piotroski_score(self, ticker: str, date: pd.Timestamp) -> int:
        """
        Calculate Piotroski F-Score (simplified version using available data)
        Returns score 0-9
        """
        if ticker not in self.price_data:
            return 5  # Neutral score

        df = self.price_data[ticker]
        df = filter_df_by_date(df, date)

        if len(df) < 252:
            return 5

        score = 0

        try:
            # Profitability proxies (using price performance)
            # 1. Positive returns (proxy for ROA > 0)
            if df['Close'].iloc[-1] > df['Close'].iloc[-252]:
                score += 1

            # 2. Positive operating cash flow proxy
            if df['Close'].pct_change(63).iloc[-1] > 0:
                score += 1

            # 3. ROA improving (price acceleration)
            recent_return = df['Close'].pct_change(126).iloc[-1]
            older_return = df['Close'].pct_change(126).iloc[-126] if len(df) > 252 else 0
            if recent_return > older_return:
                score += 1

            # 4. Quality of earnings (low volatility = quality)
            volatility = df['Close'].pct_change().rolling(60).std().iloc[-1]
            if volatility < 0.03:
                score += 1

            # Leverage/Liquidity proxies
            # 5. Price above 200 SMA (financial strength proxy)
            sma200 = df['Close'].rolling(200).mean().iloc[-1]
            if df['Close'].iloc[-1] > sma200:
                score += 1

            # 6. Improving current ratio proxy (price stability)
            if df['Close'].iloc[-1] > df['Close'].iloc[-21]:
                score += 1

            # 7. No dilution proxy (volume not spiking)
            avg_vol = df['Volume'].rolling(60).mean().iloc[-1]
            recent_vol = df['Volume'].iloc[-1]
            if recent_vol < avg_vol * 1.5:
                score += 1

            # Operating Efficiency proxies
            # 8. Margin improvement (higher highs)
            if df['High'].iloc[-1] > df['High'].iloc[-63]:
                score += 1

            # 9. Asset turnover proxy (volume trend)
            vol_trend = df['Volume'].rolling(20).mean().iloc[-1] / df['Volume'].rolling(60).mean().iloc[-1]
            if vol_trend > 0.8:
                score += 1

        except Exception:
            return 5

        return score

    def calculate_strategy_signals(self, ticker: str, date: pd.Timestamp) -> Dict:
        """
        Calculate signals from all strategies for a given ticker and date
        Returns dict with strategy scores and composite score
        """
        if ticker not in self.price_data:
            return None

        df = self.price_data[ticker]
        df = filter_df_by_date(df, date)

        if len(df) < 200:
            return None

        # Volume filter - check average daily volume in TL
        if self.min_volume > 0:
            recent_df = df.tail(20)  # Son 20 günün ortalaması
            if 'Volume' in recent_df.columns and 'Close' in recent_df.columns:
                avg_volume_tl = (recent_df['Volume'] * recent_df['Close']).mean()
                if avg_volume_tl < self.min_volume:
                    return None  # Hacim yetersiz, bu hisseyi atla

        df = self.calculate_indicators(df)

        try:
            current = df.iloc[-1]
            signals = {}

            # Strategy 1: Piotroski Value
            piotroski = self.calculate_piotroski_score(ticker, date)
            signals['piotroski'] = {
                'score': piotroski,
                'signal': 'BUY' if piotroski >= 7 else ('HOLD' if piotroski >= 4 else 'SELL'),
                'normalized': piotroski / 9 * 100
            }

            # Strategy 2: Momentum
            mom_score = 0
            if current.get('Momentum_12M', 0) > 0: mom_score += 25
            if current.get('Momentum_6M', 0) > 0: mom_score += 25
            if current.get('Momentum_3M', 0) > 0: mom_score += 25
            if current.get('Momentum_1M', 0) > 0: mom_score += 25
            signals['momentum'] = {
                'score': mom_score,
                'signal': 'BUY' if mom_score >= 75 else ('HOLD' if mom_score >= 50 else 'SELL'),
                'normalized': mom_score
            }

            # Strategy 3: Mean Reversion
            if pd.notna(current.get('BB_Lower')) and pd.notna(current.get('BB_Upper')):
                bb_range = current['BB_Upper'] - current['BB_Lower']
                if bb_range > 0:
                    bb_position = (current['Close'] - current['BB_Lower']) / bb_range
                    mr_score = (1 - bb_position) * 100 if bb_position < 0.5 else 50
                else:
                    mr_score = 50
            else:
                mr_score = 50
            signals['mean_reversion'] = {
                'score': mr_score,
                'signal': 'BUY' if mr_score >= 70 else ('HOLD' if mr_score >= 40 else 'SELL'),
                'normalized': mr_score
            }

            # Strategy 4: Trend Following
            trend_score = 0
            if current['Close'] > current.get('SMA_20', 0): trend_score += 20
            if current['Close'] > current.get('SMA_50', 0): trend_score += 30
            if current['Close'] > current.get('SMA_200', 0): trend_score += 30
            if current.get('SMA_20', 0) > current.get('SMA_50', 0): trend_score += 20
            signals['trend_following'] = {
                'score': trend_score,
                'signal': 'BUY' if trend_score >= 70 else ('HOLD' if trend_score >= 40 else 'SELL'),
                'normalized': trend_score
            }

            # Strategy 5: RSI
            rsi = current.get('RSI', 50)
            if pd.isna(rsi):
                rsi = 50
            if rsi < 30:
                rsi_score = 90
            elif rsi < 40:
                rsi_score = 70
            elif rsi < 60:
                rsi_score = 50
            elif rsi < 70:
                rsi_score = 30
            else:
                rsi_score = 10
            signals['rsi'] = {
                'score': rsi_score,
                'signal': 'BUY' if rsi_score >= 70 else ('HOLD' if rsi_score >= 40 else 'SELL'),
                'normalized': rsi_score
            }

            # Strategy 6: MACD
            macd = current.get('MACD', 0)
            macd_signal = current.get('MACD_Signal', 0)
            if pd.isna(macd) or pd.isna(macd_signal):
                macd_score = 50
            else:
                macd_score = 70 if macd > macd_signal else 30
            signals['macd'] = {
                'score': macd_score,
                'signal': 'BUY' if macd_score >= 50 else 'SELL',
                'normalized': macd_score
            }

            # Strategy 7: Volume Breakout
            vol_ratio = current.get('Volume_Ratio', 1)
            if pd.isna(vol_ratio):
                vol_ratio = 1
            price_change = df['Close'].pct_change().iloc[-1]
            if pd.isna(price_change):
                price_change = 0
            if vol_ratio > 1.5 and price_change > 0:
                vol_score = 80
            elif vol_ratio > 1.2 and price_change > 0:
                vol_score = 60
            else:
                vol_score = 40
            signals['volume_breakout'] = {
                'score': vol_score,
                'signal': 'BUY' if vol_score >= 70 else 'HOLD',
                'normalized': vol_score
            }

            # Strategy 8: 52-Week Analysis
            pct_from_high = current.get('Pct_From_High', 0)
            if pd.isna(pct_from_high):
                pct_from_high = 0
            if pct_from_high > -0.1:  # Within 10% of high
                week52_score = 40  # Expensive
            elif pct_from_high > -0.3:  # 10-30% from high
                week52_score = 70  # Good value
            else:  # More than 30% from high
                week52_score = 50  # Might be in trouble
            signals['week52'] = {
                'score': week52_score,
                'signal': 'BUY' if week52_score >= 60 else 'HOLD',
                'normalized': week52_score
            }

            # Strategy 9: Volatility Adjusted
            volatility = current.get('Volatility', 0.3)
            if pd.isna(volatility):
                volatility = 0.3
            if volatility < 0.2:
                vol_adj_score = 70
            elif volatility < 0.4:
                vol_adj_score = 50
            else:
                vol_adj_score = 30
            signals['volatility_adj'] = {
                'score': vol_adj_score,
                'signal': 'BUY' if vol_adj_score >= 60 else 'HOLD',
                'normalized': vol_adj_score
            }

            # Strategy 10: Combined Quality
            quality_score = (piotroski / 9 * 40) + (mom_score * 0.3) + (trend_score * 0.3)
            signals['quality'] = {
                'score': quality_score,
                'signal': 'BUY' if quality_score >= 65 else ('HOLD' if quality_score >= 45 else 'SELL'),
                'normalized': quality_score
            }

            # Calculate weighted composite score
            weights = {
                'piotroski': 0.20,
                'momentum': 0.15,
                'mean_reversion': 0.08,
                'trend_following': 0.15,
                'rsi': 0.08,
                'macd': 0.08,
                'volume_breakout': 0.06,
                'week52': 0.06,
                'volatility_adj': 0.06,
                'quality': 0.08
            }

            composite_score = sum(
                signals[strat]['normalized'] * weight
                for strat, weight in weights.items()
            )

            # Smart Money conditions check
            sm_volume_ok = vol_ratio > 1.5  # Volume confirmation
            sm_trend_ok = trend_score >= 70  # Strong trend (Price > MA20 > MA50)
            sm_momentum_ok = mom_score >= 50  # Positive momentum
            sm_rsi_ok = 30 <= rsi <= 70  # RSI not overbought/oversold
            sm_conditions_met = sum([sm_volume_ok, sm_trend_ok, sm_momentum_ok, sm_rsi_ok])
            smart_money_passed = sm_conditions_met >= 3  # At least 3 of 4 conditions

            return {
                'ticker': ticker,
                'date': date,
                'price': current['Close'],
                'signals': signals,
                'composite_score': composite_score,
                'piotroski_score': piotroski,
                'smart_money_passed': smart_money_passed,
                'smart_money_score': sm_conditions_met,
                'recommendation': 'STRONG_BUY' if composite_score >= 75 else (
                    'BUY' if composite_score >= 65 else (
                        'HOLD' if composite_score >= 45 else 'SELL'
                    )
                )
            }

        except Exception as e:
            return None

    def run_backtest(self, progress_callback=None) -> Dict:
        """
        Run the full backtest simulation
        """
        self.status = "running"

        # Log backtest parameters
        print(f"\n{'='*60}")
        print(f"BACKTEST BAŞLATILIYOR")
        print(f"Ticker sayısı: {len(self.tickers)}")
        print(f"İlk 5 ticker: {self.tickers[:5]}")
        print(f"Tarih aralığı: {self.start_date} - {self.end_date}")
        print(f"Min skor: {self.min_score}, Smart Money: {self.smart_money_filter}")
        print(f"{'='*60}\n")

        # Download data
        if not self.download_data(progress_callback):
            return {'error': 'Veri indirilemedi'}

        print(f"İndirilen veri sayısı: {len(self.price_data)} hisse")

        # Generate trading days
        trading_days = pd.date_range(start=self.start_date, end=self.end_date, freq='B')
        total_days = len(trading_days)

        # Rebalancing dates based on frequency
        if self.rebalance_frequency == 'daily':
            rebalance_dates = pd.date_range(start=self.start_date, end=self.end_date, freq='B')
        elif self.rebalance_frequency == 'weekly':
            rebalance_dates = pd.date_range(start=self.start_date, end=self.end_date, freq='W-MON')
        elif self.rebalance_frequency == 'quarterly':
            rebalance_dates = pd.date_range(start=self.start_date, end=self.end_date, freq='QS')
        else:  # monthly
            rebalance_dates = pd.date_range(start=self.start_date, end=self.end_date, freq='MS')

        for day_idx, current_date in enumerate(trading_days):
            self.progress = 30 + int((day_idx / total_days) * 60)  # 30-90%

            if progress_callback and day_idx % 5 == 0:
                progress_callback(self.progress, f"Simülasyon: {current_date.strftime('%Y-%m-%d')}")

            # Check for exits on existing positions
            self._check_exits(current_date)

            # Rebalancing - generate new signals and enter positions
            if current_date in rebalance_dates or day_idx == 0:
                self._rebalance(current_date)

            # Record portfolio value
            self._record_portfolio_value(current_date)

        # Close all remaining positions at end
        self._close_all_positions(self.end_date)

        # Calculate final metrics
        self.progress = 95
        if progress_callback:
            progress_callback(95, "Metrikler hesaplanıyor...")

        results = self._calculate_metrics()

        self.status = "completed"
        self.progress = 100

        return results

    def _check_exits(self, current_date: pd.Timestamp):
        """Check and execute exits for existing positions"""
        positions_to_close = []

        for ticker, position in self.positions.items():
            if ticker not in self.price_data:
                continue

            df = self.price_data[ticker]
            df = filter_df_by_date(df, current_date)

            if len(df) == 0:
                continue

            current_price = df['Close'].iloc[-1]
            entry_price = position['entry_price']
            pct_change = (current_price - entry_price) / entry_price

            days_held = (current_date - position['entry_date']).days
            months_held = days_held / 30

            exit_reason = None

            # Trailing Stop - only activates after profit threshold is met
            if self.use_trailing_stop:
                # Check if trailing stop should be activated (profit threshold met)
                trailing_activated = position.get('trailing_activated', False)

                if not trailing_activated:
                    # Check if we've hit the activation threshold
                    if pct_change >= self.trailing_stop_activation:
                        position['trailing_activated'] = True
                        position['high_price'] = current_price
                        trailing_activated = True

                if trailing_activated:
                    # Update high watermark
                    high_price = position.get('high_price', current_price)
                    if current_price > high_price:
                        position['high_price'] = current_price
                        high_price = current_price

                    # Check trailing stop from high
                    trailing_drop = (current_price - high_price) / high_price
                    if trailing_drop <= -self.trailing_stop_pct:
                        exit_reason = 'trailing_stop'

            # Regular Stop loss (only if trailing stop not triggered)
            if exit_reason is None and pct_change <= self.stop_loss:
                exit_reason = 'stop_loss'

            # Take profit
            elif exit_reason is None and pct_change >= self.take_profit:
                exit_reason = 'take_profit'

            # Holding period exceeded
            elif exit_reason is None and months_held >= self.holding_period_months:
                exit_reason = 'holding_period'

            # Dynamic exit based on score deterioration
            elif exit_reason is None and self.use_dynamic_exit and days_held > 30:
                signal = self.calculate_strategy_signals(ticker, current_date)
                if signal and signal['composite_score'] < self.exit_score_threshold:
                    exit_reason = 'score_exit'

            if exit_reason:
                positions_to_close.append((ticker, current_price, current_date, exit_reason))

        # Execute exits
        for ticker, exit_price, exit_date, exit_reason in positions_to_close:
            self._close_position(ticker, exit_price, exit_date, exit_reason)

    def _rebalance(self, current_date: pd.Timestamp):
        """Rebalance portfolio - generate signals and enter new positions"""

        # Aggressive Rotation: Always rotate to highest scoring stocks
        if self.aggressive_rotation:
            self._aggressive_rebalance(current_date)
            return

        # Standard rebalance: Only fill empty slots
        if len(self.positions) >= self.portfolio_size:
            return

        # Generate signals for all tickers not in portfolio
        signals = []
        total_checked = 0
        total_with_data = 0
        total_passed_score = 0
        smart_money_filtered = 0
        advanced_filtered = 0

        for ticker in self.price_data.keys():
            if ticker in self.positions:
                continue

            total_checked += 1
            df = filter_df_by_date(self.price_data[ticker], current_date)

            # Apply advanced filters first (before expensive signal calculation)
            filters_passed, filter_results = self.apply_advanced_filters(ticker, current_date, df)
            if not filters_passed:
                advanced_filtered += 1
                continue

            signal = self.calculate_strategy_signals(ticker, current_date)

            if signal:
                total_with_data += 1
                if signal['composite_score'] >= self.min_score:
                    total_passed_score += 1
                    # Check smart money filter if enabled
                    if self.smart_money_filter and not signal.get('smart_money_passed', False):
                        smart_money_filtered += 1
                        continue  # Skip signals that don't pass smart money filter
                    # Add filter results to signal
                    signal['filter_results'] = filter_results
                    signals.append(signal)

        # Log every year for debugging
        if current_date.month == 1 and current_date.day <= 7:
            print(f"[{current_date.strftime('%Y-%m-%d')}] Kontrol: {total_checked}, Gelişmiş filtre: {advanced_filtered}, "
                  f"Veri var: {total_with_data}, Skor geçti: {total_passed_score}, SM filtre: {smart_money_filtered}, Sinyal: {len(signals)}")

        # Sort by composite score
        signals.sort(key=lambda x: x['composite_score'], reverse=True)

        # Enter positions for top signals
        available_slots = self.portfolio_size - len(self.positions)
        position_size = self.cash / max(available_slots, 1) * 0.95  # Keep 5% cash buffer

        for signal in signals[:available_slots]:
            if position_size < 1000:  # Minimum position size
                break

            ticker = signal['ticker']
            price = signal['price']
            quantity = int(position_size / price)

            if quantity > 0:
                cost = quantity * price * (1 + self.transaction_cost)

                if cost <= self.cash:
                    self.cash -= cost
                    self.positions[ticker] = {
                        'entry_price': price,
                        'entry_date': current_date,
                        'quantity': quantity,
                        'entry_score': signal['composite_score'],
                        'piotroski': signal['piotroski_score']
                    }

                    self.signals_history.append({
                        'date': current_date.strftime('%Y-%m-%d'),
                        'ticker': ticker.replace('.IS', ''),
                        'action': 'BUY',
                        'price': round(price, 2),
                        'quantity': quantity,
                        'score': round(signal['composite_score'], 1),
                        'piotroski': signal['piotroski_score']
                    })

    def _aggressive_rebalance(self, current_date: pd.Timestamp):
        """Aggressive rebalance - always rotate to highest scoring stocks"""

        # Generate signals for ALL tickers (including those in portfolio)
        all_signals = []
        for ticker in self.price_data.keys():
            df = filter_df_by_date(self.price_data[ticker], current_date)

            # Apply advanced filters first
            filters_passed, filter_results = self.apply_advanced_filters(ticker, current_date, df)
            if not filters_passed:
                continue

            signal = self.calculate_strategy_signals(ticker, current_date)
            if signal and signal['composite_score'] >= self.min_score:
                # Check smart money filter if enabled
                if self.smart_money_filter and not signal.get('smart_money_passed', False):
                    continue  # Skip signals that don't pass smart money filter
                signal['filter_results'] = filter_results
                all_signals.append(signal)

        # Sort by composite score (highest first)
        all_signals.sort(key=lambda x: x['composite_score'], reverse=True)

        # Get top N stocks that should be in portfolio
        target_tickers = set([s['ticker'] for s in all_signals[:self.portfolio_size]])
        current_tickers = set(self.positions.keys())

        # Find stocks to sell (in portfolio but not in top N)
        to_sell = current_tickers - target_tickers

        # Find stocks to buy (in top N but not in portfolio)
        to_buy = target_tickers - current_tickers

        # Sell positions that are no longer top scoring
        for ticker in to_sell:
            if ticker in self.price_data and current_date in self.price_data[ticker].index:
                exit_price = self.price_data[ticker].loc[current_date, 'Close']
                self._close_position(ticker, exit_price, current_date, 'rotation')

        # Calculate position size for new buys
        if to_buy:
            # Get total portfolio value
            total_value = self.cash
            for ticker, pos in self.positions.items():
                if ticker in self.price_data and current_date in self.price_data[ticker].index:
                    current_price = self.price_data[ticker].loc[current_date, 'Close']
                    total_value += pos['quantity'] * current_price

            # Target position size
            target_position_size = total_value / self.portfolio_size * 0.95

            # Buy new positions
            for signal in all_signals:
                if signal['ticker'] not in to_buy:
                    continue

                ticker = signal['ticker']
                price = signal['price']
                quantity = int(target_position_size / price)

                if quantity > 0 and self.cash >= quantity * price * (1 + self.transaction_cost):
                    cost = quantity * price * (1 + self.transaction_cost)
                    self.cash -= cost
                    self.positions[ticker] = {
                        'entry_price': price,
                        'entry_date': current_date,
                        'quantity': quantity,
                        'entry_score': signal['composite_score'],
                        'piotroski': signal['piotroski_score']
                    }

                    self.signals_history.append({
                        'date': current_date.strftime('%Y-%m-%d'),
                        'ticker': ticker.replace('.IS', ''),
                        'action': 'BUY',
                        'price': round(price, 2),
                        'quantity': quantity,
                        'score': round(signal['composite_score'], 1),
                        'piotroski': signal['piotroski_score']
                    })

    def _close_position(self, ticker: str, exit_price: float, exit_date: pd.Timestamp, reason: str):
        """Close a position and record the trade"""
        if ticker not in self.positions:
            return

        position = self.positions[ticker]
        quantity = position['quantity']
        entry_price = position['entry_price']

        # Calculate profit
        proceeds = quantity * exit_price * (1 - self.transaction_cost)
        cost = quantity * entry_price
        profit = proceeds - cost
        pct_return = (exit_price - entry_price) / entry_price

        self.cash += proceeds

        exit_reason_tr = {
            'stop_loss': 'Stop Loss',
            'trailing_stop': 'Takip Eden Stop',
            'take_profit': 'Kar Al',
            'holding_period': 'Süre Doldu',
            'score_exit': 'Skor Düşüşü',
            'rotation': 'Rotasyon',
            'backtest_end': 'Backtest Sonu'
        }

        self.closed_trades.append({
            'ticker': ticker.replace('.IS', ''),
            'entry_date': position['entry_date'].strftime('%Y-%m-%d'),
            'exit_date': exit_date.strftime('%Y-%m-%d'),
            'entry_price': round(entry_price, 2),
            'exit_price': round(exit_price, 2),
            'quantity': quantity,
            'profit': round(profit, 2),
            'pct_return': round(pct_return * 100, 2),
            'days_held': (exit_date - position['entry_date']).days,
            'exit_reason': exit_reason_tr.get(reason, reason),
            'entry_score': round(position['entry_score'], 1)
        })

        self.signals_history.append({
            'date': exit_date.strftime('%Y-%m-%d'),
            'ticker': ticker.replace('.IS', ''),
            'action': 'SELL',
            'price': round(exit_price, 2),
            'quantity': quantity,
            'reason': exit_reason_tr.get(reason, reason)
        })

        del self.positions[ticker]

    def _close_all_positions(self, end_date: pd.Timestamp):
        """Close all remaining positions at end of backtest"""
        for ticker in list(self.positions.keys()):
            if ticker in self.price_data:
                df = self.price_data[ticker]
                df = filter_df_by_date(df, end_date)
                if len(df) > 0:
                    self._close_position(ticker, df['Close'].iloc[-1], end_date, 'backtest_end')

    def _record_portfolio_value(self, current_date: pd.Timestamp):
        """Record current portfolio value"""
        portfolio_value = self.cash

        for ticker, position in self.positions.items():
            if ticker in self.price_data:
                df = self.price_data[ticker]
                df = filter_df_by_date(df, current_date)
                if len(df) > 0:
                    portfolio_value += position['quantity'] * df['Close'].iloc[-1]

        # Get benchmark (XU100) value
        benchmark_value = None
        if self.benchmark_data is not None:
            benchmark_df = filter_df_by_date(self.benchmark_data, current_date)
            if len(benchmark_df) > 0:
                benchmark_value = benchmark_df['Close'].iloc[-1]

        self.portfolio_history.append({
            'date': current_date.strftime('%Y-%m-%d'),
            'value': round(portfolio_value, 2),
            'cash': round(self.cash, 2),
            'positions_count': len(self.positions),
            'benchmark': round(benchmark_value, 2) if benchmark_value else None
        })

    def _calculate_metrics(self) -> Dict:
        """Calculate comprehensive backtest metrics"""
        if not self.portfolio_history:
            return {'error': 'No data'}

        # Portfolio values
        values = [p['value'] for p in self.portfolio_history]
        dates = [p['date'] for p in self.portfolio_history]

        initial_value = values[0] if values else self.initial_capital
        final_value = values[-1] if values else self.initial_capital

        # Basic returns
        total_return = (final_value - initial_value) / initial_value * 100

        # Benchmark (XU100) returns
        benchmark_values = [p.get('benchmark') for p in self.portfolio_history if p.get('benchmark')]
        if benchmark_values and len(benchmark_values) > 1:
            initial_benchmark = benchmark_values[0]
            final_benchmark = benchmark_values[-1]
            benchmark_return = (final_benchmark - initial_benchmark) / initial_benchmark * 100
        else:
            initial_benchmark = 0
            final_benchmark = 0
            benchmark_return = 0

        # Alpha (excess return over benchmark)
        alpha = total_return - benchmark_return

        # CAGR
        years = (self.end_date - self.start_date).days / 365.25
        if years > 0 and final_value > 0 and initial_value > 0:
            cagr = ((final_value / initial_value) ** (1 / years) - 1) * 100
        else:
            cagr = 0

        # Benchmark CAGR
        if years > 0 and final_benchmark > 0 and initial_benchmark > 0:
            benchmark_cagr = ((final_benchmark / initial_benchmark) ** (1 / years) - 1) * 100
        else:
            benchmark_cagr = 0

        # Drawdown
        peak = values[0]
        max_drawdown = 0
        drawdowns = []

        for value in values:
            if value > peak:
                peak = value
            drawdown = (value - peak) / peak * 100 if peak > 0 else 0
            drawdowns.append(drawdown)
            if drawdown < max_drawdown:
                max_drawdown = drawdown

        # Volatility
        returns = pd.Series(values).pct_change().dropna()
        volatility = returns.std() * np.sqrt(252) * 100 if len(returns) > 1 else 0

        # Sharpe Ratio (assuming 10% risk-free rate for Turkey)
        risk_free_rate = 0.10
        excess_return = (cagr / 100) - risk_free_rate
        sharpe_ratio = excess_return / (volatility / 100) if volatility > 0 else 0

        # Trade statistics
        total_trades = len(self.closed_trades)
        winning_trades = [t for t in self.closed_trades if t['pct_return'] > 0]
        losing_trades = [t for t in self.closed_trades if t['pct_return'] <= 0]

        win_rate = len(winning_trades) / total_trades * 100 if total_trades > 0 else 0

        avg_win = np.mean([t['pct_return'] for t in winning_trades]) if winning_trades else 0
        avg_loss = np.mean([t['pct_return'] for t in losing_trades]) if losing_trades else 0

        avg_holding_days = np.mean([t['days_held'] for t in self.closed_trades]) if self.closed_trades else 0

        # Best and worst trades
        best_trade = max(self.closed_trades, key=lambda x: x['pct_return']) if self.closed_trades else None
        worst_trade = min(self.closed_trades, key=lambda x: x['pct_return']) if self.closed_trades else None

        # Profit factor
        gross_profit = sum(t['profit'] for t in winning_trades) if winning_trades else 0
        gross_loss = abs(sum(t['profit'] for t in losing_trades)) if losing_trades else 1
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else 0

        # Monthly returns
        df_portfolio = pd.DataFrame(self.portfolio_history)
        df_portfolio['date'] = pd.to_datetime(df_portfolio['date'])
        df_portfolio.set_index('date', inplace=True)

        monthly_values = df_portfolio['value'].resample('ME').last()
        monthly_returns = monthly_values.pct_change().dropna() * 100

        monthly_data = [
            {'month': idx.strftime('%Y-%m'), 'return': round(ret, 2)}
            for idx, ret in monthly_returns.items()
        ]

        # Yearly returns
        yearly_values = df_portfolio['value'].resample('YE').last()
        yearly_returns = yearly_values.pct_change().dropna() * 100

        yearly_data = [
            {'year': idx.strftime('%Y'), 'return': round(ret, 2), 'value': round(yearly_values.loc[idx], 0)}
            for idx, ret in yearly_returns.items()
        ]

        # Add first year
        if len(yearly_values) > 0:
            first_year_return = (yearly_values.iloc[0] - self.initial_capital) / self.initial_capital * 100
            yearly_data.insert(0, {
                'year': yearly_values.index[0].strftime('%Y'),
                'return': round(first_year_return, 2),
                'value': round(yearly_values.iloc[0], 0)
            })

        # Exit reasons analysis
        exit_reasons = {}
        for trade in self.closed_trades:
            reason = trade['exit_reason']
            if reason not in exit_reasons:
                exit_reasons[reason] = {'count': 0, 'total_return': 0, 'returns': []}
            exit_reasons[reason]['count'] += 1
            exit_reasons[reason]['returns'].append(trade['pct_return'])
            exit_reasons[reason]['total_return'] += trade['pct_return']

        for reason in exit_reasons:
            exit_reasons[reason]['avg_return'] = round(
                np.mean(exit_reasons[reason]['returns']), 2
            )
            del exit_reasons[reason]['returns']

        # Sample portfolio history (every N days for chart)
        sample_rate = max(1, len(self.portfolio_history) // 200)
        sampled_history = self.portfolio_history[::sample_rate]

        return {
            'summary': {
                'initial_capital': self.initial_capital,
                'final_value': round(final_value, 2),
                'total_return': round(total_return, 2),
                'benchmark_return': round(benchmark_return, 2),
                'alpha': round(alpha, 2),
                'cagr': round(cagr, 2),
                'benchmark_cagr': round(benchmark_cagr, 2),
                'max_drawdown': round(max_drawdown, 2),
                'volatility': round(volatility, 2),
                'sharpe_ratio': round(sharpe_ratio, 2),
                'profit_factor': round(profit_factor, 2)
            },
            'trades': {
                'total': total_trades,
                'winning': len(winning_trades),
                'losing': len(losing_trades),
                'win_rate': round(win_rate, 2),
                'avg_win': round(avg_win, 2),
                'avg_loss': round(avg_loss, 2),
                'avg_holding_days': round(avg_holding_days, 1),
                'best_trade': best_trade,
                'worst_trade': worst_trade
            },
            'exit_reasons': exit_reasons,
            'portfolio_history': sampled_history,
            'monthly_returns': monthly_data,
            'yearly_returns': yearly_data,
            'closed_trades': self.closed_trades[-100:],  # Last 100 trades
            'signals_history': self.signals_history[-200:],  # Last 200 signals
            'parameters': {
                'start_date': self.start_date.strftime('%Y-%m-%d'),
                'end_date': self.end_date.strftime('%Y-%m-%d'),
                'initial_capital': self.initial_capital,
                'portfolio_size': self.portfolio_size,
                'holding_period': self.holding_period_months,
                'stop_loss': self.stop_loss * 100,
                'take_profit': self.take_profit * 100,
                'min_score': self.min_score,
                'tickers_tested': len(self.price_data),
                'rebalance_frequency': self.rebalance_frequency,
                # Dinamik çıkış parametreleri
                'use_trailing_stop': self.use_trailing_stop,
                'trailing_stop_pct': self.trailing_stop_pct * 100,
                'trailing_stop_activation': self.trailing_stop_activation * 100,
                'use_dynamic_exit': self.use_dynamic_exit,
                'exit_score_threshold': self.exit_score_threshold,
                'aggressive_rotation': self.aggressive_rotation,
                'min_volume': self.min_volume
            }
        }


# Global backtest state
backtest_state = {
    'running': False,
    'progress': 0,
    'status': '',
    'results': None,
    'engine': None
}


def get_tickers_by_group(ticker_group: str, ticker_count: int = 50) -> List[str]:
    """Get ticker list based on group name or count"""
    tickers = []

    if ticker_group == 'BIST30':
        tickers = BIST_30
    elif ticker_group == 'BIST50':
        tickers = BIST_50
    elif ticker_group == 'BIST100':
        tickers = BIST_100
    elif ticker_group in SECTORS:
        tickers = SECTORS[ticker_group]
    elif ticker_count > 0:
        return BIST_TICKERS[:ticker_count]  # BIST_TICKERS already has .IS suffix
    else:
        return BIST_TICKERS[:50]  # Default

    # Ensure all tickers have .IS suffix for yfinance
    return [t if t.endswith('.IS') else f"{t}.IS" for t in tickers]


def run_backtest_async(params: Dict, progress_callback=None) -> Dict:
    """
    Run backtest with given parameters
    """
    global backtest_state

    backtest_state['running'] = True
    backtest_state['progress'] = 0
    backtest_state['status'] = 'Başlatılıyor...'

    try:
        # Get tickers based on group or count parameter
        ticker_group = params.get('ticker_group', '')
        ticker_count = params.get('ticker_count', 50)
        tickers = get_tickers_by_group(ticker_group, ticker_count)

        engine = BacktestEngine(
            start_date=params.get('start_date', '2023-01-01'),
            end_date=params.get('end_date', '2024-12-31'),
            initial_capital=params.get('initial_capital', 100000),
            portfolio_size=params.get('portfolio_size', 5),
            holding_period_months=params.get('holding_period', 6),
            stop_loss=params.get('stop_loss', -15) / 100,
            take_profit=params.get('take_profit', 30) / 100,
            min_score=params.get('min_score', 70),
            tickers=tickers,
            rebalance_frequency=params.get('rebalance_frequency', 'monthly'),
            # Dynamic exit parameters
            use_trailing_stop=params.get('use_trailing_stop', False),
            trailing_stop_pct=params.get('trailing_stop_pct', 10) / 100,
            trailing_stop_activation=params.get('trailing_stop_activation', 20) / 100,
            use_dynamic_exit=params.get('use_dynamic_exit', True),
            exit_score_threshold=params.get('exit_score_threshold', 40),
            aggressive_rotation=params.get('aggressive_rotation', False),
            min_volume=params.get('min_volume', 0),
            smart_money_filter=params.get('smart_money_filter', False),
            relative_strength_filter=params.get('relative_strength_filter', False)
        )

        backtest_state['engine'] = engine

        def update_progress(progress, status):
            backtest_state['progress'] = progress
            backtest_state['status'] = status

        results = engine.run_backtest(update_progress)

        backtest_state['results'] = results
        backtest_state['running'] = False
        backtest_state['progress'] = 100
        backtest_state['status'] = 'Tamamlandı'

        return results

    except Exception as e:
        backtest_state['running'] = False
        backtest_state['status'] = f'Hata: {str(e)}'
        return {'error': str(e)}


def get_backtest_status() -> Dict:
    """Get current backtest status"""
    return {
        'running': backtest_state['running'],
        'progress': backtest_state['progress'],
        'status': backtest_state['status']
    }


def get_backtest_results() -> Dict:
    """Get backtest results"""
    return backtest_state.get('results', None)


# ==================== LEGACY FUNCTIONS (Signal-based backtest) ====================
# These functions work with the database to show past signal performance

import sqlite3
from config import DB_PATH

def get_db_connection():
    """Get database connection"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_signal_backtest(days=365):
    """
    Geçmiş sinyallerin backtest sonuçlarını döndür
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')

    cursor.execute('''
        SELECT s.*,
               st.price as current_price,
               st.updated_at as last_update
        FROM signals s
        LEFT JOIN stocks st ON s.ticker = st.ticker
        WHERE s.signal_type = 'BUY'
        AND s.created_at >= ?
        ORDER BY s.created_at DESC
    ''', (start_date,))

    signals = [dict(row) for row in cursor.fetchall()]
    conn.close()

    results = []
    for signal in signals:
        entry_price = signal.get('price', 0)
        current_price = signal.get('current_price', entry_price)

        if entry_price and entry_price > 0:
            return_pct = ((current_price / entry_price) - 1) * 100 if current_price else 0

            try:
                signal_date = datetime.strptime(signal['created_at'][:10], '%Y-%m-%d')
                days_held = (datetime.now() - signal_date).days
            except:
                days_held = 0

            results.append({
                'id': signal.get('id'),
                'ticker': signal.get('ticker', '').replace('.IS', ''),
                'signal_date': signal.get('created_at', '')[:10],
                'entry_price': entry_price,
                'current_price': current_price or entry_price,
                'entry_score': signal.get('score', 0),
                'return_pct': round(return_pct, 2),
                'days_held': days_held,
                'reason': signal.get('reason', ''),
                'status': 'Kâr' if return_pct > 0 else 'Zarar' if return_pct < 0 else 'Değişmedi'
            })

    return results


def get_backtest_summary(days=365):
    """
    Backtest özet istatistikleri
    """
    results = get_signal_backtest(days)

    if not results:
        return {
            'total_signals': 0,
            'winning_signals': 0,
            'losing_signals': 0,
            'win_rate': 0,
            'avg_return': 0,
            'best_return': 0,
            'worst_return': 0,
            'total_return': 0,
            'avg_days_held': 0,
        }

    winning = [r for r in results if r['return_pct'] > 0]
    losing = [r for r in results if r['return_pct'] < 0]

    returns = [r['return_pct'] for r in results]
    days_held = [r['days_held'] for r in results]

    return {
        'total_signals': len(results),
        'winning_signals': len(winning),
        'losing_signals': len(losing),
        'win_rate': round(len(winning) / len(results) * 100, 1) if results else 0,
        'avg_return': round(sum(returns) / len(returns), 2) if returns else 0,
        'best_return': round(max(returns), 2) if returns else 0,
        'worst_return': round(min(returns), 2) if returns else 0,
        'total_return': round(sum(returns), 2),
        'avg_days_held': round(sum(days_held) / len(days_held)) if days_held else 0,
    }


def get_strategy_performance():
    """
    Strateji performans detayları
    """
    strategies = []
    for s in TOP_STRATEGIES:
        strategies.append({
            'name': s['name'],
            'weight': round(s['performance_weight'] * 100, 0),
            'backtest_return': s['backtest_return'],
            'holding_period': s.get('holding_period', 6),
            'backtest_years': s.get('backtest_years', '2019-2024'),
            'cagr': s.get('cagr', 0),
            'sharpe': s['sharpe'],
            'max_drawdown': s.get('max_drawdown', 0),
            'win_rate': s.get('win_rate', 0),
            'description': _get_strategy_description(s['weights'])
        })
    return strategies


def _get_strategy_description(weights):
    """Strateji açıklaması oluştur"""
    translations = {
        'roe': 'ROE',
        'pe_ratio': 'F/K',
        'pb_ratio': 'PD/DD',
        'piotroski_score': 'Piotroski',
        'momentum_12m': '12 Ay Momentum',
        'momentum_6m': '6 Ay Momentum',
        'forward_pe': 'İleriye Dönük F/K',
        'dividend_yield': 'Temettü Verimi',
        'debt_equity': 'Borç/Özsermaye',
        'current_ratio': 'Cari Oran'
    }
    direction = {'high': 'Yüksek', 'low': 'Düşük'}

    parts = []
    for metric, (weight, dir_) in weights.items():
        name = translations.get(metric, metric)
        dir_tr = direction.get(dir_, dir_)
        parts.append(f"{dir_tr} {name}")

    return ', '.join(parts)


def get_monthly_performance(days=365):
    """
    Aylık performans analizi
    """
    results = get_signal_backtest(days)

    monthly = {}
    for r in results:
        try:
            month = r['signal_date'][:7]
            if month not in monthly:
                monthly[month] = {'returns': [], 'count': 0}
            monthly[month]['returns'].append(r['return_pct'])
            monthly[month]['count'] += 1
        except:
            continue

    performance = []
    for month, data in sorted(monthly.items()):
        avg_return = sum(data['returns']) / len(data['returns']) if data['returns'] else 0
        performance.append({
            'month': month,
            'avg_return': round(avg_return, 2),
            'signal_count': data['count'],
            'total_return': round(sum(data['returns']), 2)
        })

    return performance


def get_ticker_performance(days=365):
    """
    Hisse bazında performans analizi
    """
    results = get_signal_backtest(days)

    ticker_stats = {}
    for r in results:
        ticker = r['ticker']
        if ticker not in ticker_stats:
            ticker_stats[ticker] = {'returns': [], 'signals': 0}
        ticker_stats[ticker]['returns'].append(r['return_pct'])
        ticker_stats[ticker]['signals'] += 1

    performance = []
    for ticker, data in ticker_stats.items():
        avg_return = sum(data['returns']) / len(data['returns']) if data['returns'] else 0
        win_rate = len([r for r in data['returns'] if r > 0]) / len(data['returns']) * 100 if data['returns'] else 0

        performance.append({
            'ticker': ticker,
            'signal_count': data['signals'],
            'avg_return': round(avg_return, 2),
            'total_return': round(sum(data['returns']), 2),
            'win_rate': round(win_rate, 1),
            'best_return': round(max(data['returns']), 2) if data['returns'] else 0,
            'worst_return': round(min(data['returns']), 2) if data['returns'] else 0,
        })

    performance.sort(key=lambda x: x['avg_return'], reverse=True)
    return performance


def get_backtest_trades(days=365, limit=100):
    """
    Backtest işlem geçmişi - detaylı
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')

    cursor.execute('''
        SELECT
            s.ticker,
            s.signal_type,
            s.price,
            s.score,
            s.reason,
            s.created_at,
            st.price as current_price,
            st.sector
        FROM signals s
        LEFT JOIN stocks st ON s.ticker = st.ticker
        WHERE s.created_at >= ?
        ORDER BY s.created_at DESC
        LIMIT ?
    ''', (start_date, limit))

    trades = []
    for row in cursor.fetchall():
        row_dict = dict(row)
        entry_price = row_dict.get('price', 0)
        current_price = row_dict.get('current_price', entry_price)

        if entry_price and entry_price > 0 and row_dict['signal_type'] == 'BUY':
            return_pct = ((current_price / entry_price) - 1) * 100 if current_price else 0
        else:
            return_pct = 0

        trades.append({
            'ticker': row_dict.get('ticker', '').replace('.IS', ''),
            'signal_type': row_dict.get('signal_type'),
            'price': entry_price,
            'current_price': current_price,
            'score': row_dict.get('score', 0),
            'reason': row_dict.get('reason', ''),
            'date': row_dict.get('created_at', '')[:10],
            'sector': row_dict.get('sector', '-'),
            'return_pct': round(return_pct, 2) if row_dict['signal_type'] == 'BUY' else None,
        })

    conn.close()
    return trades


# ==================== BACKTEST OPTIMIZER ====================

class BacktestOptimizer:
    """
    Grid search optimization for backtest parameters.
    Tests all combinations to find optimal entry/exit parameters.
    """

    # Default parameter ranges for optimization
    DEFAULT_RANGES = {
        # Entry parameters
        'min_score': [60, 65, 70, 75, 80],
        'portfolio_size': [3, 5, 7, 10],

        # Exit parameters
        'stop_loss': [-10, -15, -20, -25],  # percentages
        'take_profit': [20, 30, 40, 50],  # percentages
        'holding_period': [3, 6, 9, 12],  # months

        # Dynamic exit parameters
        'trailing_stop_pct': [5, 10, 15, 20],  # percentages
        'trailing_stop_activation': [15, 20, 25, 30],  # profit % to activate trailing
        'exit_score_threshold': [30, 40, 50],

        # Rebalance frequency
        'rebalance_frequency': ['daily', 'weekly', 'monthly'],

        # Filters
        'relative_strength_filter': [True, False],
    }

    def __init__(self,
                 start_date: str,
                 end_date: str,
                 initial_capital: float = 100000,
                 tickers: List[str] = None,
                 param_ranges: Dict = None):
        """
        Initialize optimizer

        Args:
            start_date: Backtest start date
            end_date: Backtest end date
            initial_capital: Starting capital
            tickers: List of tickers to test
            param_ranges: Custom parameter ranges (overrides defaults)
        """
        self.start_date = start_date
        self.end_date = end_date
        self.initial_capital = initial_capital
        self.tickers = tickers or BIST_TICKERS[:50]
        self.param_ranges = {**self.DEFAULT_RANGES, **(param_ranges or {})}

        # Results storage
        self.results = []
        self.best_result = None
        self.price_data_cache = {}

        # Progress tracking
        self.progress = 0
        self.status = "idle"
        self.total_combinations = 0
        self.completed_combinations = 0

    def _download_data_once(self, progress_callback=None):
        """Download data once and cache it for all runs"""
        if self.price_data_cache:
            return True

        if progress_callback:
            progress_callback(0, "Veri indiriliyor (tek seferlik)...")

        data_start = pd.to_datetime(self.start_date) - timedelta(days=400)
        data_end = pd.to_datetime(self.end_date) + timedelta(days=1)

        for i, ticker in enumerate(self.tickers):
            if progress_callback and i % 5 == 0:
                progress_callback(int((i / len(self.tickers)) * 20),
                                  f"Veri: {ticker} ({i+1}/{len(self.tickers)})")
            try:
                stock = yf.Ticker(ticker)
                df = stock.history(start=data_start, end=data_end)
                if len(df) > 50:
                    if df.index.tz is not None:
                        df.index = df.index.tz_localize(None)
                    self.price_data_cache[ticker] = df
            except Exception:
                continue
            if i % 10 == 0:
                time.sleep(0.2)

        # Download XU100 benchmark
        try:
            xu100 = yf.Ticker('XU100.IS')
            benchmark_df = xu100.history(start=data_start, end=data_end)
            if len(benchmark_df) > 50:
                if benchmark_df.index.tz is not None:
                    benchmark_df.index = benchmark_df.index.tz_localize(None)
                self.price_data_cache['XU100'] = benchmark_df
        except Exception:
            pass

        return len(self.price_data_cache) > 0

    def _create_engine_with_cached_data(self, params: Dict) -> BacktestEngine:
        """Create a BacktestEngine with pre-cached data"""
        engine = BacktestEngine(
            start_date=self.start_date,
            end_date=self.end_date,
            initial_capital=self.initial_capital,
            portfolio_size=params.get('portfolio_size', 5),
            holding_period_months=params.get('holding_period', 6),
            stop_loss=params.get('stop_loss', -15) / 100,
            take_profit=params.get('take_profit', 30) / 100,
            min_score=params.get('min_score', 70),
            tickers=list(self.price_data_cache.keys()),
            rebalance_frequency=params.get('rebalance_frequency', 'monthly'),
            use_trailing_stop=params.get('use_trailing_stop', False),
            trailing_stop_pct=params.get('trailing_stop_pct', 10) / 100,
            trailing_stop_activation=params.get('trailing_stop_activation', 20) / 100,
            use_dynamic_exit=params.get('use_dynamic_exit', True),
            exit_score_threshold=params.get('exit_score_threshold', 40),
            aggressive_rotation=params.get('aggressive_rotation', False),
            min_volume=params.get('min_volume', 0),
            smart_money_filter=params.get('smart_money_filter', False),
            relative_strength_filter=params.get('relative_strength_filter', False)
        )

        # Copy cached data to engine
        engine.price_data = {k: v.copy() for k, v in self.price_data_cache.items()
                            if k != 'XU100'}
        if 'XU100' in self.price_data_cache:
            engine.benchmark_data = self.price_data_cache['XU100'].copy()

        return engine

    def _run_single_backtest(self, params: Dict) -> Dict:
        """Run a single backtest with given parameters"""
        engine = self._create_engine_with_cached_data(params)

        # Run backtest (skip data download since we have cached data)
        engine.status = "running"

        # Generate trading days
        trading_days = pd.date_range(start=engine.start_date, end=engine.end_date, freq='B')

        # Rebalancing dates
        if engine.rebalance_frequency == 'daily':
            rebalance_dates = pd.date_range(start=engine.start_date, end=engine.end_date, freq='B')
        elif engine.rebalance_frequency == 'weekly':
            rebalance_dates = pd.date_range(start=engine.start_date, end=engine.end_date, freq='W-MON')
        elif engine.rebalance_frequency == 'quarterly':
            rebalance_dates = pd.date_range(start=engine.start_date, end=engine.end_date, freq='QS')
        else:
            rebalance_dates = pd.date_range(start=engine.start_date, end=engine.end_date, freq='MS')

        for day_idx, current_date in enumerate(trading_days):
            engine._check_exits(current_date)
            if current_date in rebalance_dates or day_idx == 0:
                engine._rebalance(current_date)
            engine._record_portfolio_value(current_date)

        engine._close_all_positions(engine.end_date)
        results = engine._calculate_metrics()

        return results

    def generate_combinations(self, optimize_params: List[str],
                               use_trailing_stop: bool = False,
                               use_dynamic_exit: bool = True,
                               aggressive_rotation: bool = False,
                               filters: Dict = None) -> List[Dict]:
        """
        Generate all parameter combinations for optimization

        Args:
            optimize_params: List of parameter names to optimize
            use_trailing_stop: Whether to include trailing stop in combinations
            use_dynamic_exit: Whether to include dynamic exit in combinations
            aggressive_rotation: Whether to enable aggressive rotation
            filters: Dict of filter settings
        """
        from itertools import product

        filters = filters or {}

        # Filter to only requested parameters
        param_values = {}
        for param in optimize_params:
            if param in self.param_ranges:
                param_values[param] = self.param_ranges[param]

        # Generate all combinations
        if not param_values:
            return [{}]

        keys = list(param_values.keys())
        values = list(param_values.values())

        combinations = []
        for combo in product(*values):
            params = dict(zip(keys, combo))
            params['use_trailing_stop'] = use_trailing_stop
            params['use_dynamic_exit'] = use_dynamic_exit
            params['aggressive_rotation'] = aggressive_rotation
            # Add filter settings (only if not being optimized)
            params['smart_money_filter'] = filters.get('smart_money_filter', False)
            # If relative_strength_filter is not in optimize_params, use the filters dict value
            if 'relative_strength_filter' not in optimize_params:
                params['relative_strength_filter'] = filters.get('relative_strength_filter', False)
            combinations.append(params)

        return combinations

    def run_optimization(self,
                         optimize_params: List[str],
                         use_trailing_stop: bool = False,
                         use_dynamic_exit: bool = True,
                         aggressive_rotation: bool = False,
                         metric: str = 'sharpe_ratio',
                         filters: Dict = None,
                         progress_callback=None) -> Dict:
        """
        Run grid search optimization

        Args:
            optimize_params: List of parameters to optimize
            use_trailing_stop: Include trailing stop
            use_dynamic_exit: Include dynamic exit
            aggressive_rotation: Enable aggressive rotation at rebalance
            metric: Metric to optimize ('sharpe_ratio', 'total_return', 'cagr', 'profit_factor')
            filters: Dict of filter settings
            progress_callback: Callback for progress updates
        """
        self.status = "running"
        self.results = []
        self.aggressive_rotation = aggressive_rotation
        self.filters = filters or {}

        # Download data once
        if not self._download_data_once(progress_callback):
            return {'error': 'Veri indirilemedi'}

        # Generate combinations
        combinations = self.generate_combinations(
            optimize_params, use_trailing_stop, use_dynamic_exit, aggressive_rotation, filters
        )
        self.total_combinations = len(combinations)
        self.completed_combinations = 0

        if progress_callback:
            progress_callback(20, f"Toplam {self.total_combinations} kombinasyon test edilecek...")

        # Run backtests for each combination
        for i, params in enumerate(combinations):
            self.completed_combinations = i + 1
            self.progress = 20 + int((i / self.total_combinations) * 75)

            if progress_callback and i % 5 == 0:
                progress_callback(self.progress,
                                  f"Test {i+1}/{self.total_combinations}: {self._format_params(params)}")

            try:
                result = self._run_single_backtest(params)

                if result and 'summary' in result:
                    self.results.append({
                        'params': params,
                        'metrics': {
                            'total_return': result['summary'].get('total_return', 0),
                            'cagr': result['summary'].get('cagr', 0),
                            'sharpe_ratio': result['summary'].get('sharpe_ratio', 0),
                            'max_drawdown': result['summary'].get('max_drawdown', 0),
                            'profit_factor': result['summary'].get('profit_factor', 0),
                            'win_rate': result['trades'].get('win_rate', 0),
                            'alpha': result['summary'].get('alpha', 0),
                            'total_trades': result['trades'].get('total', 0)
                        }
                    })
            except Exception as e:
                continue

        # Sort results by metric
        if self.results:
            self.results.sort(key=lambda x: x['metrics'].get(metric, 0), reverse=True)
            self.best_result = self.results[0]

        self.progress = 100
        self.status = "completed"

        if progress_callback:
            progress_callback(100, "Optimizasyon tamamlandı!")

        return self._generate_report(metric)

    def _format_params(self, params: Dict) -> str:
        """Format parameters for display"""
        parts = []
        if 'min_score' in params:
            parts.append(f"Skor:{params['min_score']}")
        if 'stop_loss' in params:
            parts.append(f"SL:{params['stop_loss']}%")
        if 'take_profit' in params:
            parts.append(f"TP:{params['take_profit']}%")
        if 'holding_period' in params:
            parts.append(f"Süre:{params['holding_period']}ay")
        return ", ".join(parts) if parts else "Varsayılan"

    def _generate_report(self, metric: str) -> Dict:
        """Generate optimization report"""
        if not self.results:
            return {'error': 'Sonuç bulunamadı'}

        # Top 10 results
        top_results = self.results[:10]

        # Parameter sensitivity analysis
        sensitivity = self._analyze_sensitivity(metric)

        # Best parameters
        best = self.best_result

        return {
            'status': 'completed',
            'total_combinations': self.total_combinations,
            'completed_combinations': len(self.results),
            'optimization_metric': metric,
            'best_result': {
                'params': best['params'],
                'metrics': best['metrics']
            },
            'top_10_results': [
                {
                    'rank': i + 1,
                    'params': r['params'],
                    'metrics': r['metrics']
                }
                for i, r in enumerate(top_results)
            ],
            'sensitivity_analysis': sensitivity,
            'all_results': self.results
        }

    def _analyze_sensitivity(self, metric: str) -> Dict:
        """Analyze parameter sensitivity"""
        sensitivity = {}

        for param in self.param_ranges.keys():
            param_values = {}
            for result in self.results:
                if param in result['params']:
                    val = result['params'][param]
                    if val not in param_values:
                        param_values[val] = []
                    param_values[val].append(result['metrics'].get(metric, 0))

            if param_values:
                sensitivity[param] = {
                    str(val): round(np.mean(metrics), 4)
                    for val, metrics in sorted(param_values.items())
                }

        return sensitivity


# Global optimizer state
optimizer_state = {
    'running': False,
    'progress': 0,
    'status': '',
    'results': None,
    'optimizer': None
}


def run_optimization_async(params: Dict, progress_callback=None) -> Dict:
    """
    Run optimization with given parameters
    """
    global optimizer_state

    optimizer_state['running'] = True
    optimizer_state['progress'] = 0
    optimizer_state['status'] = 'Başlatılıyor...'

    try:
        ticker_count = params.get('ticker_count', 30)
        tickers = BIST_TICKERS[:ticker_count]

        optimizer = BacktestOptimizer(
            start_date=params.get('start_date', '2022-01-01'),
            end_date=params.get('end_date', '2024-12-31'),
            initial_capital=params.get('initial_capital', 100000),
            tickers=tickers,
            param_ranges=params.get('param_ranges', None)
        )

        optimizer_state['optimizer'] = optimizer

        def update_progress(progress, status):
            optimizer_state['progress'] = progress
            optimizer_state['status'] = status

        # Collect filter settings
        filters = {
            'smart_money_filter': params.get('smart_money_filter', False),
            'relative_strength_filter': params.get('relative_strength_filter', False)
        }

        results = optimizer.run_optimization(
            optimize_params=params.get('optimize_params', ['stop_loss', 'take_profit', 'min_score']),
            use_trailing_stop=params.get('use_trailing_stop', False),
            use_dynamic_exit=params.get('use_dynamic_exit', True),
            aggressive_rotation=params.get('aggressive_rotation', False),
            metric=params.get('metric', 'sharpe_ratio'),
            filters=filters,
            progress_callback=update_progress
        )

        optimizer_state['results'] = results
        optimizer_state['running'] = False
        optimizer_state['progress'] = 100
        optimizer_state['status'] = 'Tamamlandı'

        return results

    except Exception as e:
        optimizer_state['running'] = False
        optimizer_state['status'] = f'Hata: {str(e)}'
        return {'error': str(e)}


def get_optimization_status() -> Dict:
    """Get current optimization status"""
    return {
        'running': optimizer_state['running'],
        'progress': optimizer_state['progress'],
        'status': optimizer_state['status']
    }


def get_optimization_results() -> Dict:
    """Get optimization results"""
    return optimizer_state.get('results', None)
