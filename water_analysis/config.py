import os


class Config:
    PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    DATA_DIR = os.path.join(PROJECT_ROOT, '一整年数据分析')
    OUTPUT_DIR = os.path.join(PROJECT_ROOT, 'analysis_results')
    
    WATER_DATA_PATH = os.path.join(DATA_DIR, 'FullData.xlsx')
    TEMP_DATA_PATH = os.path.join(DATA_DIR, 'TempData.xlsx')
    
    FIGURE_DIR = os.path.join(OUTPUT_DIR, 'figures')
    REPORT_DIR = os.path.join(OUTPUT_DIR, 'reports')
    DATA_DIR_OUTPUT = os.path.join(OUTPUT_DIR, 'data')
    
    ANOMALY_THRESHOLD_LOW = 10
    ANOMALY_THRESHOLD_HIGH_MULTIPLE = 3
    ANOMALY_CONTINUOUS_DAYS = 3
    
    PREDICTION_TEST_RATIO = 0.2
    POLYNOMIAL_DEGREE = 2
    
    SEASONS = {
        '春季': [3, 4, 5],
        '夏季': [6, 7, 8],
        '秋季': [9, 10, 11],
        '冬季': [12, 1, 2]
    }
    
    WORKDAYS = [0, 1, 2, 3, 4]
    WEEKENDS = [5, 6]
    
    @staticmethod
    def ensure_dirs():
        for dir_path in [Config.OUTPUT_DIR, Config.FIGURE_DIR, Config.REPORT_DIR, Config.DATA_DIR_OUTPUT]:
            if not os.path.exists(dir_path):
                os.makedirs(dir_path)
