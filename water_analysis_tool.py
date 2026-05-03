# -*- coding: utf-8 -*-
"""
水表和热力数据分析工具
整合功能：
1. 数据加载和预处理
2. 用水量预测（线性回归、多项式回归）
3. 异常检测（规则版）
4. 趋势分析增强（季节性、周期性分析）
5. 分析报告生成
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import datetime
import re
import copy
import os
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures
from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error
from sklearn.model_selection import train_test_split

plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False


class WaterDataAnalyzer:
    def __init__(self, data_dir=None):
        if data_dir is None:
            data_dir = os.path.join(os.path.dirname(__file__), '一整年数据分析')
        self.data_dir = data_dir
        self.df = None
        self.temp_df = None
        self.hourly_data = None
        self.daily_data = None
        self.monthly_data = None
        self.weekly_data = None
        self.user_stats = None
        self.results_dir = os.path.join(os.path.dirname(__file__), 'analysis_results')
        if not os.path.exists(self.results_dir):
            os.makedirs(self.results_dir)
        
    def load_and_preprocess_data(self, water_file=None, temp_file=None):
        print("正在加载和预处理数据...")
        
        if water_file is None:
            water_file = os.path.join(self.data_dir, 'FullData.xlsx')
        if temp_file is None:
            temp_file = os.path.join(self.data_dir, 'TempData.xlsx')
        
        if water_file.endswith('.csv'):
            self.df = pd.read_csv(water_file)
        else:
            self.df = pd.read_excel(water_file)
        
        print(f"原始数据行数: {len(self.df)}")
        print(f"用户数量: {self.df['HY_METER_NUMBER'].nunique()}")
        
        self.df["HY_TIME_STAMP"] = [self._handle_time(m) for m in self.df["HY_TIME_STAMP"]]
        self.df = self.df.dropna(subset=['HY_TIME_STAMP'])
        
        endData = datetime.datetime.strptime("2017-11-1 23:59:00", "%Y-%m-%d %H:%M:%S")
        timeLimit = self.df["HY_TIME_STAMP"] < endData
        ind = self.df[timeLimit].index
        self.df = self.df.loc[ind, :]
        
        self.df["TimeStamp"] = [m.timestamp() for m in self.df["HY_TIME_STAMP"]]
        self.df = self.df.sort_values(by=['HY_METER_NUMBER', 'HY_TIME_STAMP'], axis=0, ascending=True)
        self.df = self.df.reset_index(drop=True)
        
        self.df['Hour'] = [m.hour for m in self.df["HY_TIME_STAMP"]]
        self.df['Day'] = [m.day for m in self.df["HY_TIME_STAMP"]]
        self.df['Month'] = [m.month for m in self.df["HY_TIME_STAMP"]]
        self.df['Weekday'] = [m.weekday() for m in self.df["HY_TIME_STAMP"]]
        self.df['Date'] = [m.date() for m in self.df["HY_TIME_STAMP"]]
        
        df_copy = copy.deepcopy(self.df.groupby('HY_METER_NUMBER'))
        
        for user in df_copy:
            tempDf = user[1]
            ind = tempDf.index
            self.df.loc[ind, "单位时间用水"] = tempDf['HY_ORG_VALUE'].rolling(2).apply(self._calc_water_diff)
            self.df.loc[ind, "check"] = tempDf['TimeStamp'].rolling(2).apply(self._check_time_interval)
        
        self.df = self.df[self.df['check'] == 1]
        self.df = self.df.dropna(subset=['单位时间用水'])
        
        print(f"处理后数据行数: {len(self.df)}")
        print(f"时间范围: {self.df['HY_TIME_STAMP'].min()} 到 {self.df['HY_TIME_STAMP'].max()}")
        
        self._aggregate_statistics()
        self._load_temperature_data(temp_file)
        
        print("数据加载和预处理完成！")
        return self.df
    
    def _handle_time(self, s):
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
    
    def _calc_water_diff(self, da):
        cha = da.iloc[1] - da.iloc[0]
        if cha < 0 or cha > 300:
            return 0
        else:
            return cha
    
    def _check_time_interval(self, da):
        cha = da.iloc[1] - da.iloc[0]
        if cha / 60 <= 90:
            return 1
        else:
            return 0
    
    def _aggregate_statistics(self):
        print("正在聚合统计数据...")
        
        self.hourly_data = self._get_hourly_stats()
        self.daily_data = self._get_daily_stats()
        self.monthly_data = self._get_monthly_stats()
        self.weekly_data = self._get_weekly_stats()
        self.user_stats = self._get_user_stats()
        
        print("统计数据聚合完成！")
    
    def _get_hourly_stats(self):
        hours = []
        for h in range(24):
            b1 = self.df["Hour"] == h
            b2 = self.df["check"] == 1
            ind = self.df[b1 & b2].index
            v = self.df.loc[ind, "单位时间用水"].sum() / 1000
            hours.append(v)
        return pd.DataFrame({'Hour': range(24), 'WaterUsage': hours})
    
    def _get_daily_stats(self):
        daily = self.df.groupby('Date')['单位时间用水'].sum() / 1000
        return pd.DataFrame({'Date': daily.index, 'WaterUsage': daily.values})
    
    def _get_monthly_stats(self):
        months = []
        for m in range(1, 13):
            b1 = self.df["Month"] == m
            b2 = self.df["check"] == 1
            ind = self.df[b1 & b2].index
            v = self.df.loc[ind, "单位时间用水"].sum() / 1000
            months.append(v)
        return pd.DataFrame({'Month': range(1, 13), 'WaterUsage': months})
    
    def _get_weekly_stats(self):
        weekdays = []
        for w in range(7):
            b1 = self.df["Weekday"] == w
            b2 = self.df["check"] == 1
            ind = self.df[b1 & b2].index
            v = self.df.loc[ind, "单位时间用水"].sum() / 1000
            weekdays.append(v)
        weekday_names = ['星期一', '星期二', '星期三', '星期四', '星期五', '星期六', '星期日']
        return pd.DataFrame({'Weekday': range(7), 'WeekdayName': weekday_names, 'WaterUsage': weekdays})
    
    def _get_user_stats(self):
        df_copy = copy.deepcopy(self.df.groupby('HY_METER_NUMBER'))
        user_stats = []
        
        for user in df_copy:
            tempDf = user[1]
            number = tempDf.iloc[0, 0]
            b3 = tempDf["check"] == 1
            ind = tempDf[b3].index
            total_usage = self.df.loc[ind, "单位时间用水"].sum() / 1000
            
            hourly_usage = tempDf.groupby('Hour')['单位时间用水'].sum() / 1000
            daily_usage = tempDf.groupby('Date')['单位时间用水'].sum() / 1000
            
            mean_daily = daily_usage.mean() if len(daily_usage) > 0 else 0
            std_daily = daily_usage.std() if len(daily_usage) > 0 else 0
            max_daily = daily_usage.max() if len(daily_usage) > 0 else 0
            min_daily = daily_usage.min() if len(daily_usage) > 0 else 0
            
            night_usage = tempDf[(tempDf['Hour'] >= 1) & (tempDf['Hour'] <= 5)]['单位时间用水'].sum() / 1000
            peak_usage = tempDf[(tempDf['Hour'] >= 18) & (tempDf['Hour'] <= 23)]['单位时间用水'].sum() / 1000
            
            user_stats.append({
                'UserID': number,
                'TotalUsage': total_usage,
                'MeanDaily': mean_daily,
                'StdDaily': std_daily,
                'MaxDaily': max_daily,
                'MinDaily': min_daily,
                'NightUsage': night_usage,
                'PeakUsage': peak_usage,
                'DataDays': len(daily_usage)
            })
        
        return pd.DataFrame(user_stats)
    
    def _load_temperature_data(self, temp_file):
        print("正在加载温度数据...")
        try:
            if temp_file.endswith('.csv'):
                self.temp_df = pd.read_csv(temp_file)
            else:
                self.temp_df = pd.read_excel(temp_file)
            print(f"温度数据加载完成，共 {len(self.temp_df)} 条记录")
        except Exception as e:
            print(f"温度数据加载失败: {e}")
            self.temp_df = None


class WaterUsagePredictor:
    def __init__(self, analyzer):
        self.analyzer = analyzer
        self.linear_model = None
        self.poly_model = None
        self.poly_features = None
        self.prediction_results = {}
        
    def prepare_features(self, data_type='daily'):
        print(f"正在准备 {data_type} 预测特征...")
        
        if data_type == 'daily':
            df = self.analyzer.daily_data.copy()
            df['Date'] = pd.to_datetime(df['Date'])
            df['DayOfYear'] = df['Date'].dt.dayofyear
            df['Month'] = df['Date'].dt.month
            df['Weekday'] = df['Date'].dt.weekday
            df['IsWeekend'] = (df['Weekday'] >= 5).astype(int)
            
            if self.analyzer.temp_df is not None and '温度' in self.analyzer.temp_df.columns:
                temp_df = self.analyzer.temp_df.copy()
                if '时间' in temp_df.columns:
                    temp_df['Date'] = pd.to_datetime(temp_df['时间']).dt.date
                    daily_temp = temp_df.groupby('Date')['温度'].mean().reset_index()
                    daily_temp['Date'] = pd.to_datetime(daily_temp['Date'])
                    df = pd.merge(df, daily_temp, on='Date', how='left')
                    df['Temperature'] = df['温度'].fillna(df['温度'].mean())
                else:
                    df['Temperature'] = 20
            else:
                df['Temperature'] = 20
            
            X = df[['DayOfYear', 'Month', 'Weekday', 'IsWeekend', 'Temperature']].values
            y = df['WaterUsage'].values
            
        elif data_type == 'monthly':
            df = self.analyzer.monthly_data.copy()
            df['Month_sin'] = np.sin(2 * np.pi * df['Month'] / 12)
            df['Month_cos'] = np.cos(2 * np.pi * df['Month'] / 12)
            
            avg_temp = {1: 0, 2: 3, 3: 10, 4: 16, 5: 22, 6: 26,
                       7: 28, 8: 27, 9: 22, 10: 15, 11: 7, 12: 2}
            df['Temperature'] = df['Month'].map(avg_temp)
            
            X = df[['Month', 'Month_sin', 'Month_cos', 'Temperature']].values
            y = df['WaterUsage'].values
            
        elif data_type == 'hourly':
            hourly_data = []
            for h in range(24):
                for m in range(1, 13):
                    mask = (self.analyzer.df['Hour'] == h) & (self.analyzer.df['Month'] == m)
                    usage = self.analyzer.df[mask]['单位时间用水'].sum() / 1000
                    hourly_data.append({
                        'Hour': h,
                        'Month': m,
                        'WaterUsage': usage
                    })
            
            df = pd.DataFrame(hourly_data)
            df['Hour_sin'] = np.sin(2 * np.pi * df['Hour'] / 24)
            df['Hour_cos'] = np.cos(2 * np.pi * df['Hour'] / 24)
            df['Month_sin'] = np.sin(2 * np.pi * df['Month'] / 12)
            df['Month_cos'] = np.cos(2 * np.pi * df['Month'] / 12)
            df['IsNight'] = ((df['Hour'] >= 0) & (df['Hour'] <= 6)).astype(int)
            df['IsPeak'] = ((df['Hour'] >= 18) & (df['Hour'] <= 23)).astype(int)
            
            avg_temp = {1: 0, 2: 3, 3: 10, 4: 16, 5: 22, 6: 26,
                       7: 28, 8: 27, 9: 22, 10: 15, 11: 7, 12: 2}
            df['Temperature'] = df['Month'].map(avg_temp)
            
            X = df[['Hour', 'Hour_sin', 'Hour_cos', 'Month', 'Month_sin', 
                    'Month_cos', 'IsNight', 'IsPeak', 'Temperature']].values
            y = df['WaterUsage'].values
        else:
            raise ValueError(f"不支持的数据类型: {data_type}")
        
        return X, y, df
    
    def train_linear_regression(self, X, y):
        print("正在训练线性回归模型...")
        
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        self.linear_model = LinearRegression()
        self.linear_model.fit(X_train, y_train)
        
        y_pred_train = self.linear_model.predict(X_train)
        y_pred_test = self.linear_model.predict(X_test)
        
        metrics = {
            'train_mse': mean_squared_error(y_train, y_pred_train),
            'train_rmse': np.sqrt(mean_squared_error(y_train, y_pred_train)),
            'train_mae': mean_absolute_error(y_train, y_pred_train),
            'train_r2': r2_score(y_train, y_pred_train),
            'test_mse': mean_squared_error(y_test, y_pred_test),
            'test_rmse': np.sqrt(mean_squared_error(y_test, y_pred_test)),
            'test_mae': mean_absolute_error(y_test, y_pred_test),
            'test_r2': r2_score(y_test, y_pred_test),
            'coefficients': self.linear_model.coef_,
            'intercept': self.linear_model.intercept_
        }
        
        print(f"线性回归 - 训练集 R2: {metrics['train_r2']:.4f}")
        print(f"线性回归 - 测试集 R2: {metrics['test_r2']:.4f}")
        print(f"线性回归 - 测试集 RMSE: {metrics['test_rmse']:.4f}")
        
        return metrics, y_pred_train, y_pred_test, X_train, X_test, y_train, y_test
    
    def train_polynomial_regression(self, X, y, degree=2):
        print(f"正在训练 {degree} 次多项式回归模型...")
        
        self.poly_features = PolynomialFeatures(degree=degree, include_bias=False)
        X_poly = self.poly_features.fit_transform(X)
        
        X_train, X_test, y_train, y_test = train_test_split(X_poly, y, test_size=0.2, random_state=42)
        
        self.poly_model = LinearRegression()
        self.poly_model.fit(X_train, y_train)
        
        y_pred_train = self.poly_model.predict(X_train)
        y_pred_test = self.poly_model.predict(X_test)
        
        metrics = {
            'degree': degree,
            'train_mse': mean_squared_error(y_train, y_pred_train),
            'train_rmse': np.sqrt(mean_squared_error(y_train, y_pred_train)),
            'train_mae': mean_absolute_error(y_train, y_pred_train),
            'train_r2': r2_score(y_train, y_pred_train),
            'test_mse': mean_squared_error(y_test, y_pred_test),
            'test_rmse': np.sqrt(mean_squared_error(y_test, y_pred_test)),
            'test_mae': mean_absolute_error(y_test, y_pred_test),
            'test_r2': r2_score(y_test, y_pred_test)
        }
        
        print(f"多项式回归({degree}次) - 训练集 R2: {metrics['train_r2']:.4f}")
        print(f"多项式回归({degree}次) - 测试集 R2: {metrics['test_r2']:.4f}")
        print(f"多项式回归({degree}次) - 测试集 RMSE: {metrics['test_rmse']:.4f}")
        
        return metrics, y_pred_train, y_pred_test, X_train, X_test, y_train, y_test
    
    def predict_future(self, future_periods=30, data_type='daily'):
        print(f"正在预测未来 {future_periods} 个周期的用水量...")
        
        X, y, df = self.prepare_features(data_type)
        
        linear_metrics, _, _, _, _, _, _ = self.train_linear_regression(X, y)
        poly_metrics, _, _, _, _, _, _ = self.train_polynomial_regression(X, y, degree=2)
        
        if data_type == 'daily':
            last_date = df['Date'].max()
            future_dates = [last_date + datetime.timedelta(days=i+1) for i in range(future_periods)]
            future_df = pd.DataFrame({'Date': future_dates})
            future_df['DayOfYear'] = future_df['Date'].dt.dayofyear
            future_df['Month'] = future_df['Date'].dt.month
            future_df['Weekday'] = future_df['Date'].dt.weekday
            future_df['IsWeekend'] = (future_df['Weekday'] >= 5).astype(int)
            future_df['Temperature'] = 20
            X_future = future_df[['DayOfYear', 'Month', 'Weekday', 'IsWeekend', 'Temperature']].values
            
        elif data_type == 'monthly':
            last_month = df['Month'].max()
            future_months = [(last_month + i) % 12 if (last_month + i) % 12 != 0 else 12 for i in range(1, future_periods + 1)]
            future_df = pd.DataFrame({'Month': future_months})
            future_df['Month_sin'] = np.sin(2 * np.pi * future_df['Month'] / 12)
            future_df['Month_cos'] = np.cos(2 * np.pi * future_df['Month'] / 12)
            avg_temp = {1: 0, 2: 3, 3: 10, 4: 16, 5: 22, 6: 26,
                       7: 28, 8: 27, 9: 22, 10: 15, 11: 7, 12: 2}
            future_df['Temperature'] = future_df['Month'].map(avg_temp)
            X_future = future_df[['Month', 'Month_sin', 'Month_cos', 'Temperature']].values
            
        else:
            raise ValueError(f"不支持的预测类型: {data_type}")
        
        linear_pred = self.linear_model.predict(X_future)
        
        X_future_poly = self.poly_features.transform(X_future)
        poly_pred = self.poly_model.predict(X_future_poly)
        
        future_df['Linear_Prediction'] = linear_pred
        future_df['Polynomial_Prediction'] = poly_pred
        
        self.prediction_results[data_type] = {
            'future_df': future_df,
            'linear_metrics': linear_metrics,
            'poly_metrics': poly_metrics,
            'historical_data': df,
            'X': X,
            'y': y
        }
        
        return future_df, linear_metrics, poly_metrics
    
    def plot_predictions(self, data_type='daily', save_path=None):
        print(f"正在绘制 {data_type} 预测图...")
        
        if data_type not in self.prediction_results:
            print(f"没有找到 {data_type} 的预测结果，请先运行 predict_future")
            return
        
        result = self.prediction_results[data_type]
        future_df = result['future_df']
        historical_df = result['historical_data']
        
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        
        ax1 = axes[0, 0]
        if data_type == 'daily' and 'Date' in historical_df.columns:
            ax1.plot(historical_df['Date'], historical_df['WaterUsage'], 'b-', label='历史数据', alpha=0.6)
            ax1.plot(future_df['Date'], future_df['Linear_Prediction'], 'r--', label='线性回归预测')
            ax1.plot(future_df['Date'], future_df['Polynomial_Prediction'], 'g--', label='多项式回归预测')
        else:
            ax1.plot(range(len(historical_df)), historical_df['WaterUsage'], 'b-', label='历史数据', alpha=0.6)
            ax1.plot(range(len(historical_df), len(historical_df) + len(future_df)), future_df['Linear_Prediction'], 'r--', label='线性回归预测')
            ax1.plot(range(len(historical_df), len(historical_df) + len(future_df)), future_df['Polynomial_Prediction'], 'g--', label='多项式回归预测')
        
        ax1.set_xlabel('时间')
        ax1.set_ylabel('用水量 (立方米)')
        ax1.set_title(f'{data_type}用水量预测对比')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        ax2 = axes[0, 1]
        models = ['线性回归', '多项式回归']
        r2_scores = [result['linear_metrics']['test_r2'], result['poly_metrics']['test_r2']]
        colors = ['#FF6B6B', '#4ECDC4']
        bars = ax2.bar(models, r2_scores, color=colors, alpha=0.7)
        ax2.set_ylabel('R² 决定系数')
        ax2.set_title('模型预测精度对比 (R²)')
        ax2.set_ylim(0, 1.1)
        for bar, score in zip(bars, r2_scores):
            ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.02, 
                    f'{score:.4f}', ha='center', va='bottom')
        
        ax3 = axes[1, 0]
        rmse_scores = [result['linear_metrics']['test_rmse'], result['poly_metrics']['test_rmse']]
        bars = ax3.bar(models, rmse_scores, color=colors, alpha=0.7)
        ax3.set_ylabel('RMSE (立方米)')
        ax3.set_title('模型预测误差对比 (RMSE)')
        for bar, score in zip(bars, rmse_scores):
            ax3.text(bar.get_x() + bar.get_width()/2, bar.get_height() * 1.02, 
                    f'{score:.4f}', ha='center', va='bottom')
        
        ax4 = axes[1, 1]
        mae_scores = [result['linear_metrics']['test_mae'], result['poly_metrics']['test_mae']]
        bars = ax4.bar(models, mae_scores, color=colors, alpha=0.7)
        ax4.set_ylabel('MAE (立方米)')
        ax4.set_title('模型预测平均绝对误差对比 (MAE)')
        for bar, score in zip(bars, mae_scores):
            ax4.text(bar.get_x() + bar.get_width()/2, bar.get_height() * 1.02, 
                    f'{score:.4f}', ha='center', va='bottom')
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            print(f"预测图表已保存到: {save_path}")
        
        plt.close()
        
        return fig


class AnomalyDetector:
    def __init__(self, analyzer):
        self.analyzer = analyzer
        self.anomaly_results = {}
        
    def detect_empty_house(self, threshold=10):
        print("正在检测疑似空户...")
        
        user_stats = self.analyzer.user_stats.copy()
        empty_houses = user_stats[user_stats['TotalUsage'] < threshold]
        
        print(f"检测到 {len(empty_houses)} 户疑似空户（全年用水量 < {threshold} 立方米）")
        print(f"疑似空户列表: {list(empty_houses['UserID'].values)}")
        
        self.anomaly_results['empty_houses'] = empty_houses
        return empty_houses
    
    def detect_sudden_surge(self, std_multiplier=3, consecutive_days=3):
        print("正在检测用水量突增异常...")
        
        df_copy = copy.deepcopy(self.analyzer.df.groupby('HY_METER_NUMBER'))
        surge_users = []
        
        for user in df_copy:
            tempDf = user[1]
            user_id = tempDf.iloc[0, 0]
            
            daily_usage = tempDf.groupby('Date')['单位时间用水'].sum() / 1000
            
            if len(daily_usage) < 10:
                continue
            
            mean_usage = daily_usage.mean()
            std_usage = daily_usage.std()
            
            if std_usage == 0:
                continue
            
            threshold = mean_usage + std_multiplier * std_usage
            surge_days = daily_usage[daily_usage > threshold]
            
            if len(surge_days) >= consecutive_days:
                max_surge = surge_days.max()
                surge_ratio = max_surge / mean_usage if mean_usage > 0 else 0
                
                surge_users.append({
                    'UserID': user_id,
                    'MeanUsage': mean_usage,
                    'StdUsage': std_usage,
                    'Threshold': threshold,
                    'SurgeDays': len(surge_days),
                    'MaxSurge': max_surge,
                    'SurgeRatio': surge_ratio
                })
        
        surge_df = pd.DataFrame(surge_users)
        print(f"检测到 {len(surge_df)} 户存在用水量突增异常")
        
        self.anomaly_results['sudden_surge'] = surge_df
        return surge_df
    
    def detect_low_usage_users(self, percentile=10):
        print("正在检测低用水量用户...")
        
        user_stats = self.analyzer.user_stats.copy()
        threshold = np.percentile(user_stats['TotalUsage'], percentile)
        
        low_usage_users = user_stats[user_stats['TotalUsage'] <= threshold]
        
        print(f"检测到 {len(low_usage_users)} 户为低用水量用户（最低 {percentile}%）")
        print(f"低用水量阈值: {threshold:.2f} 立方米")
        
        self.anomaly_results['low_usage'] = low_usage_users
        return low_usage_users
    
    def detect_high_usage_users(self, percentile=90):
        print("正在检测高用水量用户...")
        
        user_stats = self.analyzer.user_stats.copy()
        threshold = np.percentile(user_stats['TotalUsage'], percentile)
        
        high_usage_users = user_stats[user_stats['TotalUsage'] >= threshold]
        
        print(f"检测到 {len(high_usage_users)} 户为高用水量用户（最高 {100-percentile}%）")
        print(f"高用水量阈值: {threshold:.2f} 立方米")
        
        self.anomaly_results['high_usage'] = high_usage_users
        return high_usage_users
    
    def detect_night_anomaly(self, night_ratio_threshold=0.3):
        print("正在检测夜间用水异常...")
        
        user_stats = self.analyzer.user_stats.copy()
        user_stats['NightRatio'] = user_stats['NightUsage'] / user_stats['TotalUsage']
        
        night_anomaly = user_stats[
            (user_stats['NightRatio'] > night_ratio_threshold) & 
            (user_stats['TotalUsage'] > 1)
        ]
        
        print(f"检测到 {len(night_anomaly)} 户夜间用水比例异常（夜间用水占比 > {night_ratio_threshold*100}%）")
        
        self.anomaly_results['night_anomaly'] = night_anomaly
        return night_anomaly
    
    def detect_continuous_anomaly(self, std_multiplier=2, consecutive_periods=7):
        print("正在检测连续异常波动用户...")
        
        df_copy = copy.deepcopy(self.analyzer.df.groupby('HY_METER_NUMBER'))
        continuous_anomaly_users = []
        
        for user in df_copy:
            tempDf = user[1]
            user_id = tempDf.iloc[0, 0]
            
            daily_usage = tempDf.groupby('Date')['单位时间用水'].sum() / 1000
            
            if len(daily_usage) < 14:
                continue
            
            mean_usage = daily_usage.mean()
            std_usage = daily_usage.std()
            
            if std_usage == 0:
                continue
            
            high_threshold = mean_usage + std_multiplier * std_usage
            low_threshold = mean_usage - std_multiplier * std_usage
            
            abnormal_high = (daily_usage > high_threshold).astype(int)
            abnormal_low = (daily_usage < low_threshold).astype(int)
            
            max_consecutive_high = self._max_consecutive(abnormal_high.values)
            max_consecutive_low = self._max_consecutive(abnormal_low.values)
            
            if max_consecutive_high >= consecutive_periods or max_consecutive_low >= consecutive_periods:
                continuous_anomaly_users.append({
                    'UserID': user_id,
                    'MeanUsage': mean_usage,
                    'StdUsage': std_usage,
                    'MaxConsecutiveHigh': max_consecutive_high,
                    'MaxConsecutiveLow': max_consecutive_low,
                    'HighThreshold': high_threshold,
                    'LowThreshold': low_threshold
                })
        
        continuous_df = pd.DataFrame(continuous_anomaly_users)
        print(f"检测到 {len(continuous_df)} 户存在连续异常波动")
        
        self.anomaly_results['continuous_anomaly'] = continuous_df
        return continuous_df
    
    def _max_consecutive(self, arr):
        max_count = 0
        current_count = 0
        for val in arr:
            if val == 1:
                current_count += 1
                max_count = max(max_count, current_count)
            else:
                current_count = 0
        return max_count
    
    def generate_anomaly_report(self):
        print("正在生成异常检测报告...")
        
        report = []
        report.append("=" * 60)
        report.append("                    异常检测报告")
        report.append("=" * 60)
        report.append("")
        
        report.append("一、疑似空户检测")
        report.append("-" * 40)
        if 'empty_houses' in self.anomaly_results and len(self.anomaly_results['empty_houses']) > 0:
            empty = self.anomaly_results['empty_houses']
            report.append(f"检测到 {len(empty)} 户疑似空户（全年用水量 < 10 立方米）")
            report.append(f"用户列表: {list(empty['UserID'].values)}")
            report.append(f"平均用水量: {empty['TotalUsage'].mean():.4f} 立方米")
        else:
            report.append("未检测到疑似空户")
        report.append("")
        
        report.append("二、用水量突增异常")
        report.append("-" * 40)
        if 'sudden_surge' in self.anomaly_results and len(self.anomaly_results['sudden_surge']) > 0:
            surge = self.anomaly_results['sudden_surge']
            report.append(f"检测到 {len(surge)} 户存在用水量突增异常")
            report.append(f"平均突增比例: {surge['SurgeRatio'].mean():.2f} 倍")
            if len(surge) > 0:
                report.append(f"典型异常用户: {list(surge.head(5)['UserID'].values)}")
        else:
            report.append("未检测到用水量突增异常")
        report.append("")
        
        report.append("三、低用水量用户")
        report.append("-" * 40)
        if 'low_usage' in self.anomaly_results and len(self.anomaly_results['low_usage']) > 0:
            low = self.anomaly_results['low_usage']
            report.append(f"检测到 {len(low)} 户为低用水量用户（最低 10%）")
            report.append(f"用水量范围: {low['TotalUsage'].min():.2f} - {low['TotalUsage'].max():.2f} 立方米")
        else:
            report.append("未检测到低用水量用户")
        report.append("")
        
        report.append("四、高用水量用户")
        report.append("-" * 40)
        if 'high_usage' in self.anomaly_results and len(self.anomaly_results['high_usage']) > 0:
            high = self.anomaly_results['high_usage']
            report.append(f"检测到 {len(high)} 户为高用水量用户（最高 10%）")
            report.append(f"用水量范围: {high['TotalUsage'].min():.2f} - {high['TotalUsage'].max():.2f} 立方米")
            report.append(f"平均用水量: {high['TotalUsage'].mean():.2f} 立方米")
        else:
            report.append("未检测到高用水量用户")
        report.append("")
        
        report.append("五、夜间用水异常")
        report.append("-" * 40)
        if 'night_anomaly' in self.anomaly_results and len(self.anomaly_results['night_anomaly']) > 0:
            night = self.anomaly_results['night_anomaly']
            report.append(f"检测到 {len(night)} 户夜间用水比例异常（夜间用水占比 > 30%）")
            report.append(f"平均夜间用水占比: {night['NightRatio'].mean()*100:.1f}%")
        else:
            report.append("未检测到夜间用水异常")
        report.append("")
        
        report.append("六、连续异常波动")
        report.append("-" * 40)
        if 'continuous_anomaly' in self.anomaly_results and len(self.anomaly_results['continuous_anomaly']) > 0:
            cont = self.anomaly_results['continuous_anomaly']
            report.append(f"检测到 {len(cont)} 户存在连续异常波动")
            report.append(f"最多连续异常天数（高）: {cont['MaxConsecutiveHigh'].max()}")
            report.append(f"最多连续异常天数（低）: {cont['MaxConsecutiveLow'].max()}")
        else:
            report.append("未检测到连续异常波动")
        report.append("")
        
        report.append("=" * 60)
        report.append("                    报告结束")
        report.append("=" * 60)
        
        return "\n".join(report)
    
    def plot_anomaly_statistics(self, save_path=None):
        print("正在绘制异常检测统计图...")
        
        fig, axes = plt.subplots(2, 3, figsize=(18, 12))
        
        user_stats = self.analyzer.user_stats.copy()
        
        ax1 = axes[0, 0]
        ax1.hist(user_stats['TotalUsage'], bins=30, color='skyblue', edgecolor='black', alpha=0.7)
        ax1.axvline(x=10, color='red', linestyle='--', linewidth=2, label='空户阈值 (10 m³)')
        ax1.set_xlabel('全年用水量 (立方米)')
        ax1.set_ylabel('用户数量')
        ax1.set_title('用户全年用水量分布')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        ax2 = axes[0, 1]
        if 'empty_houses' in self.anomaly_results:
            empty = len(self.anomaly_results['empty_houses'])
            normal = len(user_stats) - empty
            ax2.pie([normal, empty], labels=['正常用户', '疑似空户'], 
                   colors=['#4ECDC4', '#FF6B6B'], autopct='%1.1f%%', startangle=90)
            ax2.set_title('疑似空户占比')
        else:
            ax2.text(0.5, 0.5, '无空户数据', ha='center', va='center')
            ax2.set_title('疑似空户占比')
        
        ax3 = axes[0, 2]
        if 'low_usage' in self.anomaly_results and 'high_usage' in self.anomaly_results:
            low = len(self.anomaly_results['low_usage'])
            high = len(self.anomaly_results['high_usage'])
            normal = len(user_stats) - low - high
            ax3.bar(['低用水量', '正常', '高用水量'], [low, normal, high], 
                   color=['#45B7D1', '#96CEB4', '#FFEAA7'], alpha=0.7)
            ax3.set_ylabel('用户数量')
            ax3.set_title('用户用水量等级分布')
        else:
            ax3.text(0.5, 0.5, '无数据', ha='center', va='center')
            ax3.set_title('用户用水量等级分布')
        
        ax4 = axes[1, 0]
        user_stats['NightRatio'] = user_stats['NightUsage'] / user_stats['TotalUsage']
        valid_users = user_stats[user_stats['TotalUsage'] > 0]
        ax4.hist(valid_users['NightRatio'] * 100, bins=20, color='purple', edgecolor='black', alpha=0.6)
        ax4.axvline(x=30, color='red', linestyle='--', linewidth=2, label='异常阈值 (30%)')
        ax4.set_xlabel('夜间用水占比 (%)')
        ax4.set_ylabel('用户数量')
        ax4.set_title('用户夜间用水比例分布')
        ax4.legend()
        ax4.grid(True, alpha=0.3)
        
        ax5 = axes[1, 1]
        anomaly_counts = {}
        if 'empty_houses' in self.anomaly_results:
            anomaly_counts['疑似空户'] = len(self.anomaly_results['empty_houses'])
        if 'sudden_surge' in self.anomaly_results:
            anomaly_counts['用水量突增'] = len(self.anomaly_results['sudden_surge'])
        if 'night_anomaly' in self.anomaly_results:
            anomaly_counts['夜间异常'] = len(self.anomaly_results['night_anomaly'])
        if 'continuous_anomaly' in self.anomaly_results:
            anomaly_counts['连续波动'] = len(self.anomaly_results['continuous_anomaly'])
        
        if anomaly_counts:
            colors = plt.cm.Set3(np.linspace(0, 1, len(anomaly_counts)))
            bars = ax5.bar(list(anomaly_counts.keys()), list(anomaly_counts.values()), 
                          color=colors, alpha=0.7)
            ax5.set_ylabel('用户数量')
            ax5.set_title('各类异常用户数量统计')
            plt.setp(ax5.get_xticklabels(), rotation=45, ha='right')
            for bar in bars:
                height = bar.get_height()
                ax5.text(bar.get_x() + bar.get_width()/2., height + 0.5,
                        f'{int(height)}', ha='center', va='bottom')
        else:
            ax5.text(0.5, 0.5, '无异常数据', ha='center', va='center')
            ax5.set_title('各类异常用户数量统计')
        
        ax6 = axes[1, 2]
        if 'sudden_surge' in self.anomaly_results and len(self.anomaly_results['sudden_surge']) > 0:
            surge = self.anomaly_results['sudden_surge']
            ax6.scatter(surge['MeanUsage'], surge['SurgeRatio'], 
                       c='red', s=50, alpha=0.6, edgecolors='black')
            ax6.set_xlabel('平均日用水量 (立方米)')
            ax6.set_ylabel('突增比例 (倍)')
            ax6.set_title('突增异常用户分布')
            ax6.grid(True, alpha=0.3)
        else:
            ax6.text(0.5, 0.5, '无突增数据', ha='center', va='center')
            ax6.set_title('突增异常用户分布')
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            print(f"异常检测图表已保存到: {save_path}")
        
        plt.close()
        
        return fig


class TrendAnalyzer:
    def __init__(self, analyzer):
        self.analyzer = analyzer
        self.trend_results = {}
        
    def analyze_seasonal_pattern(self):
        print("正在分析季节性规律...")
        
        monthly = self.analyzer.monthly_data.copy()
        
        spring_mask = monthly['Month'].isin([3, 4, 5])
        summer_mask = monthly['Month'].isin([6, 7, 8])
        autumn_mask = monthly['Month'].isin([9, 10, 11])
        winter_mask = monthly['Month'].isin([12, 1, 2])
        
        seasonal = {
            '春季': monthly[spring_mask]['WaterUsage'].sum(),
            '夏季': monthly[summer_mask]['WaterUsage'].sum(),
            '秋季': monthly[autumn_mask]['WaterUsage'].sum(),
            '冬季': monthly[winter_mask]['WaterUsage'].sum()
        }
        
        seasonal_df = pd.DataFrame({
            'Season': ['春季', '夏季', '秋季', '冬季'],
            'WaterUsage': [seasonal['春季'], seasonal['夏季'], seasonal['秋季'], seasonal['冬季']]
        })
        
        seasonal_df['Percentage'] = seasonal_df['WaterUsage'] / seasonal_df['WaterUsage'].sum() * 100
        
        print(f"季节性用水量分析:")
        print(f"春季: {seasonal['春季']:.2f} 立方米 ({seasonal_df.iloc[0]['Percentage']:.1f}%)")
        print(f"夏季: {seasonal['夏季']:.2f} 立方米 ({seasonal_df.iloc[1]['Percentage']:.1f}%)")
        print(f"秋季: {seasonal['秋季']:.2f} 立方米 ({seasonal_df.iloc[2]['Percentage']:.1f}%)")
        print(f"冬季: {seasonal['冬季']:.2f} 立方米 ({seasonal_df.iloc[3]['Percentage']:.1f}%)")
        
        max_season = seasonal_df.loc[seasonal_df['WaterUsage'].idxmax(), 'Season']
        min_season = seasonal_df.loc[seasonal_df['WaterUsage'].idxmin(), 'Season']
        
        print(f"用水量最高季节: {max_season}")
        print(f"用水量最低季节: {min_season}")
        
        self.trend_results['seasonal'] = seasonal_df
        self.trend_results['seasonal_raw'] = seasonal
        return seasonal_df
    
    def analyze_weekly_pattern(self):
        print("正在分析周规律（工作日vs周末）...")
        
        weekly = self.analyzer.weekly_data.copy()
        
        weekday_mask = weekly['Weekday'].isin([0, 1, 2, 3, 4])
        weekend_mask = weekly['Weekday'].isin([5, 6])
        
        weekday_total = weekly[weekday_mask]['WaterUsage'].sum()
        weekend_total = weekly[weekend_mask]['WaterUsage'].sum()
        
        weekday_avg = weekday_total / 5
        weekend_avg = weekend_total / 2
        
        print(f"工作日总用水量: {weekday_total:.2f} 立方米")
        print(f"周末总用水量: {weekend_total:.2f} 立方米")
        print(f"工作日平均用水量: {weekday_avg:.2f} 立方米/天")
        print(f"周末平均用水量: {weekend_avg:.2f} 立方米/天")
        
        if weekday_avg > 0:
            weekend_ratio = weekend_avg / weekday_avg
            print(f"周末/工作日用水比例: {weekend_ratio:.2f}")
        
        max_day = weekly.loc[weekly['WaterUsage'].idxmax(), 'WeekdayName']
        min_day = weekly.loc[weekly['WaterUsage'].idxmin(), 'WeekdayName']
        
        print(f"用水量最高日: {max_day}")
        print(f"用水量最低日: {min_day}")
        
        self.trend_results['weekly'] = {
            'weekday_total': weekday_total,
            'weekend_total': weekend_total,
            'weekday_avg': weekday_avg,
            'weekend_avg': weekend_avg,
            'max_day': max_day,
            'min_day': min_day,
            'weekly_data': weekly
        }
        return self.trend_results['weekly']
    
    def analyze_daily_pattern(self):
        print("正在分析日内用水规律...")
        
        hourly = self.analyzer.hourly_data.copy()
        
        morning_mask = hourly['Hour'].isin([6, 7, 8, 9])
        noon_mask = hourly['Hour'].isin([10, 11, 12, 13])
        afternoon_mask = hourly['Hour'].isin([14, 15, 16, 17])
        evening_mask = hourly['Hour'].isin([18, 19, 20, 21, 22, 23])
        night_mask = hourly['Hour'].isin([0, 1, 2, 3, 4, 5])
        
        time_periods = {
            '早晨 (6-9点)': hourly[morning_mask]['WaterUsage'].sum(),
            '中午 (10-13点)': hourly[noon_mask]['WaterUsage'].sum(),
            '下午 (14-17点)': hourly[afternoon_mask]['WaterUsage'].sum(),
            '晚上 (18-23点)': hourly[evening_mask]['WaterUsage'].sum(),
            '夜间 (0-5点)': hourly[night_mask]['WaterUsage'].sum()
        }
        
        total = sum(time_periods.values())
        
        print(f"日内各时段用水量分析:")
        for period, usage in time_periods.items():
            percentage = usage / total * 100 if total > 0 else 0
            print(f"{period}: {usage:.2f} 立方米 ({percentage:.1f}%)")
        
        peak_hour = hourly.loc[hourly['WaterUsage'].idxmax(), 'Hour']
        low_hour = hourly.loc[hourly['WaterUsage'].idxmin(), 'Hour']
        
        print(f"用水高峰时段: {peak_hour}:00")
        print(f"用水低谷时段: {low_hour}:00")
        
        evening_percentage = time_periods['晚上 (18-23点)'] / total * 100 if total > 0 else 0
        night_percentage = time_periods['夜间 (0-5点)'] / total * 100 if total > 0 else 0
        
        print(f"晚上时段用水占比: {evening_percentage:.1f}%")
        print(f"夜间时段用水占比: {night_percentage:.1f}%")
        
        self.trend_results['daily'] = {
            'time_periods': time_periods,
            'peak_hour': peak_hour,
            'low_hour': low_hour,
            'evening_percentage': evening_percentage,
            'night_percentage': night_percentage,
            'hourly_data': hourly
        }
        return self.trend_results['daily']
    
    def analyze_monthly_pattern(self):
        print("正在分析月度规律...")
        
        monthly = self.analyzer.monthly_data.copy()
        
        summer_months = monthly[monthly['Month'].isin([6, 7, 8])]['WaterUsage'].sum()
        winter_months = monthly[monthly['Month'].isin([12, 1, 2])]['WaterUsage'].sum()
        
        print(f"夏季(6-8月)总用水量: {summer_months:.2f} 立方米")
        print(f"冬季(12-2月)总用水量: {winter_months:.2f} 立方米")
        
        if winter_months > 0:
            summer_winter_ratio = summer_months / winter_months
            print(f"夏季/冬季用水比例: {summer_winter_ratio:.2f}")
        
        max_month = monthly.loc[monthly['WaterUsage'].idxmax(), 'Month']
        min_month = monthly.loc[monthly['WaterUsage'].idxmin(), 'Month']
        
        month_names = ['一月', '二月', '三月', '四月', '五月', '六月', 
                      '七月', '八月', '九月', '十月', '十一月', '十二月']
        
        print(f"用水量最高月份: {month_names[max_month-1]}")
        print(f"用水量最低月份: {month_names[min_month-1]}")
        
        self.trend_results['monthly'] = {
            'summer_months': summer_months,
            'winter_months': winter_months,
            'summer_winter_ratio': summer_months / winter_months if winter_months > 0 else 0,
            'max_month': max_month,
            'min_month': min_month,
            'monthly_data': monthly
        }
        return self.trend_results['monthly']
    
    def generate_trend_report(self):
        print("正在生成趋势分析报告...")
        
        report = []
        report.append("=" * 60)
        report.append("                    趋势分析报告")
        report.append("=" * 60)
        report.append("")
        
        report.append("一、季节性规律分析")
        report.append("-" * 40)
        if 'seasonal' in self.trend_results:
            seasonal = self.trend_results['seasonal']
            seasonal_raw = self.trend_results['seasonal_raw']
            report.append(f"春季用水量: {seasonal_raw['春季']:.2f} 立方米 ({seasonal.iloc[0]['Percentage']:.1f}%)")
            report.append(f"夏季用水量: {seasonal_raw['夏季']:.2f} 立方米 ({seasonal.iloc[1]['Percentage']:.1f}%)")
            report.append(f"秋季用水量: {seasonal_raw['秋季']:.2f} 立方米 ({seasonal.iloc[2]['Percentage']:.1f}%)")
            report.append(f"冬季用水量: {seasonal_raw['冬季']:.2f} 立方米 ({seasonal.iloc[3]['Percentage']:.1f}%)")
            report.append("")
            report.append("分析结论:")
            max_season = seasonal.loc[seasonal['WaterUsage'].idxmax(), 'Season']
            min_season = seasonal.loc[seasonal['WaterUsage'].idxmin(), 'Season']
            report.append(f"- 用水量最高季节为{max_season}，最低季节为{min_season}")
            if max_season == '夏季':
                report.append("- 夏季用水量最高，可能与夏季洗浴、洗衣频繁有关")
            if min_season == '冬季':
                report.append("- 冬季用水量最低，可能与冬季洗浴频率降低有关")
        else:
            report.append("无季节性分析数据")
        report.append("")
        
        report.append("二、周规律分析（工作日vs周末）")
        report.append("-" * 40)
        if 'weekly' in self.trend_results:
            weekly = self.trend_results['weekly']
            report.append(f"工作日总用水量: {weekly['weekday_total']:.2f} 立方米")
            report.append(f"周末总用水量: {weekly['weekend_total']:.2f} 立方米")
            report.append(f"工作日平均用水量: {weekly['weekday_avg']:.2f} 立方米/天")
            report.append(f"周末平均用水量: {weekly['weekend_avg']:.2f} 立方米/天")
            report.append("")
            report.append("分析结论:")
            report.append(f"- 用水量最高日为{weekly['max_day']}，最低日为{weekly['min_day']}")
            if weekly['weekend_avg'] > weekly['weekday_avg']:
                report.append("- 周末用水量高于工作日，可能与居民周末在家时间更长有关")
            else:
                report.append("- 工作日用水量高于周末")
        else:
            report.append("无周规律分析数据")
        report.append("")
        
        report.append("三、日内用水规律分析")
        report.append("-" * 40)
        if 'daily' in self.trend_results:
            daily = self.trend_results['daily']
            report.append("各时段用水量分布:")
            for period, usage in daily['time_periods'].items():
                report.append(f"- {period}: {usage:.2f} 立方米")
            report.append("")
            report.append("分析结论:")
            report.append(f"- 用水高峰时段为{daily['peak_hour']}:00，低谷时段为{daily['low_hour']}:00")
            report.append(f"- 晚上(18-23点)用水占比: {daily['evening_percentage']:.1f}%")
            report.append(f"- 夜间(0-5点)用水占比: {daily['night_percentage']:.1f}%")
            if daily['evening_percentage'] > 40:
                report.append("- 晚上是主要用水时段，符合居民做饭、洗浴的生活规律")
        else:
            report.append("无日内规律分析数据")
        report.append("")
        
        report.append("四、月度规律分析")
        report.append("-" * 40)
        if 'monthly' in self.trend_results:
            monthly = self.trend_results['monthly']
            month_names = ['一月', '二月', '三月', '四月', '五月', '六月', 
                          '七月', '八月', '九月', '十月', '十一月', '十二月']
            report.append(f"夏季(6-8月)总用水量: {monthly['summer_months']:.2f} 立方米")
            report.append(f"冬季(12-2月)总用水量: {monthly['winter_months']:.2f} 立方米")
            report.append(f"夏季/冬季用水比例: {monthly['summer_winter_ratio']:.2f}")
            report.append("")
            report.append("分析结论:")
            report.append(f"- 用水量最高月份为{month_names[monthly['max_month']-1]}")
            report.append(f"- 用水量最低月份为{month_names[monthly['min_month']-1]}")
            if monthly['summer_winter_ratio'] > 1.5:
                report.append("- 夏季用水量明显高于冬季，呈现显著的季节性差异")
        else:
            report.append("无月度规律分析数据")
        report.append("")
        
        report.append("=" * 60)
        report.append("                    报告结束")
        report.append("=" * 60)
        
        return "\n".join(report)
    
    def plot_trend_analysis(self, save_path=None):
        print("正在绘制趋势分析图表...")
        
        fig, axes = plt.subplots(2, 3, figsize=(18, 12))
        
        ax1 = axes[0, 0]
        if 'seasonal' in self.trend_results:
            seasonal = self.trend_results['seasonal']
            colors = ['#98D8C8', '#F7DC6F', '#BB8FCE', '#85C1E9']
            bars = ax1.bar(seasonal['Season'], seasonal['WaterUsage'], color=colors, alpha=0.7)
            ax1.set_ylabel('用水量 (立方米)')
            ax1.set_title('季节性用水量分布')
            for bar, pct in zip(bars, seasonal['Percentage']):
                ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() * 1.02, 
                        f'{pct:.1f}%', ha='center', va='bottom')
        else:
            ax1.text(0.5, 0.5, '无数据', ha='center', va='center')
            ax1.set_title('季节性用水量分布')
        
        ax2 = axes[0, 1]
        if 'monthly' in self.trend_results:
            monthly = self.trend_results['monthly']['monthly_data']
            month_names = ['一', '二', '三', '四', '五', '六', '七', '八', '九', '十', '十一', '十二']
            ax2.plot(monthly['Month'], monthly['WaterUsage'], 'b-o', linewidth=2, markersize=8)
            ax2.fill_between(monthly['Month'], monthly['WaterUsage'], alpha=0.3, color='blue')
            ax2.set_xlabel('月份')
            ax2.set_ylabel('用水量 (立方米)')
            ax2.set_title('月度用水量趋势')
            ax2.set_xticks(range(1, 13))
            ax2.set_xticklabels([m + '月' for m in month_names])
            ax2.grid(True, alpha=0.3)
        else:
            ax2.text(0.5, 0.5, '无数据', ha='center', va='center')
            ax2.set_title('月度用水量趋势')
        
        ax3 = axes[0, 2]
        if 'weekly' in self.trend_results:
            weekly = self.trend_results['weekly']['weekly_data']
            colors = ['#E74C3C' if w >= 5 else '#3498DB' for w in weekly['Weekday']]
            bars = ax3.bar(weekly['WeekdayName'], weekly['WaterUsage'], color=colors, alpha=0.7)
            ax3.set_xlabel('星期')
            ax3.set_ylabel('用水量 (立方米)')
            ax3.set_title('周用水量分布（蓝色=工作日，红色=周末）')
            plt.setp(ax3.get_xticklabels(), rotation=45, ha='right')
            ax3.grid(True, alpha=0.3, axis='y')
        else:
            ax3.text(0.5, 0.5, '无数据', ha='center', va='center')
            ax3.set_title('周用水量分布')
        
        ax4 = axes[1, 0]
        if 'daily' in self.trend_results:
            hourly = self.trend_results['daily']['hourly_data']
            colors = []
            for h in hourly['Hour']:
                if 6 <= h <= 9:
                    colors.append('#F39C12')
                elif 10 <= h <= 17:
                    colors.append('#3498DB')
                elif 18 <= h <= 23:
                    colors.append('#E74C3C')
                else:
                    colors.append('#9B59B6')
            
            bars = ax4.bar(hourly['Hour'], hourly['WaterUsage'], color=colors, alpha=0.7)
            ax4.set_xlabel('小时')
            ax4.set_ylabel('用水量 (立方米)')
            ax4.set_title('24小时用水量分布')
            ax4.set_xticks(range(0, 24, 2))
            ax4.grid(True, alpha=0.3, axis='y')
            
            from matplotlib.patches import Patch
            legend_elements = [
                Patch(facecolor='#F39C12', label='早晨 (6-9)'),
                Patch(facecolor='#3498DB', label='白天 (10-17)'),
                Patch(facecolor='#E74C3C', label='晚上 (18-23)'),
                Patch(facecolor='#9B59B6', label='夜间 (0-5)')
            ]
            ax4.legend(handles=legend_elements, loc='upper left')
        else:
            ax4.text(0.5, 0.5, '无数据', ha='center', va='center')
            ax4.set_title('24小时用水量分布')
        
        ax5 = axes[1, 1]
        if 'seasonal' in self.trend_results:
            seasonal = self.trend_results['seasonal']
            colors = ['#98D8C8', '#F7DC6F', '#BB8FCE', '#85C1E9']
            wedges, texts, autotexts = ax5.pie(seasonal['WaterUsage'], 
                                                labels=seasonal['Season'],
                                                colors=colors, autopct='%1.1f%%',
                                                startangle=90, explode=[0.05]*4)
            ax5.set_title('各季节用水量占比')
        else:
            ax5.text(0.5, 0.5, '无数据', ha='center', va='center')
            ax5.set_title('各季节用水量占比')
        
        ax6 = axes[1, 2]
        if 'weekly' in self.trend_results:
            weekly = self.trend_results['weekly']
            labels = ['工作日平均', '周末平均']
            values = [weekly['weekday_avg'], weekly['weekend_avg']]
            colors = ['#3498DB', '#E74C3C']
            bars = ax6.bar(labels, values, color=colors, alpha=0.7)
            ax6.set_ylabel('平均用水量 (立方米/天)')
            ax6.set_title('工作日vs周末平均用水量对比')
            for bar, val in zip(bars, values):
                ax6.text(bar.get_x() + bar.get_width()/2, bar.get_height() * 1.02, 
                        f'{val:.2f}', ha='center', va='bottom')
        else:
            ax6.text(0.5, 0.5, '无数据', ha='center', va='center')
            ax6.set_title('工作日vs周末平均用水量对比')
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            print(f"趋势分析图表已保存到: {save_path}")
        
        plt.close()
        
        return fig


class ReportGenerator:
    def __init__(self, analyzer, predictor, anomaly_detector, trend_analyzer):
        self.analyzer = analyzer
        self.predictor = predictor
        self.anomaly_detector = anomaly_detector
        self.trend_analyzer = trend_analyzer
        self.results_dir = analyzer.results_dir
        
    def generate_full_report(self):
        print("正在生成完整分析报告...")
        
        report = []
        report.append("# 水表和热力数据分析报告")
        report.append("")
        report.append("## 一、数据概览")
        report.append("-" * 50)
        report.append("")
        
        if self.analyzer.df is not None:
            report.append(f"- 数据时间范围: {self.analyzer.df['HY_TIME_STAMP'].min()} 到 {self.analyzer.df['HY_TIME_STAMP'].max()}")
            report.append(f"- 总数据条数: {len(self.analyzer.df)}")
            report.append(f"- 用户数量: {self.analyzer.df['HY_METER_NUMBER'].nunique()}")
            report.append(f"- 总用水量: {self.analyzer.df['单位时间用水'].sum()/1000:.2f} 立方米")
        report.append("")
        
        report.append("## 二、用水量预测分析")
        report.append("-" * 50)
        report.append("")
        
        if 'daily' in self.predictor.prediction_results:
            result = self.predictor.prediction_results['daily']
            linear_metrics = result['linear_metrics']
            poly_metrics = result['poly_metrics']
            
            report.append("### 2.1 模型性能对比")
            report.append("")
            report.append("| 模型类型 | 训练集R² | 测试集R² | 测试集RMSE | 测试集MAE |")
            report.append("|----------|----------|----------|------------|-----------|")
            report.append(f"| 线性回归 | {linear_metrics['train_r2']:.4f} | {linear_metrics['test_r2']:.4f} | {linear_metrics['test_rmse']:.4f} | {linear_metrics['test_mae']:.4f} |")
            report.append(f"| 多项式回归 | {poly_metrics['train_r2']:.4f} | {poly_metrics['test_r2']:.4f} | {poly_metrics['test_rmse']:.4f} | {poly_metrics['test_mae']:.4f} |")
            report.append("")
            
            report.append("### 2.2 预测结论")
            report.append("")
            if poly_metrics['test_r2'] > linear_metrics['test_r2']:
                report.append("- 多项式回归模型表现优于线性回归模型")
            else:
                report.append("- 线性回归模型表现优于多项式回归模型")
            report.append(f"- 测试集 R² 决定系数: 线性回归 {linear_metrics['test_r2']:.4f}, 多项式回归 {poly_metrics['test_r2']:.4f}")
            report.append("")
        
        report.append("## 三、异常检测分析")
        report.append("-" * 50)
        report.append("")
        
        anomaly_report = self.anomaly_detector.generate_anomaly_report()
        report.append(anomaly_report)
        report.append("")
        
        report.append("## 四、趋势分析")
        report.append("-" * 50)
        report.append("")
        
        trend_report = self.trend_analyzer.generate_trend_report()
        report.append(trend_report)
        report.append("")
        
        return "\n".join(report)
    
    def save_report(self, report_content, filename="analysis_report.txt"):
        report_path = os.path.join(self.results_dir, filename)
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(report_content)
        print(f"报告已保存到: {report_path}")
        return report_path


def main():
    print("=" * 60)
    print("           水表和热力数据分析工具")
    print("=" * 60)
    print("")
    
    analyzer = WaterDataAnalyzer()
    analyzer.load_and_preprocess_data()
    print("")
    
    print("=" * 60)
    print("           第一部分：用水量预测分析")
    print("=" * 60)
    print("")
    
    predictor = WaterUsagePredictor(analyzer)
    
    future_df, linear_metrics, poly_metrics = predictor.predict_future(
        future_periods=30, data_type='daily'
    )
    
    prediction_plot_path = os.path.join(analyzer.results_dir, 'prediction_analysis.png')
    predictor.plot_predictions(data_type='daily', save_path=prediction_plot_path)
    print("")
    
    print("=" * 60)
    print("           第二部分：异常检测分析")
    print("=" * 60)
    print("")
    
    anomaly_detector = AnomalyDetector(analyzer)
    anomaly_detector.detect_empty_house(threshold=10)
    anomaly_detector.detect_sudden_surge(std_multiplier=3, consecutive_days=3)
    anomaly_detector.detect_low_usage_users(percentile=10)
    anomaly_detector.detect_high_usage_users(percentile=90)
    anomaly_detector.detect_night_anomaly(night_ratio_threshold=0.3)
    anomaly_detector.detect_continuous_anomaly(std_multiplier=2, consecutive_periods=7)
    
    anomaly_plot_path = os.path.join(analyzer.results_dir, 'anomaly_detection.png')
    anomaly_detector.plot_anomaly_statistics(save_path=anomaly_plot_path)
    print("")
    
    print("=" * 60)
    print("           第三部分：趋势分析增强")
    print("=" * 60)
    print("")
    
    trend_analyzer = TrendAnalyzer(analyzer)
    trend_analyzer.analyze_seasonal_pattern()
    trend_analyzer.analyze_weekly_pattern()
    trend_analyzer.analyze_daily_pattern()
    trend_analyzer.analyze_monthly_pattern()
    
    trend_plot_path = os.path.join(analyzer.results_dir, 'trend_analysis.png')
    trend_analyzer.plot_trend_analysis(save_path=trend_plot_path)
    print("")
    
    print("=" * 60)
    print("           第四部分：生成分析报告")
    print("=" * 60)
    print("")
    
    report_generator = ReportGenerator(analyzer, predictor, anomaly_detector, trend_analyzer)
    full_report = report_generator.generate_full_report()
    report_path = report_generator.save_report(full_report)
    
    print("")
    print("=" * 60)
    print("           分析完成！")
    print("=" * 60)
    print("")
    print("生成的结果文件:")
    print(f"- 分析报告: {report_path}")
    print(f"- 预测分析图: {prediction_plot_path}")
    print(f"- 异常检测图: {anomaly_plot_path}")
    print(f"- 趋势分析图: {trend_plot_path}")
    print("")
    print("所有结果保存在目录:", analyzer.results_dir)


if __name__ == "__main__":
    main()