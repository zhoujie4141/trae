#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股量化分析系统演示脚本
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.data.market_data import MarketDataSource
from src.scoring.engine import ScoringEngine
from src.reporting.terminal import ReportGenerator
from src.visualization.charts import ChartRenderer


def run_demo():
    print("\n" + "=" * 60)
    print("  🚀 A股量化分析系统 - 演示模式")
    print("=" * 60 + "\n")

    reporter = ReportGenerator()
    chart = ChartRenderer()

    # 演示1：热门板块
    print("  [步骤 1] 正在获取热门板块数据...")
    data_source = MarketDataSource()

    # 演示2：几只典型股票的分析
    demo_stocks = [
        ('000001', '平安银行'),
        ('600519', '贵州茅台'),
        ('002415', '海康威视'),
        ('300750', '宁德时代'),
    ]

    print("  [步骤 2] 正在分析演示股票...\n")
    scores = []
    df_list = []

    for code, name in demo_stocks:
        try:
            print(f"  正在处理: {code} {name}")
            df = data_source.get_stock_daily(code)
            if df.empty:
                print(f"    ⚠️ {code} 获取数据失败，跳过\n")
                continue

            engine = ScoringEngine(df, code, name)
            score = engine.evaluate()
            scores.append(score)
            df_list.append((df, code, name))
            print(f"    ✅ 综合评分: {score.composite_score:2d} | 建议: {score.recommendation}\n")
        except Exception as e:
            print(f"    ❌ {code} {name} 分析失败: {e}\n")

    if not scores:
        print("  ⚠️ 没有成功分析任何股票")
        return

    scores.sort(key=lambda x: x.composite_score, reverse=True)

    print("\n" + "=" * 60)
    print("  📊 演示结果报告")
    print("=" * 60 + "\n")

    reporter.print_stock_score_table(scores)

    print("\n" + "=" * 60)
    print("  🎯 前三名深度分析")
    print("=" * 60 + "\n")

    for i, score in enumerate(scores[:3]):
        print(f"  --- 第 {i+1} 名: {score.code} {score.name} ---")
        for df, c, n in df_list:
            if c == score.code:
                reporter.print_stock_detail(score, df)
                try:
                    filepath = chart.plot_stock_chart(df, score.code, score.name)
                    if filepath:
                        print(f"  ✅ K线图已保存: {filepath}\n")
                except Exception as e:
                    print(f"  ❌ 图表生成失败: {e}\n")

    print("\n" + "=" * 60)
    print("  📈 分析完成总结")
    print("=" * 60)
    reporter.print_summary(scores)

    print("\n  💡 提示:")
    print("  - 运行 'python main.py' 进入交互式界面")
    print("  - 图表保存在 ./charts/ 目录下")
    print("  - 评分仅供参考，请结合盘感和消息面综合判断\n")


if __name__ == '__main__':
    try:
        run_demo()
    except KeyboardInterrupt:
        print("\n\n  演示终止\n")
    except Exception as e:
        print(f"\n  ❌ 演示异常: {type(e).__name__}: {e}\n")
        import traceback
        traceback.print_exc()
