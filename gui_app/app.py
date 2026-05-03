import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.express as px
from datetime import date, datetime, timedelta
import os
import sys

plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

sys.path.append(os.path.dirname(__file__))

from data_processor import DataProcessor, HeatDataProcessor
from analyzer import WaterAnalyzer, RealTimeSimulator
from report_generator import ReportGenerator


st.set_page_config(
    page_title="水表和热力分析系统",
    page_icon="💧",
    layout="wide",
    initial_sidebar_state="expanded"
)

if 'data_processor' not in st.session_state:
    st.session_state.data_processor = DataProcessor()
if 'heat_processor' not in st.session_state:
    st.session_state.heat_processor = HeatDataProcessor()
if 'analyzer' not in st.session_state:
    st.session_state.analyzer = WaterAnalyzer()
if 'report_generator' not in st.session_state:
    st.session_state.report_generator = ReportGenerator()
if 'data_loaded' not in st.session_state:
    st.session_state.data_loaded = False
if 'heat_data_loaded' not in st.session_state:
    st.session_state.heat_data_loaded = False
if 'simulator' not in st.session_state:
    st.session_state.simulator = None


st.markdown("""
<style>
.main-header {
    font-size: 2.5rem;
    color: #1f77b4;
    text-align: center;
    margin-bottom: 2rem;
}
.metric-card {
    background-color: #f0f2f6;
    padding: 1rem;
    border-radius: 0.5rem;
    text-align: center;
}
.sidebar-header {
    font-size: 1.2rem;
    font-weight: bold;
    margin-bottom: 1rem;
}
</style>
""", unsafe_allow_html=True)

st.markdown('<h1 class="main-header">💧 水表和热力分析系统</h1>', unsafe_allow_html=True)

page = st.sidebar.radio(
    "选择功能模块",
    ["首页", "数据加载", "全年用水分析", "时段统计分析", "交互式查询", "模拟实时监控", "热力分析", "异常用户分析", "报告生成"]
)


