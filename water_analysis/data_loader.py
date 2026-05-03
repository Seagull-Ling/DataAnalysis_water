import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import datetime
import re
import copy
import os
from .config import Config

plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False


class DataLoader:
    def __init__(self, water_data_path=None, temp_data_path=None):
        self.water_data_path = water_data_path or Config.WATER_DATA_PATH
        self.temp_data_path = temp_data_path or Config.TEMP_DATA_PATH
        self.water_df = None
        self.temp_df = None
        self.processed_df = None

    def load_water_data(self):
        print("正在加载用水数据...")
        try:
            if self.water_data_path.endswith('.csv'):
                self.water_df = pd.read_csv(self.water_data_path, encoding='utf-8')
            else:
                self.water_df = pd.read_excel(self.water_data_path)
            print(f"用水数据加载成功，共 {len(self.water_df)} 条记录")
            return self.water_df
        except Exception as e:
            print(f"加载用水数据失败: {e}")
            return None

    def load_temp_data(self):
        print("正在加载温度数据...")
        try:
            if self.temp_data_path.endswith('.csv'):
                self.temp_df = pd.read_csv(self.temp_data_path, encoding='utf-8')
            else:
                self.temp_df = pd.read_excel(self.temp_data_path)
            print(f"温度数据加载成功，共 {len(self.temp_df)} 条记录")
            return self.temp_df
        except Exception as e:
            print(f"加载温度数据失败: {e}")
            return None

    def parse_time(self, s):
        try:
            orgS = s
            isPM = s.find("下午") != -1
            isZheng = s.find(".00.00.") != -1
            s = re.sub(r"-1([67])", lambda m: "-201" + m.group(1), s)
            s = re.sub(r"月 ?", "", s)
            ind = s.rindex(".00.000")
            s = s[:ind]
            ind1 = s.rindex(" ")
            ind2 = s.rindex(".")

            if isPM:
                s = s[:ind1 + 1] + str(int(s[ind1 + 1:ind2]) + 12) + s[ind2:]
            if s[ind1 + 1:ind1 + 3] == "24":
                s = s.replace("24.", "12.")
            if isZheng:
                intstr = "%02d" % (int(s[ind1 + 1:ind2]) - 1)
                s = s[:ind1 + 1] + intstr + s[ind2:]
                s = s[:ind2 + 1] + "59"
            if isPM == False and s[ind1 + 1:ind1 + 3] == "12":
                s = s.replace("12.", "00.")

            timede = datetime.timedelta(hours=8)
            s = datetime.datetime.strptime(s, "%d-%m-%Y %H.%M") + timede
            return s
        except Exception as e:
            return np.NaN

    def process_water_data(self):
        if self.water_df is None:
            self.load_water_data()
            if self.water_df is None:
                return None

        print("正在处理用水数据...")
        df = self.water_df.copy()

        if 'HY_TIME_STAMP' in df.columns:
            df["HY_TIME_STAMP"] = [self.parse_time(m) for m in df["HY_TIME_STAMP"]]
            df = df.dropna(subset=['HY_TIME_STAMP'])

            endData = datetime.datetime.strptime("2017-11-1 23:59:00", "%Y-%m-%d %H:%M:%S")
            timeLimit = df["HY_TIME_STAMP"] < endData
            ind = df[timeLimit].index
            df = df.loc[ind, :]

            df["TimeStamp"] = [m.timestamp() for m in df["HY_TIME_STAMP"]]
            df = df.sort_values(by=['HY_METER_NUMBER', 'HY_TIME_STAMP'], axis=0, ascending=True)
            df = df.reset_index(drop=True)

            df['Hour'] = [m.hour for m in df["HY_TIME_STAMP"]]
            df['Day'] = [m.day for m in df["HY_TIME_STAMP"]]
            df['Month'] = [m.month for m in df["HY_TIME_STAMP"]]
            df['Weekday'] = [m.weekday() for m in df["HY_TIME_STAMP"]]
            df['Date'] = [m.date() for m in df["HY_TIME_STAMP"]]

            def func(da):
                cha = da.iloc[1] - da.iloc[0]
                if cha < 0 or cha > 300:
                    return 0
                else:
                    return cha

            def func2(da):
                cha = da.iloc[1] - da.iloc[0]
                if cha / 60 <= 90:
                    return 1
                else:
                    return 0

            df_copy = copy.deepcopy(df.groupby('HY_METER_NUMBER'))

            for user in df_copy:
                tempDf = user[1]
                ind = tempDf.index
                if len(tempDf) >= 2:
                    df.loc[ind, "单位时间用水"] = tempDf['HY_ORG_VALUE'].rolling(2).apply(func)
                    df.loc[ind, "check"] = tempDf['TimeStamp'].rolling(2).apply(func2)

            self.processed_df = df
            print(f"用水数据处理完成，共 {len(df)} 条有效记录")
            return df
        else:
            print("数据格式不兼容，缺少必要的列")
            return None

    def merge_with_temp(self):
        if self.processed_df is None:
            self.process_water_data()
            if self.processed_df is None:
                return None

        if self.temp_df is None:
            self.load_temp_data()

        if self.temp_df is None:
            print("温度数据不可用，跳过温度合并")
            return self.processed_df

        print("正在合并用水数据和温度数据...")
        try:
            temp_df = self.temp_df.copy()
            if '日期' in temp_df.columns and '温度' in temp_df.columns:
                temp_df['Date'] = pd.to_datetime(temp_df['日期']).dt.date
                temp_df = temp_df.rename(columns={'温度': 'Temperature'})
                temp_df = temp_df[['Date', 'Temperature']].drop_duplicates()

                merged_df = self.processed_df.merge(temp_df, on='Date', how='left')
                print(f"数据合并完成，温度数据匹配率: {merged_df['Temperature'].notna().sum() / len(merged_df) * 100:.2f}%")
                return merged_df
            else:
                print("温度数据格式不兼容，缺少必要的列")
                return self.processed_df
        except Exception as e:
            print(f"合并温度数据失败: {e}")
            return self.processed_df

    def get_daily_stats(self):
        if self.processed_df is None:
            self.process_water_data()
            if self.processed_df is None:
                return None

        print("正在计算每日统计数据...")
        df = self.processed_df.copy()
        valid_data = df[df['check'] == 1]

        has_temp = 'Temperature' in df.columns and df['Temperature'].notna().any()

        agg_dict = {
            '单位时间用水': ['sum', 'mean', 'count']
        }
        if has_temp:
            agg_dict['Temperature'] = 'first'

        daily_stats = valid_data.groupby('Date').agg(agg_dict).reset_index()

        if has_temp:
            daily_stats.columns = ['Date', 'TotalWater', 'AvgWaterPerHour', 'DataPoints', 'Temperature']
        else:
            daily_stats.columns = ['Date', 'TotalWater', 'AvgWaterPerHour', 'DataPoints']

        daily_stats['TotalWater'] = daily_stats['TotalWater'] / 1000
        daily_stats['AvgWaterPerHour'] = daily_stats['AvgWaterPerHour'] / 1000

        daily_stats['Year'] = [d.year for d in daily_stats['Date']]
        daily_stats['Month'] = [d.month for d in daily_stats['Date']]
        daily_stats['Weekday'] = [d.weekday() for d in daily_stats['Date']]

        print(f"每日统计数据计算完成，共 {len(daily_stats)} 天")
        return daily_stats

    def get_monthly_stats(self):
        if self.processed_df is None:
            self.process_water_data()
            if self.processed_df is None:
                return None

        print("正在计算每月统计数据...")
        df = self.processed_df.copy()
        valid_data = df[df['check'] == 1]

        monthly_stats = valid_data.groupby('Month').agg({
            '单位时间用水': ['sum', 'mean', 'count']
        }).reset_index()

        monthly_stats.columns = ['Month', 'TotalWater', 'AvgWaterPerHour', 'DataPoints']
        monthly_stats['TotalWater'] = monthly_stats['TotalWater'] / 1000
        monthly_stats['AvgWaterPerHour'] = monthly_stats['AvgWaterPerHour'] / 1000

        print(f"每月统计数据计算完成，共 {len(monthly_stats)} 个月")
        return monthly_stats

    def get_weekly_stats(self):
        if self.processed_df is None:
            self.process_water_data()
            if self.processed_df is None:
                return None

        print("正在计算每周统计数据...")
        df = self.processed_df.copy()
        valid_data = df[df['check'] == 1]

        weekly_stats = valid_data.groupby('Weekday').agg({
            '单位时间用水': ['sum', 'mean', 'count']
        }).reset_index()

        weekly_stats.columns = ['Weekday', 'TotalWater', 'AvgWaterPerHour', 'DataPoints']
        weekly_stats['TotalWater'] = weekly_stats['TotalWater'] / 1000
        weekly_stats['AvgWaterPerHour'] = weekly_stats['AvgWaterPerHour'] / 1000
        weekly_stats['WeekdayName'] = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']

        print(f"每周统计数据计算完成")
        return weekly_stats

    def get_hourly_stats(self):
        if self.processed_df is None:
            self.process_water_data()
            if self.processed_df is None:
                return None

        print("正在计算每小时统计数据...")
        df = self.processed_df.copy()
        valid_data = df[df['check'] == 1]

        hourly_stats = valid_data.groupby('Hour').agg({
            '单位时间用水': ['sum', 'mean', 'count']
        }).reset_index()

        hourly_stats.columns = ['Hour', 'TotalWater', 'AvgWaterPerHour', 'DataPoints']
        hourly_stats['TotalWater'] = hourly_stats['TotalWater'] / 1000
        hourly_stats['AvgWaterPerHour'] = hourly_stats['AvgWaterPerHour'] / 1000

        print(f"每小时统计数据计算完成")
        return hourly_stats

    def get_user_stats(self):
        if self.processed_df is None:
            self.process_water_data()
            if self.processed_df is None:
                return None

        print("正在计算用户统计数据...")
        df = self.processed_df.copy()
        valid_data = df[df['check'] == 1]

        user_stats = valid_data.groupby('HY_METER_NUMBER').agg({
            '单位时间用水': ['sum', 'mean', 'count', 'std'],
            'HY_TIME_STAMP': ['min', 'max']
        }).reset_index()

        user_stats.columns = ['UserID', 'TotalWater', 'AvgWaterPerHour', 'DataPoints', 'StdWater',
                               'FirstRecord', 'LastRecord']
        user_stats['TotalWater'] = user_stats['TotalWater'] / 1000
        user_stats['AvgWaterPerHour'] = user_stats['AvgWaterPerHour'] / 1000
        user_stats['StdWater'] = user_stats['StdWater'] / 1000

        print(f"用户统计数据计算完成，共 {len(user_stats)} 个用户")
        return user_stats


if __name__ == "__main__":
    loader = DataLoader()
    loader.process_water_data()
    daily_stats = loader.get_daily_stats()
    monthly_stats = loader.get_monthly_stats()
    weekly_stats = loader.get_weekly_stats()
    hourly_stats = loader.get_hourly_stats()
    user_stats = loader.get_user_stats()

    print("\n数据加载和预处理测试完成！")
    print(f"每日统计数据: {len(daily_stats)} 条")
    print(f"每月统计数据: {len(monthly_stats)} 条")
    print(f"每周统计数据: {len(weekly_stats)} 条")
    print(f"每小时统计数据: {len(hourly_stats)} 条")
    print(f"用户统计数据: {len(user_stats)} 条")
