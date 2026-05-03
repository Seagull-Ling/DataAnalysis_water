import pandas as pd
import numpy as np
import datetime
import re
import os
from typing import Optional, Tuple, List, Dict


class DataProcessor:
    def __init__(self):
        self.df = None
        self.df_processed = None
        self.data_path = None
        
    def load_data(self, file_path: str) -> Tuple[bool, str]:
        if not os.path.exists(file_path):
            return False, f"文件不存在: {file_path}"
        
        try:
            if file_path.endswith('.csv'):
                self.df = pd.read_csv(file_path)
            elif file_path.endswith('.xlsx') or file_path.endswith('.xls'):
                self.df = pd.read_excel(file_path)
            else:
                return False, f"不支持的文件格式: {file_path}"
            
            self.data_path = file_path
            return True, f"数据加载成功，共 {len(self.df)} 条记录"
        except Exception as e:
            return False, f"加载数据失败: {str(e)}"
    
    def parse_time(self, time_str: str) -> Optional[datetime.datetime]:
        try:
            s = str(time_str)
            isPM = s.find("下午") != -1
            isZheng = s.find(".00.00.") != -1
            
            s = re.sub(r"-1([67])", lambda m: "-201" + m.group(1), s)
            s = re.sub(r"月 ?", "", s)
            
            ind = s.rindex(".00.000")
            s = s[:ind]
            ind1 = s.rindex(" ")
            ind2 = s.rindex(".")
            
            if isPM:
                s = s[:ind1+1] + str(int(s[ind1+1:ind2]) + 12) + s[ind2:]
            
            if s[ind1+1:ind1+3] == "24":
                s = s.replace("24.", "12.")
            
            if isZheng:
                intstr = "%02d" % (int(s[ind1 + 1:ind2]) - 1)
                s = s[:ind1 + 1] + intstr + s[ind2:]
                s = s[:ind2 + 1] + "59"
            
            if isPM == False and s[ind1+1:ind1+3] == "12":
                s = s.replace("12.", "00.")
            
            timede = datetime.timedelta(hours=8)
            s = datetime.datetime.strptime(s, "%d-%m-%Y %H.%M") + timede
            return s
        except:
            return np.NaN
    
    def preprocess_water_data(self, end_date: str = "2017-11-1 23:59:00") -> Tuple[bool, str]:
        if self.df is None:
            return False, "请先加载数据"
        
        try:
            if "HY_TIME_STAMP" not in self.df.columns:
                return False, "数据缺少 HY_TIME_STAMP 列"
            
            self.df["HY_TIME_STAMP"] = pd.to_datetime(
                [self.parse_time(m) for m in self.df["HY_TIME_STAMP"]],
                errors='coerce'
            )
            
            valid_time_mask = self.df["HY_TIME_STAMP"].notna()
            valid_count = valid_time_mask.sum()
            total_count = len(self.df)
            if valid_count < total_count:
                print(f"警告: 有 {total_count - valid_count} 条记录时间解析失败，已跳过")
            
            self.df = self.df[valid_time_mask].copy()
            
            endData = datetime.datetime.strptime(end_date, "%Y-%m-%d %H:%M:%S")
            timeLimit = self.df["HY_TIME_STAMP"] < endData
            self.df = self.df[timeLimit].copy()
            
            self.df["TimeStamp"] = self.df["HY_TIME_STAMP"].apply(lambda x: x.timestamp() if pd.notna(x) else np.nan)
            self.df = self.df.sort_values(by=['HY_METER_NUMBER', 'HY_TIME_STAMP'], axis=0, ascending=True)
            self.df = self.df.reset_index(drop=True)
            
            self.df['Hour'] = self.df["HY_TIME_STAMP"].dt.hour
            self.df['Day'] = self.df["HY_TIME_STAMP"].dt.day
            self.df['Month'] = self.df["HY_TIME_STAMP"].dt.month
            self.df['Weekday'] = self.df["HY_TIME_STAMP"].dt.weekday
            self.df['Date'] = self.df["HY_TIME_STAMP"].dt.date
            
            def func(da):
                if len(da) < 2:
                    return np.nan
                da_arr = np.array(da)
                cha = da_arr[1] - da_arr[0]
                if cha < 0 or cha > 300:
                    return 0
                else:
                    return cha
            
            def func2(da):
                if len(da) < 2:
                    return np.nan
                da_arr = np.array(da)
                cha = da_arr[1] - da_arr[0]
                if cha / 60 <= 90:
                    return 1
                else:
                    return 0
            
            df_copy = self.df.groupby('HY_METER_NUMBER')
            
            for name, group in df_copy:
                tempDf = group
                ind = tempDf.index
                if len(ind) >= 2:
                    self.df.loc[ind, "单位时间用水"] = tempDf['HY_ORG_VALUE'].rolling(2).apply(func)
                    self.df.loc[ind, "check"] = tempDf['TimeStamp'].rolling(2).apply(func2)
            
            self.df_processed = self.df.copy()
            
            return True, f"数据预处理完成，共 {len(self.df_processed)} 条有效记录"
        except Exception as e:
            import traceback
            traceback.print_exc()
            return False, f"预处理失败: {str(e)}"
    
    def get_user_list(self) -> List:
        if self.df_processed is None:
            return []
        return sorted(self.df_processed['HY_METER_NUMBER'].unique().tolist())
    
    def get_date_range(self) -> Tuple[Optional[datetime.date], Optional[datetime.date]]:
        if self.df_processed is None:
            return None, None
        return self.df_processed['Date'].min(), self.df_processed['Date'].max()
    
    def filter_data(self, start_date: datetime.date = None, 
                     end_date: datetime.date = None,
                     user_ids: List = None,
                     months: List[int] = None,
                     weekdays: List[int] = None,
                     hours: List[int] = None) -> pd.DataFrame:
        if self.df_processed is None:
            return pd.DataFrame()
        
        df = self.df_processed.copy()
        
        if start_date:
            df = df[df['Date'] >= start_date]
        if end_date:
            df = df[df['Date'] <= end_date]
        if user_ids:
            df = df[df['HY_METER_NUMBER'].isin(user_ids)]
        if months:
            df = df[df['Month'].isin(months)]
        if weekdays:
            df = df[df['Weekday'].isin(weekdays)]
        if hours:
            df = df[df['Hour'].isin(hours)]
        
        return df


