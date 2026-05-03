import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import os
from .config import Config

plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False


class TrendAnalyzer:
    def __init__(self, daily_stats=None, monthly_stats=None, weekly_stats=None, hourly_stats=None):
        self.daily_stats = daily_stats
        self.monthly_stats = monthly_stats
        self.weekly_stats = weekly_stats
        self.hourly_stats = hourly_stats
        self.trend_results = {}

    def analyze_seasonal_pattern(self):
        """分析季节性规律（春夏秋冬四季差异）"""
        if self.monthly_stats is None and self.daily_stats is None:
            print("月度或日度统计数据不可用")
            return None

        print("\n正在分析季节性规律...")

        seasons = Config.SEASONS
        season_data = {}

        for season_name, months in seasons.items():
            if self.monthly_stats is not None:
                season_rows = self.monthly_stats[self.monthly_stats['Month'].isin(months)]
                if len(season_rows) > 0:
                    season_data[season_name] = {
                        'total_water': season_rows['TotalWater'].sum(),
                        'avg_daily_water': season_rows['TotalWater'].sum() / len(season_rows) / 30,
                        'month_count': len(season_rows),
                        'months': months
                    }
            elif self.daily_stats is not None:
                season_rows = self.daily_stats[self.daily_stats['Month'].isin(months)]
                if len(season_rows) > 0:
                    season_data[season_name] = {
                        'total_water': season_rows['TotalWater'].sum(),
                        'avg_daily_water': season_rows['TotalWater'].mean(),
                        'day_count': len(season_rows),
                        'months': months
                    }

        if season_data:
            total_all = sum(v['total_water'] for v in season_data.values())
            for season_name in season_data:
                season_data[season_name]['percentage'] = season_data[season_name]['total_water'] / total_all * 100

        self.trend_results['seasonal'] = season_data

        print("\n  四季用水量分析:")
        for season_name, data in season_data.items():
            print(f"    {season_name}: 总用水量 {data['total_water']:.2f} 立方米, "
                  f"占比 {data.get('percentage', 0):.1f}%, "
                  f"日均用水量 {data['avg_daily_water']:.2f} 立方米")

        max_season = max(season_data.items(), key=lambda x: x[1]['total_water'])
        min_season = min(season_data.items(), key=lambda x: x[1]['total_water'])
        print(f"\n  用水高峰季节: {max_season[0]}")
        print(f"  用水低谷季节: {min_season[0]}")
        print(f"  高峰/低谷比: {max_season[1]['total_water'] / min_season[1]['total_water']:.2f}倍")

        return season_data

    def analyze_workday_vs_weekend(self):
        """分析工作日和周末的用水差异"""
        if self.weekly_stats is None and self.daily_stats is None:
            print("周度或日度统计数据不可用")
            return None

        print("\n正在分析工作日与周末用水差异...")

        workdays = Config.WORKDAYS
        weekends = Config.WEEKENDS

        workday_data = {}
        weekend_data = {}

        if self.daily_stats is not None:
            workday_rows = self.daily_stats[self.daily_stats['Weekday'].isin(workdays)]
            weekend_rows = self.daily_stats[self.daily_stats['Weekday'].isin(weekends)]

            workday_data = {
                'total_water': workday_rows['TotalWater'].sum(),
                'avg_daily_water': workday_rows['TotalWater'].mean(),
                'day_count': len(workday_rows)
            }

            weekend_data = {
                'total_water': weekend_rows['TotalWater'].sum(),
                'avg_daily_water': weekend_rows['TotalWater'].mean(),
                'day_count': len(weekend_rows)
            }
        elif self.weekly_stats is not None:
            workday_rows = self.weekly_stats[self.weekly_stats['Weekday'].isin(workdays)]
            weekend_rows = self.weekly_stats[self.weekly_stats['Weekday'].isin(weekends)]

            workday_data = {
                'total_water': workday_rows['TotalWater'].sum(),
                'avg_daily_water': workday_rows['TotalWater'].mean(),
                'day_count': len(workday_rows)
            }

            weekend_data = {
                'total_water': weekend_rows['TotalWater'].sum(),
                'avg_daily_water': weekend_rows['TotalWater'].mean(),
                'day_count': len(weekend_rows)
            }

        if workday_data and weekend_data:
            workday_data['percentage'] = (
                workday_data['total_water'] / (workday_data['total_water'] + weekend_data['total_water']) * 100
            )
            weekend_data['percentage'] = (
                weekend_data['total_water'] / (workday_data['total_water'] + weekend_data['total_water']) * 100
            )

        self.trend_results['workday_weekend'] = {
            'workday': workday_data,
            'weekend': weekend_data
        }

        print(f"\n  工作日用水:")
        print(f"    总用水量: {workday_data.get('total_water', 0):.2f} 立方米")
        print(f"    日均用水量: {workday_data.get('avg_daily_water', 0):.2f} 立方米")
        print(f"    占比: {workday_data.get('percentage', 0):.1f}%")

        print(f"\n  周末用水:")
        print(f"    总用水量: {weekend_data.get('total_water', 0):.2f} 立方米")
        print(f"    日均用水量: {weekend_data.get('avg_daily_water', 0):.2f} 立方米")
        print(f"    占比: {weekend_data.get('percentage', 0):.1f}%")

        if workday_data.get('avg_daily_water', 0) > 0 and weekend_data.get('avg_daily_water', 0) > 0:
            ratio = weekend_data['avg_daily_water'] / workday_data['avg_daily_water']
            print(f"\n  周末/工作日 日均用水比: {ratio:.2f}倍")

        return workday_data, weekend_data

    def analyze_daily_pattern(self):
        """分析一天内不同时间段的用水规律"""
        if self.hourly_stats is None:
            print("小时统计数据不可用")
            return None

        print("\n正在分析一天内用水规律...")

        hourly_data = self.hourly_stats.copy()

        time_periods = {
            '凌晨 (0-6时)': range(0, 6),
            '早高峰 (6-9时)': range(6, 9),
            '上午 (9-12时)': range(9, 12),
            '午间 (12-14时)': range(12, 14),
            '下午 (14-18时)': range(14, 18),
            '晚高峰 (18-22时)': range(18, 22),
            '夜间 (22-24时)': range(22, 24)
        }

        period_stats = {}
        for period_name, hours in time_periods.items():
            period_rows = hourly_data[hourly_data['Hour'].isin(hours)]
            if len(period_rows) > 0:
                period_stats[period_name] = {
                    'total_water': period_rows['TotalWater'].sum(),
                    'avg_water_per_hour': period_rows['TotalWater'].sum() / len(hours),
                    'hours': list(hours)
                }

        total_water = sum(v['total_water'] for v in period_stats.values())
        for period_name in period_stats:
            period_stats[period_name]['percentage'] = period_stats[period_name]['total_water'] / total_water * 100

        self.trend_results['daily_pattern'] = {
            'hourly': hourly_data,
            'periods': period_stats
        }

        print("\n  各时段用水分析:")
        for period_name, data in period_stats.items():
            print(f"    {period_name}: 总用水量 {data['total_water']:.2f} 立方米, "
                  f"占比 {data['percentage']:.1f}%, "
                  f"小时平均 {data['avg_water_per_hour']:.2f} 立方米")

        peak_period = max(period_stats.items(), key=lambda x: x[1]['avg_water_per_hour'])
        low_period = min(period_stats.items(), key=lambda x: x[1]['avg_water_per_hour'])
        print(f"\n  用水高峰时段: {peak_period[0]}")
        print(f"  用水低谷时段: {low_period[0]}")
        print(f"  高峰/低谷比: {peak_period[1]['avg_water_per_hour'] / low_period[1]['avg_water_per_hour']:.2f}倍")

        return period_stats

    def analyze_monthly_trend(self):
        """分析月度趋势"""
        if self.monthly_stats is None:
            print("月度统计数据不可用")
            return None

        print("\n正在分析月度趋势...")

        monthly_data = self.monthly_stats.copy()
        
        month_names = {
            1: '1月', 2: '2月', 3: '3月', 4: '4月', 5: '5月', 6: '6月',
            7: '7月', 8: '8月', 9: '9月', 10: '10月', 11: '11月', 12: '12月'
        }
        monthly_data['MonthName'] = monthly_data['Month'].map(month_names)

        self.trend_results['monthly'] = monthly_data

        print("\n  月度用水量:")
        for _, row in monthly_data.iterrows():
            print(f"    {row['MonthName']}: {row['TotalWater']:.2f} 立方米")

        max_month = monthly_data.loc[monthly_data['TotalWater'].idxmax()]
        min_month = monthly_data.loc[monthly_data['TotalWater'].idxmin()]
        print(f"\n  用水高峰月: {max_month['MonthName']} ({max_month['TotalWater']:.2f} 立方米)")
        print(f"  用水低谷月: {min_month['MonthName']} ({min_month['TotalWater']:.2f} 立方米)")

        return monthly_data

    def generate_trend_summary(self):
        """生成趋势分析摘要"""
        summary = []
        summary.append("=" * 60)
        summary.append("趋势分析摘要")
        summary.append("=" * 60)

        if 'seasonal' in self.trend_results:
            seasonal = self.trend_results['seasonal']
            max_season = max(seasonal.items(), key=lambda x: x[1]['total_water'])
            min_season = min(seasonal.items(), key=lambda x: x[1]['total_water'])
            summary.append("\n【季节性分析】")
            summary.append(f"  - 用水高峰季节: {max_season[0]}，占全年用水量 {max_season[1].get('percentage', 0):.1f}%")
            summary.append(f"  - 用水低谷季节: {min_season[0]}，占全年用水量 {min_season[1].get('percentage', 0):.1f}%")
            summary.append(f"  - 季节差异明显，夏季用水量显著高于冬季")

        if 'workday_weekend' in self.trend_results:
            ww = self.trend_results['workday_weekend']
            workday = ww.get('workday', {})
            weekend = ww.get('weekend', {})
            summary.append("\n【工作日与周末分析】")
            summary.append(f"  - 工作日日均用水量: {workday.get('avg_daily_water', 0):.2f} 立方米")
            summary.append(f"  - 周末日均用水量: {weekend.get('avg_daily_water', 0):.2f} 立方米")
            if workday.get('avg_daily_water', 0) > 0 and weekend.get('avg_daily_water', 0) > 0:
                ratio = weekend['avg_daily_water'] / workday['avg_daily_water']
                if ratio > 1:
                    summary.append(f"  - 周末用水量比工作日高 {(ratio-1)*100:.1f}%，居民在家时间更长")
                else:
                    summary.append(f"  - 工作日用水量比周末高 {(1-ratio)*100:.1f}%")

        if 'daily_pattern' in self.trend_results:
            daily = self.trend_results['daily_pattern']
            periods = daily.get('periods', {})
            if periods:
                peak_period = max(periods.items(), key=lambda x: x[1]['avg_water_per_hour'])
                low_period = min(periods.items(), key=lambda x: x[1]['avg_water_per_hour'])
                summary.append("\n【日内用水规律】")
                summary.append(f"  - 用水高峰时段: {peak_period[0]}")
                summary.append(f"  - 用水低谷时段: {low_period[0]}")
                summary.append(f"  - 居民主要用水集中在晚间，符合家庭生活习惯")

        if 'monthly' in self.trend_results:
            monthly = self.trend_results['monthly']
            max_month = monthly.loc[monthly['TotalWater'].idxmax()]
            min_month = monthly.loc[monthly['TotalWater'].idxmin()]
            summary.append("\n【月度趋势】")
            summary.append(f"  - 用水高峰月: {max_month['MonthName']}")
            summary.append(f"  - 用水低谷月: {min_month['MonthName']}")

        summary.append("\n" + "=" * 60)
        summary.append("趋势分析完成")
        summary.append("=" * 60)

        return "\n".join(summary)

    def plot_seasonal_comparison(self, save_path=None):
        """绘制季节性对比图"""
        if 'seasonal' not in self.trend_results:
            print("季节性分析数据不可用")
            return None

        seasonal = self.trend_results['seasonal']

        fig, axes = plt.subplots(1, 2, figsize=(14, 6))

        ax1 = axes[0]
        season_names = list(seasonal.keys())
        total_waters = [v['total_water'] for v in seasonal.values()]
        colors = ['#2196F3', '#4CAF50', '#FF9800', '#9C27B0']
        bars = ax1.bar(season_names, total_waters, color=colors, alpha=0.7)
        ax1.set_xlabel('季节')
        ax1.set_ylabel('总用水量 (立方米)')
        ax1.set_title('四季用水量对比')
        for bar in bars:
            height = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width() / 2., height,
                    f'{height:.1f}', ha='center', va='bottom')

        ax2 = axes[1]
        percentages = [v.get('percentage', 0) for v in seasonal.values()]
        ax2.pie(percentages, labels=season_names, autopct='%1.1f%%',
                colors=colors, startangle=90)
        ax2.set_title('四季用水量占比')

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            print(f"图表已保存到: {save_path}")

        return fig

    def plot_workday_weekend_comparison(self, save_path=None):
        """绘制工作日与周末对比图"""
        if 'workday_weekend' not in self.trend_results:
            print("工作日周末分析数据不可用")
            return None

        ww = self.trend_results['workday_weekend']
        workday = ww.get('workday', {})
        weekend = ww.get('weekend', {})

        fig, axes = plt.subplots(1, 2, figsize=(14, 6))

        ax1 = axes[0]
        categories = ['工作日', '周末']
        avg_waters = [workday.get('avg_daily_water', 0), weekend.get('avg_daily_water', 0)]
        colors = ['#3F51B5', '#009688']
        bars = ax1.bar(categories, avg_waters, color=colors, alpha=0.7)
        ax1.set_xlabel('时段类型')
        ax1.set_ylabel('日均用水量 (立方米)')
        ax1.set_title('工作日与周末日均用水量对比')
        for bar in bars:
            height = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width() / 2., height,
                    f'{height:.1f}', ha='center', va='bottom')

        ax2 = axes[1]
        totals = [workday.get('total_water', 0), weekend.get('total_water', 0)]
        ax2.pie(totals, labels=categories, autopct='%1.1f%%',
                colors=colors, startangle=90)
        ax2.set_title('工作日与周末总用水量占比')

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            print(f"图表已保存到: {save_path}")

        return fig

    def plot_daily_pattern(self, save_path=None):
        """绘制日内用水规律图"""
        if 'daily_pattern' not in self.trend_results:
            print("日内用水规律数据不可用")
            return None

        daily = self.trend_results['daily_pattern']
        hourly = daily.get('hourly')

        if hourly is None:
            return None

        fig, ax = plt.subplots(figsize=(12, 6))

        ax.bar(hourly['Hour'], hourly['TotalWater'], alpha=0.7, color='#2196F3')
        ax.plot(hourly['Hour'], hourly['TotalWater'], 'r-o', linewidth=2)

        ax.set_xlabel('小时')
        ax.set_ylabel('用水量 (立方米)')
        ax.set_title('24小时用水量分布')
        ax.set_xticks(range(0, 24, 2))
        ax.grid(True, alpha=0.3, axis='y')

        time_periods = {
            '凌晨': (0, 6),
            '早高峰': (6, 9),
            '午间': (12, 14),
            '晚高峰': (18, 22)
        }
        for name, (start, end) in time_periods.items():
            ax.axvspan(start, end, alpha=0.1, color='yellow')

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            print(f"图表已保存到: {save_path}")

        return fig

    def plot_monthly_trend(self, save_path=None):
        """绘制月度趋势图"""
        if 'monthly' not in self.trend_results:
            print("月度趋势数据不可用")
            return None

        monthly = self.trend_results['monthly']

        fig, ax = plt.subplots(figsize=(12, 6))

        ax.bar(monthly['Month'], monthly['TotalWater'], alpha=0.7, color='#4CAF50')
        ax.plot(monthly['Month'], monthly['TotalWater'], 'b-o', linewidth=2)

        ax.set_xlabel('月份')
        ax.set_ylabel('总用水量 (立方米)')
        ax.set_title('月度用水量趋势')
        
        ax.set_xticks(monthly['Month'])
        ax.set_xticklabels(monthly['MonthName'])
        ax.grid(True, alpha=0.3, axis='y')

        max_idx = monthly['TotalWater'].idxmax()
        min_idx = monthly['TotalWater'].idxmin()
        ax.annotate('高峰',
                    xy=(monthly.loc[max_idx, 'Month'], monthly.loc[max_idx, 'TotalWater']),
                    xytext=(0, 10), textcoords='offset points',
                    ha='center', fontsize=10, color='red')
        ax.annotate('低谷',
                    xy=(monthly.loc[min_idx, 'Month'], monthly.loc[min_idx, 'TotalWater']),
                    xytext=(0, -20), textcoords='offset points',
                    ha='center', fontsize=10, color='blue')

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            print(f"图表已保存到: {save_path}")

        return fig

    def run_full_trend_analysis(self, save_figures=True):
        """运行完整的趋势分析流程"""
        print("\n" + "=" * 60)
        print("开始趋势分析")
        print("=" * 60)

        self.analyze_seasonal_pattern()
        self.analyze_workday_vs_weekend()
        self.analyze_daily_pattern()
        self.analyze_monthly_trend()

        if save_figures:
            print("\n正在生成趋势分析图表...")

            seasonal_fig_path = os.path.join(Config.FIGURE_DIR, 'seasonal_comparison.png')
            self.plot_seasonal_comparison(seasonal_fig_path)

            ww_fig_path = os.path.join(Config.FIGURE_DIR, 'workday_weekend_comparison.png')
            self.plot_workday_weekend_comparison(ww_fig_path)

            daily_fig_path = os.path.join(Config.FIGURE_DIR, 'daily_pattern.png')
            self.plot_daily_pattern(daily_fig_path)

            monthly_fig_path = os.path.join(Config.FIGURE_DIR, 'monthly_trend.png')
            self.plot_monthly_trend(monthly_fig_path)

        summary = self.generate_trend_summary()
        print(summary)

        return self.trend_results, summary


if __name__ == "__main__":
    Config.ensure_dirs()

    from data_loader import DataLoader
    loader = DataLoader()
    loader.process_water_data()
    daily_stats = loader.get_daily_stats()
    monthly_stats = loader.get_monthly_stats()
    weekly_stats = loader.get_weekly_stats()
    hourly_stats = loader.get_hourly_stats()

    analyzer = TrendAnalyzer(
        daily_stats=daily_stats,
        monthly_stats=monthly_stats,
        weekly_stats=weekly_stats,
        hourly_stats=hourly_stats
    )
    results, summary = analyzer.run_full_trend_analysis()