if page == "首页":
    st.write("## 欢迎使用水表和热力分析系统")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown("""
        <div class="metric-card">
            <h3>📊 数据加载</h3>
            <p>支持Excel、CSV格式数据导入</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div class="metric-card">
            <h3>📈 用水分析</h3>
            <p>按小时、天、周、月、季度统计</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div class="metric-card">
            <h3>🔍 交互查询</h3>
            <p>多条件筛选，动态生成结果</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        st.markdown("""
        <div class="metric-card">
            <h3>📋 报告生成</h3>
            <p>一键生成完整分析报告</p>
        </div>
        """, unsafe_allow_html=True)
    
    st.write("---")
    st.write("### 系统功能说明")
    st.write("""
    本系统提供以下功能模块：
    
    1. **数据加载**: 导入水表数据和热力数据
    2. **全年用水分析**: 整体统计分析，包括时段、周、月、季度用水分布
    3. **时段统计分析**: 按天/周/月/季度进行详细统计
    4. **交互式查询**: 支持时间范围、用户编号、月份、时段等多条件查询
    5. **模拟实时监控**: 基于已有数据模拟实时数据流入效果
    6. **热力分析**: 流量比计算、异常用户检测
    7. **异常用户分析**: 夜间高用水、低用水、零用水用户检测
    8. **报告生成**: 一键生成完整分析报告
    
    **使用方法**: 
    - 先在"数据加载"页面导入数据
    - 然后在各功能页面进行分析
    """)


elif page == "数据加载":
    st.write("## 数据加载")
    
    tab1, tab2 = st.tabs(["水表数据", "热力数据"])
    
    with tab1:
        st.write("### 水表数据加载")
        
        data_dir = st.text_input(
            "数据文件路径", 
            value=os.path.join(os.path.dirname(os.path.dirname(__file__)), "一整年数据分析"),
            help="输入包含数据文件的文件夹路径"
        )
        
        if os.path.exists(data_dir):
            data_files = [f for f in os.listdir(data_dir) if f.endswith(('.xlsx', '.xls', '.csv'))]
            selected_file = st.selectbox("选择数据文件", data_files if data_files else ["无可用文件"])
            
            col1, col2 = st.columns(2)
            with col1:
                end_date = st.text_input("数据截止日期", value="2017-11-1 23:59:00")
            
            if st.button("加载并预处理数据", key="load_water"):
                if selected_file and selected_file != "无可用文件":
                    file_path = os.path.join(data_dir, selected_file)
                    
                    with st.spinner("正在加载数据..."):
                        success, message = st.session_state.data_processor.load_data(file_path)
                        
                        if success:
                            st.success(message)
                            
                            with st.spinner("正在预处理数据..."):
                                success_pre, message_pre = st.session_state.data_processor.preprocess_water_data(end_date)
                                
                                if success_pre:
                                    st.success(message_pre)
                                    st.session_state.data_loaded = True
                                    
                                    df = st.session_state.data_processor.df_processed
                                    st.write(f"**数据统计:**")
                                    st.write(f"- 总记录数: {len(df)}")
                                    st.write(f"- 用户数: {df['HY_METER_NUMBER'].nunique()}")
                                    min_date, max_date = st.session_state.data_processor.get_date_range()
                                    st.write(f"- 日期范围: {min_date} 至 {max_date}")
                                    
                                    st.write("**数据预览:**")
                                    st.dataframe(df.head(10))
                                else:
                                    st.error(message_pre)
                        else:
                            st.error(message)
                else:
                    st.error("请选择有效的数据文件")
        else:
            st.error(f"路径不存在: {data_dir}")
    
    with tab2:
        st.write("### 热力数据加载")
        
        heat_data_dir = st.text_input(
            "热力数据文件路径", 
            value=os.path.join(os.path.dirname(os.path.dirname(__file__)), "热力分析"),
            help="输入包含热力数据文件的文件夹路径",
            key="heat_dir"
        )
        
        if os.path.exists(heat_data_dir):
            heat_files = [f for f in os.listdir(heat_data_dir) if f.endswith(('.xlsx', '.xls', '.csv'))]
            selected_heat_file = st.selectbox("选择热力数据文件", heat_files if heat_files else ["无可用文件"])
            
            if st.button("加载热力数据", key="load_heat"):
                if selected_heat_file and selected_heat_file != "无可用文件":
                    file_path = os.path.join(heat_data_dir, selected_heat_file)
                    
                    with st.spinner("正在加载热力数据..."):
                        success, message = st.session_state.heat_processor.load_heat_data(file_path)
                        
                        if success:
                            st.success(message)
                            st.session_state.heat_data_loaded = True
                            
                            df = st.session_state.heat_processor.df
                            st.write(f"**数据统计:**")
                            st.write(f"- 总记录数: {len(df)}")
                            st.write(f"- 列数: {len(df.columns)}")
                            
                            st.write("**数据预览:**")
                            st.dataframe(df.head(10))
                        else:
                            st.error(message)


elif page == "全年用水分析":
    if not st.session_state.data_loaded:
        st.warning("请先在'数据加载'页面加载数据")
    else:
        st.write("## 全年用水分析")
        
        with st.spinner("正在计算统计数据..."):
            df = st.session_state.data_processor.df_processed
            analyzer = st.session_state.analyzer
            
            hourly_stats = analyzer.get_hourly_stats(df)
            weekly_stats = analyzer.get_weekly_stats(df)
            monthly_stats = analyzer.get_monthly_stats(df)
            quarterly_stats = analyzer.get_quarterly_stats(df)
            user_stats = analyzer.get_user_consumption(df)
            abnormal_stats = analyzer.get_abnormal_users(df)
        
        st.write("### 整体概览")
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("总用水量", f"{quarterly_stats['total']:.2f} m³")
        with col2:
            st.metric("用户总数", f"{len(user_stats['users'])} 户")
        with col3:
            st.metric("异常用户", f"{abnormal_stats['total_abnormal']} 户")
        with col4:
            st.metric("高峰时段", f"{hourly_stats['peak_hour']}:00")
        
        st.write("---")
        
        tab1, tab2, tab3, tab4, tab5 = st.tabs(["时段分布", "周分布", "月分布", "季度分布", "用户排行"])
        
        with tab1:
            st.write("### 24小时用水分布")
            
            fig_hour = go.Figure()
            fig_hour.add_trace(go.Bar(
                x=hourly_stats['hours'],
                y=hourly_stats['values'],
                marker_color='#1f77b4'
            ))
            fig_hour.update_layout(
                title="各时段用水量",
                xaxis_title="小时",
                yaxis_title="用水量 (立方米)",
                xaxis=dict(tickmode='linear', tick0=0, dtick=1)
            )
            st.plotly_chart(fig_hour, use_container_width=True)
            
            st.write("**关键结论:**")
            total_hourly = sum(hourly_stats['values'])
            if total_hourly > 0:
                evening = sum(hourly_stats['values'][19:24])
                night = sum(hourly_stats['values'][0:5])
                st.info(f"""
                - 用水高峰时段: {hourly_stats['peak_hour']}:00
                - 用水低谷时段: {hourly_stats['valley_hour']}:00
                - 晚间(19:00-24:00)用水占比: {evening/total_hourly*100:.1f}%
                - 夜间(0:00-5:00)用水占比: {night/total_hourly*100:.1f}%
                """)
        
        with tab2:
            st.write("### 周用水分布")
            
            fig_week = go.Figure()
            fig_week.add_trace(go.Bar(
                x=weekly_stats['weekdays'],
                y=weekly_stats['values'],
                marker_color='#2ca02c'
            ))
            fig_week.update_layout(
                title="一周用水量分布",
                xaxis_title="星期",
                yaxis_title="用水量 (立方米)"
            )
            st.plotly_chart(fig_week, use_container_width=True)
            
            st.write("**关键结论:**")
            st.info(f"""
            - 一周用水高峰: {weekly_stats['max_weekday']}
            - 一周用水低谷: {weekly_stats['min_weekday']}
            """)
        
        with tab3:
            st.write("### 月度用水分布")
            
            fig_month = go.Figure()
            fig_month.add_trace(go.Bar(
                x=monthly_stats['months'],
                y=monthly_stats['values'],
                marker_color='#ff7f0e'
            ))
            fig_month.update_layout(
                title="各月用水量",
                xaxis_title="月份",
                yaxis_title="用水量 (立方米)"
            )
            st.plotly_chart(fig_month, use_container_width=True)
            
            st.write("**关键结论:**")
            st.info(f"""
            - 用水高峰月: {monthly_stats.get('max_month', 'N/A')}
            - 用水低谷月: {monthly_stats.get('min_month', 'N/A')}
            - 总用水量: {monthly_stats['total']:.2f} 立方米
            """)
        
        with tab4:
            st.write("### 季度用水分布")
            
            fig_quarter = make_subplots(rows=1, cols=2, specs=[[{"type": "domain"}, {"type": "xy"}]])
            
            fig_quarter.add_trace(go.Pie(
                labels=quarterly_stats['quarters'],
                values=quarterly_stats['values'],
                name="用水量占比"
            ), row=1, col=1)
            
            fig_quarter.add_trace(go.Bar(
                x=quarterly_stats['quarters'],
                y=quarterly_stats['values'],
                marker_color=['#1f77b4', '#2ca02c', '#ff7f0e', '#d62728'],
                name="用水量"
            ), row=1, col=2)
            
            fig_quarter.update_layout(
                title="季度用水量分布",
                showlegend=False
            )
            st.plotly_chart(fig_quarter, use_container_width=True)
            
            st.write("**关键结论:**")
            quarter_data = list(zip(quarterly_stats['quarters'], quarterly_stats['values'], quarterly_stats['percentages']))
            quarter_data_sorted = sorted(quarter_data, key=lambda x: x[1], reverse=True)
            
            st.info(f"""
            - 用水量最高季度: {quarter_data_sorted[0][0]} ({quarter_data_sorted[0][2]:.1f}%)
            - 用水量最低季度: {quarter_data_sorted[-1][0]} ({quarter_data_sorted[-1][2]:.1f}%)
            - 总用水量: {quarterly_stats['total']:.2f} 立方米
            """)
        
        with tab5:
            st.write("### 用户用水量排行")
            
            col1, col2 = st.columns(2)
            with col1:
                top_n = st.slider("显示前N名用户", min_value=5, max_value=50, value=10)
            
            top_users = user_stats['users'][:top_n]
            top_values = user_stats['consumptions'][:top_n]
            
            fig_user = go.Figure()
            fig_user.add_trace(go.Bar(
                x=[str(u) for u in top_users],
                y=top_values,
                marker_color='#9467bd'
            ))
            fig_user.update_layout(
                title=f"用水量前{top_n}用户",
                xaxis_title="用户编号",
                yaxis_title="用水量 (立方米)",
                xaxis_tickangle=-45
            )
            st.plotly_chart(fig_user, use_container_width=True)
            
            st.write("**用户用水统计表格:**")
            user_df = pd.DataFrame({
                '用户编号': user_stats['users'],
                '用水量(立方米)': user_stats['consumptions']
            })
            st.dataframe(user_df.head(top_n), use_container_width=True)


elif page == "时段统计分析":
    if not st.session_state.data_loaded:
        st.warning("请先在'数据加载'页面加载数据")
    else:
        st.write("## 时段统计分析")
        
        df = st.session_state.data_processor.df_processed
        analyzer = st.session_state.analyzer
        
        analysis_type = st.radio(
            "选择分析类型",
            ["按天统计", "按周统计", "按月统计", "按季度统计", "某月时段分析"]
        )
        
        if analysis_type == "按天统计":
            st.write("### 按天统计分析")
            
            daily_stats = analyzer.get_daily_stats(df)
            
            if daily_stats['dates']:
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=daily_stats['dates'],
                    y=daily_stats['values'],
                    mode='lines+markers',
                    line=dict(color='#1f77b4')
                ))
                fig.update_layout(
                    title="每日用水量趋势",
                    xaxis_title="日期",
                    yaxis_title="用水量 (立方米)",
                    xaxis_tickangle=-45
                )
                st.plotly_chart(fig, use_container_width=True)
                
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("总用水量", f"{daily_stats['total']:.2f} m³")
                with col2:
                    st.metric("日均用水量", f"{daily_stats['avg_daily']:.2f} m³")
                with col3:
                    st.metric("最大日用水量", f"{daily_stats['max_daily']:.2f} m³")
                with col4:
                    st.metric("最小日用水量", f"{daily_stats['min_daily']:.2f} m³")
            else:
                st.warning("无可用数据")
        
        elif analysis_type == "按周统计":
            st.write("### 按周统计分析")
            
            weekly_stats = analyzer.get_weekly_stats(df)
            
            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=weekly_stats['weekdays'],
                y=weekly_stats['values'],
                marker_color='#2ca02c'
            ))
            fig.update_layout(
                title="一周用水量分布",
                xaxis_title="星期",
                yaxis_title="用水量 (立方米)"
            )
            st.plotly_chart(fig, use_container_width=True)
            
            st.info(f"""
            - 一周用水高峰: {weekly_stats['max_weekday']}
            - 一周用水低谷: {weekly_stats['min_weekday']}
            - 总用水量: {weekly_stats['total']:.2f} 立方米
            """)
        
        elif analysis_type == "按月统计":
            st.write("### 按月统计分析")
            
            monthly_stats = analyzer.get_monthly_stats(df)
            
            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=monthly_stats['months'],
                y=monthly_stats['values'],
                marker_color='#ff7f0e'
            ))
            fig.update_layout(
                title="各月用水量",
                xaxis_title="月份",
                yaxis_title="用水量 (立方米)"
            )
            st.plotly_chart(fig, use_container_width=True)
            
            st.info(f"""
            - 用水高峰月: {monthly_stats.get('max_month', 'N/A')}
            - 用水低谷月: {monthly_stats.get('min_month', 'N/A')}
            """)
        
        elif analysis_type == "按季度统计":
            st.write("### 按季度统计分析")
            
            quarterly_stats = analyzer.get_quarterly_stats(df)
            
            fig = make_subplots(rows=1, cols=2, specs=[[{"type": "domain"}, {"type": "xy"}]])
            
            fig.add_trace(go.Pie(
                labels=quarterly_stats['quarters'],
                values=quarterly_stats['values'],
                textinfo='label+percent',
                name="用水量占比"
            ), row=1, col=1)
            
            fig.add_trace(go.Bar(
                x=quarterly_stats['quarters'],
                y=quarterly_stats['values'],
                marker_color=['#1f77b4', '#2ca02c', '#ff7f0e', '#d62728'],
                name="用水量"
            ), row=1, col=2)
            
            fig.update_layout(
                title="季度用水量分布",
                showlegend=False,
                height=500
            )
            st.plotly_chart(fig, use_container_width=True)
            
            st.write("**季度统计表格:**")
            quarter_df = pd.DataFrame({
                '季度': quarterly_stats['quarters'],
                '用水量(立方米)': quarterly_stats['values'],
                '占比(%)': [f"{p:.1f}%" for p in quarterly_stats['percentages']]
            })
            st.dataframe(quarter_df, use_container_width=True)
        
        elif analysis_type == "某月时段分析":
            st.write("### 某月时段分析")
            
            month = st.selectbox("选择月份", range(1, 13), index=0)
            
            hourly_in_month = analyzer.get_hourly_by_month(df, month)
            daily_in_month = analyzer.get_daily_in_month(df, month)
            
            col1, col2 = st.columns(2)
            
            with col1:
                if hourly_in_month['values']:
                    fig = go.Figure()
                    fig.add_trace(go.Bar(
                        x=hourly_in_month['hours'],
                        y=hourly_in_month['values'],
                        marker_color='#1f77b4'
                    ))
                    fig.update_layout(
                        title=f"{month}月24小时用水分布",
                        xaxis_title="小时",
                        yaxis_title="用水量 (立方米)"
                    )
                    st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                if daily_in_month['days']:
                    fig = go.Figure()
                    fig.add_trace(go.Scatter(
                        x=daily_in_month['days'],
                        y=daily_in_month['values'],
                        mode='lines+markers',
                        line=dict(color='#ff7f0e')
                    ))
                    fig.update_layout(
                        title=f"{month}月每日用水量",
                        xaxis_title="日期",
                        yaxis_title="用水量 (立方米)"
                    )
                    st.plotly_chart(fig, use_container_width=True)


elif page == "交互式查询":
    if not st.session_state.data_loaded:
        st.warning("请先在'数据加载'页面加载数据")
    else:
        st.write("## 交互式查询")
        
        df = st.session_state.data_processor.df_processed
        analyzer = st.session_state.analyzer
        processor = st.session_state.data_processor
        
        st.write("### 查询条件设置")
        
        col1, col2 = st.columns(2)
        
        with col1:
            query_type = st.radio(
                "查询类型",
                ["时间范围查询", "用户查询", "月度查询", "时段查询"]
            )
        
        with col2:
            show_chart = st.checkbox("显示图表", value=True)
        
        if query_type == "时间范围查询":
            st.write("#### 时间范围查询")
            
            min_date, max_date = processor.get_date_range()
            
            col1, col2 = st.columns(2)
            with col1:
                start_date = st.date_input("开始日期", value=min_date, min_value=min_date, max_value=max_date)
            with col2:
                end_date = st.date_input("结束日期", value=max_date, min_value=min_date, max_value=max_date)
            
            if st.button("执行查询"):
                with st.spinner("正在查询..."):
                    filtered_df = processor.filter_data(start_date=start_date, end_date=end_date)
                    
                    if filtered_df.empty:
                        st.warning("无符合条件的数据")
                    else:
                        daily_stats = analyzer.get_daily_stats(filtered_df)
                        hourly_stats = analyzer.get_hourly_stats(filtered_df)
                        user_stats = analyzer.get_user_consumption(filtered_df)
                        
                        st.write("### 查询结果")
                        
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("总用水量", f"{daily_stats['total']:.2f} m³")
                        with col2:
                            st.metric("涉及用户数", f"{len(user_stats['users'])} 户")
                        with col3:
                            st.metric("记录数", f"{len(filtered_df)} 条")
                        
                        if show_chart:
                            st.write("#### 每日用水趋势")
                            
                            if daily_stats['dates']:
                                fig = go.Figure()
                                fig.add_trace(go.Scatter(
                                    x=daily_stats['dates'],
                                    y=daily_stats['values'],
                                    mode='lines+markers'
                                ))
                                fig.update_layout(
                                    title=f"{start_date} 至 {end_date} 每日用水量",
                                    xaxis_title="日期",
                                    yaxis_title="用水量 (立方米)"
                                )
                                st.plotly_chart(fig, use_container_width=True)
                            
                            st.write("#### 时段分布")
                            if hourly_stats['values']:
                                fig = go.Figure()
                                fig.add_trace(go.Bar(
                                    x=hourly_stats['hours'],
                                    y=hourly_stats['values']
                                ))
                                fig.update_layout(
                                    title="时段用水量分布",
                                    xaxis_title="小时",
                                    yaxis_title="用水量 (立方米)"
                                )
                                st.plotly_chart(fig, use_container_width=True)
                        
                        st.write("#### 数据预览")
                        st.dataframe(filtered_df.head(50), use_container_width=True)
        
        elif query_type == "用户查询":
            st.write("#### 用户用水查询")
            
            user_list = processor.get_user_list()
            
            selected_users = st.multiselect(
                "选择用户编号（可多选）",
                user_list,
                default=user_list[:3] if len(user_list) >= 3 else user_list
            )
            
            if st.button("查询用户数据"):
                if not selected_users:
                    st.warning("请选择至少一个用户")
                else:
                    with st.spinner("正在查询..."):
                        filtered_df = processor.filter_data(user_ids=selected_users)
                        
                        if filtered_df.empty:
                            st.warning("无符合条件的数据")
                        else:
                            user_stats = analyzer.get_user_consumption(filtered_df)
                            daily_stats = analyzer.get_daily_stats(filtered_df)
                            
                            st.write("### 查询结果")
                            
                            col1, col2 = st.columns(2)
                            with col1:
                                st.metric("总用水量", f"{user_stats['total']:.2f} m³")
                            with col2:
                                st.metric("查询用户数", f"{len(selected_users)} 户")
                            
                            if show_chart and daily_stats['dates']:
                                st.write("#### 用水趋势")
                                fig = go.Figure()
                                fig.add_trace(go.Scatter(
                                    x=daily_stats['dates'],
                                    y=daily_stats['values'],
                                    mode='lines+markers'
                                ))
                                fig.update_layout(
                                    title="用户每日用水量趋势",
                                    xaxis_title="日期",
                                    yaxis_title="用水量 (立方米)"
                                )
                                st.plotly_chart(fig, use_container_width=True)
                            
                            st.write("#### 用户用水量统计")
                            user_df = pd.DataFrame({
                                '用户编号': user_stats['users'],
                                '用水量(立方米)': user_stats['consumptions']
                            })
                            st.dataframe(user_df, use_container_width=True)
                            
                            st.write("#### 数据预览")
                            st.dataframe(filtered_df.head(50), use_container_width=True)
        
        elif query_type == "月度查询":
            st.write("#### 月度用水查询")
            
            selected_months = st.multiselect(
                "选择月份（可多选）",
                list(range(1, 13)),
                default=[6, 7, 8]
            )
            
            if st.button("查询月度数据"):
                if not selected_months:
                    st.warning("请选择至少一个月份")
                else:
                    with st.spinner("正在查询..."):
                        filtered_df = processor.filter_data(months=selected_months)
                        
                        if filtered_df.empty:
                            st.warning("无符合条件的数据")
                        else:
                            monthly_stats = analyzer.get_monthly_stats(filtered_df)
                            hourly_stats = analyzer.get_hourly_stats(filtered_df)
                            
                            st.write("### 查询结果")
                            
                            col1, col2 = st.columns(2)
                            with col1:
                                st.metric("总用水量", f"{monthly_stats['total']:.2f} m³")
                            with col2:
                                st.metric("查询月份", f"{len(selected_months)} 个")
                            
                            if show_chart:
                                col1, col2 = st.columns(2)
                                
                                with col1:
                                    if monthly_stats['values']:
                                        fig = go.Figure()
                                        fig.add_trace(go.Bar(
                                            x=monthly_stats['months'],
                                            y=monthly_stats['values']
                                        ))
                                        fig.update_layout(
                                            title="各月用水量",
                                            xaxis_title="月份",
                                            yaxis_title="用水量 (立方米)"
                                        )
                                        st.plotly_chart(fig, use_container_width=True)
                                
                                with col2:
                                    if hourly_stats['values']:
                                        fig = go.Figure()
                                        fig.add_trace(go.Bar(
                                            x=hourly_stats['hours'],
                                            y=hourly_stats['values'],
                                            marker_color='#ff7f0e'
                                        ))
                                        fig.update_layout(
                                            title="时段用水分布",
                                            xaxis_title="小时",
                                            yaxis_title="用水量 (立方米)"
                                        )
                                        st.plotly_chart(fig, use_container_width=True)
                            
                            st.write("#### 数据预览")
                            st.dataframe(filtered_df.head(50), use_container_width=True)
        
        elif query_type == "时段查询":
            st.write("#### 时段用水查询")
            
            col1, col2 = st.columns(2)
            with col1:
                start_hour = st.slider("开始时段", min_value=0, max_value=23, value=0)
            with col2:
                end_hour = st.slider("结束时段", min_value=0, max_value=23, value=23)
            
            selected_weekdays = st.multiselect(
                "选择星期（可选，不选则全部）",
                ["周一", "周二", "周三", "周四", "周五", "周六", "周日"],
                default=[]
            )
            
            weekday_map = {"周一": 0, "周二": 1, "周三": 2, "周四": 3, "周五": 4, "周六": 5, "周日": 6}
            weekdays = [weekday_map[w] for w in selected_weekdays] if selected_weekdays else None
            hours = list(range(start_hour, end_hour + 1))
            
            if st.button("查询时段数据"):
                with st.spinner("正在查询..."):
                    filtered_df = processor.filter_data(hours=hours, weekdays=weekdays)
                    
                    if filtered_df.empty:
                        st.warning("无符合条件的数据")
                    else:
                        hourly_stats = analyzer.get_hourly_stats(filtered_df)
                        weekly_stats = analyzer.get_weekly_stats(filtered_df)
                        
                        st.write("### 查询结果")
                        
                        col1, col2 = st.columns(2)
                        with col1:
                            st.metric("总用水量", f"{hourly_stats['total']:.2f} m³")
                        with col2:
                            st.metric("查询时段", f"{start_hour}:00 - {end_hour}:59")
                        
                        if show_chart:
                            col1, col2 = st.columns(2)
                            
                            with col1:
                                if hourly_stats['values']:
                                    fig = go.Figure()
                                    fig.add_trace(go.Bar(
                                        x=hourly_stats['hours'],
                                        y=hourly_stats['values']
                                    ))
                                    fig.update_layout(
                                        title="时段用水量分布",
                                        xaxis_title="小时",
                                        yaxis_title="用水量 (立方米)"
                                    )
                                    st.plotly_chart(fig, use_container_width=True)
                            
                            with col2:
                                if weekly_stats['values']:
                                    fig = go.Figure()
                                    fig.add_trace(go.Bar(
                                        x=weekly_stats['weekdays'],
                                        y=weekly_stats['values'],
                                        marker_color='#2ca02c'
                                    ))
                                    fig.update_layout(
                                        title="周用水量分布",
                                        xaxis_title="星期",
                                        yaxis_title="用水量 (立方米)"
                                    )
                                    st.plotly_chart(fig, use_container_width=True)
                        
                        st.write("#### 数据预览")
                        st.dataframe(filtered_df.head(50), use_container_width=True)


elif page == "模拟实时监控":
    if not st.session_state.data_loaded:
        st.warning("请先在'数据加载'页面加载数据")
    else:
        st.write("## 模拟实时监控")
        
        df = st.session_state.data_processor.df_processed
        
        if st.session_state.simulator is None:
            st.session_state.simulator = RealTimeSimulator(df)
        
        simulator = st.session_state.simulator
        
        st.write("### 监控控制")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            step_size = st.slider("每次处理记录数", min_value=10, max_value=1000, value=100)
        with col2:
            auto_play = st.checkbox("自动播放", value=False)
        with col3:
            if st.button("重置"):
                simulator.reset()
        with col4:
            if st.button("下一步"):
                simulator.step(step_size)
        
        st.write("---")
        
        if auto_play:
            simulator.step(step_size)
        
        stats = simulator.get_current_stats()
        
        st.write("### 实时监控看板")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                "当前时间",
                stats.get('current_time', 'N/A').strftime('%Y-%m-%d %H:%M') if stats.get('current_time') else 'N/A'
            )
        
        with col2:
            st.metric(
                "累计处理记录",
                f"{stats.get('records_processed', 0)} 条"
            )
        
        with col3:
            st.metric(
                "累计用水量",
                f"{stats.get('total_water', 0):.2f} m³"
            )
        
        with col4:
            st.metric(
                "处理进度",
                f"{stats.get('progress', 0):.1f}%"
            )
        
        st.progress(stats.get('progress', 0) / 100)
        
        st.write("---")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("### 活跃用户趋势")
            
            if simulator.recent_data:
                recent_df = pd.DataFrame(simulator.recent_data[-500:] if len(simulator.recent_data) > 500 else simulator.recent_data)
                
                if 'HY_TIME_STAMP' in recent_df.columns and len(recent_df) > 0:
                    recent_df['time_group'] = recent_df['HY_TIME_STAMP'].dt.strftime('%H:%M')
                    user_counts = recent_df.groupby('time_group')['HY_METER_NUMBER'].nunique()
                    
                    fig = go.Figure()
                    fig.add_trace(go.Scatter(
                        x=user_counts.index,
                        y=user_counts.values,
                        mode='lines+markers',
                        fill='tozeroy'
                    ))
                    fig.update_layout(
                        title="活跃用户数趋势",
                        xaxis_title="时间",
                        yaxis_title="活跃用户数"
                    )
                    st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.write("### 实时用水流量")
            
            if simulator.recent_data:
                recent_df = pd.DataFrame(simulator.recent_data[-500:] if len(simulator.recent_data) > 500 else simulator.recent_data)
                
                if 'HY_TIME_STAMP' in recent_df.columns and len(recent_df) > 0:
                    recent_df['time_group'] = recent_df['HY_TIME_STAMP'].dt.strftime('%H:%M')
                    
                    valid_data = recent_df[(recent_df['check'] == 1) & (recent_df['单位时间用水'].notna())]
                    if not valid_data.empty:
                        water_flow = valid_data.groupby('time_group')['单位时间用水'].sum() / 1000
                        
                        fig = go.Figure()
                        fig.add_trace(go.Bar(
                            x=water_flow.index,
                            y=water_flow.values,
                            marker_color='#ff7f0e'
                        ))
                        fig.update_layout(
                            title="时段用水量",
                            xaxis_title="时间",
                            yaxis_title="用水量 (立方米)"
                        )
                        st.plotly_chart(fig, use_container_width=True)
        
        st.write("---")
        st.write("### 异常提醒")
        
        if simulator.recent_data:
            recent_df = pd.DataFrame(simulator.recent_data[-1000:] if len(simulator.recent_data) > 1000 else simulator.recent_data)
            
            valid_data = recent_df[(recent_df['check'] == 1) & (recent_df['单位时间用水'].notna())]
            
            if not valid_data.empty:
                high_usage = valid_data[valid_data['单位时间用水'] > 100]
                
                if len(high_usage) > 0:
                    st.warning(f"⚠️ 检测到大流量用水记录: {len(high_usage)} 条")
                    st.dataframe(high_usage[['HY_METER_NUMBER', 'HY_TIME_STAMP', '单位时间用水']].head(10), use_container_width=True)
                else:
                    st.success("✅ 近期无异常大流量用水记录")


elif page == "热力分析":
    if not st.session_state.heat_data_loaded:
        st.warning("请先在'数据加载'页面加载热力数据")
    else:
        st.write("## 热力分析")
        
        processor = st.session_state.heat_processor
        
        st.write("### 计算参数设置")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            ReZhiBiao = st.number_input("热指标 q (W/m²)", value=1.0, min_value=0.1, max_value=10.0, step=0.1)
        with col2:
            Gongshui = st.number_input("供水温度 tg (°C)", value=3.5, min_value=0.0, max_value=100.0, step=0.5)
        with col3:
            HuiShui = st.number_input("回水温度 th (°C)", value=3.0, min_value=0.0, max_value=100.0, step=0.5)
        
        if st.button("执行热力分析"):
            with st.spinner("正在计算..."):
                result = processor.analyze_heat_data(ReZhiBiao, Gongshui, HuiShui)
                
                if "error" in result:
                    st.error(result["error"])
                else:
                    st.write("### 分析结果")
                    
                    col1, col2, col3, col4 = st.columns(4)
                    
                    with col1:
                        st.metric("总户数", f"{result['total_users']} 户")
                    with col2:
                        st.metric("正常用户", f"{result['normal_users']} 户")
                    with col3:
                        st.metric("异常用户", f"{result['abnormal_users']} 户")
                    with col4:
                        st.metric("偷热嫌疑", f"{result['steal_suspicion']} 户")
                    
                    st.write("---")
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.write("### 异常情况统计")
                        
                        anomaly_data = {
                            '类型': ['无面积数据', '停热用户', '流量异常', '偷热嫌疑'],
                            '数量': [
                                result['no_area'],
                                result['stop_heat'],
                                result['flow_abnormal'],
                                result['steal_suspicion']
                            ]
                        }
                        anomaly_df = pd.DataFrame(anomaly_data)
                        
                        fig = go.Figure()
                        fig.add_trace(go.Pie(
                            labels=anomaly_df['类型'],
                            values=anomaly_df['数量'],
                            textinfo='label+percent',
                            marker_colors=['#1f77b4', '#2ca02c', '#ff7f0e', '#d62728']
                        ))
                        fig.update_layout(title="异常用户分布")
                        st.plotly_chart(fig, use_container_width=True)
                    
                    with col2:
                        st.write("### 详细统计表格")
                        st.dataframe(anomaly_df, use_container_width=True)
                        
                        if result['steal_suspicion'] > 0:
                            st.error(f"⚠️ 发现 {result['steal_suspicion']} 户存在偷热嫌疑，建议重点关注！")
                        
                        if result['flow_abnormal'] > 0:
                            st.warning(f"⚠️ 发现 {result['flow_abnormal']} 户流量异常，需要核实")
                    
                    st.write("---")
                    st.write("### 用户详细数据")
                    
                    df = result['df']
                    
                    tab1, tab2, tab3, tab4 = st.tabs(["全部用户", "偷热嫌疑", "流量异常", "停热用户"])
                    
                    with tab1:
                        st.dataframe(df, use_container_width=True)
                    
                    with tab2:
                        steal_df = df[df['备注'] == '存在偷热嫌疑']
                        if not steal_df.empty:
                            st.dataframe(steal_df, use_container_width=True)
                        else:
                            st.info("无偷热嫌疑用户")
                    
                    with tab3:
                        flow_df = df[df['备注'] == '流量异常']
                        if not flow_df.empty:
                            st.dataframe(flow_df, use_container_width=True)
                        else:
                            st.info("无流量异常用户")
                    
                    with tab4:
                        stop_df = df[df['备注'] == '停热']
                        if not stop_df.empty:
                            st.dataframe(stop_df, use_container_width=True)
                        else:
                            st.info("无停热用户")


elif page == "异常用户分析":
    if not st.session_state.data_loaded:
        st.warning("请先在'数据加载'页面加载数据")
    else:
        st.write("## 异常用户分析")
        
        df = st.session_state.data_processor.df_processed
        analyzer = st.session_state.analyzer
        
        with st.spinner("正在分析异常用户..."):
            abnormal_stats = analyzer.get_abnormal_users(df)
            user_stats = analyzer.get_user_consumption(df)
        
        st.write("### 异常用户概览")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("总用户数", f"{len(user_stats['users'])} 户")
        with col2:
            st.metric("夜间高用水用户", f"{len(abnormal_stats['night_high_users'])} 户")
        with col3:
            st.metric("低用水量用户", f"{len(abnormal_stats['low_users'])} 户")
        with col4:
            st.metric("零用水量用户", f"{len(abnormal_stats['zero_users'])} 户")
        
        st.write("---")
        
        tab1, tab2, tab3 = st.tabs(["夜间高用水用户", "低用水量用户", "零用水量用户"])
        
        with tab1:
            st.write("### 夜间高用水用户分析")
            st.info("定义: 夜间(2:00-5:00)用水量超过50立方米的用户")
            
            night_high = abnormal_stats['night_high_users']
            
            if night_high:
                users = [u for u, v in night_high]
                values = [v for u, v in night_high]
                
                fig = go.Figure()
                fig.add_trace(go.Bar(
                    x=[str(u) for u in users],
                    y=values,
                    marker_color='#d62728'
                ))
                fig.update_layout(
                    title="夜间高用水用户排行",
                    xaxis_title="用户编号",
                    yaxis_title="夜间用水量 (立方米)",
                    xaxis_tickangle=-45
                )
                st.plotly_chart(fig, use_container_width=True)
                
                st.write("#### 用户列表")
                night_df = pd.DataFrame({
                    '用户编号': users,
                    '夜间用水量(立方米)': values
                })
                st.dataframe(night_df, use_container_width=True)
                
                st.warning(f"⚠️ 共发现 {len(night_high)} 户夜间高用水用户，建议核实是否存在漏水或异常用水情况")
            else:
                st.success("✅ 未发现夜间高用水用户")
        
        with tab2:
            st.write("### 低用水量用户分析")
            st.info("定义: 全年用水量低于10立方米的用户（可能为空户）")
            
            low_users = abnormal_stats['low_users']
            
            if low_users:
                users = [u for u, v in low_users]
                values = [v for u, v in low_users]
                
                fig = go.Figure()
                fig.add_trace(go.Bar(
                    x=[str(u) for u in users],
                    y=values,
                    marker_color='#ff7f0e'
                ))
                fig.update_layout(
                    title="低用水量用户排行",
                    xaxis_title="用户编号",
                    yaxis_title="用水量 (立方米)",
                    xaxis_tickangle=-45
                )
                st.plotly_chart(fig, use_container_width=True)
                
                st.write("#### 用户列表")
                low_df = pd.DataFrame({
                    '用户编号': users,
                    '用水量(立方米)': values
                })
                st.dataframe(low_df, use_container_width=True)
                
                st.warning(f"⚠️ 共发现 {len(low_users)} 户低用水量用户，可能为空户，建议核实")
            else:
                st.success("✅ 未发现低用水量用户")
        
        with tab3:
            st.write("### 零用水量用户分析")
            st.info("定义: 全年用水量为0的用户")
            
            zero_users = abnormal_stats['zero_users']
            
            if zero_users:
                st.write(f"**共发现 {len(zero_users)} 户零用水量用户:**")
                
                zero_df = pd.DataFrame({
                    '用户编号': [str(u) for u in zero_users]
                })
                st.dataframe(zero_df, use_container_width=True)
                
                st.error(f"⚠️ 共发现 {len(zero_users)} 户零用水量用户，强烈建议核实是否为空户或表计故障")
            else:
                st.success("✅ 未发现零用水量用户")
        
        st.write("---")
        st.write("### 用户用水量分布")
        
        if user_stats['consumptions']:
            fig = go.Figure()
            fig.add_trace(go.Histogram(
                x=user_stats['consumptions'],
                nbinsx=20,
                marker_color='#1f77b4'
            ))
            fig.update_layout(
                title="用户用水量分布直方图",
                xaxis_title="用水量 (立方米)",
                yaxis_title="用户数"
            )
            st.plotly_chart(fig, use_container_width=True)
            
            st.write("**统计信息:**")
            col1, col2, col3, col4 = st.columns(4)
            
            consumptions = user_stats['consumptions']
            with col1:
                st.metric("平均用水量", f"{np.mean(consumptions):.2f} m³")
            with col2:
                st.metric("中位数", f"{np.median(consumptions):.2f} m³")
            with col3:
                st.metric("最大值", f"{np.max(consumptions):.2f} m³")
            with col4:
                st.metric("最小值", f"{np.min(consumptions):.2f} m³")


elif page == "报告生成":
    st.write("## 报告生成")
    
    generator = st.session_state.report_generator
    
    tab1, tab2, tab3 = st.tabs(["生成报告", "查看历史报告", "报告说明"])
    
    with tab1:
        st.write("### 生成新报告")
        
        report_type = st.radio(
            "选择报告类型",
            ["用水分析报告", "热力分析报告"]
        )
        
        if report_type == "用水分析报告":
            if not st.session_state.data_loaded:
                st.warning("请先在'数据加载'页面加载水表数据")
            else:
                st.write("#### 报告选项")
                
                col1, col2 = st.columns(2)
                with col1:
                    report_title = st.text_input("报告标题", value="全年用水分析报告")
                with col2:
                    include_charts = st.checkbox("包含图表分析", value=True)
                
                if st.button("生成用水分析报告"):
                    with st.spinner("正在生成报告..."):
                        df = st.session_state.data_processor.df_processed
                        analyzer = st.session_state.analyzer
                        
                        stats = {
                            'hourly': analyzer.get_hourly_stats(df),
                            'daily': analyzer.get_daily_stats(df),
                            'weekly': analyzer.get_weekly_stats(df),
                            'monthly': analyzer.get_monthly_stats(df),
                            'quarterly': analyzer.get_quarterly_stats(df),
                            'user': analyzer.get_user_consumption(df),
                            'abnormal': analyzer.get_abnormal_users(df)
                        }
                        
                        min_date, max_date = st.session_state.data_processor.get_date_range()
                        date_range = (str(min_date), str(max_date)) if min_date and max_date else None
                        
                        filepath = generator.generate_water_report(
                            stats,
                            report_type=report_title,
                            date_range=date_range
                        )
                        
                        st.success(f"报告已生成: {filepath}")
                        
                        with open(filepath, 'r', encoding='utf-8') as f:
                            report_content = f.read()
                        
                        st.text_area("报告预览", report_content, height=400)
        
        elif report_type == "热力分析报告":
            if not st.session_state.heat_data_loaded:
                st.warning("请先在'数据加载'页面加载热力数据")
            else:
                st.write("#### 计算参数")
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    ReZhiBiao = st.number_input("热指标 q", value=1.0, key="report_q")
                with col2:
                    Gongshui = st.number_input("供水温度", value=3.5, key="report_gong")
                with col3:
                    HuiShui = st.number_input("回水温度", value=3.0, key="report_hui")
                
                if st.button("生成热力分析报告"):
                    with st.spinner("正在生成报告..."):
                        processor = st.session_state.heat_processor
                        result = processor.analyze_heat_data(ReZhiBiao, Gongshui, HuiShui)
                        
                        if "error" in result:
                            st.error(result["error"])
                        else:
                            filepath = generator.generate_heat_report(
                                result,
                                ReZhiBiao,
                                Gongshui,
                                HuiShui
                            )
                            
                            st.success(f"报告已生成: {filepath}")
                            
                            with open(filepath, 'r', encoding='utf-8') as f:
                                report_content = f.read()
                            
                            st.text_area("报告预览", report_content, height=400)
    
    with tab2:
        st.write("### 历史报告列表")
        
        reports = generator.get_report_list()
        
        if reports:
            for report in reports:
                col1, col2, col3, col4 = st.columns([3, 2, 1, 1])
                with col1:
                    st.write(f"**{report['filename']}**")
                with col2:
                    st.write(f"修改时间: {report['modified']}")
                with col3:
                    st.write(f"大小: {report['size']}")
                with col4:
                    if st.button("查看", key=f"view_{report['filename']}"):
                        with open(report['filepath'], 'r', encoding='utf-8') as f:
                            content = f.read()
                        st.text_area("报告内容", content, height=400, key=f"content_{report['filename']}")
                st.write("---")
        else:
            st.info("暂无历史报告，请先生成报告")
    
    with tab3:
        st.write("### 报告说明")
        
        st.write("""
        #### 用水分析报告包含内容:
        
        1. **整体统计概览**
           - 总用水量、用户数、户均用水量
           - 用水高峰月/低谷月
        
        2. **时段用水分析**
           - 24小时用水分布
           - 高峰/低谷时段
           - 夜间/晚间用水占比
        
        3. **周用水分析**
           - 一周各日用水量
           - 高峰/低谷日期
        
        4. **月度用水分析**
           - 各月用水量统计
        
        5. **季度用水分析**
           - 各季度用水量及占比
        
        6. **用户用水排行**
           - 用水量前10用户
        
        7. **异常用户分析**
           - 夜间高用水用户
           - 低用水量用户（可能为空户）
           - 零用水量用户
        
        ---
        
        #### 热力分析报告包含内容:
        
        1. **计算参数**
           - 热指标、供水温度、回水温度
        
        2. **用户统计**
           - 总户数、正常用户、异常用户
        
        3. **异常情况明细**
           - 无面积数据用户
           - 停热用户
           - 流量异常用户
           - 偷热嫌疑用户
        
        4. **处理建议**
        """)


st.sidebar.write("---")
st.sidebar.write("### 系统状态")
if st.session_state.data_loaded:
    st.sidebar.success("✅ 水表数据已加载")
else:
    st.sidebar.warning("⚠️ 水表数据未加载")

if st.session_state.heat_data_loaded:
    st.sidebar.success("✅ 热力数据已加载")
else:
    st.sidebar.warning("⚠️ 热力数据未加载")

st.sidebar.write("---")
st.sidebar.write("### 使用提示")
st.sidebar.info("""
1. 先在'数据加载'页面导入数据
2. 然后在各功能页面进行分析
3. 最后可在'报告生成'页面导出报告
""")
