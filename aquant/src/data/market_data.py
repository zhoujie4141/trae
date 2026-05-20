import time
import pandas as pd
import akshare as ak
from datetime import datetime, timedelta


class MarketDataSource:
    def __init__(self, cache: dict | None = None):
        self._cache = cache or {}

    def get_hot_sectors(self, top_n: int = 10) -> pd.DataFrame:
        print("  [数据] 正在获取热门板块数据...")
        try:
            df = ak.stock_board_industry_name_em()
        except Exception as e:
            print(f"  [警告] 获取行业板块失败: {e}, 尝试备用接口...")
            try:
                df = ak.stock_board_concept_name_em()
            except Exception as e2:
                print(f"  [错误] 备用接口也失败: {e2}")
                return pd.DataFrame()

        df = df.sort_values('涨跌幅', ascending=False).head(top_n)
        return df[['板块名称', '涨跌幅', '总市值', '换手率', '上涨家数', '下跌家数']].reset_index(drop=True)

    def get_chance_boards(self, top_n: int = 10) -> pd.DataFrame:
        print("  [数据] 正在获取热门概念板块...")
        try:
            df = ak.stock_board_concept_name_em()
        except Exception as e:
            print(f"  [警告] 获取概念板块失败: {e}")
            return pd.DataFrame()

        df = df.sort_values('涨跌幅', ascending=False).head(top_n)
        return df[['板块名称', '涨跌幅', '换手率', '上涨家数', '下跌家数']].reset_index(drop=True)

    def get_leading_stocks_in_sector(self, sector_name: str, top_n: int = 5) -> pd.DataFrame:
        print(f"  [数据] 正在获取 {sector_name} 板块中的领涨股...")
        try:
            df = ak.stock_board_industry_cons_em(symbol=sector_name)
        except Exception as e:
            print(f"  [警告] 获取板块成分股失败: {e}")
            return pd.DataFrame()

        df = df.sort_values('涨跌幅', ascending=False).head(top_n)
        cols = ['名称', '代码', '最新价', '涨跌幅', '成交量', '成交额', '换手率']
        available_cols = [c for c in cols if c in df.columns]
        return df[available_cols].reset_index(drop=True)

    def get_stock_daily(
        self,
        symbol: str,
        days: int = 120,
        adjust: str = 'qfq'
    ) -> pd.DataFrame:
        cache_key = f"{symbol}_{days}_{adjust}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        try:
            df = ak.stock_zh_a_hist(
                symbol=symbol,
                period='daily',
                start_date=(datetime.now() - timedelta(days=days * 2)).strftime('%Y%m%d'),
                end_date=datetime.now().strftime('%Y%m%d'),
                adjust=adjust
            )
            df.columns = [
                'date', 'open', 'close', 'high', 'low',
                'volume', 'amount', 'amplitude', 'change_pct',
                'change_amount', 'turnover'
            ]
            df['date'] = pd.to_datetime(df['date'])
            df = df.sort_values('date').reset_index(drop=True)

            for col in ['open', 'close', 'high', 'low', 'volume']:
                df[col] = pd.to_numeric(df[col], errors='coerce')
            df['volume'] = df['volume'].fillna(0)

            result = df.tail(days).reset_index(drop=True)
            self._cache[cache_key] = result
            return result

        except Exception as e:
            print(f"  [错误] 获取股票 {symbol} 日线数据失败: {e}")
            return pd.DataFrame()

    def search_stocks_by_keyword(self, keyword: str) -> pd.DataFrame:
        try:
            df = ak.stock_info_a_code_name()
            matched = df[df['name'].str.contains(keyword, na=False) | df['code'].str.contains(keyword, na=False)]
            return matched.head(20)
        except Exception:
            return pd.DataFrame()

    def get_index_components(self, index_code: str = '000300') -> pd.DataFrame:
        try:
            df = ak.index_zh_a_hist_min_em(symbol=index_code, period='daily', start_date='20200101', end_date='20300101')
            return df
        except Exception:
            return pd.DataFrame()
