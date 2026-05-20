#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试真实数据获取的脚本
"""
import os
import sys
import warnings
warnings.filterwarnings("ignore")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 70)
print("  A股量化分析系统 - 真实数据测试")
print("=" * 70)

from src.data.market_data import MarketDataSource

ds = MarketDataSource()

print("\n[1] 测试获取热门板块数据...")
sectors = ds.get_hot_sectors(top_n=5)
if not sectors.empty:
    print(f"  ✅ 成功获取 {len(sectors)} 个板块！")
    print(sectors[['板块名称', '涨跌幅']].to_string(index=False))
else:
    print("  ⚠️ 使用模拟板块数据")

print("\n[2] 测试获取个股日线数据（平安银行000001）...")
df = ds.get_stock_daily("000001", days=60)
if not df.empty:
    print(f"  ✅ 成功获取 {len(df)} 条日线数据！")
    print(f"  日期范围: {df['date'].iloc[0].strftime('%Y-%m-%d')} ~ {df['date'].iloc[-1].strftime('%Y-%m-%d')}")
    print(f"  最新价格: {df['close'].iloc[-1]:.2f}")
    print(f"  成交量: {df['volume'].iloc[-1]:,.0f}")
else:
    print("  ⚠️ 使用模拟数据")

print("\n[3] 测试分析流程...")
from src.scoring.engine import ScoringEngine
from src.reporting.terminal import ReportGenerator

engine = ScoringEngine(df, "000001", "平安银行")
score = engine.evaluate()
print(f"  ✅ 分析完成！")
print(f"  综合评分: {score.composite_score}")
print(f"  建议: {score.recommendation}")

print("\n[4] 测试报告生成...")
reporter = ReportGenerator()
print("\n" + "=" * 70)
reporter.print_stock_detail(score, df)

print("\n" + "=" * 70)
print("  测试完成！")
print("=" * 70)
