import numpy as np
import pandas as pd
from typing import TypedDict


class TrendIndicators:
    @staticmethod
    def sma(close: pd.Series, period: int) -> pd.Series:
        return close.rolling(window=period).mean()

    @staticmethod
    def ema(close: pd.Series, period: int) -> pd.Series:
        return close.ewm(span=period, adjust=False).mean()

    @staticmethod
    def macd(
        close: pd.Series,
        fast: int = 12,
        slow: int = 26,
        signal: int = 9
    ) -> tuple[pd.Series, pd.Series, pd.Series]:
        ema_fast = close.ewm(span=fast, adjust=False).mean()
        ema_slow = close.ewm(span=slow, adjust=False).mean()
        dif = ema_fast - ema_slow
        dea = dif.ewm(span=signal, adjust=False).mean()
        bar = (dif - dea) * 2
        return dif, dea, bar

    @staticmethod
    def kdj(
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        n: int = 9,
        m1: int = 3,
        m2: int = 3
    ) -> tuple[pd.Series, pd.Series, pd.Series]:
        low_n = low.rolling(window=n, min_periods=1).min()
        high_n = high.rolling(window=n, min_periods=1).max()
        rsv = (close - low_n) / (high_n - low_n) * 100
        rsv = rsv.fillna(50)

        K = pd.Series(index=rsv.index, dtype=float)
        D = pd.Series(index=rsv.index, dtype=float)
        K.iloc[0] = 50
        D.iloc[0] = 50

        for i in range(1, len(rsv)):
            K.iloc[i] = (2 / (m1 + 1)) * rsv.iloc[i] + (m1 - 1) / (m1 + 1) * K.iloc[i - 1]
            D.iloc[i] = (2 / (m2 + 1)) * K.iloc[i] + (m2 - 1) / (m2 + 1) * D.iloc[i - 1]

        J = 3 * K - 2 * D
        return K, D, J

    @staticmethod
    def rsi(close: pd.Series, period: int = 14) -> pd.Series:
        delta = close.diff()
        gain = delta.clip(lower=0)
        loss = -delta.clip(upper=0)
        avg_gain = gain.ewm(alpha=1 / period, adjust=False).mean()
        avg_loss = loss.ewm(alpha=1 / period, adjust=False).mean()
        rs = avg_gain / avg_loss.replace(0, np.nan)
        rsi = 100 - 100 / (1 + rs)
        return rsi.fillna(50)

    @staticmethod
    def boll(
        close: pd.Series,
        period: int = 20,
        std_dev: float = 2.0
    ) -> tuple[pd.Series, pd.Series, pd.Series]:
        mid = close.rolling(window=period).mean()
        std = close.rolling(window=period).std()
        upper = mid + std_dev * std
        lower = mid - std_dev * std
        return upper, mid, lower

    @staticmethod
    def atr(
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        period: int = 14
    ) -> pd.Series:
        tr1 = high - low
        tr2 = (high - close.shift()).abs()
        tr3 = (low - close.shift()).abs()
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        return tr.rolling(window=period).mean()

    @staticmethod
    def adx(
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        period: int = 14
    ) -> pd.Series:
        plus_dm = high.diff()
        minus_dm = -low.diff()
        plus_dm = plus_dm.where((plus_dm > minus_dm) & (plus_dm > 0), 0.0)
        minus_dm = minus_dm.where((minus_dm > plus_dm) & (minus_dm > 0), 0.0)

        tr1 = high - low
        tr2 = (high - close.shift()).abs()
        tr3 = (low - close.shift()).abs()
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

        atr = tr.rolling(window=period).mean()
        plus_di = 100 * (plus_dm.rolling(window=period).mean() / atr)
        minus_di = 100 * (minus_dm.rolling(window=period).mean() / atr)

        dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di)
        adx = dx.rolling(window=period).mean()
        return adx.fillna(0)


class VolumeIndicators:
    @staticmethod
    def volume_ma(volume: pd.Series, period: int = 5) -> pd.Series:
        return volume.rolling(window=period).mean()

    @staticmethod
    def volume_ratio(volume: pd.Series, period: int = 20) -> pd.Series:
        vol_ma = volume.rolling(window=period).mean()
        vr = volume / vol_ma
        return vr.fillna(1.0)

    @staticmethod
    def money_flow(
        close: pd.Series,
        high: pd.Series,
        low: pd.Series,
        volume: pd.Series,
        period: int = 20
    ) -> pd.Series:
        typical_price = (high + low + close) / 3
        money_flow = typical_price * volume
        return money_flow.rolling(window=period).sum()

    @staticmethod
    def vwap(
        close: pd.Series,
        volume: pd.Series,
        period: int = 20
    ) -> pd.Series:
        typical_price = close
        return (typical_price * volume).rolling(window=period).sum() / volume.rolling(window=period).sum()


