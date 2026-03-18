import time
import datetime
import requests
import pandas as pd

class KaipanlaCrawler:
    def __init__(self):
        # 基础配置
        self.sector_base_url = "https://apphwhq.longhuvip.com/w1/api/index.php"
        self.base_url = "https://apphis.longhuvip.com/w1/api/index.php"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"
        }
        self.sector_headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
            "Referer": "https://apphwhq.longhuvip.com/"
        }

    def _get_single_day_data(self, stock_code, date, data_type="intraday", timeout=300):
        """
        内部方法：获取单只股票单日数据（分时/大单/竞价等）
        """
        try:
            if data_type == "intraday":
                return self.get_stock_intraday(stock_code, date, timeout)
            elif data_type == "big_order":
                return self.get_stock_big_order_intraday(stock_code, date, timeout)
            elif data_type == "call_auction":
                return self.get_stock_call_auction_tick(stock_code, date, timeout)
            else:
                print(f"不支持的数据类型: {data_type}")
                return {}
        except Exception as e:
            print(f"获取单日数据失败 ({stock_code} {date}): {e}")
            import traceback
            traceback.print_exc()
            return {}

    def get_sector_ranking(self, date=None, timeout=300):
        """
        获取板块排名数据
        """
        is_realtime = date is None
        url = self.sector_base_url if is_realtime else self.base_url
        headers = self.sector_headers if is_realtime else self.headers
        display_date = datetime.datetime.now().strftime("%Y-%m-%d") if is_realtime else date

        data_params = {
            "a": "GetSectorRanking",
            "apiv": "w42",
            "c": "SectorData" if is_realtime else "SectorHistory",
            "PhoneOSNew": "1",
            "DeviceID": "e78ba169-6c03-3faf-8e5e-a72f8411a8eb",
            "VerSion": "5.21.0.2",
            "Token": "0daffcf404348e2fb714795ba5bdff02",
            "UserID": "4315515"
        }
        if not is_realtime:
            data_params["Day"] = date.replace('-', '')

        try:
            time.sleep(0.5)
            response = requests.post(
                url,
                data=data_params,
                headers=headers,
                verify=False,
                proxies={'http': None, 'https': None},
                timeout=timeout
            )
            response.raise_for_status()

            if not response.text.strip():
                print(f"请求板块排名数据失败: 响应内容为空")
                return {}

            try:
                result = response.json()
            except (ValueError, requests.exceptions.JSONDecodeError) as json_error:
                print(f"请求板块排名数据失败: JSON解析错误 - {json_error}")
                print(f"响应内容: {response.text[:200]}...")
                return {}

            if not result or result.get("errcode") != "0":
                error_code = result.get('errcode', 'unknown error') if result else 'empty response'
                print(f"获取板块排名数据失败: {error_code}")
                return {}

            sector_data = result.get("sector_list", [])
            records = []
            for item in sector_data:
                records.append({
                    "sector_name": item.get("name", ""),
                    "rise_pct": float(item.get("rise_pct", 0)),
                    "capital_inflow": float(item.get("inflow", 0)),
                    "stock_count": int(item.get("stock_num", 0)),
                    "rise_count": int(item.get("rise_num", 0)),
                    "fall_count": int(item.get("fall_num", 0)),
                    "leader_stock": item.get("leader", ""),
                    "date": display_date
                })

            return {
                "date": display_date,
                "data": pd.DataFrame(records),
                "total_sectors": len(sector_data)
            }
        except Exception as e:
            print(f"获取板块排名数据失败: {e}")
            import traceback
            traceback.print_exc()
            return {}

    def get_daily_data(self, stock_codes, start_date, end_date, data_type="intraday", timeout=300):
        """
        获取多日数据
        """
        all_data = {}
        date_range = pd.date_range(start=start_date, end=end_date)
        
        for stock_code in stock_codes:
            stock_data = {}
            for single_date in date_range:
                date_str = single_date.strftime("%Y-%m-%d")
                # 跳过非交易日（简单判断，可根据实际情况优化）
                if single_date.weekday() >= 5:
                    continue
                daily_data = self._get_single_day_data(stock_code, date_str, data_type, timeout)
                if daily_data:
                    stock_data[date_str] = daily_data
            all_data[stock_code] = stock_data
        
        return all_data

    def get_sector_strength(self, sector_code, date=None, timeout=300):
        """
        获取板块强度数据
        """
        is_realtime = date is None
        url = self.sector_base_url if is_realtime else self.base_url
        headers = self.sector_headers if is_realtime else self.headers
        display_date = datetime.datetime.now().strftime("%Y-%m-%d") if is_realtime else date

        data_params = {
            "a": "GetSectorStrength",
            "apiv": "w42",
            "c": "SectorData" if is_realtime else "SectorHistory",
            "SectorID": sector_code,
            "PhoneOSNew": "1",
            "DeviceID": "e78ba169-6c03-3faf-8e5e-a72f8411a8eb",
            "VerSion": "5.21.0.2",
            "Token": "0daffcf404348e2fb714795ba5bdff02",
            "UserID": "4315515"
        }
        if not is_realtime:
            data_params["Day"] = date.replace('-', '')

        try:
            time.sleep(0.5)
            response = requests.post(
                url,
                data=data_params,
                headers=headers,
                verify=False,
                proxies={'http': None, 'https': None},
                timeout=timeout
            )
            response.raise_for_status()

            if not response.text.strip():
                print(f"请求板块强度数据失败 ({sector_code}): 响应内容为空")
                return {}

            try:
                result = response.json()
            except (ValueError, requests.exceptions.JSONDecodeError) as json_error:
                print(f"请求板块强度数据失败 ({sector_code}): JSON解析错误 - {json_error}")
                print(f"响应内容: {response.text[:200]}...")
                return {}

            if not result or result.get("errcode") != "0":
                error_code = result.get('errcode', 'unknown error') if result else 'empty response'
                print(f"获取板块强度数据失败: {error_code}")
                return {}

            return {
                "sector_code": sector_code,
                "date": display_date,
                "strength_value": float(result.get("strength", 0)),
                "rise_pct": float(result.get("rise_pct", 0)),
                "capital_flow": float(result.get("capital", 0)),
                "data": pd.DataFrame(result.get("detail", []))
            }
        except Exception as e:
            print(f"获取板块强度数据失败 ({sector_code}): {e}")
            import traceback
            traceback.print_exc()
            return {}

    def get_market_sentiment(self, date=None, timeout=300):
        """
        获取市场情绪数据
        """
        is_realtime = date is None
        url = self.sector_base_url if is_realtime else self.base_url
        headers = self.sector_headers if is_realtime else self.headers
        display_date = datetime.datetime.now().strftime("%Y-%m-%d") if is_realtime else date

        data_params = {
            "a": "GetMarketSentiment",
            "apiv": "w42",
            "c": "MarketData" if is_realtime else "MarketHistory",
            "PhoneOSNew": "1",
            "DeviceID": "e78ba169-6c03-3faf-8e5e-a72f8411a8eb",
            "VerSion": "5.21.0.2",
            "Token": "0daffcf404348e2fb714795ba5bdff02",
            "UserID": "4315515"
        }
        if not is_realtime:
            data_params["Day"] = date.replace('-', '')

        try:
            time.sleep(0.5)
            response = requests.post(
                url,
                data=data_params,
                headers=headers,
                verify=False,
                proxies={'http': None, 'https': None},
                timeout=timeout
            )
            response.raise_for_status()

            if not response.text.strip():
                print(f"请求市场情绪数据失败: 响应内容为空")
                return {}

            try:
                result = response.json()
            except (ValueError, requests.exceptions.JSONDecodeError) as json_error:
                print(f"请求市场情绪数据失败: JSON解析错误 - {json_error}")
                print(f"响应内容: {response.text[:200]}...")
                return {}

            if not result or result.get("errcode") != "0":
                error_code = result.get('errcode', 'unknown error') if result else 'empty response'
                print(f"获取市场情绪数据失败: {error_code}")
                return {}

            return {
                "date": display_date,
                "market_mood_index": float(result.get("mood_index", 0)),
                "rise_stock_count": int(result.get("rise_num", 0)),
                "fall_stock_count": int(result.get("fall_num", 0)),
                "limit_up_count": int(result.get("limit_up", 0)),
                "limit_down_count": int(result.get("limit_down", 0)),
                "avg_rise_pct": float(result.get("avg_rise", 0)),
                "hot_sector_count": int(result.get("hot_sector", 0)),
                "data": pd.DataFrame(result.get("detail", []))
            }
        except Exception as e:
            print(f"获取市场情绪数据失败: {e}")
            import traceback
            traceback.print_exc()
            return {}

    def get_sector_intraday(self, sector_code, date=None, timeout=300):
        """
        获取板块分时数据
        """
        is_realtime = date is None
        url = self.sector_base_url if is_realtime else self.base_url
        headers = self.sector_headers if is_realtime else self.headers
        display_date = datetime.datetime.now().strftime("%Y-%m-%d") if is_realtime else date

        data_params = {
            "a": "GetSectorTrend",
            "apiv": "w42",
            "c": "SectorData" if is_realtime else "SectorHistory",
            "SectorID": sector_code,
            "PhoneOSNew": "1",
            "DeviceID": "e78ba169-6c03-3faf-8e5e-a72f8411a8eb",
            "VerSion": "5.21.0.2",
            "Token": "0daffcf404348e2fb714795ba5bdff02",
            "UserID": "4315515"
        }
        if not is_realtime:
            data_params["Day"] = date.replace('-', '')

        try:
            time.sleep(0.5)
            response = requests.post(
                url,
                data=data_params,
                headers=headers,
                verify=False,
                proxies={'http': None, 'https': None},
                timeout=timeout
            )
            response.raise_for_status()

            if not response.text.strip():
                print(f"请求板块分时数据失败 ({sector_code}): 响应内容为空")
                return {}

            try:
                result = response.json()
            except (ValueError, requests.exceptions.JSONDecodeError) as json_error:
                print(f"请求板块分时数据失败 ({sector_code}): JSON解析错误 - {json_error}")
                print(f"响应内容: {response.text[:200]}...")
                return {}

            if not result or result.get("errcode") != "0":
                error_code = result.get('errcode', 'unknown error') if result else 'empty response'
                print(f"获取板块分时数据失败: {error_code}")
                return {}

            trend_data = result.get("trend", [])
            records = []
            for item in trend_data:
                if len(item) >= 5:
                    records.append({
                        "time": item[0],
                        "price": float(item[1]),
                        "avg_price": float(item[2]),
                        "volume": int(item[3]),
                        "flag": int(item[4]),
                        "capital_inflow": float(item[5]) if len(item) > 5 else 0.0
                    })

            return {
                "sector_code": sector_code,
                "sector_name": result.get("name", ""),
                "date": display_date,
                "preclose": float(result.get("preclose", 0)),
                "open": float(result.get("open", 0)),
                "high": float(result.get("high", 0)),
                "low": float(result.get("low", 0)),
                "close": float(result.get("close", 0)),
                "rise_pct": float(result.get("rise_pct", 0)),
                "data": pd.DataFrame(records)
            }
        except Exception as e:
            print(f"获取板块分时数据失败 ({sector_code}): {e}")
            import traceback
            traceback.print_exc()
            return {}

    def get_stock_intraday(self, stock_code, date=None, timeout=300):
        """获取个股分时数据（支持历史/实时）"""
        is_realtime = date is None
        
        if is_realtime:
            url = self.sector_base_url
            headers = self.sector_headers
            display_date = datetime.datetime.now().strftime("%Y-%m-%d")
        else:
            url = self.base_url
            headers = self.headers
            display_date = date
        
        is_index = stock_code.startswith('SH') and stock_code.endswith('1') or stock_code.startswith('SZ') and '399' in stock_code
        
        if is_index:
            if is_realtime:
                data_params = {
                    "a": "GetZstrend",
                    "apiv": "w42",
                    "c": "StockL2Data",
                    "StockID": stock_code,
                    "PhoneOSNew": "1",
                    "UserID": "0",
                    "DeviceID": "e78ba169-6c03-3faf-8e5e-a72f8411a8eb",
                    "VerSion": "5.21.0.2",
                    "Token": "0"
                }
            else:
                url = "https://apphis.longhuvip.com/w1/api/index.php"
                headers = self.headers
                data_params = {
                    "a": "GetStockTrend",
                    "c": "StockL2History",
                    "PhoneOSNew": "1",
                    "DeviceID": "e78ba169-6c03-3faf-8e5e-a72f8411a8eb",
                    "VerSion": "5.21.0.2",
                    "Token": "0",
                    "apiv": "w42",
                    "StockID": stock_code,
                    "UserID": "0",
                    "Day": date.replace('-', '')
                }
        else:
            if is_realtime:
                data_params = {
                    "a": "GetStockTrendIncremental",
                    "apiv": "w42",
                    "c": "StockL2Data",
                    "StockID": stock_code,
                    "PhoneOSNew": "1",
                    "DeviceID": "e78ba169-6c03-3faf-8e5e-a72f8411a8eb",
                    "VerSion": "5.21.0.2",
                    "Token": "0daffcf404348e2fb714795ba5bdff02",
                    "UserID": "4315515"
                }
            else:
                data_params = {
                    "a": "GetStockTrend",
                    "apiv": "w42",
                    "c": "StockL2History",
                    "StockID": stock_code,
                    "PhoneOSNew": "1",
                    "DeviceID": "e78ba169-6c03-3faf-8e5e-a72f8411a8eb",
                    "VerSion": "5.21.0.2",
                    "Token": "0daffcf404348e2fb714795ba5bdff02",
                    "UserID": "4315515",
                    "Day": date.replace('-', '')
                }

        try:
            time.sleep(0.5)
            response = requests.post(
                url,
                data=data_params,
                headers=headers,
                verify=False,
                proxies={'http': None, 'https': None},
                timeout=timeout
            )
            response.raise_for_status()
            
            if not response.text.strip():
                print(f"请求个股分时数据失败 ({stock_code}): 响应内容为空")
                return {}
            
            try:
                result = response.json()
            except (ValueError, requests.exceptions.JSONDecodeError) as json_error:
                print(f"请求个股分时数据失败 ({stock_code}): JSON解析错误 - {json_error}")
                print(f"响应内容: {response.text[:200]}...")
                return {}
            
            if not result or result.get("errcode") != "0":
                error_code = result.get('errcode', 'unknown error') if result else 'empty response'
                print(f"获取个股分时数据失败: {error_code}")
                return {}
            
            trend_data = result.get("trend", [])
            
            if not trend_data:
                print(f"未获取到股票 {stock_code} 的分时数据")
                return {}
            
            records = []
            
            if is_index:
                for item in trend_data:
                    if len(item) >= 5:
                        record = {
                            "time": item[0],
                            "price": float(item[1]),
                            "avg_price": float(item[2]),
                            "volume": int(item[3]),
                            "turnover": 0.0,
                            "main_net_inflow": 0.0,
                            "flag": int(item[4])
                        }
                        records.append(record)
            else:
                for item in trend_data:
                    if len(item) >= 7:
                        record = {
                            "time": item[0],
                            "price": float(item[1]),
                            "avg_price": float(item[2]),
                            "volume": int(item[3]),
                            "turnover": float(item[4]),
                            "main_net_inflow": float(item[5]),
                            "flag": int(item[6])
                        }
                        records.append(record)
                    elif len(item) >= 5:
                        record = {
                            "time": item[0],
                            "price": float(item[1]),
                            "avg_price": float(item[2]),
                            "volume": int(item[3]),
                            "turnover": 0.0,
                            "main_net_inflow": 0.0,
                            "flag": int(item[4])
                        }
                        records.append(record)
            
            df = pd.DataFrame(records)
            
            if is_index:
                total_main_inflow = 0.0
                total_main_outflow = 0.0
            else:
                if 'main_net_inflow' in df.columns and not df.empty:
                    main_inflow_data = df['main_net_inflow'].fillna(0)
                    if main_inflow_data.abs().sum() > 0:
                        total_main_inflow = main_inflow_data[main_inflow_data > 0].sum()
                        total_main_outflow = main_inflow_data[main_inflow_data < 0].sum()
                    else:
                        total_main_inflow = 0.0
                        total_main_outflow = 0.0
                else:
                    total_main_inflow = 0.0
                    total_main_outflow = 0.0
            
            return {
                "stock_code": stock_code,
                "date": result.get("day", display_date),
                "total_turnover": result.get("total_turnover", 0),
                "preclose_px": result.get("preclose_px", 0),
                "begin_px": result.get("begin_px", 0),
                "lprice": result.get("lprice", 0),
                "hprice": result.get("hprice", 0),
                "px_change_rate": result.get("px_change_rate", 0),
                "total_main_inflow": total_main_inflow,
                "total_main_outflow": total_main_outflow,
                "data": df
            }
            
        except Exception as e:
            print(f"请求个股分时数据失败 ({stock_code}): {e}")
            import traceback
            traceback.print_exc()
            return {}

    def get_market_index(self, index_codes=None, date=None, timeout=300):
        """
        获取市场指数数据
        """
        if index_codes is None:
            index_codes = ["SH000001", "SZ399001", "SZ399006", "SH000300"]
        
        is_realtime = date is None
        index_data = {}
        
        for index_code in index_codes:
            idx_data = self.get_index_intraday(index_code, date, timeout)
            if idx_data:
                index_data[index_code] = idx_data
        
        return {
            "date": datetime.datetime.now().strftime("%Y-%m-%d") if is_realtime else date,
            "data": index_data
        }

    def get_abnormal_stocks(self, date=None, abnormal_type="all", timeout=300):
        """
        获取异动股票数据
        """
        is_realtime = date is None
        url = self.sector_base_url if is_realtime else self.base_url
        headers = self.sector_headers if is_realtime else self.headers
        display_date = datetime.datetime.now().strftime("%Y-%m-%d") if is_realtime else date

        data_params = {
            "a": "GetAbnormalStocks",
            "apiv": "w42",
            "c": "StockData" if is_realtime else "StockHistory",
            "Type": abnormal_type,
            "PhoneOSNew": "1",
            "DeviceID": "e78ba169-6c03-3faf-8e5e-a72f8411a8eb",
            "VerSion": "5.21.0.2",
            "Token": "0daffcf404348e2fb714795ba5bdff02",
            "UserID": "4315515"
        }
        if not is_realtime:
            data_params["Day"] = date.replace('-', '')

        try:
            time.sleep(0.5)
            response = requests.post(
                url,
                data=data_params,
                headers=headers,
                verify=False,
                proxies={'http': None, 'https': None},
                timeout=timeout
            )
            response.raise_for_status()

            if not response.text.strip():
                print(f"请求异动股票数据失败: 响应内容为空")
                return {}

            try:
                result = response.json()
            except (ValueError, requests.exceptions.JSONDecodeError) as json_error:
                print(f"请求异动股票数据失败: JSON解析错误 - {json_error}")
                print(f"响应内容: {response.text[:200]}...")
                return {}

            if not result or result.get("errcode") != "0":
                error_code = result.get('errcode', 'unknown error') if result else 'empty response'
                print(f"获取异动股票数据失败: {error_code}")
                return {}

            abnormal_data = result.get("stocks", [])
            records = []
            for item in abnormal_data:
                records.append({
                    "stock_code": item.get("code", ""),
                    "stock_name": item.get("name", ""),
                    "price": float(item.get("price", 0)),
                    "rise_pct": float(item.get("rise_pct", 0)),
                    "abnormal_type": item.get("type", ""),
                    "abnormal_reason": item.get("reason", ""),
                    "volume": int(item.get("volume", 0)),
                    "turnover": float(item.get("turnover", 0)),
                    "date": display_date
                })

            return {
                "date": display_date,
                "abnormal_type": abnormal_type,
                "data": pd.DataFrame(records),
                "total_count": len(abnormal_data)
            }
        except Exception as e:
            print(f"获取异动股票数据失败: {e}")
            import traceback
            traceback.print_exc()
            return {}

    def get_multiple_sectors_strength(self, sector_codes, date=None, timeout=300):
        """
        获取多个板块强度数据
        """
        sector_strength_data = {}
        for sector_code in sector_codes:
            strength_data = self.get_sector_strength(sector_code, date, timeout)
            if strength_data:
                sector_strength_data[sector_code] = strength_data
        
        return {
            "date": datetime.datetime.now().strftime("%Y-%m-%d") if date is None else date,
            "data": sector_strength_data
        }

    def get_sector_capital_data(self, sector_code, date=None, timeout=300):
        """
        获取板块资金数据
        """
        is_realtime = date is None
        url = self.sector_base_url if is_realtime else self.base_url
        headers = self.sector_headers if is_realtime else self.headers
        display_date = datetime.datetime.now().strftime("%Y-%m-%d") if is_realtime else date

        data_params = {
            "a": "GetSectorCapital",
            "apiv": "w42",
            "c": "SectorData" if is_realtime else "SectorHistory",
            "SectorID": sector_code,
            "PhoneOSNew": "1",
            "DeviceID": "e78ba169-6c03-3faf-8e5e-a72f8411a8eb",
            "VerSion": "5.21.0.2",
            "Token": "0daffcf404348e2fb714795ba5bdff02",
            "UserID": "4315515"
        }
        if not is_realtime:
            data_params["Day"] = date.replace('-', '')

        try:
            time.sleep(0.5)
            response = requests.post(
                url,
                data=data_params,
                headers=headers,
                verify=False,
                proxies={'http': None, 'https': None},
                timeout=timeout
            )
            response.raise_for_status()

            if not response.text.strip():
                print(f"请求板块资金数据失败 ({sector_code}): 响应内容为空")
                return {}

            try:
                result = response.json()
            except (ValueError, requests.exceptions.JSONDecodeError) as json_error:
                print(f"请求板块资金数据失败 ({sector_code}): JSON解析错误 - {json_error}")
                print(f"响应内容: {response.text[:200]}...")
                return {}

            if not result or result.get("errcode") != "0":
                error_code = result.get('errcode', 'unknown error') if result else 'empty response'
                print(f"获取板块资金数据失败: {error_code}")
                return {}

            capital_trend = result.get("capital_trend", [])
            records = []
            for item in capital_trend:
                if len(item) >= 4:
                    records.append({
                        "time": item[0],
                        "main_capital": float(item[1]),
                        "retail_capital": float(item[2]),
                        "total_capital": float(item[3])
                    })

            return {
                "sector_code": sector_code,
                "sector_name": result.get("name", ""),
                "date": display_date,
                "total_main_inflow": float(result.get("main_inflow", 0)),
                "total_main_outflow": float(result.get("main_outflow", 0)),
                "total_retail_inflow": float(result.get("retail_inflow", 0)),
                "total_retail_outflow": float(result.get("retail_outflow", 0)),
                "net_capital": float(result.get("net_capital", 0)),
                "data": pd.DataFrame(records)
            }
        except Exception as e:
            print(f"获取板块资金数据失败 ({sector_code}): {e}")
            import traceback
            traceback.print_exc()
            return {}

    def get_realtime_market_mood(self, timeout=300):
        """
        获取实时市场情绪
        """
        return self.get_market_sentiment(date=None, timeout=timeout)

    def get_realtime_board_stocks(self, board_type="limit_up", timeout=300):
        """
        获取实时涨停/跌停板股票
        """
        return self.get_abnormal_stocks(date=None, abnormal_type=board_type, timeout=timeout)

    def get_index_intraday(self, index_code="SH000001", date=None, timeout=300):
        """
        获取大盘指数分时数据
        """
        is_realtime = date is None
        
        if is_realtime:
            url = self.sector_base_url
            headers = self.sector_headers
            display_date = datetime.datetime.now().strftime("%Y-%m-%d")
            
            data_params = {
                "a": "GetStockTrendIncremental",
                "c": "StockL2Data",
                "PhoneOSNew": "1",
                "DeviceID": "e78ba169-6c03-3faf-8e5e-a72f8411a8eb",
                "VerSion": "5.21.0.2",
                "Token": "0daffcf404348e2fb714795ba5bdff02",
                "apiv": "w42",
                "Type": "1",
                "StockID": index_code,
                "UserID": "4315515"
            }
        else:
            url = self.base_url
            headers = self.headers
            display_date = date
            
            data_params = {
                "a": "GetStockTrend",
                "apiv": "w42",
                "c": "StockL2History",
                "StockID": index_code,
                "PhoneOSNew": "1",
                "UserID": "4315515",
                "DeviceID": "e78ba169-6c03-3faf-8e5e-a72f8411a8eb",
                "VerSion": "5.21.0.2",
                "Token": "0daffcf404348e2fb714795ba5bdff02",
                "Day": date.replace('-', '')
            }
        
        try:
            response = requests.post(
                url,
                data=data_params,
                headers=headers,
                verify=False,
                proxies={'http': None, 'https': None},
                timeout=timeout
            )
            response.raise_for_status()
            
            if not response.text.strip():
                print(f"请求指数分时数据失败 ({index_code}): 响应内容为空")
                return {}

            try:
                result = response.json()
            except (ValueError, requests.exceptions.JSONDecodeError) as json_error:
                print(f"请求指数分时数据失败 ({index_code}): JSON解析错误 - {json_error}")
                print(f"响应内容: {response.text[:200]}...")
                return {}
            
            if not result or result.get("errcode") != "0":
                print(f"获取指数分时数据失败: {result.get('errcode', 'unknown error')}")
                return {}
            
            index_name = result.get("name", "")
            preclose = float(result.get("preclose", 0))
            trend_data = result.get("trend", [])
            
            if not trend_data:
                print(f"未获取到指数 {index_code} 的分时数据")
                return {}
            
            if preclose == 0 and len(trend_data) > 0:
                first_price = float(trend_data[0][1])
                preclose = first_price
                print(f"警告: API未返回昨收价，使用开盘价 {preclose:.2f} 作为参考")
            
            records = []
            for item in trend_data:
                if len(item) >= 5:
                    price = float(item[1])
                    avg_price = float(item[2])
                    pct_change = ((price - preclose) / preclose * 100) if preclose > 0 else 0
                    
                    try:
                        timestamp = datetime.datetime.strptime(f"{display_date} {item[0]}", "%Y-%m-%d %H:%M")
                    except:
                        timestamp = None
                    
                    record = {
                        "time": item[0],
                        "timestamp": timestamp,
                        "price": price,
                        "avg_price": avg_price,
                        "pct_change": pct_change,
                        "volume": int(item[3]) if len(item) > 3 else 0,
                        "trend": int(item[4]) if len(item) > 4 else 0
                    }
                    records.append(record)
            
            df = pd.DataFrame(records)
            
            # 计算开高低收
            open_price = df['price'].iloc[0] if not df.empty else 0
            close_price = df['price'].iloc[-1] if not df.empty else 0
            high_price = df['price'].max() if not df.empty else 0
            low_price = df['price'].min() if not df.empty else 0
            change_pct = ((close_price - preclose) / preclose * 100) if preclose > 0 else 0
            
            return {
                "index_code": index_code,
                "index_name": index_name,
                "date": display_date,
                "open": open_price,
                "close": close_price,
                "high": high_price,
                "low": low_price,
                "preclose": preclose,
                "change_pct": change_pct,
                "data": df
            }
        except Exception as e:
            print(f"获取指数分时数据失败 ({index_code}): {e}")
            import traceback
            traceback.print_exc()
            return {}

    def get_ths_hot_rank(self, timeout=300):
        """
        获取同花顺热度排名
        """
        url = "https://apphwhq.longhuvip.com/w1/api/index.php"
        headers = self.sector_headers

        data_params = {
            "a": "GetTHSHotRank",
            "apiv": "w42",
            "c": "HotData",
            "PhoneOSNew": "1",
            "DeviceID": "e78ba169-6c03-3faf-8e5e-a72f8411a8eb",
            "VerSion": "5.21.0.2",
            "Token": "0daffcf404348e2fb714795ba5bdff02",
            "UserID": "4315515"
        }

        try:
            time.sleep(0.5)
            response = requests.post(
                url,
                data=data_params,
                headers=headers,
                verify=False,
                proxies={'http': None, 'https': None},
                timeout=timeout
            )
            response.raise_for_status()

            if not response.text.strip():
                print(f"请求同花顺热度排名失败: 响应内容为空")
                return {}

            try:
                result = response.json()
            except (ValueError, requests.exceptions.JSONDecodeError) as json_error:
                print(f"请求同花顺热度排名失败: JSON解析错误 - {json_error}")
                print(f"响应内容: {response.text[:200]}...")
                return {}

            if not result or result.get("errcode") != "0":
                error_code = result.get('errcode', 'unknown error') if result else 'empty response'
                print(f"获取同花顺热度排名失败: {error_code}")
                return {}

            hot_data = result.get("hot_list", [])
            records = []
            for item in hot_data:
                records.append({
                    "rank": int(item.get("rank", 0)),
                    "stock_code": item.get("code", ""),
                    "stock_name": item.get("name", ""),
                    "hot_value": int(item.get("hot", 0)),
                    "rise_pct": float(item.get("rise_pct", 0)),
                    "price": float(item.get("price", 0)),
                    "hot_change": int(item.get("change", 0))
                })

            return {
                "update_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "data": pd.DataFrame(records)
            }
        except Exception as e:
            print(f"获取同花顺热度排名失败: {e}")
            import traceback
            traceback.print_exc()
            return {}

    def get_sector_all_stocks(self, sector_code, date=None, timeout=300):
        """
        获取板块所有成分股
        """
        is_realtime = date is None
        url = self.sector_base_url if is_realtime else self.base_url
        headers = self.sector_headers if is_realtime else self.headers
        display_date = datetime.datetime.now().strftime("%Y-%m-%d") if is_realtime else date

        data_params = {
            "a": "GetSectorStocks",
            "apiv": "w42",
            "c": "SectorData" if is_realtime else "SectorHistory",
            "SectorID": sector_code,
            "PhoneOSNew": "1",
            "DeviceID": "e78ba169-6c03-3faf-8e5e-a72f8411a8eb",
            "VerSion": "5.21.0.2",
            "Token": "0daffcf404348e2fb714795ba5bdff02",
            "UserID": "4315515"
        }
        if not is_realtime:
            data_params["Day"] = date.replace('-', '')

        try:
            time.sleep(0.5)
            response = requests.post(
                url,
                data=data_params,
                headers=headers,
                verify=False,
                proxies={'http': None, 'https': None},
                timeout=timeout
            )
            response.raise_for_status()

            if not response.text.strip():
                print(f"请求板块成分股失败 ({sector_code}): 响应内容为空")
                return {}

            try:
                result = response.json()
            except (ValueError, requests.exceptions.JSONDecodeError) as json_error:
                print(f"请求板块成分股失败 ({sector_code}): JSON解析错误 - {json_error}")
                print(f"响应内容: {response.text[:200]}...")
                return {}

            if not result or result.get("errcode") != "0":
                error_code = result.get('errcode', 'unknown error') if result else 'empty response'
                print(f"获取板块成分股失败: {error_code}")
                return {}

            stock_list = result.get("stocks", [])
            records = []
            for item in stock_list:
                records.append({
                    "stock_code": item.get("code", ""),
                    "stock_name": item.get("name", ""),
                    "price": float(item.get("price", 0)),
                    "rise_pct": float(item.get("rise_pct", 0)),
                    "volume": int(item.get("volume", 0)),
                    "turnover": float(item.get("turnover", 0)),
                    "market_cap": float(item.get("market_cap", 0)),
                    "weight": float(item.get("weight", 0)),
                    "date": display_date
                })

            return {
                "sector_code": sector_code,
                "sector_name": result.get("sector_name", ""),
                "date": display_date,
                "data": pd.DataFrame(records),
                "stock_count": len(stock_list)
            }
        except Exception as e:
            print(f"获取板块成分股失败 ({sector_code}): {e}")
            import traceback
            traceback.print_exc()
            return {}

    def get_sector_bidding_anomaly(self, sector_code, date=None, timeout=300):
        """
        获取板块竞价异动数据
        """
        is_realtime = date is None
        url = self.sector_base_url if is_realtime else self.base_url
        headers = self.sector_headers if is_realtime else self.headers
        display_date = datetime.datetime.now().strftime("%Y-%m-%d") if is_realtime else date

        data_params = {
            "a": "GetSectorBiddingAnomaly",
            "apiv": "w42",
            "c": "SectorData" if is_realtime else "SectorHistory",
            "SectorID": sector_code,
            "PhoneOSNew": "1",
            "DeviceID": "e78ba169-6c03-3faf-8e5e-a72f8411a8eb",
            "VerSion": "5.21.0.2",
            "Token": "0daffcf404348e2fb714795ba5bdff02",
            "UserID": "4315515"
        }
        if not is_realtime:
            data_params["Day"] = date.replace('-', '')

        try:
            time.sleep(0.5)
            response = requests.post(
                url,
                data=data_params,
                headers=headers,
                verify=False,
                proxies={'http': None, 'https': None},
                timeout=timeout
            )
            response.raise_for_status()

            if not response.text.strip():
                print(f"请求板块竞价异动失败 ({sector_code}): 响应内容为空")
                return {}

            try:
                result = response.json()
            except (ValueError, requests.exceptions.JSONDecodeError) as json_error:
                print(f"请求板块竞价异动失败 ({sector_code}): JSON解析错误 - {json_error}")
                print(f"响应内容: {response.text[:200]}...")
                return {}

            if not result or result.get("errcode") != "0":
                error_code = result.get('errcode', 'unknown error') if result else 'empty response'
                print(f"获取板块竞价异动失败: {error_code}")
                return {}

            anomaly_data = result.get("anomaly_list", [])
            records = []
            for item in anomaly_data:
                records.append({
                    "stock_code": item.get("code", ""),
                    "stock_name": item.get("name", ""),
                    "bidding_price": float(item.get("bidding_price", 0)),
                    "bidding_change": float(item.get("bidding_change", 0)),
                    "bidding_volume": int(item.get("bidding_volume", 0)),
                    "bidding_ratio": float(item.get("bidding_ratio", 0)),
                    "open_price": float(item.get("open_price", 0)),
                    "date": display_date
                })

            return {
                "sector_code": sector_code,
                "sector_name": result.get("sector_name", ""),
                "date": display_date,
                "data": pd.DataFrame(records),
                "anomaly_count": len(anomaly_data)
            }
        except Exception as e:
            print(f"获取板块竞价异动失败 ({sector_code}): {e}")
            import traceback
            traceback.print_exc()
            return {}

    def get_stock_call_auction_tick(self, stock_code, date=None, timeout=300):
        """
        获取股票竞价逐笔数据
        """
        is_realtime = date is None
        url = self.sector_base_url if is_realtime else self.base_url
        headers = self.sector_headers if is_realtime else self.headers
        display_date = datetime.datetime.now().strftime("%Y-%m-%d") if is_realtime else date

        data_params = {
            "a": "GetStockCallAuction",
            "apiv": "w42",
            "c": "StockData" if is_realtime else "StockHistory",
            "StockID": stock_code,
            "PhoneOSNew": "1",
            "DeviceID": "e78ba169-6c03-3faf-8e5e-a72f8411a8eb",
            "VerSion": "5.21.0.2",
            "Token": "0daffcf404348e2fb714795ba5bdff02",
            "UserID": "4315515"
        }
        if not is_realtime:
            data_params["Day"] = date.replace('-', '')

        try:
            time.sleep(0.5)
            response = requests.post(
                url,
                data=data_params,
                headers=headers,
                verify=False,
                proxies={'http': None, 'https': None},
                timeout=timeout
            )
            response.raise_for_status()

            if not response.text.strip():
                print(f"请求股票竞价数据失败 ({stock_code}): 响应内容为空")
                return {}

            try:
                result = response.json()
            except (ValueError, requests.exceptions.JSONDecodeError) as json_error:
                print(f"请求股票竞价数据失败 ({stock_code}): JSON解析错误 - {json_error}")
                print(f"响应内容: {response.text[:200]}...")
                return {}

            if not result or result.get("errcode") != "0":
                error_code = result.get('errcode', 'unknown error') if result else 'empty response'
                print(f"获取股票竞价数据失败: {error_code}")
                return {}

            tick_data = result.get("tick_list", [])
            records = []
            for item in tick_data:
                if len(item) >= 6:
                    records.append({
                        "time": item[0],
                        "price": float(item[1]),
                        "volume": int(item[2]),
                        "direction": item[3],
                        "order_type": item[4],
                        "order_price": float(item[5]),
                        "date": display_date
                    })

            return {
                "stock_code": stock_code,
                "date": display_date,
                "open_price": float(result.get("open_price", 0)),
                "preclose_price": float(result.get("preclose", 0)),
                "bidding_price": float(result.get("bidding_price", 0)),
                "bidding_volume": int(result.get("bidding_volume", 0)),
                "data": pd.DataFrame(records)
            }
        except Exception as e:
            print(f"获取股票竞价数据失败 ({stock_code}): {e}")
            import traceback
            traceback.print_exc()
            return {}

