#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股量化分析系统 - 优化版模拟数据演示脚本
"""
import os
import sys
import random
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.scoring.engine import ScoringEngine
from src.reporting.terminal import ReportGenerator
from src.visualization.charts import ChartRenderer


def generate_better_mock_data(code, name, start_price=100.0, periods=120):
    """生成更真实的模拟K线数据，包含涨跌幅等列"""
    np.random.seed(hash(code) % (2**31 - 1))

    # 生成日期序列
    dates = []
    current = datetime.now() - timedelta(days=periods * 2)
    while len(dates) < periods:
        if current.weekday() < 5:
            dates.append(current)
        current += timedelta(days=1)

    # 生成带趋势和波动的价格
    prices = []
    price = start_price
    vol = 0.02
    trend = 0.0005

    for _ in range(periods):
        change = np.random.normal(trend, vol)
        price *= (1 + change)
        prices.append(max(price, 1))

    data = []
    for i, d in enumerate(dates):
        close = prices[i]
        open_ = close * (1 + np.random.uniform(-0.01, 0.01))
        high = max(open_, close) * (1 + np.random.uniform(0, 0.025))
        low = min(open_, close) * (1 - np.random.uniform(0, 0.025))
        volume = int(50000000 * (1 + np.random.uniform(-0.7, 0.7)))

        # 计算涨跌幅
        if i > 0:
            prev_close = prices[i-1]
            change_pct = (close - prev_close) / prev_close * 100
        else:
            change_pct = 0.0

        data.append({
            'date': d,
            'open': open_,
            'high': high,
            'low': low,
            'close': close,
            'volume': volume,
            'amount': volume * close / 10000,
            'change_pct': change_pct,
        })

    df = pd.DataFrame(data)
    return df


def run_better_demo():
    print("\n" + "=" * 60)
    print("  🚀 A股量化分析系统 - 演示模式")
    print("=" * 60 + "\n")

    reporter = ReportGenerator()
    chart = ChartRenderer()

    print("  [步骤 1] 正在生成分析数据...")
    demo_stocks = [
        ('000001', '平安银行', 12.50),
        ('600519', '贵州茅台', 1780.0),
        ('300750', '宁德时代', 190.0),
        ('002415', '海康威视', 36.0),
        ('601318', '中国平安', 48.0),
    ]

    print("  [步骤 2] 正在执行技术面分析...\n")
    scores = []
    df_list = []

    for code, name, start in demo_stocks:
        print(f"  正在分析: {code} {name}")

        df = generate_better_mock_data(code, name, start, periods=120)

        engine = ScoringEngine(df, code, name)
        score = engine.evaluate()

        scores.append(score)
        df_list.append((df, code, name))

        print(f"    ✅ 综合评分: {score.composite_score:2d} | 建议: {score.recommendation}\n")

    scores.sort(key=lambda x: x.composite_score, reverse=True)

    print("=" * 60)
    print("  📊 综合评分排名表")
    print("=" * 60 + "\n")

    reporter.print_stock_score_table(scores)

    print("=" * 60)
    print("  🎯 前三名深度分析")
    print("=" * 60 + "\n")

    for i, score in enumerate(scores[:3]):
        print(f"\n--- 第 {i+1} 名: {score.code} {score.name} ---")
        for df, c, n in df_list:
            if c == score.code:
                reporter.print_stock_detail(score, df)
                try:
                    filepath = chart.plot_stock_chart(df, score.code, score.name)
                    if filepath:
                        print(f"  ✅ K线图已保存: {filepath}\n")
                except Exception as e:
                    print(f"  ❌ 图表生成失败: {e}\n")
                break

    print("=" * 60)
    print("  📈 分析完成总结")
    print("=" * 60)
    reporter.print_summary(scores)

    print("\n  💡 如何使用真实数据:")
    print("  - 运行 'python main.py' 进入交互式界面")
    print("  - 选择 [1] 或 [2] 查看当天热门板块")
    print("  - 选择 [3] 分析板块内个股")
    print("  - 选择 [4] 或 [5] 分析个股或自选股\n")


if __name__ == '__main__':
    run_better_demo()
