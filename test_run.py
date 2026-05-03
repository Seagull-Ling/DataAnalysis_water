# -*- coding: utf-8 -*-
import sys
print("Python版本:", sys.version)

try:
    import numpy as np
    print("numpy:", np.__version__)
except ImportError as e:
    print("numpy导入失败:", e)

try:
    import pandas as pd
    print("pandas:", pd.__version__)
except ImportError as e:
    print("pandas导入失败:", e)

try:
    import matplotlib
    print("matplotlib:", matplotlib.__version__)
except ImportError as e:
    print("matplotlib导入失败:", e)

try:
    from sklearn.linear_model import LinearRegression
    from sklearn.preprocessing import PolynomialFeatures
    from sklearn.metrics import mean_squared_error, r2_score
    print("sklearn: OK")
except ImportError as e:
    print("sklearn导入失败:", e)

try:
    import openpyxl
    print("openpyxl:", openpyxl.__version__)
except ImportError as e:
    print("openpyxl导入失败:", e)

print("\n所有依赖检查完成!")

# 测试数据加载
print("\n测试数据加载...")
data_dir = r'd:\TREA\DataAnalysis_water\一整年数据分析'
excel_file = rf'{data_dir}\FullData.xlsx'

try:
    df = pd.read_excel(excel_file, nrows=100)
    print(f"成功读取Excel文件，前100行数据形状: {df.shape}")
    print(f"列名: {list(df.columns)}")
except Exception as e:
    print(f"读取Excel文件失败: {e}")

print("\n测试完成!")