# 补充缺失的get_stock_big_order_intraday方法（依赖使用）
    def get_stock_big_order_intraday(self, stock_code, date=None, timeout=300):
        """
        获取个股大单净额分时数据（支持历史数据）
        """
        is_realtime = date is None
        
        if is_realtime:
            url = self.sector_base_url
            headers = self.sector_headers
            display_date = datetime.datetime.now().strftime("%Y-%m-%d")
            
            data_params = {
                "a": "GetMainMonitor_Trend_w30",
                "c": "StockL2Data",
                "PhoneOSNew": "1",
                "DeviceID": "e78ba169-6c03-3faf-8e5e-a72f8411a8eb",
                "VerSion": "5.21.0.2",
                "Token": "0daffcf404348e2fb714795ba5bdff02",
                "Money": "2",
                "apiv": "w42",
                "StockID": stock_code,
                "UserID": "4315515",
                "IsBS": "0"
            }
        else:
            url = "https://apphis.longhuvip.com/w1/api/index.php"
            headers = self.headers
            display_date = date
            
            data_params = {
                "a": "GetMainMonitor_Trend_w30",
                "c": "StockL2History",
                "PhoneOSNew": "1",
                "DeviceID": "e78ba169-6c03-3faf-8e5e-a72f8411a8eb",
                "VerSion": "5.21.0.2",
                "Token": "0daffcf404348e2fb714795ba5bdff02",
                "Date": date,
                "Money": "0",
                "apiv": "w42",
                "StockID": stock_code,
                "UserID": "4315515",
                "IsBS": "0"
            }
        
        try:
            time.sleep(0.5)
            response = requests.post(
                url,
                data=data_params,
                headers=headers,
                verify=False,
                proxies={'http': None, 'https': None},
                timeout=timeout
            )
            response.raise_for_status()
            
            if not response.text.strip():
                print(f"请求大单净额数据失败 ({stock_code}): 响应内容为空")
                return {}
            
            try:
                result = response.json()
            except (ValueError, requests.exceptions.JSONDecodeError) as json_error:
                print(f"请求大单净额数据失败 ({stock_code}): JSON解析错误 - {json_error}")
                print(f"响应内容: {response.text[:200]}...")
                return {}
            
            if not result or result.get("errcode") != "0":
                error_code = result.get('errcode', 'unknown error') if result else 'empty response'
                print(f"获取大单净额数据失败: {error_code}")
                return {}
            
            trend_data = result.get("trend", [])
            
            if not trend_data:
                print(f"未获取到股票 {stock_code} 的大单净额数据")
                return {}
            
            big_order_buy_total = 0
            big_order_sell_total = 0
            big_order_net_total = 0
            
            if not is_realtime:
                big_order_buy_total = result.get("ZJB", 0)
                big_order_sell_total = result.get("ZJS", 0)
                big_order_net_total = big_order_buy_total + big_order_sell_total
            
            records = []
            for item in trend_data:
                if len(item) >= 13:
                    record = {
                        "time": item[0],
                        "unknown1": item[1],
                        "big_order_net": float(item[2]),
                        "intraday_buy": float(item[3]),
                        "intraday_sell": float(item[4]),
                        "buy_orders": int(item[5]),
                        "sell_orders": int(item[6]),
                        "unknown2": item[7],
                        "unknown3": item[8],
                        "unknown4": item[9],
                        "unknown5": item[10],
                        "unknown6": item[11],
                        "unknown7": item[12]
                    }
                    records.append(record)
            
            df = pd.DataFrame(records)
            
            return {
                "stock_code": stock_code,
                "date": result.get("date", display_date),
                "big_order_buy_total": big_order_buy_total,
                "big_order_sell_total": big_order_sell_total,
                "big_order_net_total": big_order_net_total,
                "data": df
            }
            
        except Exception as e:
            print(f"请求大单净额数据失败 ({stock_code}): {e}")
            import traceback
            traceback.print_exc()
            return {}

if __name__ == "__main__":
    # 简单测试
    crawler = KaipanlaCrawler()
    # 测试指数分时数据
    index_data = crawler.get_index_intraday("SH000001")
    print(f"上证指数数据获取状态: {'成功' if index_data else '失败'}")
