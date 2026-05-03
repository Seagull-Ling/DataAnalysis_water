import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from datetime import date


class WaterAnalyzer:
    def __init__(self):
        pass
    
    def get_hourly_stats(self, df: pd.DataFrame) -> Dict:
        if df is None or df.empty:
            return {"hours": [], "values": [], "total": 0}
        
        valid_data = df[(df['check'] == 1) & (df['单位时间用水'].notna())]
        
        hours = list(range(24))
        values = []
        for h in hours:
            hour_data = valid_data[valid_data['Hour'] == h]
            val = hour_data['单位时间用水'].sum() / 1000
            values.append(val)
        
        total = sum(values)
        return {
            "hours": hours,
            "values": values,
            "total": total,
            "peak_hour": hours[values.index(max(values))] if values else 0,
            "valley_hour": hours[values.index(min(values))] if values else 0
        }
    
    def get_daily_stats(self, df: pd.DataFrame) -> Dict:
        if df is None or df.empty:
            return {"dates": [], "values": [], "total": 0}
        
        valid_data = df[(df['check'] == 1) & (df['单位时间用水'].notna())]
        
        if valid_data.empty:
            return {"dates": [], "values": [], "total": 0}
        
        daily_stats = valid_data.groupby('Date')['单位时间用水'].sum() / 1000
        dates = [d.strftime('%Y-%m-%d') for d in daily_stats.index]
        values = daily_stats.values.tolist()
        
        return {
            "dates": dates,
            "values": values,
            "total": sum(values),
            "avg_daily": np.mean(values) if values else 0,
            "max_daily": max(values) if values else 0,
            "min_daily": min(values) if values else 0
        }
    
    def get_weekly_stats(self, df: pd.DataFrame) -> Dict:
        if df is None or df.empty:
            return {"weekdays": [], "values": [], "total": 0}
        
        valid_data = df[(df['check'] == 1) & (df['单位时间用水'].notna())]
        
        weekdays = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
        values = []
        for w in range(7):
            weekday_data = valid_data[valid_data['Weekday'] == w]
            val = weekday_data['单位时间用水'].sum() / 1000
            values.append(val)
        
        total = sum(values)
        return {
            "weekdays": weekdays,
            "values": values,
            "total": total,
            "max_weekday": weekdays[values.index(max(values))] if values else "",
            "min_weekday": weekdays[values.index(min(values))] if values else ""
        }
    
    def get_monthly_stats(self, df: pd.DataFrame) -> Dict:
        if df is None or df.empty:
            return {"months": [], "values": [], "total": 0}
        
        valid_data = df[(df['check'] == 1) & (df['单位时间用水'].notna())]
        
        month_names = ["一月", "二月", "三月", "四月", "五月", "六月", 
                       "七月", "八月", "九月", "十月", "十一月", "十二月"]
        values = []
        months_present = []
        
        for m in range(1, 13):
            month_data = valid_data[valid_data['Month'] == m]
            val = month_data['单位时间用水'].sum() / 1000
            if val > 0:
                months_present.append(month_names[m-1])
                values.append(val)
        
        total = sum(values)
        return {
            "months": months_present if months_present else month_names,
            "values": values if values else [0]*12,
            "total": total,
            "max_month": months_present[values.index(max(values))] if values and months_present else "",
            "min_month": months_present[values.index(min(values))] if values and months_present else ""
        }
    
    def get_quarterly_stats(self, df: pd.DataFrame) -> Dict:
        if df is None or df.empty:
            return {"quarters": [], "values": [], "total": 0}
        
        valid_data = df[(df['check'] == 1) & (df['单位时间用水'].notna())]
        
        quarters = ["第一季度(1-3月)", "第二季度(4-6月)", "第三季度(7-9月)", "第四季度(10-12月)"]
        quarter_ranges = [(1, 3), (4, 6), (7, 9), (10, 12)]
        
        values = []
        for start, end in quarter_ranges:
            quarter_data = valid_data[(valid_data['Month'] >= start) & (valid_data['Month'] <= end)]
            val = quarter_data['单位时间用水'].sum() / 1000
            values.append(val)
        
        total = sum(values)
        return {
            "quarters": quarters,
            "values": values,
            "total": total,
            "percentages": [v/total*100 if total > 0 else 0 for v in values]
        }
    
    def get_user_consumption(self, df: pd.DataFrame, user_id: str = None) -> Dict:
        if df is None or df.empty:
            return {"users": [], "consumptions": [], "total": 0}
        
        valid_data = df[(df['check'] == 1) & (df['单位时间用水'].notna())]
        
        if user_id:
            valid_data = valid_data[valid_data['HY_METER_NUMBER'] == user_id]
        
        user_stats = valid_data.groupby('HY_METER_NUMBER')['单位时间用水'].sum() / 1000
        
        users = [str(u) for u in user_stats.index.tolist()]
        consumptions = user_stats.values.tolist()
        
        sorted_pairs = sorted(zip(consumptions, users), reverse=True)
        sorted_consumptions, sorted_users = zip(*sorted_pairs) if sorted_pairs else ([], [])
        
        return {
            "users": list(sorted_users),
            "consumptions": list(sorted_consumptions),
            "total": sum(consumptions),
            "top_users": list(sorted_users[:10]) if len(sorted_users) >= 10 else list(sorted_users),
            "top_consumptions": list(sorted_consumptions[:10]) if len(sorted_consumptions) >= 10 else list(sorted_consumptions)
        }
    
    def get_abnormal_users(self, df: pd.DataFrame) -> Dict:
        if df is None or df.empty:
            return {"night_high_users": [], "low_users": [], "zero_users": []}
        
        valid_data = df[(df['check'] == 1) & (df['单位时间用水'].notna())]
        
        night_data = valid_data[(valid_data['Hour'] >= 2) & (valid_data['Hour'] <= 5)]
        night_stats = night_data.groupby('HY_METER_NUMBER')['单位时间用水'].sum() / 1000
        
        total_stats = valid_data.groupby('HY_METER_NUMBER')['单位时间用水'].sum() / 1000
        
        night_high_users = night_stats[night_stats > 50].index.tolist()
        night_high_values = night_stats[night_stats > 50].values.tolist()
        
        low_users = total_stats[total_stats < 10].index.tolist()
        low_values = total_stats[total_stats < 10].values.tolist()
        
        zero_users = total_stats[total_stats == 0].index.tolist()
        
        return {
            "night_high_users": [(str(u), v) for u, v in zip(night_high_users, night_high_values)],
            "low_users": [(str(u), v) for u, v in zip(low_users, low_values)],
            "zero_users": [str(u) for u in zero_users],
            "total_abnormal": len(night_high_users) + len(low_users) + len(zero_users)
        }
    
    def get_hourly_by_month(self, df: pd.DataFrame, month: int) -> Dict:
        if df is None or df.empty:
            return {"hours": [], "values": []}
        
        valid_data = df[(df['check'] == 1) & (df['单位时间用水'].notna()) & (df['Month'] == month)]
        
        hours = list(range(24))
        values = []
        for h in hours:
            hour_data = valid_data[valid_data['Hour'] == h]
            val = hour_data['单位时间用水'].sum() / 1000
            values.append(val)
        
        return {
            "hours": hours,
            "values": values,
            "month": month
        }
    
    def get_daily_in_month(self, df: pd.DataFrame, month: int) -> Dict:
        if df is None or df.empty:
            return {"days": [], "values": []}
        
        valid_data = df[(df['check'] == 1) & (df['单位时间用水'].notna()) & (df['Month'] == month)]
        
        if valid_data.empty:
            return {"days": [], "values": [], "month": month}
        
        daily_stats = valid_data.groupby('Day')['单位时间用水'].sum() / 1000
        
        days = daily_stats.index.tolist()
        values = daily_stats.values.tolist()
        
        return {
            "days": days,
            "values": values,
            "month": month,
            "total": sum(values)
        }


