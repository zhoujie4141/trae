import pandas as pd
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich import box
from datetime import datetime
from ..scoring.engine import StockScore


class ReportGenerator:
    def __init__(self):
        self.console = Console()

    def print_header(self):
        self.console.print()
        self.console.rule(f"[bold cyan]A股量化分析报告  {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        self.console.print()

    def print_sector_report(self, sector_name: str, df):
        if df.empty:
            return

        table = Table(
            title=f"📊 {sector_name}",
            box=box.ROUNDED,
            show_header=True,
            header_style="bold cyan"
        )
        table.add_column("名称", style="white", no_wrap=True)
        table.add_column("代码", style="dim")
        table.add_column("最新价", justify="right")
        table.add_column("涨跌幅", justify="right")
        table.add_column("换手率", justify="right")

        for _, row in df.iterrows():
            code = str(row.get('代码', ''))
            name = str(row.get('名称', ''))
            price = str(row.get('最新价', '-'))
            pct = row.get('涨跌幅', 0)
            turnover = str(row.get('换手率', '-'))

            pct_str = f"{pct:.2f}%" if isinstance(pct, (int, float)) else pct
            pct_style = "[red]" if isinstance(pct, (int, float)) and pct > 0 else "[green]"
            if isinstance(pct, (int, float)) and pct > 0:
                pct_str = "+" + pct_str

            table.add_row(name, code, price, f"{pct_style}{pct_str}", turnover)

        self.console.print(table)
        self.console.print()

    def print_stock_score_table(self, scores: list[StockScore]):
        if not scores:
            self.console.print("[yellow]暂无评分数据[/yellow]")
            return

        table = Table(
            title="📈 个股综合评分表",
            box=box.ROUNDED,
            show_header=True,
            header_style="bold magenta"
        )
        table.add_column("代码", style="dim", no_wrap=True)
        table.add_column("名称", style="white", no_wrap=True)
        table.add_column("最新价", justify="right")
        table.add_column("涨跌幅", justify="right")
        table.add_column("趋势", justify="center")
        table.add_column("动量", justify="center")
        table.add_column("量能", justify="center")
        table.add_column("形态", justify="center")
        table.add_column("综合", justify="center")
        table.add_column("信号", style="bold")

        for s in scores:
            pct = s.change_pct
            pct_str = f"+{pct:.2f}%" if pct >= 0 else f"{pct:.2f}%"
            pct_style = "[red]" if pct >= 0 else "[green]"

            def score_color(score: int) -> str:
                if score >= 3:
                    return "[green]●{score}[/green]"
                elif score >= 1:
                    return "[yellow]●{score}[/yellow]"
                elif score >= -1:
                    return "[blue]●{score}[/blue]"
                else:
                    return "[red]●{score}[/red]"

            trend_color = score_color(s.trend_score).format(score=s.trend_score)
            momentum_color = score_color(s.momentum_score).format(score=s.momentum_score)
            volume_color = score_color(s.volume_score).format(score=s.volume_score)
            pattern_color = score_color(s.pattern_score).format(score=s.pattern_score)

            if s.composite_score >= 7:
                composite_style = "[bold green]"
            elif s.composite_score >= 4:
                composite_style = "[bold yellow]"
            elif s.composite_score >= 1:
                composite_style = "[bold blue]"
            else:
                composite_style = "[bold red]"

            rec_color = {
                '💹 强烈买入': '[bold green]',
                '✅ 买入': '[green]',
                '👀 谨慎关注': '[yellow]',
                '⏸️ 观望': '[blue]',
                '❌ 回避': '[red]',
                '⚠️ 高风险': '[bold red]',
                '⚠️ 涨停': '[bold red]',
                '🔔 跌停': '[cyan]',
            }.get(s.recommendation, '')

            table.add_row(
                s.code,
                s.name,
                f"{s.close:.2f}",
                f"{pct_style}{pct_str}",
                trend_color,
                momentum_color,
                volume_color,
                pattern_color,
                f"{composite_style}{s.composite_score}[/]",
                f"{rec_color}{s.recommendation}[/]",
            )

        self.console.print(table)
        self.console.print()

    def print_stock_detail(self, score: StockScore, df):
        if df.empty:
            return

        latest = df.iloc[-1]

        indicators_text = Text()
        indicators_text.append("【技术指标】\n", style="bold cyan")
        for col, label in [
            ('ma5', 'MA5'), ('ma10', 'MA10'), ('ma20', 'MA20'), ('ma60', 'MA60'),
        ]:
            val = latest.get(col)
            if pd.notna(val):
                indicators_text.append(f"  {label}: {val:.2f}\n")

        kdj_vals = {
            'kdj_k': 'K', 'kdj_d': 'D', 'kdj_j': 'J'
        }
        indicators_text.append("  KDJ: ", style="cyan")
        kdj_parts = []
        for col, lbl in kdj_vals.items():
            val = latest.get(col)
            if pd.notna(val):
                kdj_parts.append(f"{lbl}={val:.1f}")
        indicators_text.append(' '.join(kdj_parts) + "\n")

        rsi_vals = {'rsi6': 'RSI6', 'rsi14': 'RSI14'}
        indicators_text.append("  RSI: ", style="cyan")
        rsi_parts = []
        for col, lbl in rsi_vals.items():
            val = latest.get(col)
            if pd.notna(val):
                rsi_parts.append(f"{lbl}={val:.1f}")
        indicators_text.append(' '.join(rsi_parts) + "\n")

        macd_vals = {
            'macd_dif': 'DIF', 'macd_dea': 'DEA', 'macd_bar': 'BAR'
        }
        indicators_text.append("  MACD: ", style="cyan")
        macd_parts = []
        for col, lbl in macd_vals.items():
            val = latest.get(col)
            if pd.notna(val):
                macd_parts.append(f"{lbl}={val:.3f}")
        indicators_text.append(' '.join(macd_parts) + "\n")

        vol_ratio = latest.get('vol_ratio', 0)
        indicators_text.append(f"  量比: {vol_ratio:.2f}x\n")
        indicators_text.append(f"  ATR: {latest.get('atr', 0):.2f}\n")

        signals_text = Text()
        signals_text.append("【信号汇总】\n", style="bold cyan")
        if score.buy_signals:
            signals_text.append("  买入信号:\n", style="green")
            for s in score.buy_signals:
                signals_text.append(f"    ✅ {s}\n", style="green")
        if score.sell_signals:
            signals_text.append("  卖出信号:\n", style="red")
            for s in score.sell_signals:
                signals_text.append(f"    🔻 {s}\n", style="red")
        if score.risk_flags:
            signals_text.append("  风险提示:\n", style="yellow")
            for s in score.risk_flags:
                signals_text.append(f"    ⚠️ {s}\n", style="yellow")
        if score.patterns:
            signals_text.append("  形态识别:\n", style="cyan")
            for p in score.patterns:
                signals_text.append(f"    {p}\n", style="white")

        self.console.print(Panel(
            indicators_text,
            title=f"📊 {score.code} {score.name} 详情",
            border_style="cyan",
            box=box.ROUNDED
        ))
        self.console.print(Panel(
            signals_text,
            title=f"🎯 综合评分: {score.composite_score}  |  建议: {score.recommendation}",
            border_style="magenta",
            box=box.ROUNDED
        ))
        self.console.print(f"  💡 {score.reason}\n")

    def print_summary(self, scores: list[StockScore]):
        if not scores:
            return

        bullish = [s for s in scores if '买入' in s.recommendation or '强烈' in s.recommendation]
        neutral = [s for s in scores if '观望' in s.recommendation or '关注' in s.recommendation]
        bearish = [s for s in scores if '回避' in s.recommendation or '高风险' in s.recommendation]

        summary = Text()
        summary.append(f"  共分析 {len(scores)} 只股票\n", style="white")
        summary.append(f"  ✅ 看多: {len(bullish)} 只  ", style="green")
        summary.append(f"  ⏸️ 中性: {len(neutral)} 只  ", style="yellow")
        summary.append(f"  ❌ 看空: {len(bearish)} 只\n", style="red")

        if bullish:
            summary.append(f"  优先关注: ", style="bold")
            names = ' / '.join([f"{s.name}({s.composite_score}分)" for s in bullish[:3]])
            summary.append(names + "\n", style="green bold")

        self.console.print(Panel(
            summary,
            title="📋 今日复盘总结",
            border_style="bold green",
            box=box.ROUNDED
        ))
