import sys
import os

project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

print("=" * 60)
print("水表和热力数据分析工具 - 测试脚本")
print("=" * 60)

from water_analysis.config import Config
Config.ensure_dirs()

print("\n【步骤1】测试数据加载模块")
print("-" * 60)

from water_analysis.data_loader import DataLoader

loader = DataLoader()
loader.process_water_data()

print(f"处理后的数据行数: {len(loader.processed_df) if loader.processed_df is not None else 0}")

daily_stats = loader.get_daily_stats()
print(f"每日统计行数: {len(daily_stats) if daily_stats is not None else 0}")
print(f"每日统计列名: {daily_stats.columns.tolist()}")

monthly_stats = loader.get_monthly_stats()
print(f"月度统计行数: {len(monthly_stats) if monthly_stats is not None else 0}")

weekly_stats = loader.get_weekly_stats()
print(f"周度统计行数: {len(weekly_stats) if weekly_stats is not None else 0}")

hourly_stats = loader.get_hourly_stats()
print(f"小时统计行数: {len(hourly_stats) if hourly_stats is not None else 0}")

user_stats = loader.get_user_stats()
print(f"用户统计行数: {len(user_stats) if user_stats is not None else 0}")

print("\n数据加载模块测试通过!")

print("\n【步骤2】测试预测模块")
print("-" * 60)

from water_analysis.prediction import WaterConsumptionPredictor

predictor = WaterConsumptionPredictor(
    daily_stats=daily_stats,
    hourly_stats=hourly_stats
)
prediction_results = predictor.run_full_prediction(save_figures=True)

print("\n预测模块测试通过!")

print("\n【步骤3】测试异常检测模块")
print("-" * 60)

from water_analysis.anomaly_detection import AnomalyDetector

detector = AnomalyDetector(
    user_stats=user_stats,
    processed_df=loader.processed_df,
    daily_stats=daily_stats
)
anomaly_results, anomaly_summary = detector.run_full_anomaly_detection(save_figures=True)

print("\n异常检测模块测试通过!")

print("\n【步骤4】测试趋势分析模块")
print("-" * 60)

from water_analysis.trend_analysis import TrendAnalyzer

trend_analyzer = TrendAnalyzer(
    daily_stats=daily_stats,
    monthly_stats=monthly_stats,
    weekly_stats=weekly_stats,
    hourly_stats=hourly_stats
)
trend_results, trend_summary = trend_analyzer.run_full_trend_analysis(save_figures=True)

print("\n趋势分析模块测试通过!")

print("\n【步骤5】测试关联分析模块")
print("-" * 60)

from water_analysis.correlation_analysis import CorrelationAnalyzer

corr_analyzer = CorrelationAnalyzer(
    daily_stats=daily_stats,
    processed_df=loader.processed_df,
    user_stats=user_stats
)
correlation_results, correlation_summary = corr_analyzer.run_full_correlation_analysis(save_figures=True)

print("\n关联分析模块测试通过!")

print("\n【步骤6】测试报告生成模块")
print("-" * 60)

from water_analysis.report_generator import ReportGenerator

data_summary = {}
if loader.processed_df is not None:
    data_summary = {
        'start_date': loader.processed_df['Date'].min() if 'Date' in loader.processed_df.columns else 'N/A',
        'end_date': loader.processed_df['Date'].max() if 'Date' in loader.processed_df.columns else 'N/A',
        'total_records': len(loader.processed_df),
        'total_users': len(loader.processed_df['HY_METER_NUMBER'].unique()) if 'HY_METER_NUMBER' in loader.processed_df.columns else 0,
        'total_water': loader.processed_df[loader.processed_df['check'] == 1]['单位时间用水'].sum() / 1000 if 'check' in loader.processed_df.columns else 0,
        'temp_available': 'Temperature' in daily_stats.columns if daily_stats is not None else False
    }

reporter = ReportGenerator()
full_report = reporter.generate_full_report(
    prediction_results=prediction_results,
    anomaly_results=anomaly_results,
    anomaly_summary=anomaly_summary,
    trend_results=trend_results,
    trend_summary=trend_summary,
    correlation_results=correlation_results,
    correlation_summary=correlation_summary,
    data_summary=data_summary
)

report_path = reporter.save_report(full_report)

print("\n报告生成模块测试通过!")

print("\n" + "=" * 60)
print("所有模块测试完成!")
print("=" * 60)

print(f"\n【输出文件位置】")
print(f"  报告文件: {report_path}")
print(f"  图表目录: {Config.FIGURE_DIR}")
print(f"  数据目录: {Config.DATA_DIR_OUTPUT}")

print("\n【主要分析结果摘要】")
print(f"  1. 预测模型:")
if 'linear_regression' in prediction_results:
    linear_metrics = prediction_results['linear_regression'].get('metrics', {})
    print(f"     - 线性回归测试集 R²: {linear_metrics.get('test_r2', 0):.4f}")
if 'polynomial_regression' in prediction_results:
    poly_metrics = prediction_results['polynomial_regression'].get('metrics', {})
    print(f"     - 多项式回归测试集 R²: {poly_metrics.get('test_r2', 0):.4f}")

print(f"\n  2. 异常检测:")
print(f"     - 疑似空户: {anomaly_summary.get('low_consumption_count', 0)} 户")
print(f"     - 用水量暴增: {anomaly_summary.get('spike_users_count', 0)} 户")
print(f"     - 连续异常波动: {anomaly_summary.get('continuous_anomaly_count', 0)} 个时段")
print(f"     - 规律异常: {anomaly_summary.get('pattern_anomaly_count', 0)} 户")

print(f"\n  3. 趋势分析:")
if 'seasonal' in trend_results:
    seasonal = trend_results['seasonal']
    if seasonal:
        max_season = max(seasonal.items(), key=lambda x: x[1]['total_water'])
        min_season = min(seasonal.items(), key=lambda x: x[1]['total_water'])
        print(f"     - 用水高峰季节: {max_season[0]}")
        print(f"     - 用水低谷季节: {min_season[0]}")

print(f"\n  4. 关联分析:")
if 'temperature_water' in correlation_results:
    temp_water = correlation_results['temperature_water']
    print(f"     - 温度与用水量相关系数: {temp_water.get('correlation', 0):.4f}")
    print(f"     - 决定系数 R²: {temp_water.get('r_squared', 0):.4f}")

print("\n" + "=" * 60)
print("程序运行结束。")
print("=" * 60)