class TechnicalEngine:
    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()
        self.trend = TrendIndicators()
        self.volume = VolumeIndicators()
        self._compute_all()

    def _compute_all(self):
        close = self.df['close']
        high = self.df['high']
        low = self.df['low']
        volume = self.df['volume']

        self.df['ma5'] = self.trend.sma(close, 5)
        self.df['ma10'] = self.trend.sma(close, 10)
        self.df['ma20'] = self.trend.sma(close, 20)
        self.df['ma60'] = self.trend.sma(close, 60)

        self.df['ema12'] = self.trend.ema(close, 12)
        self.df['ema26'] = self.trend.ema(close, 26)

        dif, dea, bar = self.trend.macd(close)
        self.df['macd_dif'] = dif
        self.df['macd_dea'] = dea
        self.df['macd_bar'] = bar

        K, D, J = self.trend.kdj(high, low, close)
        self.df['kdj_k'] = K
        self.df['kdj_d'] = D
        self.df['kdj_j'] = J

        self.df['rsi6'] = self.trend.rsi(close, 6)
        self.df['rsi14'] = self.trend.rsi(close, 14)

        upper, mid, lower = self.trend.boll(close)
        self.df['boll_upper'] = upper
        self.df['boll_mid'] = mid
        self.df['boll_lower'] = lower

        self.df['atr'] = self.trend.atr(high, low, close)
        self.df['adx'] = self.trend.adx(high, low, close)

        self.df['vol_ma5'] = self.volume.volume_ma(volume, 5)
        self.df['vol_ma20'] = self.volume.volume_ma(volume, 20)
        self.df['vol_ratio'] = self.volume.volume_ratio(volume, 20)

        self.df['price_change_pct'] = close.pct_change() * 100
        self.df['vol_change_pct'] = volume.pct_change() * 100

    def get_latest_signals(self) -> dict:
        if len(self.df) < 5:
            return {}

        latest = self.df.iloc[-1]
        prev1 = self.df.iloc[-2]
        prev2 = self.df.iloc[-3]

        signals = {}

        close = latest['close']
        ma5 = latest['ma5']
        ma10 = latest['ma10']
        ma20 = latest['ma20']

        if pd.notna(ma20):
            if ma5 > ma10 > ma20:
                signals['均线多头'] = 1
            elif ma5 < ma10 < ma20:
                signals['均线空头'] = -1
            else:
                signals['均线纠缠'] = 0
        else:
            signals['均线多头'] = 0

        macd_bar = latest['macd_bar']
        prev_macd_bar = prev1['macd_bar']
        if pd.notna(macd_bar):
            if macd_bar > 0 and prev_macd_bar <= 0:
                signals['MACD金叉'] = 1
            elif macd_bar < 0 and prev_macd_bar >= 0:
                signals['MACD死叉'] = -1
            elif macd_bar > 0:
                signals['MACD红柱'] = 1
            else:
                signals['MACD绿柱'] = -1
        else:
            signals['MACD红柱'] = 0

        k = latest['kdj_k']
        d = latest['kdj_d']
        if pd.notna(k) and pd.notna(d):
            prev_k = prev1['kdj_k']
            prev_d = prev1['kdj_d']
            if prev_k <= prev_d and k > d:
                signals['KDJ金叉'] = 1
            elif prev_k >= prev_d and k < d:
                signals['KDJ死叉'] = -1
            elif k > 80:
                signals['KDJ超买'] = -1
            elif k < 20:
                signals['KDJ超卖'] = 1
            else:
                signals['KDJ中性'] = 0
        else:
            signals['KDJ中性'] = 0

        rsi6 = latest['rsi6']
        rsi14 = latest['rsi14']
        if pd.notna(rsi6):
            if rsi6 > 80:
                signals['RSI超买'] = -1
            elif rsi6 < 20:
                signals['RSI超卖'] = 1
            else:
                signals['RSI中性'] = 0
        else:
            signals['RSI中性'] = 0

        vol_ratio = latest['vol_ratio']
        if pd.notna(vol_ratio):
            if vol_ratio > 2.0:
                signals['巨量异动'] = 1
            elif vol_ratio > 1.5:
                signals['放量'] = 1
            elif vol_ratio < 0.5:
                signals['缩量'] = -1
            else:
                signals['量能正常'] = 0
        else:
            signals['量能正常'] = 0

        if close > latest['boll_upper']:
            signals['BOLL突破上轨'] = 1
        elif close < latest['boll_lower']:
            signals['BOLL突破下轨'] = -1
        else:
            signals['BOLL正常'] = 0

        trend_strength = signals.get('均线多头', 0) if isinstance(signals.get('均线多头'), (int, float)) else 0
        macd_signal = signals.get('MACD红柱', 0) if isinstance(signals.get('MACD红柱'), (int, float)) else 0
        kdj_signal = 1 if signals.get('KDJ金叉') == 1 else (-1 if signals.get('KDJ死叉') == -1 else 0)
        vol_signal = signals.get('放量', 0) if isinstance(signals.get('放量'), (int, float)) else 0
        rsi_signal = 1 if signals.get('RSI超卖') == 1 else (-1 if signals.get('RSI超买') == -1 else 0)

        self._signals = signals
        self._composite_score = {
            'trend_strength': trend_strength,
            'macd_signal': macd_signal,
            'kdj_signal': kdj_signal,
            'vol_signal': vol_signal,
            'rsi_signal': rsi_signal,
        }
        return signals

    @property
    def signals(self) -> dict:
        return getattr(self, '_signals', {})

    @property
    def composite_score(self) -> dict:
        return getattr(self, '_composite_score', {})


