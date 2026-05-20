import os
import sys
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.data.market_data import MarketDataSource
from src.scoring.engine import ScoringEngine
from src.reporting.terminal import ReportGenerator
from src.visualization.charts import ChartRenderer


class QuantTerminal:
    def __init__(self):
        self.data_source = MarketDataSource()
        self.reporter = ReportGenerator()
        self.chart = ChartRenderer()
        self._current_sector = None
        self._current_scores = []
        self._watchlist = []

    def run(self):
        while True:
            print("\n" + "=" * 50)
            print("  A股量化分析工具 v1.0")
            print("=" * 50)
            print("  [1] 今日热门板块")
            print("  [2] 热门概念板块")
            print("  [3] 板块内选股分析")
            print("  [4] 个股深度分析")
            print("  [5] 自选股分析")
            print("  [6] 关键词搜索股票")
            print("  [7] 多股对比")
            print("  [0] 退出")
            print()
            choice = input("  请选择功能 [0-7]: ").strip()

            if choice == '1':
                self._hot_sectors()
            elif choice == '2':
                self._chance_boards()
            elif choice == '3':
                self._sector_analysis()
            elif choice == '4':
                self._single_stock_analysis()
            elif choice == '5':
                self._watchlist_analysis()
            elif choice == '6':
                self._search_stocks()
            elif choice == '7':
                self._compare_stocks()
            elif choice == '0':
                print("\n  再见！祝您投资顺利 👍\n")
                break
            else:
                print("  无效选择，请重新输入。")

    def _hot_sectors(self):
        self.reporter.print_header()
        df = self.data_source.get_hot_sectors(top_n=10)
        if not df.empty:
            self.reporter.print_sector_report('今日热门行业板块', df)
        input("  按回车继续...")

    def _chance_boards(self):
        self.reporter.print_header()
        df = self.data_source.get_chance_boards(top_n=10)
        if not df.empty:
            self.reporter.print_sector_report('今日热门概念板块', df)
        input("  按回车继续...")

    def _sector_analysis(self):
        print()
        self._current_sector = input("  请输入板块名称（如：银行、半导体、人工智能）: ").strip()
        if not self._current_sector:
            return

        print(f"\n  正在分析板块: {self._current_sector}")
        df_stocks = self.data_source.get_leading_stocks_in_sector(self._current_sector, top_n=8)
        if df_stocks.empty:
            print(f"  ⚠️ 未找到板块 [{self._current_sector}] 相关数据")
            input("  按回车继续...")
            return

        self.reporter.print_header()
        self.reporter.print_sector_report(f'{self._current_sector} 板块个股', df_stocks)

        scores = []
        codes = df_stocks.get('代码', pd.Series()).tolist()
        names = df_stocks.get('名称', pd.Series()).tolist()

        for code, name in zip(codes, names):
            try:
                df_daily = self.data_source.get_stock_daily(str(code).zfill(6))
                if df_daily.empty:
                    continue
                engine = ScoringEngine(df_daily, str(code).zfill(6), str(name))
                score = engine.evaluate()
                scores.append(score)
                print(f"    ✅ {code} {name} -> 综合评分 {score.composite_score} | {score.recommendation}")
            except Exception as e:
                print(f"    ❌ {code} {name} 分析失败: {e}")

        if scores:
            scores.sort(key=lambda x: x.composite_score, reverse=True)
            self._current_scores = scores
            self.reporter.print_sector_report(f'{self._current_sector} 评分排名', scores)
            self.reporter.print_summary(scores)

            chart_choice = input("\n  是否生成K线图？(y/n): ").strip().lower()
            if chart_choice == 'y':
                self._generate_charts(scores[:3])

        input("  按回车继续...")

    def _single_stock_analysis(self):
        code = input("  请输入股票代码（6位，如 000001）: ").strip().zfill(6)
        name = input("  请输入股票名称（可选）: ").strip() or code

        print(f"\n  正在获取 {code} {name} 数据...")
        df = self.data_source.get_stock_daily(code)
        if df.empty:
            print("  ⚠️ 获取数据失败，请检查代码是否正确")
            input("  按回车继续...")
            return

        engine = ScoringEngine(df, code, name)
        score = engine.evaluate()

        self.reporter.print_header()
        self.reporter.print_stock_detail(score, df)

        chart_choice = input("\n  是否生成K线图？(y/n): ").strip().lower()
        if chart_choice == 'y':
            filepath = self.chart.plot_stock_chart(df, code, name)
            if filepath:
                print(f"  ✅ 图表已保存: {filepath}")

        add_watch = input("\n  是否加入自选股？(y/n): ").strip().lower()
        if add_watch == 'y':
            self._watchlist_add(code, name)
            print(f"  ✅ 已加入自选股")

        input("  按回车继续...")

    def _watchlist_analysis(self):
        if not self._watchlist:
            print("\n  自选股列表为空，请先通过 [个股深度分析] 添加股票。")
            input("  按回车继续...")
            return

        self.reporter.print_header()
        print(f"  自选股列表: {', '.join([f'{c}({n})' for c, n in self._watchlist])}\n")

        scores = []
        for code, name in self._watchlist:
            try:
                df = self.data_source.get_stock_daily(code)
                if df.empty:
                    continue
                engine = ScoringEngine(df, code, name)
                score = engine.evaluate()
                scores.append(score)
                print(f"    ✅ {code} {name} -> 综合评分 {score.composite_score} | {score.recommendation}")
            except Exception as e:
                print(f"    ❌ {code} {name} 分析失败: {e}")

        if scores:
            scores.sort(key=lambda x: x.composite_score, reverse=True)
            self._current_scores = scores
            self.reporter.print_stock_score_table(scores)
            self.reporter.print_summary(scores)

        input("  按回车继续...")

    def _search_stocks(self):
        keyword = input("  请输入搜索关键词（股票名称或代码）: ").strip()
        if not keyword:
            return

        results = self.data_source.search_stocks_by_keyword(keyword)
        if results.empty:
            print("  未找到匹配的股票")
            input("  按回车继续...")
            return

        print(f"\n  找到 {len(results)} 只匹配的股票:\n")
        for _, row in results.iterrows():
            print(f"    {row.get('code', '')} {row.get('name', '')}")

        add_code = input("\n  请输入要分析的股票代码: ").strip().zfill(6)
        if add_code:
            name = ''
            for _, row in results.iterrows():
                if str(row.get('code', '')).zfill(6) == add_code:
                    name = str(row.get('name', ''))
                    break
            if name:
                self._single_stock_analysis_with_code(add_code, name)
            else:
                self._single_stock_analysis_with_code(add_code, add_code)

        input("  按回车继续...")

    def _single_stock_analysis_with_code(self, code: str, name: str):
        print(f"\n  正在获取 {code} {name} 数据...")
        df = self.data_source.get_stock_daily(code)
        if df.empty:
            print("  ⚠️ 获取数据失败")
            return

        engine = ScoringEngine(df, code, name)
        score = engine.evaluate()
        self.reporter.print_header()
        self.reporter.print_stock_detail(score, df)

    def _compare_stocks(self):
        codes_input = input("  请输入股票代码，多个用逗号分隔（如 000001,600519,300750）: ").strip()
        if not codes_input:
            return

        codes = [c.strip().zfill(6) for c in codes_input.split(',')][:5]

        df_list = []
        for code in codes:
            try:
                df = self.data_source.get_stock_daily(code)
                if not df.empty:
                    name = code
                    try:
                        search = self.data_source.search_stocks_by_keyword(code)
                        if not search.empty:
                            name = str(search.iloc[0].get('name', code))
                    except Exception:
                        pass
                    df_list.append((df, code, name))
                    print(f"    ✅ {code} 数据加载完成")
            except Exception as e:
                print(f"    ❌ {code} 加载失败: {e}")

        if len(df_list) >= 2:
            filepath = self.chart.plot_comparison(df_list)
            print(f"\n  ✅ 对比图已保存: {filepath}")

        input("  按回车继续...")

    def _watchlist_add(self, code: str, name: str):
        code = code.zfill(6)
        if not any(c == code for c, _ in self._watchlist):
            self._watchlist.append((code, name))

    def _generate_charts(self, scores):
        for score in scores:
            try:
                df = self.data_source.get_stock_daily(score.code)
                if not df.empty:
                    filepath = self.chart.plot_stock_chart(df, score.code, score.name)
                    if filepath:
                        print(f"  ✅ 图表已保存: {filepath}")
            except Exception as e:
                print(f"  ❌ {score.code} {score.name} 图表生成失败: {e}")


if __name__ == '__main__':
    terminal = QuantTerminal()
    terminal.run()
