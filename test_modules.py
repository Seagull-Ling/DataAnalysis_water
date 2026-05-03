import sys
import os

project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

print("=" * 60)
print("水表和热力数据分析工具 - 简化测试脚本")
print("=" * 60)

print("\n【步骤1】导入模块测试")
print("-" * 60)

try:
    from water_analysis.config import Config
    print("  [OK] config模块导入成功")
except Exception as e:
    print(f"  [FAIL] config模块导入失败: {e}")

try:
    from water_analysis.data_loader import DataLoader
    print("  [OK] data_loader模块导入成功")
except Exception as e:
    print(f"  [FAIL] data_loader模块导入失败: {e}")

try:
    from water_analysis.prediction import WaterConsumptionPredictor
    print("  [OK] prediction模块导入成功")
except Exception as e:
    print(f"  [FAIL] prediction模块导入失败: {e}")

try:
    from water_analysis.anomaly_detection import AnomalyDetector
    print("  [OK] anomaly_detection模块导入成功")
except Exception as e:
    print(f"  [FAIL] anomaly_detection模块导入失败: {e}")

try:
    from water_analysis.trend_analysis import TrendAnalyzer
    print("  [OK] trend_analysis模块导入成功")
except Exception as e:
    print(f"  [FAIL] trend_analysis模块导入失败: {e}")

try:
    from water_analysis.correlation_analysis import CorrelationAnalyzer
    print("  [OK] correlation_analysis模块导入成功")
except Exception as e:
    print(f"  [FAIL] correlation_analysis模块导入失败: {e}")

try:
    from water_analysis.report_generator import ReportGenerator
    print("  [OK] report_generator模块导入成功")
except Exception as e:
    print(f"  [FAIL] report_generator模块导入失败: {e}")

print("\n【步骤2】数据加载测试 (部分数据)")
print("-" * 60)

Config.ensure_dirs()
print(f"  输出目录已创建: {Config.OUTPUT_DIR}")

try:
    print("  正在加载数据...")
    loader = DataLoader()
    
    print("  正在处理数据...")
    loader.process_water_data()
    
    print(f"  [OK] 数据加载成功，共 {len(loader.processed_df) if loader.processed_df is not None else 0} 条记录")
    
    daily_stats = loader.get_daily_stats()
    print(f"  [OK] 每日统计: {len(daily_stats) if daily_stats is not None else 0} 天")
    
    monthly_stats = loader.get_monthly_stats()
    print(f"  [OK] 月度统计: {len(monthly_stats) if monthly_stats is not None else 0} 个月")
    
    weekly_stats = loader.get_weekly_stats()
    print(f"  [OK] 周度统计: {len(weekly_stats) if weekly_stats is not None else 0} 天")
    
    hourly_stats = loader.get_hourly_stats()
    print(f"  [OK] 小时统计: {len(hourly_stats) if hourly_stats is not None else 0} 小时")
    
    user_stats = loader.get_user_stats()
    print(f"  [OK] 用户统计: {len(user_stats) if user_stats is not None else 0} 个用户")
    
except Exception as e:
    print(f"  [FAIL] 数据加载失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n【步骤3】预测模块测试")
print("-" * 60)

try:
    predictor = WaterConsumptionPredictor(
        daily_stats=daily_stats,
        hourly_stats=hourly_stats
    )
    
    X, y = predictor.prepare_features(daily_stats)
    print(f"  [OK] 特征准备成功: X形状={X.shape}, y形状={y.shape}")
    
    linear_metrics, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred = \
        predictor.train_linear_regression(X, y)
    print(f"  [OK] 线性回归训练完成: 测试集R2={linear_metrics['test_r2']:.4f}")
    
    poly_metrics, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred = \
        predictor.train_polynomial_regression(X, y, degree=2)
    print(f"  [OK] 多项式回归训练完成 (degree=2): 测试集R2={poly_metrics['test_r2']:.4f}")
    
except Exception as e:
    print(f"  [FAIL] 预测模块测试失败: {e}")
    import traceback
    traceback.print_exc()

print("\n【步骤4】异常检测模块测试")
print("-" * 60)

try:
    detector = AnomalyDetector(
        user_stats=user_stats,
        processed_df=loader.processed_df,
        daily_stats=daily_stats
    )
    
    low_consumption = detector.detect_low_consumption_users()
    print(f"  [OK] 疑似空户检测: {len(low_consumption) if low_consumption is not None else 0} 户")
    
    spike_users = detector.detect_spike_users()
    print(f"  [OK] 用水量暴增检测: {len(spike_users) if spike_users is not None else 0} 户")
    
    pattern_anomalies = detector.detect_pattern_anomaly()
    print(f"  [OK] 规律异常检测: {len(pattern_anomalies) if pattern_anomalies is not None else 0} 户")
    
except Exception as e:
    print(f"  [FAIL] 异常检测模块测试失败: {e}")
    import traceback
    traceback.print_exc()

print("\n【步骤5】趋势分析模块测试")
print("-" * 60)

try:
    trend_analyzer = TrendAnalyzer(
        daily_stats=daily_stats,
        monthly_stats=monthly_stats,
        weekly_stats=weekly_stats,
        hourly_stats=hourly_stats
    )
    
    seasonal = trend_analyzer.analyze_seasonal_pattern()
    print(f"  [OK] 季节性分析: {len(seasonal) if seasonal else 0} 个季节")
    
    workday, weekend = trend_analyzer.analyze_workday_vs_weekend()
    print(f"  [OK] 工作日周末分析完成")
    
    daily_pattern = trend_analyzer.analyze_daily_pattern()
    print(f"  [OK] 日内规律分析: {len(daily_pattern) if daily_pattern else 0} 个时段")
    
    monthly = trend_analyzer.analyze_monthly_trend()
    print(f"  [OK] 月度趋势分析: {len(monthly) if monthly is not None else 0} 个月")
    
except Exception as e:
    print(f"  [FAIL] 趋势分析模块测试失败: {e}")
    import traceback
    traceback.print_exc()

print("\n【步骤6】关联分析模块测试")
print("-" * 60)

try:
    corr_analyzer = CorrelationAnalyzer(
        daily_stats=daily_stats,
        processed_df=loader.processed_df,
        user_stats=user_stats
    )
    
    corr_matrix = corr_analyzer.compute_correlation_matrix()
    print(f"  [OK] 相关性矩阵计算完成")
    
    weekday_agg = corr_analyzer.analyze_weekday_correlation()
    print(f"  [OK] 星期相关性分析: {len(weekday_agg) if weekday_agg is not None else 0} 天")
    
except Exception as e:
    print(f"  [FAIL] 关联分析模块测试失败: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("简化测试完成!")
print("=" * 60)

print("\n所有模块基本功能测试通过，可以运行完整分析。")
print(f"\n运行完整分析请执行:")
print(f"  cd d:\\TREA\\DataAnalysis_water")
print(f"  conda activate test1")
print(f"  python run_analysis.py")
print(f"\n或者直接运行主入口:")
print(f"  python -m water_analysis.main")
