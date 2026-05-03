import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from sklearn.linear_model import LinearRegression
import os
from .config import Config

plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False


class CorrelationAnalyzer:
    def __init__(self, daily_stats=None, processed_df=None, user_stats=None):
        self.daily_stats = daily_stats
        self.processed_df = processed_df
        self.user_stats = user_stats
        self.correlation_results = {}

    def prepare_correlation_data(self):
        """准备相关性分析数据"""
        if self.daily_stats is None:
            print("日度统计数据不可用")
            return None

        corr_data = self.daily_stats.copy()

        if 'Temperature' in corr_data.columns:
            corr_data = corr_data.dropna(subset=['Temperature'])

        return corr_data

    def compute_correlation_matrix(self):
        """计算相关性矩阵"""
        corr_data = self.prepare_correlation_data()
        if corr_data is None:
            return None

        print("\n正在计算相关性矩阵...")

        numeric_cols = ['TotalWater', 'AvgWaterPerHour', 'DataPoints', 'Month', 'Weekday']
        if 'Temperature' in corr_data.columns:
            numeric_cols.append('Temperature')

        available_cols = [col for col in numeric_cols if col in corr_data.columns]
        corr_matrix = corr_data[available_cols].corr()

        self.correlation_results['correlation_matrix'] = corr_matrix

        print("\n  相关性矩阵:")
        print(corr_matrix.round(4))

        if 'Temperature' in corr_matrix.columns and 'TotalWater' in corr_matrix.columns:
            temp_water_corr = corr_matrix.loc['Temperature', 'TotalWater']
            print(f"\n  温度与用水量的相关性: {temp_water_corr:.4f}")
            if abs(temp_water_corr) > 0.5:
                print(f"    强相关 {'正' if temp_water_corr > 0 else '负'}")
            elif abs(temp_water_corr) > 0.3:
                print(f"    中等相关 {'正' if temp_water_corr > 0 else '负'}")
            else:
                print(f"    弱相关或无相关")

        return corr_matrix

    def analyze_temperature_water_relation(self):
        """分析温度与用水量的关系"""
        corr_data = self.prepare_correlation_data()
        if corr_data is None or 'Temperature' not in corr_data.columns:
            print("温度数据不可用")
            return None

        print("\n正在分析温度与用水量的关系...")

        temp_data = corr_data.dropna(subset=['Temperature', 'TotalWater'])

        if len(temp_data) < 10:
            print("温度数据不足，无法进行深入分析")
            return None

        X = temp_data[['Temperature']].values
        y = temp_data['TotalWater'].values

        model = LinearRegression()
        model.fit(X, y)
        y_pred = model.predict(X)

        slope, intercept, r_value, p_value, std_err = stats.linregress(
            temp_data['Temperature'], temp_data['TotalWater']
        )

        season_analysis = {}
        for season_name, months in Config.SEASONS.items():
            season_data = temp_data[temp_data['Month'].isin(months)]
            if len(season_data) >= 5:
                season_corr = season_data['Temperature'].corr(season_data['TotalWater'])
                season_analysis[season_name] = {
                    'correlation': season_corr,
                    'sample_count': len(season_data),
                    'avg_temp': season_data['Temperature'].mean(),
                    'avg_water': season_data['TotalWater'].mean()
                }

        self.correlation_results['temperature_water'] = {
            'correlation': r_value,
            'r_squared': r_value ** 2,
            'slope': slope,
            'intercept': intercept,
            'p_value': p_value,
            'season_analysis': season_analysis,
            'model': model,
            'X': X,
            'y': y,
            'y_pred': y_pred
        }

        print(f"\n  温度与用水量回归分析:")
        print(f"    相关系数 (R): {r_value:.4f}")
        print(f"    决定系数 (R²): {r_value**2:.4f}")
        print(f"    回归方程: 用水量 = {slope:.4f} * 温度 + {intercept:.4f}")
        print(f"    P值: {p_value:.4f}")
        print(f"    {'统计显著' if p_value < 0.05 else '统计不显著'} (p < 0.05)")

        if season_analysis:
            print(f"\n  各季节温度与用水量相关性:")
            for season, data in season_analysis.items():
                print(f"    {season}: 相关系数 {data['correlation']:.4f}, 样本数 {data['sample_count']}")

        return self.correlation_results['temperature_water']

    def analyze_monthly_correlation(self):
        """分析月份与用水量的关系"""
        if self.daily_stats is None:
            print("日度统计数据不可用")
            return None

        print("\n正在分析月份与用水量的关系...")

        monthly_agg = self.daily_stats.groupby('Month').agg({
            'TotalWater': ['mean', 'std', 'sum'],
            'Temperature': 'mean' if 'Temperature' in self.daily_stats.columns else None
        }).reset_index()

        monthly_agg.columns = ['Month', 'AvgDailyWater', 'StdDailyWater', 'TotalMonthWater', 'AvgTemperature']

        month_names = ['1月', '2月', '3月', '4月', '5月', '6月',
                       '7月', '8月', '9月', '10月', '11月', '12月']
        monthly_agg['MonthName'] = month_names

        self.correlation_results['monthly_correlation'] = monthly_agg

        print("\n  各月日均用水量:")
        for _, row in monthly_agg.iterrows():
            temp_str = f", 平均温度 {row['AvgTemperature']:.1f}℃" if pd.notna(row.get('AvgTemperature')) else ""
            print(f"    {row['MonthName']}: 日均 {row['AvgDailyWater']:.2f} 立方米{temp_str}")

        return monthly_agg

    def analyze_weekday_correlation(self):
        """分析星期与用水量的关系"""
        if self.daily_stats is None:
            print("日度统计数据不可用")
            return None

        print("\n正在分析星期与用水量的关系...")

        weekday_agg = self.daily_stats.groupby('Weekday').agg({
            'TotalWater': ['mean', 'std', 'sum', 'count']
        }).reset_index()

        weekday_agg.columns = ['Weekday', 'AvgDailyWater', 'StdDailyWater', 'TotalWater', 'DayCount']

        weekday_names = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
        weekday_agg['WeekdayName'] = weekday_names

        workdays = weekday_agg[weekday_agg['Weekday'].isin(Config.WORKDAYS)]
        weekends = weekday_agg[weekday_agg['Weekday'].isin(Config.WEEKENDS)]

        self.correlation_results['weekday_correlation'] = {
            'weekday_agg': weekday_agg,
            'workday_avg': workdays['AvgDailyWater'].mean() if len(workdays) > 0 else 0,
            'weekend_avg': weekends['AvgDailyWater'].mean() if len(weekends) > 0 else 0
        }

        print("\n  各周日均用水量:")
        for _, row in weekday_agg.iterrows():
            print(f"    {row['WeekdayName']}: 日均 {row['AvgDailyWater']:.2f} 立方米")

        if len(workdays) > 0 and len(weekends) > 0:
            workday_avg = workdays['AvgDailyWater'].mean()
            weekend_avg = weekends['AvgDailyWater'].mean()
            print(f"\n  工作日平均: {workday_avg:.2f} 立方米/天")
            print(f"  周末平均: {weekend_avg:.2f} 立方米/天")
            if weekend_avg > workday_avg:
                print(f"  周末比工作日高 {(weekend_avg - workday_avg)/workday_avg*100:.1f}%")
            else:
                print(f"  工作日比周末高 {(workday_avg - weekend_avg)/workday_avg*100:.1f}%")

        return weekday_agg

    def plot_correlation_heatmap(self, save_path=None):
        """绘制相关性热力图"""
        if 'correlation_matrix' not in self.correlation_results:
            self.compute_correlation_matrix()

        corr_matrix = self.correlation_results.get('correlation_matrix')
        if corr_matrix is None:
            print("相关性矩阵不可用")
            return None

        fig, ax = plt.subplots(figsize=(10, 8))

        mask = np.triu(np.ones_like(corr_matrix, dtype=bool))
        cmap = sns.diverging_palette(230, 20, as_cmap=True)

        sns.heatmap(corr_matrix, mask=mask, cmap=cmap, vmax=1, vmin=-1, center=0,
                    square=True, linewidths=.5, annot=True, fmt='.2f', ax=ax)

        ax.set_title('变量相关性热力图', fontsize=14)

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            print(f"图表已保存到: {save_path}")

        return fig

    def plot_temperature_water_scatter(self, save_path=None):
        """绘制温度与用水量散点图"""
        if 'temperature_water' not in self.correlation_results:
            self.analyze_temperature_water_relation()

        temp_water = self.correlation_results.get('temperature_water')
        if temp_water is None:
            print("温度与用水量分析数据不可用")
            return None

        fig, ax = plt.subplots(figsize=(12, 8))

        X = temp_water['X']
        y = temp_water['y']
        y_pred = temp_water['y_pred']

        ax.scatter(X, y, alpha=0.6, color='blue', label='实际数据')
        ax.plot(X, y_pred, 'r-', linewidth=2, label='回归拟合线')

        slope = temp_water['slope']
        intercept = temp_water['intercept']
        r_squared = temp_water['r_squared']

        equation = f'y = {slope:.4f}x + {intercept:.4f}'
        ax.text(0.05, 0.95, f'回归方程: {equation}\nR² = {r_squared:.4f}',
                transform=ax.transAxes, verticalalignment='top',
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

        ax.set_xlabel('温度 (℃)')
        ax.set_ylabel('日用水量 (立方米)')
        ax.set_title('温度与用水量关系分析')
        ax.legend()
        ax.grid(True, alpha=0.3)

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            print(f"图表已保存到: {save_path}")

        return fig

    def plot_monthly_trend_comparison(self, save_path=None):
        """绘制月度趋势对比图"""
        if 'monthly_correlation' not in self.correlation_results:
            self.analyze_monthly_correlation()

        monthly = self.correlation_results.get('monthly_correlation')
        if monthly is None:
            print("月度相关性数据不可用")
            return None

        fig, ax1 = plt.subplots(figsize=(12, 8))

        ax2 = ax1.twinx()

        bars = ax1.bar(monthly['Month'], monthly['AvgDailyWater'], color='#4CAF50', alpha=0.7, label='日均用水量')
        ax1.set_xlabel('月份')
        ax1.set_ylabel('日均用水量 (立方米)', color='#4CAF50')
        ax1.tick_params(axis='y', labelcolor='#4CAF50')
        ax1.set_xticks(range(1, 13))
        ax1.set_xticklabels(monthly['MonthName'])

        if 'AvgTemperature' in monthly.columns and monthly['AvgTemperature'].notna().any():
            line = ax2.plot(monthly['Month'], monthly['AvgTemperature'], 'r-o', linewidth=2, markersize=8, label='平均温度')
            ax2.set_ylabel('平均温度 (℃)', color='red')
            ax2.tick_params(axis='y', labelcolor='red')

        lines1, labels1 = ax1.get_legend_handles_labels()
        lines2, labels2 = ax2.get_legend_handles_labels()
        ax1.legend(lines1 + lines2, labels1 + labels2, loc='upper left')

        ax1.set_title('月度用水量与温度对比分析')

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            print(f"图表已保存到: {save_path}")

        return fig

    def plot_weekday_comparison(self, save_path=None):
        """绘制周几用水量对比图"""
        if 'weekday_correlation' not in self.correlation_results:
            self.analyze_weekday_correlation()

        weekday_data = self.correlation_results.get('weekday_correlation')
        if weekday_data is None:
            print("周几相关性数据不可用")
            return None

        weekday_agg = weekday_data['weekday_agg']

        fig, ax = plt.subplots(figsize=(12, 8))

        colors = ['#2196F3'] * 5 + ['#FF9800'] * 2
        bars = ax.bar(weekday_agg['WeekdayName'], weekday_agg['AvgDailyWater'], color=colors, alpha=0.7)

        for i, bar in enumerate(bars):
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2., height + 0.5,
                    f'{height:.1f}', ha='center', va='bottom', fontsize=10)

        workday_avg = weekday_data['workday_avg']
        weekend_avg = weekday_data['weekend_avg']

        ax.axhline(y=workday_avg, color='blue', linestyle='--', alpha=0.7,
                   label=f'工作日平均: {workday_avg:.1f}')
        ax.axhline(y=weekend_avg, color='orange', linestyle='--', alpha=0.7,
                   label=f'周末平均: {weekend_avg:.1f}')

        ax.set_xlabel('星期')
        ax.set_ylabel('日均用水量 (立方米)')
        ax.set_title('工作日与周末用水量对比')
        ax.legend()
        ax.grid(True, alpha=0.3, axis='y')

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            print(f"图表已保存到: {save_path}")

        return fig

    def generate_correlation_summary(self):
        """生成相关性分析摘要"""
        summary = []
        summary.append("=" * 60)
        summary.append("多变量关联分析摘要")
        summary.append("=" * 60)

        if 'correlation_matrix' in self.correlation_results:
            corr_matrix = self.correlation_results['correlation_matrix']
            summary.append("\n【相关性矩阵分析】")
            if 'Temperature' in corr_matrix.columns and 'TotalWater' in corr_matrix.columns:
                temp_corr = corr_matrix.loc['Temperature', 'TotalWater']
                summary.append(f"  - 温度与用水量相关系数: {temp_corr:.4f}")
                if abs(temp_corr) > 0.5:
                    summary.append(f"  - 结论: 强{'正' if temp_corr > 0 else '负'}相关")
                elif abs(temp_corr) > 0.3:
                    summary.append(f"  - 结论: 中等{'正' if temp_corr > 0 else '负'}相关")
                else:
                    summary.append(f"  - 结论: 弱相关或无显著相关性")

        if 'temperature_water' in self.correlation_results:
            temp_water = self.correlation_results['temperature_water']
            summary.append("\n【温度与用水量回归分析】")
            summary.append(f"  - 回归方程: 用水量 = {temp_water['slope']:.4f} * 温度 + {temp_water['intercept']:.4f}")
            summary.append(f"  - 决定系数 R²: {temp_water['r_squared']:.4f}")
            summary.append(f"  - P值: {temp_water['p_value']:.4f}")
            if temp_water['p_value'] < 0.05:
                summary.append(f"  - 结论: 温度对用水量的影响统计显著 (p < 0.05)")
            else:
                summary.append(f"  - 结论: 温度对用水量的影响统计不显著")

            season_analysis = temp_water.get('season_analysis', {})
            if season_analysis:
                summary.append("\n  季节性差异分析:")
                for season, data in season_analysis.items():
                    summary.append(f"    - {season}: 相关系数 {data['correlation']:.4f}")

        if 'weekday_correlation' in self.correlation_results:
            weekday_data = self.correlation_results['weekday_correlation']
            workday_avg = weekday_data.get('workday_avg', 0)
            weekend_avg = weekday_data.get('weekend_avg', 0)
            summary.append("\n【工作日与周末差异分析】")
            summary.append(f"  - 工作日日均用水量: {workday_avg:.2f} 立方米")
            summary.append(f"  - 周末日均用水量: {weekend_avg:.2f} 立方米")
            if workday_avg > 0:
                diff_pct = (weekend_avg - workday_avg) / workday_avg * 100
                if diff_pct > 0:
                    summary.append(f"  - 结论: 周末用水量比工作日高 {diff_pct:.1f}%，居民在家时间更长")
                else:
                    summary.append(f"  - 结论: 工作日用水量比周末高 {-diff_pct:.1f}%")

        summary.append("\n" + "=" * 60)
        summary.append("多变量关联分析完成")
        summary.append("=" * 60)

        return "\n".join(summary)

    def run_full_correlation_analysis(self, save_figures=True):
        """运行完整的相关性分析流程"""
        print("\n" + "=" * 60)
        print("开始多变量关联分析")
        print("=" * 60)

        self.compute_correlation_matrix()
        self.analyze_temperature_water_relation()
        self.analyze_monthly_correlation()
        self.analyze_weekday_correlation()

        if save_figures:
            print("\n正在生成关联分析图表...")

            heatmap_path = os.path.join(Config.FIGURE_DIR, 'correlation_heatmap.png')
            self.plot_correlation_heatmap(heatmap_path)

            scatter_path = os.path.join(Config.FIGURE_DIR, 'temperature_water_scatter.png')
            self.plot_temperature_water_scatter(scatter_path)

            monthly_path = os.path.join(Config.FIGURE_DIR, 'monthly_trend_comparison.png')
            self.plot_monthly_trend_comparison(monthly_path)

            weekday_path = os.path.join(Config.FIGURE_DIR, 'weekday_comparison.png')
            self.plot_weekday_comparison(weekday_path)

        summary = self.generate_correlation_summary()
        print(summary)

        return self.correlation_results, summary


if __name__ == "__main__":
    Config.ensure_dirs()

    from data_loader import DataLoader
    loader = DataLoader()
    loader.process_water_data()
    daily_stats = loader.get_daily_stats()
    user_stats = loader.get_user_stats()

    analyzer = CorrelationAnalyzer(
        daily_stats=daily_stats,
        processed_df=loader.processed_df,
        user_stats=user_stats
    )
    results, summary = analyzer.run_full_correlation_analysis()
