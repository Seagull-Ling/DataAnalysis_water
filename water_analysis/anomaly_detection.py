import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import os
from .config import Config

plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False


class AnomalyDetector:
    def __init__(self, user_stats=None, processed_df=None, daily_stats=None):
        self.user_stats = user_stats
        self.processed_df = processed_df
        self.daily_stats = daily_stats
        self.anomaly_results = {}

    def detect_low_consumption_users(self, threshold=None):
        """检测全年用水量极低的疑似空户"""
        if self.user_stats is None:
            print("用户统计数据不可用")
            return None

        threshold = threshold or Config.ANOMALY_THRESHOLD_LOW
        print(f"\n正在检测疑似空户 (全年用水量 < {threshold} 立方米)...")

        low_consumption = self.user_stats[self.user_stats['TotalWater'] < threshold].copy()
        low_consumption = low_consumption.sort_values('TotalWater', ascending=True)

        zero_consumption = low_consumption[low_consumption['TotalWater'] <= 0]
        near_zero_consumption = low_consumption[(low_consumption['TotalWater'] > 0) & (low_consumption['TotalWater'] < threshold)]

        self.anomaly_results['low_consumption'] = {
            'all': low_consumption,
            'zero': zero_consumption,
            'near_zero': near_zero_consumption,
            'threshold': threshold
        }

        print(f"  发现疑似空户: {len(low_consumption)} 户")
        print(f"  零用水量用户: {len(zero_consumption)} 户")
        print(f"  低用水量用户 (0 < 用水量 < {threshold}): {len(near_zero_consumption)} 户")

        if len(low_consumption) > 0:
            print("\n  疑似空户列表 (前10户):")
            for _, row in low_consumption.head(10).iterrows():
                print(f"    用户ID: {row['UserID']}, 全年用水量: {row['TotalWater']:.4f} 立方米")

        return low_consumption

    def detect_spike_users(self, multiple_threshold=None):
        """检测用水量突然暴增的异常用户"""
        if self.processed_df is None:
            print("处理后的数据不可用")
            return None

        multiple_threshold = multiple_threshold or Config.ANOMALY_THRESHOLD_HIGH_MULTIPLE
        print(f"\n正在检测用水量暴增用户 (超过均值 {multiple_threshold} 倍以上)...")

        valid_data = self.processed_df[self.processed_df['check'] == 1].copy()
        if '单位时间用水' not in valid_data.columns:
            print("缺少单位时间用水量数据")
            return None

        user_hourly_stats = valid_data.groupby('HY_METER_NUMBER').agg({
            '单位时间用水': ['mean', 'std', 'max', 'count']
        }).reset_index()
        user_hourly_stats.columns = ['UserID', 'MeanWater', 'StdWater', 'MaxWater', 'DataPoints']

        user_hourly_stats['SpikeRatio'] = user_hourly_stats['MaxWater'] / (user_hourly_stats['MeanWater'] + 1e-6)

        spike_users = user_hourly_stats[user_hourly_stats['SpikeRatio'] > multiple_threshold].copy()
        spike_users = spike_users.sort_values('SpikeRatio', ascending=False)

        self.anomaly_results['spike_users'] = {
            'all': spike_users,
            'threshold': multiple_threshold,
            'user_hourly_stats': user_hourly_stats
        }

        print(f"  发现用水量暴增用户: {len(spike_users)} 户")

        if len(spike_users) > 0:
            print("\n  用水量暴增用户列表 (前10户):")
            for _, row in spike_users.head(10).iterrows():
                print(f"    用户ID: {row['UserID']}, 峰值/均值比: {row['SpikeRatio']:.2f}倍, "
                      f"最大值: {row['MaxWater']:.2f}升, 均值: {row['MeanWater']:.2f}升")

        return spike_users

    def detect_continuous_anomaly(self, continuous_days=None):
        """检测连续异常波动的用户"""
        if self.processed_df is None:
            print("处理后的数据不可用")
            return None

        continuous_days = continuous_days or Config.ANOMALY_CONTINUOUS_DAYS
        print(f"\n正在检测连续异常波动用户 (连续 {continuous_days} 天以上)...")

        valid_data = self.processed_df[self.processed_df['check'] == 1].copy()

        user_daily_stats = valid_data.groupby(['HY_METER_NUMBER', 'Date']).agg({
            '单位时间用水': 'sum'
        }).reset_index()
        user_daily_stats.columns = ['UserID', 'Date', 'DailyWater']
        user_daily_stats['DailyWater'] = user_daily_stats['DailyWater'] / 1000

        user_overall_stats = user_daily_stats.groupby('UserID').agg({
            'DailyWater': ['mean', 'std']
        }).reset_index()
        user_overall_stats.columns = ['UserID', 'MeanDaily', 'StdDaily']

        merged = user_daily_stats.merge(user_overall_stats, on='UserID', how='left')
        merged['IsHigh'] = merged['DailyWater'] > merged['MeanDaily'] + 2 * merged['StdDaily']
        merged['IsLow'] = merged['DailyWater'] < merged['MeanDaily'] - 2 * merged['StdDaily']
        merged['IsAnomaly'] = merged['IsHigh'] | merged['IsLow']

        continuous_anomaly_users = []

        for user_id, group in merged.groupby('UserID'):
            group = group.sort_values('Date')
            group['AnomalyBlock'] = (group['IsAnomaly'] != group['IsAnomaly'].shift(1)).cumsum()

            anomaly_blocks = group[group['IsAnomaly']].groupby('AnomalyBlock').agg({
                'Date': ['min', 'max', 'count'],
                'DailyWater': ['sum', 'mean']
            })

            for _, block in anomaly_blocks.iterrows():
                if block[('Date', 'count')] >= continuous_days:
                    continuous_anomaly_users.append({
                        'UserID': user_id,
                        'StartDate': block[('Date', 'min')],
                        'EndDate': block[('Date', 'max')],
                        'DurationDays': block[('Date', 'count')],
                        'TotalWater': block[('DailyWater', 'sum')],
                        'AvgWater': block[('DailyWater', 'mean')]
                    })

        continuous_anomaly_df = pd.DataFrame(continuous_anomaly_users)
        if not continuous_anomaly_df.empty:
            continuous_anomaly_df = continuous_anomaly_df.sort_values('DurationDays', ascending=False)

        self.anomaly_results['continuous_anomaly'] = {
            'all': continuous_anomaly_df,
            'threshold_days': continuous_days
        }

        print(f"  发现连续异常波动用户: {len(continuous_anomaly_df)} 个异常时段")

        if len(continuous_anomaly_df) > 0:
            print("\n  连续异常波动列表 (前10个):")
            for _, row in continuous_anomaly_df.head(10).iterrows():
                print(f"    用户ID: {row['UserID']}, 异常时段: {row['StartDate']} 至 {row['EndDate']}, "
                      f"持续天数: {row['DurationDays']}天, 日均用水量: {row['AvgWater']:.2f}立方米")

        return continuous_anomaly_df

    def detect_pattern_anomaly(self):
        """检测长期规律异常的用户"""
        if self.processed_df is None:
            print("处理后的数据不可用")
            return None

        print("\n正在检测长期规律异常用户...")

        valid_data = self.processed_df[self.processed_df['check'] == 1].copy()

        user_hourly_pattern = valid_data.groupby(['HY_METER_NUMBER', 'Hour']).agg({
            '单位时间用水': 'sum'
        }).reset_index()
        user_hourly_pattern.columns = ['UserID', 'Hour', 'HourlyWater']
        user_hourly_pattern['HourlyWater'] = user_hourly_pattern['HourlyWater'] / 1000

        overall_hourly_pattern = valid_data.groupby('Hour').agg({
            '单位时间用水': 'sum'
        }).reset_index()
        overall_hourly_pattern.columns = ['Hour', 'OverallHourlyWater']
        overall_hourly_pattern['OverallHourlyWater'] = overall_hourly_pattern['OverallHourlyWater'] / 1000
        overall_hourly_pattern['OverallRatio'] = (
            overall_hourly_pattern['OverallHourlyWater'] / overall_hourly_pattern['OverallHourlyWater'].sum()
        )

        pattern_anomalies = []

        for user_id, group in user_hourly_pattern.groupby('UserID'):
            user_total = group['HourlyWater'].sum()
            if user_total <= 0:
                continue

            group['UserRatio'] = group['HourlyWater'] / user_total

            merged = group.merge(overall_hourly_pattern[['Hour', 'OverallRatio']], on='Hour', how='left')
            merged['RatioDiff'] = abs(merged['UserRatio'] - merged['OverallRatio'])

            avg_diff = merged['RatioDiff'].mean()
            max_diff = merged['RatioDiff'].max()

            peak_hour_user = group.loc[group['HourlyWater'].idxmax(), 'Hour']
            peak_hour_overall = overall_hourly_pattern.loc[overall_hourly_pattern['OverallRatio'].idxmax(), 'Hour']

            night_hours = range(0, 6)
            night_ratio_user = group[group['Hour'].isin(night_hours)]['HourlyWater'].sum() / user_total
            night_ratio_overall = overall_hourly_pattern[overall_hourly_pattern['Hour'].isin(night_hours)]['OverallRatio'].sum()

            night_ratio_diff = abs(night_ratio_user - night_ratio_overall)

            if avg_diff > 0.05 or max_diff > 0.15 or night_ratio_diff > 0.1:
                pattern_anomalies.append({
                    'UserID': user_id,
                    'AvgPatternDiff': avg_diff,
                    'MaxPatternDiff': max_diff,
                    'UserPeakHour': peak_hour_user,
                    'OverallPeakHour': peak_hour_overall,
                    'NightRatioUser': night_ratio_user,
                    'NightRatioOverall': night_ratio_overall,
                    'NightRatioDiff': night_ratio_diff
                })

        pattern_anomalies_df = pd.DataFrame(pattern_anomalies)
        if not pattern_anomalies_df.empty:
            pattern_anomalies_df = pattern_anomalies_df.sort_values('MaxPatternDiff', ascending=False)

        self.anomaly_results['pattern_anomaly'] = {
            'all': pattern_anomalies_df,
            'overall_hourly_pattern': overall_hourly_pattern
        }

        print(f"  发现规律异常用户: {len(pattern_anomalies_df)} 户")

        if len(pattern_anomalies_df) > 0:
            print("\n  规律异常用户列表 (前10户):")
            for _, row in pattern_anomalies_df.head(10).iterrows():
                print(f"    用户ID: {row['UserID']}, 最大模式差异: {row['MaxPatternDiff']:.2%}, "
                      f"用户高峰时段: {row['UserPeakHour']}时, 夜间用水占比: {row['NightRatioUser']:.2%}")

        return pattern_anomalies_df

    def plot_anomaly_distribution(self, save_path=None):
        """绘制异常用户分布图"""
        print("\n正在绘制异常用户分布图...")

        fig, axes = plt.subplots(2, 2, figsize=(14, 12))

        if 'low_consumption' in self.anomaly_results:
            low_data = self.anomaly_results['low_consumption']
            ax = axes[0, 0]
            all_users = self.user_stats.copy()
            all_users['Category'] = '正常用户'
            all_users.loc[all_users['TotalWater'] < low_data['threshold'], 'Category'] = '疑似空户'

            category_counts = all_users['Category'].value_counts()
            colors = ['#4CAF50', '#FF5722']
            ax.pie(category_counts.values, labels=category_counts.index, autopct='%1.1f%%',
                   colors=colors, startangle=90)
            ax.set_title('疑似空户分布')

        if 'spike_users' in self.anomaly_results:
            spike_data = self.anomaly_results['spike_users']
            ax = axes[0, 1]
            user_stats = spike_data['user_hourly_stats']
            ax.scatter(user_stats['MeanWater'], user_stats['MaxWater'], alpha=0.6, c='blue')
            spike_users = spike_data['all']
            if len(spike_users) > 0:
                ax.scatter(spike_users['MeanWater'], spike_users['MaxWater'],
                          alpha=0.8, c='red', label='异常用户')
                ax.legend()
            ax.set_xlabel('平均每小时用水量 (升)')
            ax.set_ylabel('最大每小时用水量 (升)')
            ax.set_title('用水量峰值异常检测')
            ax.set_xscale('log')
            ax.set_yscale('log')
            ax.grid(True, alpha=0.3)

        if 'pattern_anomaly' in self.anomaly_results:
            pattern_data = self.anomaly_results['pattern_anomaly']
            ax = axes[1, 0]
            overall = pattern_data['overall_hourly_pattern']
            ax.bar(overall['Hour'], overall['OverallRatio'] * 100, alpha=0.7, label='整体平均')

            if len(pattern_data['all']) > 0:
                sample_user = pattern_data['all'].iloc[0]['UserID']
                user_pattern = None
                valid_data = self.processed_df[self.processed_df['check'] == 1]
                user_data = valid_data[valid_data['HY_METER_NUMBER'] == sample_user]
                if len(user_data) > 0:
                    user_hourly = user_data.groupby('Hour')['单位时间用水'].sum().reset_index()
                    user_hourly.columns = ['Hour', 'HourlyWater']
                    user_hourly['Ratio'] = user_hourly['HourlyWater'] / user_hourly['HourlyWater'].sum()
                    ax.plot(user_hourly['Hour'], user_hourly['Ratio'] * 100, 'r-o', label=f'异常用户{sample_user}')
                    ax.legend()

            ax.set_xlabel('小时')
            ax.set_ylabel('用水占比 (%)')
            ax.set_title('用水模式对比 (24小时分布)')
            ax.set_xticks(range(0, 24, 3))
            ax.grid(True, alpha=0.3)

        if 'continuous_anomaly' in self.anomaly_results:
            continuous_data = self.anomaly_results['continuous_anomaly']
            ax = axes[1, 1]
            if len(continuous_data['all']) > 0:
                duration_counts = continuous_data['all']['DurationDays'].value_counts().sort_index()
                ax.bar(range(len(duration_counts)), duration_counts.values, alpha=0.7, color='orange')
                ax.set_xticks(range(len(duration_counts)))
                ax.set_xticklabels([f'{d}天' for d in duration_counts.index])
                ax.set_xlabel('异常持续天数')
                ax.set_ylabel('用户数量')
                ax.set_title('连续异常波动持续天数分布')
            else:
                ax.text(0.5, 0.5, '无连续异常数据', ha='center', va='center', transform=ax.transAxes)
                ax.set_title('连续异常波动持续天数分布')

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            print(f"图表已保存到: {save_path}")

        return fig

    def run_full_anomaly_detection(self, save_figures=True):
        """运行完整的异常检测流程"""
        print("\n" + "=" * 60)
        print("开始异常检测分析")
        print("=" * 60)

        self.detect_low_consumption_users()
        self.detect_spike_users()
        self.detect_continuous_anomaly()
        self.detect_pattern_anomaly()

        if save_figures:
            fig_path = os.path.join(Config.FIGURE_DIR, 'anomaly_detection_summary.png')
            self.plot_anomaly_distribution(fig_path)

        print("\n" + "=" * 60)
        print("异常检测分析完成")
        print("=" * 60)

        summary = {
            'low_consumption_count': len(self.anomaly_results.get('low_consumption', {}).get('all', [])),
            'spike_users_count': len(self.anomaly_results.get('spike_users', {}).get('all', [])),
            'continuous_anomaly_count': len(self.anomaly_results.get('continuous_anomaly', {}).get('all', [])),
            'pattern_anomaly_count': len(self.anomaly_results.get('pattern_anomaly', {}).get('all', [])),
            'total_anomaly_users': len(set(
                list(self.anomaly_results.get('low_consumption', {}).get('all', pd.DataFrame()).get('UserID', [])) +
                list(self.anomaly_results.get('spike_users', {}).get('all', pd.DataFrame()).get('UserID', [])) +
                list(self.anomaly_results.get('pattern_anomaly', {}).get('all', pd.DataFrame()).get('UserID', []))
            ))
        }

        print(f"\n异常检测汇总:")
        print(f"  疑似空户: {summary['low_consumption_count']} 户")
        print(f"  用水量暴增: {summary['spike_users_count']} 户")
        print(f"  连续异常波动: {summary['continuous_anomaly_count']} 个时段")
        print(f"  规律异常: {summary['pattern_anomaly_count']} 户")

        return self.anomaly_results, summary


if __name__ == "__main__":
    Config.ensure_dirs()

    from data_loader import DataLoader
    loader = DataLoader()
    loader.process_water_data()
    user_stats = loader.get_user_stats()
    daily_stats = loader.get_daily_stats()

    detector = AnomalyDetector(
        user_stats=user_stats,
        processed_df=loader.processed_df,
        daily_stats=daily_stats
    )
    results, summary = detector.run_full_anomaly_detection()
