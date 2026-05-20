import pandas as pd
from dataclasses import dataclass, field
from typing import Optional
from ..analysis.indicators import TechnicalEngine, PatternDetector


@dataclass
class StockScore:
    code: str
    name: str
    close: float
    change_pct: float
    trend_score: int = 0
    momentum_score: int = 0
    volume_score: int = 0
    pattern_score: int = 0
    composite_score: int = 0
    buy_signals: list[str] = field(default_factory=list)
    sell_signals: list[str] = field(default_factory=list)
    patterns: list[str] = field(default_factory=list)
    risk_flags: list[str] = field(default_factory=list)
    recommendation: str = '观望'
    reason: str = ''

    @property
    def total_score(self) -> int:
        return self.composite_score


class ScoringEngine:
    def __init__(self, df: pd.DataFrame, code: str, name: str):
        self.code = code
        self.name = name
        self._engine = TechnicalEngine(df)
        self.df = self._engine.df
        self._engine.get_latest_signals()
        self._patterns = PatternDetector.detect(self.df)
        self._score: Optional[StockScore] = None

    def evaluate(self) -> StockScore:
        latest = self.df.iloc[-1]
        change_pct = float(latest.get('change_pct', 0)) if len(self.df) > 1 else 0.0
        close = float(latest['close'])

        signals = self._engine.signals
        cs = self._engine.composite_score

        trend_score = self._calc_trend_score(signals, cs)
        momentum_score = self._calc_momentum_score(signals, cs)
        volume_score = self._calc_volume_score(signals, cs)
        pattern_score = self._calc_pattern_score(self._patterns)

        composite = int(
            trend_score * 0.30 +
            momentum_score * 0.35 +
            volume_score * 0.20 +
            pattern_score * 0.15
        )

        buy_signals, sell_signals, risk_flags = self._collect_signals(signals, self._patterns)

        recommendation, reason = self._make_recommendation(
            composite, trend_score, momentum_score, volume_score,
            risk_flags, change_pct, close
        )

        self._score = StockScore(
            code=self.code,
            name=self.name,
            close=close,
            change_pct=change_pct,
            trend_score=trend_score,
            momentum_score=momentum_score,
            volume_score=volume_score,
            pattern_score=pattern_score,
            composite_score=composite,
            buy_signals=buy_signals,
            sell_signals=sell_signals,
            patterns=self._patterns,
            risk_flags=risk_flags,
            recommendation=recommendation,
            reason=reason,
        )
        return self._score

    def _calc_trend_score(self, signals: dict, cs: dict) -> int:
        score = 0
        if signals.get('均线多头') == 1:
            score += 2
        elif signals.get('均线空头') == -1:
            score -= 2
        else:
            score -= 1

        if signals.get('均线多头') == 1:
            ma5 = self.df['ma5'].iloc[-1]
            ma20 = self.df['ma20'].iloc[-1]
            if pd.notna(ma5) and pd.notna(ma20):
                gap = (ma5 - ma20) / ma20 * 100
                if gap > 3:
                    score += 2
                elif gap > 1:
                    score += 1

        if cs.get('trend_strength', 0) == 1:
            score += 1

        adx = self.df['adx'].iloc[-1] if pd.notna(self.df['adx'].iloc[-1]) else 0
        if adx > 25:
            score += 1

        return max(-3, min(5, score))

    def _calc_momentum_score(self, signals: dict, cs: dict) -> int:
        score = 0

        if signals.get('MACD金叉') == 1:
            score += 3
        elif signals.get('MACD红柱') == 1:
            score += 1
        elif signals.get('MACD死叉') == -1:
            score -= 3
        elif signals.get('MACD绿柱') == -1:
            score -= 1

        if signals.get('KDJ金叉') == 1:
            j = self.df['kdj_j'].iloc[-1]
            if j < 80:
                score += 2
            else:
                score += 1
        elif signals.get('KDJ死叉') == -1:
            score -= 2
        elif signals.get('KDJ超卖') == 1:
            score += 1
        elif signals.get('KDJ超买') == -1:
            score -= 1

        rsi6 = self.df['rsi6'].iloc[-1] if pd.notna(self.df['rsi6'].iloc[-1]) else 50
        if 40 <= rsi6 <= 60:
            score += 0
        elif rsi6 < 40:
            score += 1
        elif rsi6 > 70:
            score -= 1

        return max(-5, min(5, score))

    def _calc_volume_score(self, signals: dict, cs: dict) -> int:
        score = 0

        if signals.get('放量') == 1:
            score += 2
        elif signals.get('巨量异动') == 1:
            score += 3
        elif signals.get('缩量') == -1:
            score -= 1

        vol_ratio = self.df['vol_ratio'].iloc[-1] if pd.notna(self.df['vol_ratio'].iloc[-1]) else 1.0
        if vol_ratio > 2.5:
            score += 1
        elif vol_ratio > 1.8:
            score += 1

        vol_change = self.df['vol_change_pct'].iloc[-1] if pd.notna(self.df['vol_change_pct'].iloc[-1]) else 0
        if vol_change > 50 and vol_ratio > 1.5:
            score += 1

        return max(-2, min(4, score))

    def _calc_pattern_score(self, patterns: list[str]) -> int:
        score = 0
        positive = ['三线多头排列', '5日新高', '放量上行', 'MACD水上金叉', '巨量突破', 'MACD红柱放大']
        negative = ['近期涨幅过大', 'RSI超买', 'MACD绿柱放大', 'MACD水下死叉']

        for p in patterns:
            if any(pos in p for pos in positive):
                score += 1
            if any(neg in p for neg in negative):
                score -= 1

        return max(-4, min(5, score))

    def _collect_signals(self, signals: dict, patterns: list[str]) -> tuple[list, list, list]:
        buy = []
        sell = []
        risks = []

        buy_map = {
            'MACD金叉': 'MACD金叉（买入信号）',
            'KDJ金叉': 'KDJ金叉（买入信号）',
            'RSI超卖': 'RSI超卖（反弹可能）',
            '巨量异动': '量能巨幅放大（关注方向）',
            '放量': '成交量放大',
            'KDJ超卖': 'KDJ超卖区间',
            '均线多头': '均线多头排列',
        }
        sell_map = {
            'MACD死叉': 'MACD死叉（卖出信号）',
            'KDJ死叉': 'KDJ死叉（卖出信号）',
            'RSI超买': 'RSI超买（警惕回调）',
            'KDJ超买': 'KDJ超买区间',
            '均线空头': '均线空头排列',
        }
        risk_map = {
            '近期涨幅过大': '⚠️ 短期涨幅过大，注意回调风险',
            '近期跌幅较大': '🔔 近期跌幅较大，关注超跌反弹',
        }

        for key, label in buy_map.items():
            if signals.get(key) == 1:
                buy.append(label)

        for key, label in sell_map.items():
            if signals.get(key) == -1:
                sell.append(label)

        for key, label in risk_map.items():
            if key in ' '.join(patterns):
                risks.append(label)

        return buy, sell, risks

    def _make_recommendation(
        self,
        composite: int,
        trend: int,
        momentum: int,
        volume: int,
        risks: list,
        change_pct: float,
        close: float
    ) -> tuple[str, str]:
        if change_pct > 9.5:
            return '⚠️ 涨停', '当日已涨停，明日关注开盘及板块持续性'

        if change_pct < -9.5:
            return '🔔 跌停', '当日已跌停，注意止损'

        if len(risks) > 1:
            return '⚠️ 高风险', f'存在{len(risks)}项风险提示，建议谨慎'

        if composite >= 7:
            if momentum >= 2 and volume >= 1:
                return '💹 强烈买入', f'综合评分{composite}，趋势+动量+量能共振，看多'
            elif trend >= 2:
                return '✅ 买入', f'综合评分{composite}，趋势向好，可考虑买入'
            else:
                return '✅ 关注', f'综合评分{composite}，信号偏多，谨慎关注'

        elif composite >= 4:
            return '👀 谨慎关注', f'综合评分{composite}，信号混合，可小仓试探'

        elif composite >= 1:
            return '⏸️ 观望', f'综合评分{composite}，方向不明确，建议等待'

        else:
            return '❌ 回避', f'综合评分{composite}，空头信号占优，观望为主'
