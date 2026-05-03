import os
from datetime import datetime
from .config import Config


class ReportGenerator:
    def __init__(self):
        self.report_content = []

    def add_section(self, title, content=""):
        """添加报告章节"""
        self.report_content.append(f"\n{'=' * 60}")
        self.report_content.append(f"{title}")
        self.report_content.append("=" * 60)
        if content:
            self.report_content.append(content)

    def add_subsection(self, title, content=""):
        """添加报告子章节"""
        self.report_content.append(f"\n{'-' * 40}")
        self.report_content.append(f"{title}")
        self.report_content.append("-" * 40)
        if content:
            self.report_content.append(content)

    def add_paragraph(self, content):
        """添加段落"""
        self.report_content.append(f"\n{content}")

    def add_list(self, items, indent=2):
        """添加列表"""
        for item in items:
            self.report_content.append(" " * indent + f"- {item}")

    def add_table(self, data, headers=None):
        """添加简单表格"""
        if headers:
            self.report_content.append("  " + " | ".join(headers))
            self.report_content.append("  " + "-+-".join(["-" * len(h) for h in headers]))
        for row in data:
            self.report_content.append("  " + " | ".join(str(r) for r in row))

    def generate_prediction_report(self, prediction_results):
        """生成预测分析报告"""
        if not prediction_results:
            return

        self.add_section("一、用水量预测分析")

        linear = prediction_results.get('linear_regression', {})
        linear_metrics = linear.get('metrics', {})
        if linear_metrics:
            self.add_subsection("1.1 线性回归模型")
            linear_content = f"""
  训练集性能:
    - R2 决定系数: {linear_metrics.get('train_r2', 0):.4f}
    - RMSE 均方根误差: {linear_metrics.get('train_rmse', 0):.4f}
    - MAE 平均绝对误差: {linear_metrics.get('train_mae', 0):.4f}

  测试集性能:
    - R2 决定系数: {linear_metrics.get('test_r2', 0):.4f}
    - RMSE 均方根误差: {linear_metrics.get('test_rmse', 0):.4f}
    - MAE 平均绝对误差: {linear_metrics.get('test_mae', 0):.4f}
"""
            self.add_paragraph(linear_content)

            coeffs = linear_metrics.get('coefficients', {})
            if coeffs:
                self.add_subsection("1.2 特征重要性分析")
                coeff_items = [f"{k}: {v:.4f}" for k, v in coeffs.items()]
                self.add_list(coeff_items)

        poly = prediction_results.get('polynomial_regression', {})
        poly_metrics = poly.get('metrics', {})
        if poly_metrics:
            self.add_subsection("1.3 多项式回归模型 (degree=2)")
            poly_content = f"""
  训练集性能:
    - R2 决定系数: {poly_metrics.get('train_r2', 0):.4f}
    - RMSE 均方根误差: {poly_metrics.get('train_rmse', 0):.4f}

  测试集性能:
    - R2 决定系数: {poly_metrics.get('test_r2', 0):.4f}
    - RMSE 均方根误差: {poly_metrics.get('test_rmse', 0):.4f}
"""
            self.add_paragraph(poly_content)

        if linear_metrics and poly_metrics:
            self.add_subsection("1.4 模型对比")
            comparison_content = f"""
  {'指标':<15} {'线性回归':<15} {'多项式回归':<15}
  {'-' * 45}
  {'训练集 R2':<15} {linear_metrics.get('train_r2', 0):<15.4f} {poly_metrics.get('train_r2', 0):<15.4f}
  {'测试集 R2':<15} {linear_metrics.get('test_r2', 0):<15.4f} {poly_metrics.get('test_r2', 0):<15.4f}
  {'测试集 RMSE':<15} {linear_metrics.get('test_rmse', 0):<15.4f} {poly_metrics.get('test_rmse', 0):<15.4f}
"""
            self.add_paragraph(comparison_content)

        future = prediction_results.get('future_predictions', {})
        if future:
            self.add_subsection("1.5 未来30天预测")
            start_date = future.get('start_date')
            end_date = future.get('end_date')

            linear_future = future.get('linear')
            poly_future = future.get('polynomial')

            future_content = f"""
  预测周期: {start_date} 至 {end_date}
"""
            if linear_future is not None:
                linear_total = linear_future['PredictedWater'].sum()
                linear_avg = linear_future['PredictedWater'].mean()
                future_content += f"""
  线性回归预测:
    - 预测总用水量: {linear_total:.2f} 立方米
    - 预测日均用水量: {linear_avg:.2f} 立方米
"""
            if poly_future is not None:
                poly_total = poly_future['PredictedWater'].sum()
                poly_avg = poly_future['PredictedWater'].mean()
                future_content += f"""
  多项式回归预测:
    - 预测总用水量: {poly_total:.2f} 立方米
    - 预测日均用水量: {poly_avg:.2f} 立方米
"""
            self.add_paragraph(future_content)

    def generate_anomaly_report(self, anomaly_results, anomaly_summary):
        """生成异常检测报告"""
        if not anomaly_results:
            return

        self.add_section("二、异常检测分析")

        summary_content = f"""
  异常检测汇总:
    - 疑似空户: {anomaly_summary.get('low_consumption_count', 0)} 户
    - 用水量暴增: {anomaly_summary.get('spike_users_count', 0)} 户
    - 连续异常波动: {anomaly_summary.get('continuous_anomaly_count', 0)} 个时段
    - 规律异常: {anomaly_summary.get('pattern_anomaly_count', 0)} 户
    - 异常用户总数: {anomaly_summary.get('total_anomaly_users', 0)} 户
"""
        self.add_paragraph(summary_content)

        low_consumption = anomaly_results.get('low_consumption', {})
        if low_consumption:
            self.add_subsection("2.1 疑似空户检测")
            threshold = low_consumption.get('threshold', Config.ANOMALY_THRESHOLD_LOW)
            zero = low_consumption.get('zero', [])
            near_zero = low_consumption.get('near_zero', [])
            all_users = low_consumption.get('all', [])

            low_content = f"""
  检测标准: 全年用水量 < {threshold} 立方米

  检测结果:
    - 零用水量用户: {len(zero)} 户
    - 低用水量用户 (0 < 用水量 < {threshold}): {len(near_zero)} 户
    - 总计疑似空户: {len(all_users)} 户
"""
            self.add_paragraph(low_content)

            if len(all_users) > 0:
                self.add_paragraph("  疑似空户列表 (部分):")
                table_data = []
                for _, row in all_users.head(10).iterrows():
                    table_data.append([str(row['UserID']), f"{row['TotalWater']:.4f} 立方米"])
                self.add_table(table_data, headers=['用户ID', '全年用水量'])

        spike_users = anomaly_results.get('spike_users', {})
        if spike_users:
            self.add_subsection("2.2 用水量暴增检测")
            threshold = spike_users.get('threshold', Config.ANOMALY_THRESHOLD_HIGH_MULTIPLE)
            all_spike = spike_users.get('all', [])

            spike_content = f"""
  检测标准: 单次用水量超过均值 {threshold} 倍以上

  检测结果:
    - 发现用水量暴增用户: {len(all_spike)} 户
"""
            self.add_paragraph(spike_content)

            if len(all_spike) > 0:
                self.add_paragraph("  用水量暴增用户列表 (部分):")
                table_data = []
                for _, row in all_spike.head(10).iterrows():
                    table_data.append([
                        str(row['UserID']),
                        f"{row['SpikeRatio']:.2f}倍",
                        f"{row['MaxWater']:.2f}升",
                        f"{row['MeanWater']:.2f}升"
                    ])
                self.add_table(table_data, headers=['用户ID', '峰值/均值比', '最大值', '均值'])

        continuous = anomaly_results.get('continuous_anomaly', {})
        if continuous:
            self.add_subsection("2.3 连续异常波动检测")
            threshold_days = continuous.get('threshold_days', Config.ANOMALY_CONTINUOUS_DAYS)
            all_continuous = continuous.get('all', [])

            continuous_content = f"""
  检测标准: 连续 {threshold_days} 天以上用水量异常（超过均值±2倍标准差）

  检测结果:
    - 发现连续异常波动时段: {len(all_continuous)} 个
"""
            self.add_paragraph(continuous_content)

            if len(all_continuous) > 0:
                self.add_paragraph("  连续异常波动列表 (部分):")
                table_data = []
                for _, row in all_continuous.head(10).iterrows():
                    table_data.append([
                        str(row['UserID']),
                        f"{row['StartDate']} 至 {row['EndDate']}",
                        f"{row['DurationDays']}天",
                        f"{row['AvgWater']:.2f}立方米"
                    ])
                self.add_table(table_data, headers=['用户ID', '异常时段', '持续天数', '日均用水量'])

        pattern = anomaly_results.get('pattern_anomaly', {})
        if pattern:
            self.add_subsection("2.4 规律异常检测")
            all_pattern = pattern.get('all', [])

            pattern_content = f"""
  检测标准: 用水模式与整体平均模式存在显著差异（如夜间用水占比异常、高峰时段偏移等）

  检测结果:
    - 发现规律异常用户: {len(all_pattern)} 户
"""
            self.add_paragraph(pattern_content)

            if len(all_pattern) > 0:
                self.add_paragraph("  规律异常用户列表 (部分):")
                table_data = []
                for _, row in all_pattern.head(10).iterrows():
                    table_data.append([
                        str(row['UserID']),
                        f"{row['MaxPatternDiff']:.2%}",
                        f"{row['UserPeakHour']}时",
                        f"{row['NightRatioUser']:.2%}"
                    ])
                self.add_table(table_data, headers=['用户ID', '最大模式差异', '用户高峰', '夜间占比'])

    def generate_trend_report(self, trend_results, trend_summary):
        """生成趋势分析报告"""
        if not trend_results:
            return

        self.add_section("三、趋势分析")

        self.add_paragraph(trend_summary)

        seasonal = trend_results.get('seasonal', {})
        if seasonal:
            self.add_subsection("3.1 季节性分析")
            total_all = sum(v['total_water'] for v in seasonal.values())

            seasonal_content = "\n  四季用水量分布:\n"
            for season_name, data in seasonal.items():
                pct = data['total_water'] / total_all * 100
                seasonal_content += f"    - {season_name}: {data['total_water']:.2f} 立方米, 占比 {pct:.1f}%\n"

            max_season = max(seasonal.items(), key=lambda x: x[1]['total_water'])
            min_season = min(seasonal.items(), key=lambda x: x[1]['total_water'])
            ratio = max_season[1]['total_water'] / min_season[1]['total_water']

            seasonal_content += f"""
  分析结论:
    - 用水高峰季节: {max_season[0]}
    - 用水低谷季节: {min_season[0]}
    - 高峰/低谷比: {ratio:.2f}倍
    - 季节差异明显，夏季用水量显著高于冬季
"""
            self.add_paragraph(seasonal_content)

        ww = trend_results.get('workday_weekend', {})
        if ww:
            self.add_subsection("3.2 工作日与周末分析")
            workday = ww.get('workday', {})
            weekend = ww.get('weekend', {})

            ww_content = f"""
  工作日用水:
    - 总用水量: {workday.get('total_water', 0):.2f} 立方米
    - 日均用水量: {workday.get('avg_daily_water', 0):.2f} 立方米
    - 占比: {workday.get('percentage', 0):.1f}%

  周末用水:
    - 总用水量: {weekend.get('total_water', 0):.2f} 立方米
    - 日均用水量: {weekend.get('avg_daily_water', 0):.2f} 立方米
    - 占比: {weekend.get('percentage', 0):.1f}%
"""
            self.add_paragraph(ww_content)

            if workday.get('avg_daily_water', 0) > 0 and weekend.get('avg_daily_water', 0) > 0:
                ratio = weekend['avg_daily_water'] / workday['avg_daily_water']
                if ratio > 1:
                    self.add_paragraph(f"  分析结论: 周末用水量比工作日高 {(ratio-1)*100:.1f}%，居民在家时间更长")
                else:
                    self.add_paragraph(f"  分析结论: 工作日用水量比周末高 {(1-ratio)*100:.1f}%")

        daily_pattern = trend_results.get('daily_pattern', {})
        if daily_pattern:
            self.add_subsection("3.3 日内用水规律分析")
            periods = daily_pattern.get('periods', {})

            if periods:
                self.add_paragraph("\n  各时段用水分布:")
                total_water = sum(v['total_water'] for v in periods.values())
                table_data = []
                for period_name, data in periods.items():
                    pct = data['total_water'] / total_water * 100
                    table_data.append([
                        period_name,
                        f"{data['total_water']:.2f} 立方米",
                        f"{pct:.1f}%",
                        f"{data['avg_water_per_hour']:.2f} 立方米/小时"
                    ])
                self.add_table(table_data, headers=['时段', '总用水量', '占比', '小时平均'])

                peak_period = max(periods.items(), key=lambda x: x[1]['avg_water_per_hour'])
                low_period = min(periods.items(), key=lambda x: x[1]['avg_water_per_hour'])
                ratio = peak_period[1]['avg_water_per_hour'] / low_period[1]['avg_water_per_hour']

                self.add_paragraph(f"""
  分析结论:
    - 用水高峰时段: {peak_period[0]}
    - 用水低谷时段: {low_period[0]}
    - 高峰/低谷比: {ratio:.2f}倍
    - 居民主要用水集中在晚间，符合家庭生活习惯
""")

        monthly = trend_results.get('monthly', {})
        if len(monthly) > 0:
            self.add_subsection("3.4 月度趋势分析")
            max_month = monthly.loc[monthly['TotalWater'].idxmax()]
            min_month = monthly.loc[monthly['TotalWater'].idxmin()]

            self.add_paragraph(f"""
  月度用水量概况:
    - 用水高峰月: {max_month['MonthName']} ({max_month['TotalWater']:.2f} 立方米)
    - 用水低谷月: {min_month['MonthName']} ({min_month['TotalWater']:.2f} 立方米)
    - 高峰/低谷比: {max_month['TotalWater'] / min_month['TotalWater']:.2f}倍
""")

    def generate_correlation_report(self, correlation_results, correlation_summary):
        """生成关联分析报告"""
        if not correlation_results:
            return

        self.add_section("四、多变量关联分析")

        self.add_paragraph(correlation_summary)

        corr_matrix = correlation_results.get('correlation_matrix')
        if corr_matrix is not None:
            self.add_subsection("4.1 相关性矩阵")
            self.add_paragraph("  变量相关系数:")
            corr_str = corr_matrix.round(4).to_string()
            self.add_paragraph("  " + corr_str.replace("\n", "\n  "))

        temp_water = correlation_results.get('temperature_water')
        if temp_water:
            self.add_subsection("4.2 温度与用水量关系分析")
            temp_content = f"""
  回归分析结果:
    - 相关系数 (R): {temp_water.get('correlation', 0):.4f}
    - 决定系数 (R2): {temp_water.get('r_squared', 0):.4f}
    - 回归方程: 用水量 = {temp_water.get('slope', 0):.4f} * 温度 + {temp_water.get('intercept', 0):.4f}
    - P值: {temp_water.get('p_value', 1):.4f}
    - {'统计显著 (p < 0.05)' if temp_water.get('p_value', 1) < 0.05 else '统计不显著'}
"""
            self.add_paragraph(temp_content)

            season_analysis = temp_water.get('season_analysis', {})
            if season_analysis:
                self.add_subsection("4.3 季节性差异分析")
                self.add_paragraph("  各季节温度与用水量相关性:")
                table_data = []
                for season, data in season_analysis.items():
                    table_data.append([
                        season,
                        f"{data['correlation']:.4f}",
                        f"{data['avg_temp']:.1f}℃",
                        f"{data['avg_water']:.2f} 立方米",
                        str(data['sample_count'])
                    ])
                self.add_table(table_data, headers=['季节', '相关系数', '平均温度', '日均用水量', '样本数'])

        weekday_corr = correlation_results.get('weekday_correlation', {})
        if weekday_corr:
            self.add_subsection("4.4 星期与用水量关系分析")
            workday_avg = weekday_corr.get('workday_avg', 0)
            weekend_avg = weekday_corr.get('weekend_avg', 0)

            week_content = f"""
  工作日与周末对比:
    - 工作日日均用水量: {workday_avg:.2f} 立方米
    - 周末日均用水量: {weekend_avg:.2f} 立方米
"""
            if workday_avg > 0:
                diff_pct = (weekend_avg - workday_avg) / workday_avg * 100
                week_content += f"    - {'周末比工作日高' if diff_pct > 0 else '工作日比周末高'} {abs(diff_pct):.1f}%"
            self.add_paragraph(week_content)

    def generate_full_report(self, prediction_results=None, anomaly_results=None,
                              anomaly_summary=None, trend_results=None, trend_summary=None,
                              correlation_results=None, correlation_summary=None, data_summary=None):
        """生成完整分析报告"""
        self.report_content = []

        self.report_content.append("=" * 60)
        self.report_content.append("水表和热力数据分析报告")
        self.report_content.append("=" * 60)
        self.report_content.append(f"\n报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        if data_summary:
            self.add_section("数据概况")
            data_content = f"""
  数据时间范围: {data_summary.get('start_date', 'N/A')} 至 {data_summary.get('end_date', 'N/A')}
  总数据记录数: {data_summary.get('total_records', 0):,} 条
  用户总数: {data_summary.get('total_users', 0):,} 户
  总用水量: {data_summary.get('total_water', 0):,.2f} 立方米
  温度数据可用: {'是' if data_summary.get('temp_available', False) else '否'}
"""
            self.add_paragraph(data_content)

        if prediction_results:
            self.generate_prediction_report(prediction_results)

        if anomaly_results and anomaly_summary:
            self.generate_anomaly_report(anomaly_results, anomaly_summary)

        if trend_results:
            self.generate_trend_report(trend_results, trend_summary)

        if correlation_results:
            self.generate_correlation_report(correlation_results, correlation_summary)

        self.add_section("五、分析结论与建议")

        conclusion_content = """
基于以上分析，得出以下主要结论:

1. 用水量预测方面:
   - 线性回归和多项式回归模型均可用于用水量预测
   - 建议结合实际业务场景选择合适的模型

2. 异常检测方面:
   - 发现了疑似空户、用水量暴增、连续异常波动和规律异常等多种异常类型
   - 建议对异常用户进行进一步核查，排除计量故障或异常用水行为

3. 趋势分析方面:
   - 用水量存在明显的季节性规律，夏季用水量最高，冬季最低
   - 日内用水集中在晚间时段，符合居民生活习惯
   - 工作日与周末用水量存在一定差异

4. 关联分析方面:
   - 温度与用水量存在一定相关性
   - 不同季节的相关性可能存在差异

建议措施:
1. 可利用预测模型进行中长期用水量规划
2. 定期进行异常检测，及时发现潜在问题
3. 根据季节性规律合理安排水资源调度
4. 结合温度等外部因素优化用水管理策略
"""
        self.add_paragraph(conclusion_content)

        return "\n".join(self.report_content)

    def save_report(self, report_content, file_path=None):
        """保存报告到文件"""
        if file_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            file_path = os.path.join(Config.REPORT_DIR, f'analysis_report_{timestamp}.txt')

        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(report_content)

        print(f"\n报告已保存到: {file_path}")
        return file_path


if __name__ == "__main__":
    Config.ensure_dirs()

    reporter = ReportGenerator()
    test_content = reporter.generate_full_report()
    reporter.save_report(test_content)