class HeatDataProcessor:
    def __init__(self):
        self.df = None
    
    def load_heat_data(self, file_path: str) -> Tuple[bool, str]:
        if not os.path.exists(file_path):
            return False, f"文件不存在: {file_path}"
        
        try:
            if file_path.endswith('.csv'):
                self.df = pd.read_csv(file_path)
            elif file_path.endswith('.xlsx') or file_path.endswith('.xls'):
                self.df = pd.read_excel(file_path)
            else:
                return False, f"不支持的文件格式: {file_path}"
            
            return True, f"热力数据加载成功，共 {len(self.df)} 条记录"
        except Exception as e:
            return False, f"加载数据失败: {str(e)}"
    
    def analyze_heat_data(self, ReZhiBiao: float, Gongshui: float, HuiShui: float) -> Dict:
        if self.df is None:
            return {"error": "请先加载数据"}
        
        try:
            df = self.df.copy()
            
            df['理论流量 (m³/h)'] = np.nan
            df["流量 比"] = np.nan
            df["备注"] = ""
            
            notZero = df['房屋面积(㎡)'] != 0
            areaNotNull = df['房屋面积(㎡)'].notnull()
            ind1 = df[~(notZero & areaNotNull)].index
            df.loc[ind1, '备注'] = '无面积数据'
            
            stopHeat = df['客户状态'].str.match('停热', na=False)
            momentZero = df['瞬时流量 (m³/h)'] == 0
            ind2 = df[stopHeat & momentZero].index
            df.loc[ind2, '备注'] = '停热'
            
            shunNaN = df[df['瞬时流量 (m³/h)'].isnull()].index
            df.loc[shunNaN, '备注'] = "无瞬时流量"
            
            giveHeat = df['客户状态'].str.match('供热', na=False)
            ind3 = df[giveHeat & momentZero].index
            df.loc[ind3, '备注'] = '流量异常'
            
            geraterZeor = df['瞬时流量 (m³/h)'] > 0
            ind4 = df[stopHeat & geraterZeor].index
            df.loc[ind4, '备注'] = '存在偷热嫌疑'
            
            ind5 = df[(notZero & areaNotNull) & ~(stopHeat & momentZero)].index
            df.loc[ind5, '理论流量 (m³/h)'] = df.loc[ind5, '房屋面积(㎡)'].map(
                lambda x: (860 * 1e-6) * ReZhiBiao * x / (Gongshui - HuiShui)
            )
            df.loc[ind5, "流量 比"] = df.loc[ind5, '瞬时流量 (m³/h)'] / df.loc[ind5, '理论流量 (m³/h)']
            
            df['单元'] = df['客户地址'].str.split('-').map(lambda x: x[1] + '-' + x[2] if len(x) >= 3 else '未知')
            
            summary = {
                "total_users": len(df),
                "normal_users": len(df[(df['备注'] == '') | (df['备注'].isna())]),
                "abnormal_users": len(df[df['备注'] != '']),
                "no_area": len(df[df['备注'] == '无面积数据']),
                "stop_heat": len(df[df['备注'] == '停热']),
                "flow_abnormal": len(df[df['备注'] == '流量异常']),
                "steal_suspicion": len(df[df['备注'] == '存在偷热嫌疑']),
                "df": df
            }
            
            return summary
        except Exception as e:
            return {"error": f"分析失败: {str(e)}"}
