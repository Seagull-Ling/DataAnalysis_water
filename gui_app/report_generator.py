import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, Optional
import os


class ReportGenerator:
    def __init__(self):
        self.report_dir = os.path.join(os.path.dirname(__file__), 'reports')
        os.makedirs(self.report_dir, exist_ok=True)
    
    def generate_water_report(self, 
                                stats: Dict, 
                                report_type: str = "全年用水分析",
                                date_range: Optional[tuple] = None) -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"用水分析报告_{timestamp}.txt"
        filepath = os.path.join(self.report_dir, filename)
        
        hourly_stats = stats.get('hourly', {})
        daily_stats = stats.get('daily', {})
        weekly_stats = stats.get('weekly', {})
        monthly_stats = stats.get('monthly', {})
        quarterly_stats = stats.get('quarterly', {})
        user_stats = stats.get('user', {})
        abnormal_stats = stats.get('abnormal', {})
        
        report_lines = []
        report_lines.append("=" * 60)
        report_lines.append(f"                     {report_type}")
        report_lines.append("=" * 60)
        report_lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        if date_range:
            report_lines.append(f"分析范围: {date_range[0]} 至 {date_range[1]}")
        report_lines.append("")
        
        report_lines.append("-" * 40)
        report_lines.append("一、整体统计概览")
        report_lines.append("-" * 40)
        
        total_water = quarterly_stats.get('total', 0)
        report_lines.append(f"  总用水量: {total_water:.2f} 立方米")
        
        if user_stats.get('users'):
            report_lines.append(f"  涉及用户数: {len(user_stats['users'])} 户")
            avg_per_user = total_water / len(user_stats['users']) if len(user_stats['users']) > 0 else 0
            report_lines.append(f"  户均用水量: {avg_per_user:.2f} 立方米/户")
        
        if monthly_stats.get('max_month'):
            report_lines.append(f"  用水高峰月: {monthly_stats['max_month']}")
        if monthly_stats.get('min_month'):
            report_lines.append(f"  用水低谷月: {monthly_stats['min_month']}")
        report_lines.append("")
        
        report_lines.append("-" * 40)
        report_lines.append("二、时段用水分析")
        report_lines.append("-" * 40)
        
        if hourly_stats.get('values') and sum(hourly_stats['values']) > 0:
            report_lines.append(f"  用水高峰时段: {hourly_stats['peak_hour']}:00")
            report_lines.append(f"  用水低谷时段: {hourly_stats['valley_hour']}:00")
            
            total_hourly = sum(hourly_stats['values'])
            evening = sum(hourly_stats['values'][19:24])
            night = sum(hourly_stats['values'][0:5])
            report_lines.append(f"  夜间(0:00-5:00)用水占比: {night/total_hourly*100:.1f}%")
            report_lines.append(f"  晚间(19:00-24:00)用水占比: {evening/total_hourly*100:.1f}%")
        report_lines.append("")
        
        report_lines.append("-" * 40)
        report_lines.append("三、周用水分析")
        report_lines.append("-" * 40)
        
        if weekly_stats.get('values') and sum(weekly_stats['values']) > 0:
            report_lines.append(f"  一周用水高峰: {weekly_stats['max_weekday']}")
            report_lines.append(f"  一周用水低谷: {weekly_stats['min_weekday']}")
            
            weekdays = weekly_stats['weekdays']
            values = weekly_stats['values']
            report_lines.append("  各周用水量:")
            for day, val in zip(weekdays, values):
                report_lines.append(f"    {day}: {val:.2f} 立方米")
        report_lines.append("")
        
        report_lines.append("-" * 40)
        report_lines.append("四、月度用水分析")
        report_lines.append("-" * 40)
        
        if monthly_stats.get('values') and sum(monthly_stats['values']) > 0:
            months = monthly_stats['months']
            values = monthly_stats['values']
            report_lines.append("  各月用水量:")
            for mon, val in zip(months, values):
                report_lines.append(f"    {mon}: {val:.2f} 立方米")
        report_lines.append("")
        
        report_lines.append("-" * 40)
        report_lines.append("五、季度用水分析")
        report_lines.append("-" * 40)
        
        if quarterly_stats.get('values') and sum(quarterly_stats['values']) > 0:
            quarters = quarterly_stats['quarters']
            values = quarterly_stats['values']
            percentages = quarterly_stats['percentages']
            report_lines.append("  各季度用水量及占比:")
            for q, v, p in zip(quarters, values, percentages):
                report_lines.append(f"    {q}: {v:.2f} 立方米 ({p:.1f}%)")
        report_lines.append("")
        
        report_lines.append("-" * 40)
        report_lines.append("六、用户用水排行")
        report_lines.append("-" * 40)
        
        if user_stats.get('top_users'):
            report_lines.append("  用水量前10用户:")
            for i, (user, consumption) in enumerate(zip(user_stats['top_users'], user_stats['top_consumptions'])):
                report_lines.append(f"    第{i+1}名 - 用户{user}: {consumption:.2f} 立方米")
        report_lines.append("")
        
        report_lines.append("-" * 40)
        report_lines.append("七、异常用户分析")
        report_lines.append("-" * 40)
        
        night_high = abnormal_stats.get('night_high_users', [])
        low_users = abnormal_stats.get('low_users', [])
        zero_users = abnormal_stats.get('zero_users', [])
        
        report_lines.append(f"  夜间高用水用户 (夜间用水量>50m³): {len(night_high)} 户")
        if night_high:
            report_lines.append("    用户列表:")
            for user, val in night_high[:10]:
                report_lines.append(f"      - 用户{user}: {val:.2f} 立方米")
        
        report_lines.append(f"  低用水量用户 (全年<10m³): {len(low_users)} 户")
        if low_users:
            report_lines.append("    可能为空户或异常用户:")
            for user, val in low_users[:10]:
                report_lines.append(f"      - 用户{user}: {val:.2f} 立方米")
        
        report_lines.append(f"  零用水量用户: {len(zero_users)} 户")
        if zero_users:
            report_lines.append("    建议核实:")
            for user in zero_users[:10]:
                report_lines.append(f"      - 用户{user}")
        
        report_lines.append("")
        report_lines.append("=" * 60)
        report_lines.append("                       报告结束")
        report_lines.append("=" * 60)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write('\n'.join(report_lines))
        
        return filepath
    
    def generate_heat_report(self, 
                               heat_stats: Dict,
                               ReZhiBiao: float,
                               Gongshui: float,
                               HuiShui: float) -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"热力分析报告_{timestamp}.txt"
        filepath = os.path.join(self.report_dir, filename)
        
        report_lines = []
        report_lines.append("=" * 60)
        report_lines.append("                     热力分析报告")
        report_lines.append("=" * 60)
        report_lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append("")
        
        report_lines.append("-" * 40)
        report_lines.append("一、计算参数")
        report_lines.append("-" * 40)
        report_lines.append(f"  热指标q: {ReZhiBiao} W/m²")
        report_lines.append(f"  供水温度tg: {Gongshui} °C")
        report_lines.append(f"  回水温度th: {HuiShui} °C")
        report_lines.append(f"  供回水温差: {Gongshui - HuiShui} °C")
        report_lines.append("")
        
        report_lines.append("-" * 40)
        report_lines.append("二、用户统计")
        report_lines.append("-" * 40)
        report_lines.append(f"  总户数: {heat_stats.get('total_users', 0)} 户")
        report_lines.append(f"  正常用户: {heat_stats.get('normal_users', 0)} 户")
        report_lines.append(f"  异常用户: {heat_stats.get('abnormal_users', 0)} 户")
        report_lines.append("")
        
        report_lines.append("-" * 40)
        report_lines.append("三、异常情况明细")
        report_lines.append("-" * 40)
        report_lines.append(f"  无面积数据: {heat_stats.get('no_area', 0)} 户")
        report_lines.append(f"  停热用户: {heat_stats.get('stop_heat', 0)} 户")
        report_lines.append(f"  流量异常: {heat_stats.get('flow_abnormal', 0)} 户")
        report_lines.append(f"  偷热嫌疑: {heat_stats.get('steal_suspicion', 0)} 户")
        report_lines.append("")
        
        if heat_stats.get('steal_suspicion', 0) > 0:
            report_lines.append("  注意: 存在偷热嫌疑的用户需要重点关注!")
            report_lines.append("  建议: 对以下情况进行现场核实:")
            report_lines.append("    1. 客户状态为'停热'但瞬时流量>0的用户")
            report_lines.append("    2. 客户状态为'供热'但瞬时流量=0的用户(流量异常)")
        report_lines.append("")
        
        report_lines.append("=" * 60)
        report_lines.append("                       报告结束")
        report_lines.append("=" * 60)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write('\n'.join(report_lines))
        
        return filepath
    
    def get_report_list(self) -> list:
        if not os.path.exists(self.report_dir):
            return []
        
        reports = []
        for f in os.listdir(self.report_dir):
            if f.endswith('.txt'):
                filepath = os.path.join(self.report_dir, f)
                mtime = os.path.getmtime(filepath)
                size = os.path.getsize(filepath)
                reports.append({
                    'filename': f,
                    'filepath': filepath,
                    'modified': datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M:%S'),
                    'size': f"{size / 1024:.1f} KB"
                })
        
        return sorted(reports, key=lambda x: x['modified'], reverse=True)