class PatternDetector:
    @staticmethod
    def detect(df: pd.DataFrame) -> list[str]:
        if len(df) < 20:
            return []

        patterns = []
        close = df['close']
        high = df['high']
        low = df['low']
        vol = df['volume']

        c1 = close.iloc[-1] > df['ma5'].iloc[-1] if pd.notna(df['ma5'].iloc[-1]) else False
        c2 = df['ma5'].iloc[-1] > df['ma10'].iloc[-1] if pd.notna(df['ma10'].iloc[-1]) else False
        c3 = df['ma10'].iloc[-1] > df['ma20'].iloc[-1] if pd.notna(df['ma20'].iloc[-1]) else False

        if c1 and c2 and c3:
            patterns.append('🎯 三线多头排列（强势）')

        recent_5 = close.tail(5)
        if recent_5.max() == recent_5.iloc[-1]:
            patterns.append('🚀 5日新高')

        vol_now = vol.iloc[-1]
        vol_ma20 = vol.iloc[-20:].mean() if len(vol) >= 20 else vol.mean()
        if vol_ma20 > 0 and vol_now > vol_ma20 * 2:
            patterns.append('⚡ 巨量突破')
        elif vol_ma20 > 0 and vol_now > vol_ma20 * 1.5:
            patterns.append('📈 放量上行')

        rsi6 = df['rsi6'].iloc[-1] if pd.notna(df['rsi6'].iloc[-1]) else 50
        if rsi6 < 30:
            patterns.append('🔔 RSI超卖（反弹可能）')
        elif rsi6 > 70:
            patterns.append('⚠️ RSI超买（警惕回调）')

        macd_bar_now = df['macd_bar'].iloc[-1] if pd.notna(df['macd_bar'].iloc[-1]) else 0
        macd_bar_prev = df['macd_bar'].iloc[-2] if pd.notna(df['macd_bar'].iloc[-2]) else 0
        if macd_bar_now > 0 and macd_bar_now > macd_bar_prev:
            patterns.append('💹 MACD红柱放大')
        elif macd_bar_now < 0 and macd_bar_now < macd_bar_prev:
            patterns.append('📉 MACD绿柱放大')

        price_change = df['price_change_pct'].iloc[-5:].sum()
        if price_change > 15:
            patterns.append('⚠️ 近期涨幅过大(>15%)')
        elif price_change < -15:
            patterns.append('🔔 近期跌幅较大(<-15%)')

        diff = df['macd_dif'].iloc[-1] if pd.notna(df['macd_dif'].iloc[-1]) else 0
        dea = df['macd_dea'].iloc[-1] if pd.notna(df['macd_dea'].iloc[-1]) else 0
        diff_prev = df['macd_dif'].iloc[-2] if pd.notna(df['macd_dif'].iloc[-2]) else 0
        dea_prev = df['macd_dea'].iloc[-2] if pd.notna(df['macd_dea'].iloc[-2]) else 0
        if diff > dea and diff_prev <= dea_prev:
            patterns.append('✅ MACD水上金叉')
        elif diff < dea and diff_prev >= dea_prev:
            patterns.append('❌ MACD水下死叉')

        return patterns
