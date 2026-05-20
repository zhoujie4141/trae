import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd
from pathlib import Path


plt.rcParams['font.sans-serif'] = ['WenQuanYi Micro Hei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False


class ChartRenderer:
    def __init__(self, output_dir: str = './charts'):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def plot_stock_chart(
        self,
        df: pd.DataFrame,
        code: str,
        name: str,
        filename: str | None = None
    ) -> str:
        if df.empty or len(df) < 5:
            return ''

        df = df.copy()
        df['date_num'] = range(len(df))

        fig, axes = plt.subplots(
            3, 1,
            figsize=(14, 10),
            gridspec_kw={'height_ratios': [3, 1, 1]},
            sharex=True
        )
        fig.suptitle(f'{code} {name}', fontsize=14, fontweight='bold')

        ax_main = axes[0]
        ax_vol = axes[1]
        ax_macd = axes[2]

        closes = df['close'].values
        highs = df['high'].values
        lows = df['low'].values
        opens = df['open'].values
        volumes = df['volume'].values

        dates = df['date'].values

        up = closes >= opens
        down = closes < opens

        width = 0.6
        for i in range(len(df)):
            color = '#EF5350' if closes[i] >= opens[i] else '#26A69A'
            ax_main.add_patch(mpatches.Rectangle(
                (i - width / 2, lows[i]),
                width,
                highs[i] - lows[i],
                color=color, linewidth=0.5
            ))
            body_bottom = min(opens[i], closes[i])
            body_height = abs(closes[i] - opens[i])
            ax_main.add_patch(mpatches.Rectangle(
                (i - width / 2, body_bottom),
                width,
                max(body_height, 0.001),
                color=color, linewidth=0.5
            ))

        if 'ma5' in df.columns and pd.notna(df['ma5'].iloc[0]):
            ax_main.plot(df['date_num'], df['ma5'].values, color='#FF9800', linewidth=1.2, label='MA5')
        if 'ma10' in df.columns and pd.notna(df['ma10'].iloc[0]):
            ax_main.plot(df['date_num'], df['ma10'].values, color='#2196F3', linewidth=1.2, label='MA10')
        if 'ma20' in df.columns and pd.notna(df['ma20'].iloc[0]):
            ax_main.plot(df['date_num'], df['ma20'].values, color='#9C27B0', linewidth=1.2, label='MA20')
        if 'ma60' in df.columns and pd.notna(df['ma60'].iloc[0]):
            ax_main.plot(df['date_num'], df['ma60'].values, color='#607D8B', linewidth=1.2, label='MA60')

        if 'boll_upper' in df.columns and pd.notna(df['boll_upper'].iloc[0]):
            ax_main.plot(df['date_num'], df['boll_upper'].values, color='#BDBDBD', linewidth=0.8, linestyle='--')
            ax_main.plot(df['date_num'], df['boll_lower'].values, color='#BDBDBD', linewidth=0.8, linestyle='--')
            ax_main.fill_between(
                df['date_num'],
                df['boll_upper'].values,
                df['boll_lower'].values,
                alpha=0.05, color='#BDBDBD'
            )

        ax_main.set_ylabel('Price', fontsize=10)
        ax_main.legend(loc='upper left', fontsize=8)
        ax_main.grid(True, alpha=0.3)
        ax_main.set_xlim(-0.5, len(df) - 0.5)

        bar_colors = ['#EF5350' if closes[i] >= opens[i] else '#26A69A' for i in range(len(df))]
        ax_vol.bar(df['date_num'], volumes / 1e8, color=bar_colors, alpha=0.7, width=0.8)
        if 'vol_ma5' in df.columns and pd.notna(df['vol_ma5'].iloc[0]):
            ax_vol.plot(df['date_num'], df['vol_ma5'].values / 1e8, color='#FF9800', linewidth=1)
        ax_vol.set_ylabel('Volume (亿)', fontsize=10)
        ax_vol.grid(True, alpha=0.3)

        if 'macd_bar' in df.columns:
            macd_bars = df['macd_bar'].values
            colors = ['#EF5350' if b >= 0 else '#26A69A' for b in macd_bars]
            ax_macd.bar(df['date_num'], macd_bars, color=colors, alpha=0.7, width=0.8)

        if 'macd_dif' in df.columns and pd.notna(df['macd_dif'].iloc[0]):
            ax_macd.plot(df['date_num'], df['macd_dif'].values, color='#2196F3', linewidth=1.1, label='DIF')
        if 'macd_dea' in df.columns and pd.notna(df['macd_dea'].iloc[0]):
            ax_macd.plot(df['date_num'], df['macd_dea'].values, color='#FF9800', linewidth=1.1, label='DEA')

        ax_macd.set_ylabel('MACD', fontsize=10)
        ax_macd.legend(loc='upper left', fontsize=8)
        ax_macd.grid(True, alpha=0.3)
        ax_macd.axhline(y=0, color='gray', linewidth=0.5)

        tick_spacing = max(1, len(df) // 12)
        tick_positions = list(range(0, len(df), tick_spacing))
        tick_labels = [pd.to_datetime(str(d)).strftime('%m-%d') for d in dates[::tick_spacing]]
        ax_macd.set_xticks(tick_positions)
        ax_macd.set_xticklabels(tick_labels, fontsize=8, rotation=45)

        plt.tight_layout()

        if filename is None:
            filename = f'{code}_{name}.png'
        filepath = self.output_dir / filename
        plt.savefig(filepath, dpi=120, bbox_inches='tight', facecolor='white')
        plt.close()
        return str(filepath)

    def plot_comparison(self, df_list: list[tuple[pd.DataFrame, str, str]]) -> str:
        n = len(df_list)
        fig, axes = plt.subplots(n, 1, figsize=(12, 4 * n), sharex=False)
        if n == 1:
            axes = [axes]

        for idx, (df, code, name) in enumerate(df_list):
            if df.empty:
                continue
            ax = axes[idx]
            closes = df['close'].values
            ax.plot(range(len(closes)), closes, linewidth=1.5, label='close')
            if 'ma5' in df.columns:
                ax.plot(range(len(df)), df['ma5'].values, linewidth=1, label='MA5')
            if 'ma20' in df.columns:
                ax.plot(range(len(df)), df['ma20'].values, linewidth=1, label='MA20')
            ax.set_title(f'{code} {name}', fontsize=11)
            ax.legend(fontsize=8)
            ax.grid(True, alpha=0.3)

        plt.tight_layout()
        filepath = self.output_dir / 'comparison.png'
        plt.savefig(filepath, dpi=120, bbox_inches='tight', facecolor='white')
        plt.close()
        return str(filepath)
