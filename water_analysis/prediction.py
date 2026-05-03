import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import os
from .config import Config

plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False


class WaterConsumptionPredictor:
    def __init__(self, daily_stats=None, hourly_stats=None):
        self.daily_stats = daily_stats
        self.hourly_stats = hourly_stats
        self.linear_model = None
        self.poly_model = None
        self.poly_features = None

    def prepare_features(self, df, include_temp=True, for_prediction=False):
        if df is None:
            return None, None

        X = pd.DataFrame()
        X['Month'] = df['Month']
        X['Weekday'] = df['Weekday']
        X['Month_sin'] = np.sin(2 * np.pi * df['Month'] / 12)
        X['Month_cos'] = np.cos(2 * np.pi * df['Month'] / 12)
        X['Weekday_sin'] = np.sin(2 * np.pi * df['Weekday'] / 7)
        X['Weekday_cos'] = np.cos(2 * np.pi * df['Weekday'] / 7)

        if include_temp and 'Temperature' in df.columns:
            temp_notna = df['Temperature'].notna()
            if temp_notna.any():
                X['Temperature'] = df['Temperature'].fillna(df['Temperature'].mean())

        if for_prediction:
            return X, None

        if 'TotalWater' in df.columns:
            y = df['TotalWater']
        elif 'AvgWaterPerHour' in df.columns:
            y = df['AvgWaterPerHour']
        else:
            y = None

        return X, y

    def train_linear_regression(self, X, y, test_size=0.2):
        print("正在训练线性回归模型...")
        
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42
        )

        self.linear_model = LinearRegression()
        self.linear_model.fit(X_train, y_train)

        y_train_pred = self.linear_model.predict(X_train)
        y_test_pred = self.linear_model.predict(X_test)

        metrics = {
            'train_mse': mean_squared_error(y_train, y_train_pred),
            'train_rmse': np.sqrt(mean_squared_error(y_train, y_train_pred)),
            'train_mae': mean_absolute_error(y_train, y_train_pred),
            'train_r2': r2_score(y_train, y_train_pred),
            'test_mse': mean_squared_error(y_test, y_test_pred),
            'test_rmse': np.sqrt(mean_squared_error(y_test, y_test_pred)),
            'test_mae': mean_absolute_error(y_test, y_test_pred),
            'test_r2': r2_score(y_test, y_test_pred),
            'coefficients': dict(zip(X.columns, self.linear_model.coef_)),
            'intercept': self.linear_model.intercept_
        }

        print(f"线性回归模型训练完成:")
        print(f"  训练集 R2: {metrics['train_r2']:.4f}")
        print(f"  测试集 R2: {metrics['test_r2']:.4f}")
        print(f"  测试集 RMSE: {metrics['test_rmse']:.4f}")

        return metrics, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred

    def train_polynomial_regression(self, X, y, degree=2, test_size=0.2):
        print(f"正在训练多项式回归模型 (degree={degree})...")

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42
        )

        self.poly_features = PolynomialFeatures(degree=degree, include_bias=False)
        X_train_poly = self.poly_features.fit_transform(X_train)
        X_test_poly = self.poly_features.transform(X_test)

        self.poly_model = LinearRegression()
        self.poly_model.fit(X_train_poly, y_train)

        y_train_pred = self.poly_model.predict(X_train_poly)
        y_test_pred = self.poly_model.predict(X_test_poly)

        metrics = {
            'train_mse': mean_squared_error(y_train, y_train_pred),
            'train_rmse': np.sqrt(mean_squared_error(y_train, y_train_pred)),
            'train_mae': mean_absolute_error(y_train, y_train_pred),
            'train_r2': r2_score(y_train, y_train_pred),
            'test_mse': mean_squared_error(y_test, y_test_pred),
            'test_rmse': np.sqrt(mean_squared_error(y_test, y_test_pred)),
            'test_mae': mean_absolute_error(y_test, y_test_pred),
            'test_r2': r2_score(y_test, y_test_pred),
            'degree': degree
        }

        print(f"多项式回归模型训练完成 (degree={degree}):")
        print(f"  训练集 R2: {metrics['train_r2']:.4f}")
        print(f"  测试集 R2: {metrics['test_r2']:.4f}")
        print(f"  测试集 RMSE: {metrics['test_rmse']:.4f}")

        return metrics, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred

    def predict_future(self, start_date, end_date, model_type='linear', temperature_data=None):
        print(f"正在预测 {start_date} 到 {end_date} 的用水量...")

        date_range = pd.date_range(start=start_date, end=end_date, freq='D')
        future_df = pd.DataFrame({
            'Date': date_range.date,
            'Month': date_range.month,
            'Weekday': date_range.weekday
        })

        if temperature_data is not None:
            future_df = future_df.merge(temperature_data, on='Date', how='left')
            if 'Temperature' in future_df.columns:
                future_df['Temperature'] = future_df['Temperature'].fillna(
                    future_df.groupby('Month')['Temperature'].transform('mean')
                )

        X_future, _ = self.prepare_features(future_df, include_temp='Temperature' in future_df.columns, for_prediction=True)

        if model_type == 'linear' and self.linear_model is not None:
            predictions = self.linear_model.predict(X_future)
        elif model_type == 'polynomial' and self.poly_model is not None and self.poly_features is not None:
            X_future_poly = self.poly_features.transform(X_future)
            predictions = self.poly_model.predict(X_future_poly)
        else:
            print("模型未训练，无法预测")
            return None

        future_df['PredictedWater'] = predictions
        return future_df

    def plot_prediction_comparison(self, y_test, y_test_pred, model_name, save_path=None):
        print(f"正在绘制 {model_name} 预测对比图...")

        fig, axes = plt.subplots(1, 2, figsize=(14, 6))

        ax1 = axes[0]
        ax1.scatter(y_test, y_test_pred, alpha=0.6, color='blue')
        min_val = min(min(y_test), min(y_test_pred))
        max_val = max(max(y_test), max(y_test_pred))
        ax1.plot([min_val, max_val], [min_val, max_val], 'r--', label='理想预测线')
        ax1.set_xlabel('实际用水量 (立方米)')
        ax1.set_ylabel('预测用水量 (立方米)')
        ax1.set_title(f'{model_name} - 预测值 vs 实际值')
        ax1.legend()
        ax1.grid(True, alpha=0.3)

        ax2 = axes[1]
        residuals = y_test - y_test_pred
        ax2.scatter(y_test_pred, residuals, alpha=0.6, color='green')
        ax2.axhline(y=0, color='r', linestyle='--')
        ax2.set_xlabel('预测用水量 (立方米)')
        ax2.set_ylabel('残差')
        ax2.set_title(f'{model_name} - 残差图')
        ax2.grid(True, alpha=0.3)

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            print(f"图表已保存到: {save_path}")

        return fig

    def plot_future_predictions(self, future_df, model_name, save_path=None, historical_data=None):
        print(f"正在绘制 {model_name} 未来预测图...")

        fig, ax = plt.subplots(figsize=(14, 6))

        if historical_data is not None and 'Date' in historical_data.columns:
            historical_data = historical_data.sort_values('Date')
            ax.plot(historical_data['Date'], historical_data.get('TotalWater', historical_data.get('AvgWaterPerHour')),
                    label='历史数据', color='blue', alpha=0.6)

        ax.plot(future_df['Date'], future_df['PredictedWater'],
                label=f'{model_name}预测', color='red', linestyle='--', marker='o', markersize=3)

        ax.set_xlabel('日期')
        ax.set_ylabel('用水量 (立方米)')
        ax.set_title(f'{model_name} 用水量预测')
        ax.legend()
        ax.grid(True, alpha=0.3)
        plt.xticks(rotation=45)

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            print(f"图表已保存到: {save_path}")

        return fig

    def run_full_prediction(self, save_figures=True):
        print("\n" + "=" * 60)
        print("开始用水量预测分析")
        print("=" * 60)

        results = {
            'linear_regression': {},
            'polynomial_regression': {},
            'future_predictions': {}
        }

        if self.daily_stats is not None:
            X, y = self.prepare_features(self.daily_stats)
            if X is not None and y is not None:
                print("\n" + "-" * 60)
                print("线性回归分析")
                print("-" * 60)
                linear_metrics, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred = \
                    self.train_linear_regression(X, y)
                results['linear_regression'] = {
                    'metrics': linear_metrics,
                    'X_train': X_train,
                    'X_test': X_test,
                    'y_train': y_train,
                    'y_test': y_test,
                    'y_train_pred': y_train_pred,
                    'y_test_pred': y_test_pred
                }

                if save_figures:
                    linear_fig_path = os.path.join(Config.FIGURE_DIR, 'linear_regression_comparison.png')
                    self.plot_prediction_comparison(y_test, y_test_pred, '线性回归', linear_fig_path)

                print("\n" + "-" * 60)
                print("多项式回归分析 (degree=2)")
                print("-" * 60)
                poly_metrics, X_train, X_test, y_train, y_test, y_train_pred, y_test_pred = \
                    self.train_polynomial_regression(X, y, degree=2)
                results['polynomial_regression'] = {
                    'metrics': poly_metrics,
                    'X_train': X_train,
                    'X_test': X_test,
                    'y_train': y_train,
                    'y_test': y_test,
                    'y_train_pred': y_train_pred,
                    'y_test_pred': y_test_pred
                }

                if save_figures:
                    poly_fig_path = os.path.join(Config.FIGURE_DIR, 'polynomial_regression_comparison.png')
                    self.plot_prediction_comparison(y_test, y_test_pred, '多项式回归(degree=2)', poly_fig_path)

                print("\n" + "-" * 60)
                print("模型对比")
                print("-" * 60)
                print(f"{'指标':<15} {'线性回归':<15} {'多项式回归(degree=2)':<15}")
                print("-" * 45)
                print(f"{'训练集 R2':<15} {linear_metrics['train_r2']:<15.4f} {poly_metrics['train_r2']:<15.4f}")
                print(f"{'测试集 R2':<15} {linear_metrics['test_r2']:<15.4f} {poly_metrics['test_r2']:<15.4f}")
                print(f"{'测试集 RMSE':<15} {linear_metrics['test_rmse']:<15.4f} {poly_metrics['test_rmse']:<15.4f}")
                print(f"{'测试集 MAE':<15} {linear_metrics['test_mae']:<15.4f} {poly_metrics['test_mae']:<15.4f}")

                print("\n" + "-" * 60)
                print("未来30天预测")
                print("-" * 60)

                last_date = self.daily_stats['Date'].max()
                start_date = last_date + pd.Timedelta(days=1)
                end_date = start_date + pd.Timedelta(days=29)

                linear_future = self.predict_future(
                    start_date.strftime('%Y-%m-%d'),
                    end_date.strftime('%Y-%m-%d'),
                    model_type='linear'
                )

                poly_future = self.predict_future(
                    start_date.strftime('%Y-%m-%d'),
                    end_date.strftime('%Y-%m-%d'),
                    model_type='polynomial'
                )

                results['future_predictions'] = {
                    'linear': linear_future,
                    'polynomial': poly_future,
                    'start_date': start_date,
                    'end_date': end_date
                }

                if linear_future is not None:
                    print(f"\n线性回归预测 ({start_date} 到 {end_date}):")
                    print(f"  预测总用水量: {linear_future['PredictedWater'].sum():.2f} 立方米")
                    print(f"  预测日均用水量: {linear_future['PredictedWater'].mean():.2f} 立方米")

                    if save_figures:
                        linear_pred_path = os.path.join(Config.FIGURE_DIR, 'linear_future_prediction.png')
                        self.plot_future_predictions(
                            linear_future, '线性回归', linear_pred_path,
                            historical_data=self.daily_stats
                        )

                if poly_future is not None:
                    print(f"\n多项式回归预测 ({start_date} 到 {end_date}):")
                    print(f"  预测总用水量: {poly_future['PredictedWater'].sum():.2f} 立方米")
                    print(f"  预测日均用水量: {poly_future['PredictedWater'].mean():.2f} 立方米")

                    if save_figures:
                        poly_pred_path = os.path.join(Config.FIGURE_DIR, 'polynomial_future_prediction.png')
                        self.plot_future_predictions(
                            poly_future, '多项式回归', poly_pred_path,
                            historical_data=self.daily_stats
                        )

        print("\n" + "=" * 60)
        print("用水量预测分析完成")
        print("=" * 60)

        return results


if __name__ == "__main__":
    Config.ensure_dirs()

    from data_loader import DataLoader
    loader = DataLoader()
    loader.process_water_data()
    daily_stats = loader.get_daily_stats()

    predictor = WaterConsumptionPredictor(daily_stats=daily_stats)
    results = predictor.run_full_prediction()
