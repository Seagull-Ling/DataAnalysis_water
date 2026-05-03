import os
import sys

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from water_analysis.config import Config
from water_analysis.data_loader import DataLoader
from water_analysis.prediction import WaterConsumptionPredictor
from water_analysis.anomaly_detection import AnomalyDetector
from water_analysis.trend_analysis import TrendAnalyzer
from water_analysis.correlation_analysis import CorrelationAnalyzer
from water_analysis.report_generator import ReportGenerator


def main():
    print("\n" + "=" * 60)
    print("水表和热力数据分析工具 v2.0")
    print("=" * 60)

    Config.ensure_dirs()

    print("\n【第一步】数据加载和预处理")
    print("-" * 60)

    loader = DataLoader()
    loader.process_water_data()

    daily_stats = loader.get_daily_stats()
    monthly_stats = loader.get_monthly_stats()
    weekly_stats = loader.get_weekly_stats()
    hourly_stats = loader.get_hourly_stats()
    user_stats = loader.get_user_stats()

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

    print("\n【第二步】用水量预测分析")
    print("-" * 60)

    predictor = WaterConsumptionPredictor(
        daily_stats=daily_stats,
        hourly_stats=hourly_stats
    )
    prediction_results = predictor.run_full_prediction(save_figures=True)

    print("\n【第三步】异常检测分析")
    print("-" * 60)

    detector = AnomalyDetector(
        user_stats=user_stats,
        processed_df=loader.processed_df,
        daily_stats=daily_stats
    )
    anomaly_results, anomaly_summary = detector.run_full_anomaly_detection(save_figures=True)

    print("\n【第四步】趋势分析")
    print("-" * 60)

    trend_analyzer = TrendAnalyzer(
        daily_stats=daily_stats,
        monthly_stats=monthly_stats,
        weekly_stats=weekly_stats,
        hourly_stats=hourly_stats
    )
    trend_results, trend_summary = trend_analyzer.run_full_trend_analysis(save_figures=True)

    print("\n【第五步】多变量关联分析")
    print("-" * 60)

    corr_analyzer = CorrelationAnalyzer(
        daily_stats=daily_stats,
        processed_df=loader.processed_df,
        user_stats=user_stats
    )
    correlation_results, correlation_summary = corr_analyzer.run_full_correlation_analysis(save_figures=True)

    print("\n【第六步】生成分析报告")
    print("-" * 60)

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

    print("\n" + "=" * 60)
    print("分析完成！")
    print("=" * 60)

    print(f"\n【输出文件位置】")
    print(f"  报告文件: {report_path}")
    print(f"  图表目录: {Config.FIGURE_DIR}")
    print(f"  数据目录: {Config.DATA_DIR_OUTPUT}")

    print("\n【主要分析结果摘要】")
    print(f"  1. 预测模型:")
    if 'linear_regression' in prediction_results:
        linear_metrics = prediction_results['linear_regression'].get('metrics', {})
        print(f"     - 线性回归测试集 R2: {linear_metrics.get('test_r2', 0):.4f}")
    if 'polynomial_regression' in prediction_results:
        poly_metrics = prediction_results['polynomial_regression'].get('metrics', {})
        print(f"     - 多项式回归测试集 R2: {poly_metrics.get('test_r2', 0):.4f}")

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
        print(f"     - 决定系数 R2: {temp_water.get('r_squared', 0):.4f}")

    print("\n" + "=" * 60)
    print("程序运行结束。")
    print("=" * 60)


if __name__ == "__main__":
    main()
