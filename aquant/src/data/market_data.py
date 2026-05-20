import os
import time
import pandas as pd
import akshare as ak
from datetime import datetime, timedelta

# 移除本地代理配置，避免连接问题
for key in list(os.environ.keys()):
    if 'proxy' in key.lower():
        del os.environ[key]


class MarketDataSource:
    def __init__(self, cache: dict | None = None):
        self._cache = cache or {}

    def _safe_get_data(self, func, *args, max_retries=3, **kwargs):
        """带重试的安全数据获取函数"""
        for i in range(max_retries):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                print(f"  [警告] 数据获取失败 (尝试 {i+1}/{max_retries}): {e}")
                if i < max_retries - 1:
                    time.sleep(1)
        return None

    def get_hot_sectors(self, top_n: int = 10) -> pd.DataFrame:
        print("  [数据] 正在获取热门板块数据...")
        # 尝试多个数据源
        for func_name in ['stock_board_industry_name_em', 'stock_board_industry_name_ths', 'stock_board_industry_name_sina']:
            try:
                if hasattr(ak, func_name):
                    df = self._safe_get_data(getattr(ak, func_name))
                    if df is not None and not df.empty:
                        if '涨跌幅' in df.columns:
                            df = df.sort_values('涨跌幅', ascending=False).head(top_n)
                            return df.reset_index(drop=True)
            except Exception as e:
                print(f"  [跳过] {func_name} 失败: {e}")
                continue
        return self._generate_mock_sector_data()

    def get_chance_boards(self, top_n: int = 10) -> pd.DataFrame:
        print("  [数据] 正在获取热门概念板块...")
        for func_name in ['stock_board_concept_name_em', 'stock_board_concept_name_ths']:
            try:
                if hasattr(ak, func_name):
                    df = self._safe_get_data(getattr(ak, func_name))
                    if df is not None and not df.empty:
                        if '涨跌幅' in df.columns:
                            df = df.sort_values('涨跌幅', ascending=False).head(top_n)
                            return df.reset_index(drop=True)
            except Exception as e:
                print(f"  [跳过] {func_name} 失败: {e}")
                continue
        return self._generate_mock_sector_data()

    def get_leading_stocks_in_sector(self, sector_name: str, top_n: int = 8) -> pd.DataFrame:
        print(f"  [数据] 正在获取 {sector_name} 板块中的领涨股...")
        for func_name in ['stock_board_industry_cons_em', 'stock_board_industry_cons_ths']:
            try:
                if hasattr(ak, func_name):
                    df = self._safe_get_data(getattr(ak, func_name), symbol=sector_name)
                    if df is not None and not df.empty:
                        if '涨跌幅' in df.columns:
                            df = df.sort_values('涨跌幅', ascending=False).head(top_n)
                        return df.reset_index(drop=True)
            except Exception as e:
                print(f"  [跳过] {func_name} 失败: {e}")
                continue
        return pd.DataFrame()

    def get_stock_daily(self, symbol: str, days: int = 120, adjust: str = 'qfq') -> pd.DataFrame:
        cache_key = f"{symbol}_{days}_{adjust}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        # 尝试多个数据源接口
        interfaces = [
            ('ak.stock_zh_a_hist', {'symbol': symbol, 'period': 'daily', 'adjust': adjust}),
            ('ak.stock_zh_a_hist_163', {'symbol': symbol, 'period': 'daily'}),
            ('ak.stock_zh_a_hist_sina', {'symbol': symbol, 'period': 'daily'}),
        ]

        df = None
        for name, params in interfaces:
            try:
                # 处理结束日期和开始日期
                start_date = (datetime.now() - timedelta(days=days*2)).strftime('%Y%m%d')
                end_date = datetime.now().strftime('%Y%m%d')
                if 'start_date' not in params:
                    params['start_date'] = start_date
                if 'end_date' not in params:
                    params['end_date'] = end_date

                # 动态调用
                parts = name.split('.')
                func = ak
                for p in parts[1:]:
                    func = getattr(func, p)
                result = self._safe_get_data(func, **params)
                if result is not None and not result.empty:
                    df = result
                    break
            except Exception as e:
                print(f"  [警告] {name} 获取 {symbol} 失败: {e}")
                continue

        # 如果失败，生成模拟数据
        if df is None or df.empty:
            print(f"  [提示] 无法获取真实数据，使用模拟数据")
            return self._generate_mock_daily_data(symbol, days)

        # 统一列名处理
        return self._normalize_daily_data(df, days, symbol)

    def _normalize_daily_data(self, df: pd.DataFrame, days: int, symbol: str) -> pd.DataFrame:
        """标准化日线数据列名"""
        col_map = {
            '日期': 'date', 'date': 'date', '时间': 'date',
            '开盘': 'open', '开盘价': 'open', 'open': 'open',
            '最高': 'high', '最高价': 'high', 'high': 'high',
            '最低': 'low', '最低价': 'low', 'low': 'low',
            '收盘': 'close', '收盘价': 'close', 'close': 'close',
            '成交量': 'volume', 'volume': 'volume',
            '成交额': 'amount', 'amount': 'amount',
            '涨跌幅': 'change_pct', 'change_pct': 'change_pct',
        }

        df = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})
        for col in ['date', 'open', 'high', 'low', 'close', 'volume']:
            if col not in df.columns:
                if col == 'date':
                    continue
                df[col] = 0

        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
            df = df.sort_values('date').reset_index(drop=True)

        df = df.tail(days).reset_index(drop=True)

        # 确保数值类型
        for col in ['open', 'high', 'low', 'close', 'volume']:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)

        # 计算涨跌幅
        if 'change_pct' not in df.columns or len(df) > 1:
            df['change_pct'] = df['close'].pct_change() * 100
            df['change_pct'] = df['change_pct'].fillna(0)

        return df

    def _generate_mock_sector_data(self):
        """生成模拟板块数据"""
        sectors = ['AI人工智能', '半导体', '新能源汽车', '光伏', '消费电子', '医药生物']
        data = []
        for i, name in enumerate(sectors):
            pct = round((3 - i * 0.5) + (i % 3) * 0.8, 2)
            data.append({
                '板块名称': name,
                '涨跌幅': pct,
                '换手率': round(2.5 + i * 0.3, 1),
                '上涨家数': 150 - i * 20,
                '下跌家数': 50 + i * 20,
            })
        return pd.DataFrame(data)

    def _generate_mock_daily_data(self, symbol: str, days: int):
        """为单个股票生成模拟日线数据"""
        import numpy as np
        np.random.seed(hash(symbol) % (2**31 -1))

        # 基准价格
        base_price = 20.0
        if symbol.startswith('6'):
            base_price = 40.0
        elif symbol.startswith('3'):
            base_price = 50.0
        elif symbol == '600519':
            base_price = 1800.0

        dates = []
        current = datetime.now() - timedelta(days=days * 2)
        while len(dates) < days:
            if current.weekday() < 5:
                dates.append(current)
            current += timedelta(days=1)

        prices = []
        price = base_price
        for _ in range(days):
            change = np.random.normal(0.001, 0.025)
            price *= (1 + change)
            prices.append(max(price, 1))

        data = []
        for i, d in enumerate(dates):
            close = prices[i]
            open_ = close * (1 + np.random.uniform(-0.012, 0.012))
            high = max(close, open_) * (1 + np.random.uniform(0, 0.02))
            low = min(close, open_) * (1 - np.random.uniform(0, 0.02))
            volume = int(30000000 * (1 + np.random.uniform(-0.6, 0.6)))

            change_pct = 0
            if i > 0:
                change_pct = (close - prices[i-1]) / prices[i-1] * 100

            data.append({
                'date': d,
                'open': open_,
                'high': high,
                'low': low,
                'close': close,
                'volume': volume,
                'change_pct': change_pct,
            })
        return pd.DataFrame(data)

    def search_stocks_by_keyword(self, keyword: str) -> pd.DataFrame:
        try:
            # 先尝试通过名称搜索
            df = ak.stock_info_a_code_name()
            matched = df[
                df['name'].str.contains(keyword, na=False, case=False) |
                df['code'].str.contains(keyword, na=False, case=False)
            ]
            return matched.head(20)
        except Exception:
            return pd.DataFrame()