class RealTimeSimulator:
    def __init__(self, df: pd.DataFrame = None):
        self.df = df
        self.current_index = 0
        self.speed = 1.0
        self.is_playing = False
        self.start_time = None
        self.current_time = None
        self.recent_data = []
    
    def set_data(self, df: pd.DataFrame):
        self.df = df
        if df is not None and not df.empty:
            self.df = self.df.sort_values('HY_TIME_STAMP').reset_index(drop=True)
            self.start_time = self.df['HY_TIME_STAMP'].iloc[0]
            self.current_time = self.start_time
            self.current_index = 0
    
    def step(self, steps: int = 100) -> Dict:
        if self.df is None or self.df.empty:
            return {"error": "没有数据"}
        
        end_index = min(self.current_index + steps, len(self.df))
        new_data = self.df.iloc[self.current_index:end_index].copy()
        
        if len(new_data) > 0:
            self.current_time = new_data['HY_TIME_STAMP'].iloc[-1]
            self.recent_data.extend(new_data.to_dict('records'))
        
        self.current_index = end_index
        
        valid_data = new_data[(new_data['check'] == 1) & (new_data['单位时间用水'].notna())]
        total_water = valid_data['单位时间用水'].sum() / 1000 if not valid_data.empty else 0
        
        active_users = new_data['HY_METER_NUMBER'].nunique()
        
        return {
            "current_time": self.current_time,
            "total_water_this_step": total_water,
            "active_users": active_users,
            "records_processed": len(new_data),
            "total_processed": self.current_index,
            "progress": self.current_index / len(self.df) * 100 if len(self.df) > 0 else 0
        }
    
    def get_current_stats(self) -> Dict:
        if self.df is None or self.df.empty:
            return {"error": "没有数据"}
        
        recent_df = pd.DataFrame(self.recent_data[-1000:] if len(self.recent_data) > 1000 else self.recent_data)
        
        if recent_df.empty:
            return {
                "current_time": self.current_time,
                "total_water": 0,
                "active_users": 0,
                "records_processed": self.current_index,
                "progress": self.current_index / len(self.df) * 100 if len(self.df) > 0 else 0
            }
        
        valid_data = recent_df[(recent_df['check'] == 1) & (recent_df['单位时间用水'].notna())]
        total_water = valid_data['单位时间用水'].sum() / 1000 if not valid_data.empty else 0
        active_users = recent_df['HY_METER_NUMBER'].nunique()
        
        return {
            "current_time": self.current_time,
            "total_water": total_water,
            "active_users": active_users,
            "records_processed": self.current_index,
            "progress": self.current_index / len(self.df) * 100 if len(self.df) > 0 else 0
        }
    
    def reset(self):
        self.current_index = 0
        self.recent_data = []
        if self.df is not None and not self.df.empty:
            self.current_time = self.df['HY_TIME_STAMP'].iloc[0]
