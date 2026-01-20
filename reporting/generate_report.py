"""
月报生成主程序 - CLI 入口

使用示例:
    python generate_report.py --month 2025-06
    python generate_report.py --month 2025-06 --output custom_report.md
"""
import argparse
from datetime import datetime
from pathlib import Path
import sys

from jinja2 import Environment, FileSystemLoader

from .config import ASSETS_DIR, TEMPLATES_DIR, REPORTS_DIR
from .metrics import (
    load_data,
    calculate_headcount_metrics,
    aggregate_attendance,
    aggregate_by_org,
    calculate_monthly_trend,
    get_prev_month,
    calculate_mom_changes,
    calculate_attendance_mom,
    build_current_profile,
    summarize_profile,
    calculate_turnover_by_dimension,
    calculate_turnover_by_tenure,
    calculate_net_change_waterfall,
)
from .viz import (
    create_kpi_cards,
    create_trend_chart,
    create_org_stacked_bar,
    create_attendance_pie,
    create_work_hours_distribution,
    create_summary_table_image,
    create_categorical_bar,
    create_bucket_bar,
    create_dimension_turnover_chart,
    create_tenure_turnover_chart,
    create_waterfall_chart,
)


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description='生成人力数据分析月报（支持 Markdown 和 HTML 交互式报告）'
    )
    parser.add_argument(
        '--month',
        type=str,
        required=True,
        help='报告月份，格式: YYYY-MM，例如: 2025-06'
    )
    parser.add_argument(
        '--output',
        type=str,
        default=None,
        help='输出文件路径（默认: reporting/reports/report_YYYY-MM.html）'
    )
    parser.add_argument(
        '--no-cache',
        action='store_true',
        help='不使用 Parquet 缓存，强制从 CSV 加载'
    )
    
    return parser.parse_args()


def generate_report(report_month: str, output_path: Path = None, use_cache: bool = True):
    """
    生成月报主流程
    
    Args:
        report_month: 报告月份 'YYYY-MM'
        output_path: 输出文件路径
        use_cache: 是否使用数据缓存
    """
    print(f"\n{'='*60}")
    print(f"开始生成月报: {report_month}")
    print(f"{'='*60}\n")
    
    # 1. 加载数据
    print("步骤 1/5: 加载数据...")
    data = load_data(use_cache=use_cache)
    df_job = data['job']
    df_person = data['person']
    df_attendance = data['attendance']
    df_org = data['org']
    
    # 2. 计算指标
    print("\n步骤 2/5: 计算指标...")
    metrics = calculate_headcount_metrics(df_job, report_month)
    print(f"  期末在职: {metrics['eop_headcount']} 人")
    print(f"  入职: {metrics['join_count']} 人")
    print(f"  离职: {metrics['leave_count']} 人")
    print(f"  离职率: {metrics['turnover_rate']}%")
    
    attendance = aggregate_attendance(df_attendance, report_month)
    print(f"  出勤天数: {attendance['total_days']} 天")
    print(f"  人均工时: {attendance['avg_work_hours']} 小时")
    
    org_summary = aggregate_by_org(df_job, df_org, report_month, top_n=10)
    trend_data = calculate_monthly_trend(df_job, report_month, periods=6)

    # 新增深化分析维度
    print("  计算部门维度分析...")
    dept_turnover = calculate_turnover_by_dimension(df_job, df_person, report_month, dimension="dept", top_n=10)
    print("  计算职能维度分析...")
    function_turnover = calculate_turnover_by_dimension(df_job, df_person, report_month, dimension="function", top_n=10)
    print("  计算工龄分层离职率...")
    tenure_turnover = calculate_turnover_by_tenure(df_job, df_person, report_month)
    print("  计算月度净增长数据...")
    waterfall_data = calculate_net_change_waterfall(df_job, report_month, periods=6)

    # 环比指标
    prev_month = get_prev_month(report_month)
    prev_metrics = calculate_headcount_metrics(df_job, prev_month)
    prev_attendance = aggregate_attendance(df_attendance, prev_month)
    mom = calculate_mom_changes(metrics, prev_metrics)
    attendance_mom = calculate_attendance_mom(attendance, prev_attendance)

    # 人力画像
    profile = build_current_profile(df_job, df_person, report_month)
    profile_summary = summarize_profile(profile)
    profile_flags = {
        "has_education": "education" in profile_summary and not profile_summary["education"].empty,
        "has_function": "function" in profile_summary and not profile_summary["function"].empty,
        "has_city": "city" in profile_summary and not profile_summary["city"].empty,
        "has_age": "age" in profile_summary and not profile_summary["age"].empty,
        "has_age_stats": "age_stats" in profile_summary and not profile_summary["age_stats"].empty,
        "has_tenure": "tenure" in profile_summary and not profile_summary["tenure"].empty,
        "has_tenure_stats": "tenure_stats" in profile_summary and not profile_summary["tenure_stats"].empty,
    }
    
    # 3. 生成图表
    print("\n步骤 3/5: 生成图表...")
    assets_month_dir = ASSETS_DIR / report_month
    assets_month_dir.mkdir(parents=True, exist_ok=True)
    
    # KPI 卡片
    kpi_path = assets_month_dir / "kpi_cards.png"
    create_kpi_cards(metrics, kpi_path)
    
    # 趋势图
    trend_path = assets_month_dir / "trend_chart.png"
    create_trend_chart(trend_data, trend_path)
    
    # 组织堆叠图
    org_chart_path = assets_month_dir / "org_chart.png"
    create_org_stacked_bar(org_summary, org_chart_path)
    
    # 考勤饼图
    attendance_pie_path = assets_month_dir / "attendance_pie.png"
    create_attendance_pie(attendance, attendance_pie_path)
    
    # 工作时长分布
    hours_dist_path = assets_month_dir / "work_hours_dist.png"
    create_work_hours_distribution(attendance['detail_by_employee'], hours_dist_path)
    
    # 部门数据表图片
    org_table_path = assets_month_dir / "org_table.png"
    create_summary_table_image(org_summary, org_table_path, title="Top 10 部门数据汇总")

    # 人力画像图表
    education_path = assets_month_dir / "education_dist.png"
    function_path = assets_month_dir / "function_dist.png"
    city_path = assets_month_dir / "city_dist.png"
    age_path = assets_month_dir / "age_dist.png"
    tenure_path = assets_month_dir / "tenure_dist.png"

    if "education" in profile_summary:
        create_categorical_bar(profile_summary["education"], "学历", "人数", "学历结构分布（Top 8）", education_path)
    if "function" in profile_summary:
        create_categorical_bar(profile_summary["function"], "职能大类", "人数", "职能大类分布（Top 8）", function_path)
    if "city" in profile_summary:
        create_categorical_bar(profile_summary["city"], "城市", "人数", "工作城市分布（Top 8）", city_path)
    if "age" in profile_summary:
        create_bucket_bar(profile_summary["age"], "年龄段", "人数", "年龄分布", age_path)
    if "tenure" in profile_summary:
        create_bucket_bar(profile_summary["tenure"], "司龄段", "人数", "司龄分布", tenure_path)
    
    # 新增深化维度图表
    print("  生成部门维度离职率图表...")
    dept_turnover_path = assets_month_dir / "dept_turnover.png"
    create_dimension_turnover_chart(dept_turnover, "部门", dept_turnover_path)
    
    print("  生成职能维度离职率图表...")
    function_turnover_path = assets_month_dir / "function_turnover.png"
    create_dimension_turnover_chart(function_turnover, "职能", function_turnover_path)
    
    print("  生成工龄分层离职率图表...")
    tenure_turnover_path = assets_month_dir / "tenure_turnover.png"
    create_tenure_turnover_chart(tenure_turnover, tenure_turnover_path)
    
    print("  生成月度净增长瀑布图...")
    waterfall_path = assets_month_dir / "waterfall.png"
    create_waterfall_chart(waterfall_data, waterfall_path)
    
    # 4. 渲染 HTML 报告
    print("\n步骤 4/5: 渲染 HTML 报告...")
    
    # 解析月份以生成报告元数据
    year, month = map(int, report_month.split('-'))
    period_start = f"{year}-{month:02d}-01"
    
    if month == 12:
        period_end = f"{year}-{month:02d}-31"
    else:
        from datetime import date
        import calendar
        last_day = calendar.monthrange(year, month)[1]
        period_end = f"{year}-{month:02d}-{last_day:02d}"
    
    # 趋势方向判断
    if len(trend_data) >= 2:
        first_hc = trend_data.iloc[0]['期末在职']
        last_hc = trend_data.iloc[-1]['期末在职']
        if last_hc > first_hc * 1.05:
            trend_direction = "上升"
        elif last_hc < first_hc * 0.95:
            trend_direction = "下降"
        else:
            trend_direction = "稳定"
    else:
        trend_direction = "稳定"
    
    # 流动水平
    avg_leave = metrics['leave_count']
    if avg_leave > metrics['eop_headcount'] * 0.05:
        flow_status = "较高"
    elif avg_leave > metrics['eop_headcount'] * 0.03:
        flow_status = "正常"
    else:
        flow_status = "较低"
    
    # 工作时长分布模式
    if attendance['avg_work_hours'] > 200:
        hours_distribution_pattern = "高强度"
    elif attendance['avg_work_hours'] > 160:
        hours_distribution_pattern = "正常"
    else:
        hours_distribution_pattern = "偏低"
    
    # 配置 Jinja2 环境
    env = Environment(loader=FileSystemLoader(TEMPLATES_DIR))

    # 准备 HTML 报告所需的图表数据 (Chart.js 格式)
    charts_data = {}

    # 1. 趋势图
    charts_data['trend'] = {
        'labels': [str(x) for x in trend_data['月份'].tolist()],
        'datasets': [
            {'type': 'line', 'label': '期末在职', 'data': trend_data['期末在职'].tolist(), 'borderColor': '#0d9488', 'backgroundColor': '#0d9488', 'yAxisID': 'y', 'order': 1},
            {'type': 'bar', 'label': '入职', 'data': trend_data['入职'].tolist(), 'backgroundColor': '#99f6e4', 'yAxisID': 'y1', 'order': 2},
            {'type': 'bar', 'label': '离职', 'data': trend_data['离职'].tolist(), 'backgroundColor': '#ef4444', 'yAxisID': 'y1', 'order': 3}
        ]
    }
    
    # 2. 部门风险
    top_turnover_dept = None
    if not dept_turnover.empty:
        # Sort by turnover rate for risk identification
        dept_risk_sorted = dept_turnover.sort_values('离职率%', ascending=False)
        top = dept_risk_sorted.iloc[0]
        top_turnover_dept = {'name': top['维度名称'], 'rate': top['离职率%']}
        
    charts_data['dept_risk'] = {
        'labels': dept_turnover['维度名称'].tolist(),
        'datasets': [
            {'label': '离职率 (%)', 'data': dept_turnover['离职率%'].tolist(), 'backgroundColor': '#ef4444'},
            {'label': '入职率 (%)', 'data': dept_turnover['入职率%'].tolist(), 'backgroundColor': '#0d9488'}
        ]
    }
    
    # 3. 工龄风险
    charts_data['tenure_risk'] = {
        'labels': tenure_turnover['工龄段'].tolist(),
        'datasets': [{'label': '离职率 (%)', 'data': tenure_turnover['离职率%'].tolist(), 'backgroundColor': '#f97316'}]
    }
    
    # 4. 净增长瀑布
    charts_data['waterfall'] = {
        'labels': [str(x) for x in waterfall_data['月份'].tolist()],
        'datasets': [{'label': '净增长', 'data': waterfall_data['净增长'].tolist(), 'backgroundColor': ['#22c55e' if x >= 0 else '#ef4444' for x in waterfall_data['净增长']]}]
    }

    # 5. 人力画像
    def get_pie_data(key, label_col, value_col, colors=None):
        if key in profile_summary:
            df = profile_summary[key]
            return {
                'labels': df[label_col].tolist(),
                'datasets': [{'data': df[value_col].tolist(), 'backgroundColor': colors or ['#0d9488', '#2dd4bf', '#99f6e4', '#ccfbf1', '#64748b', '#94a3b8', '#cbd5e1', '#e2e8f0']}]
            }
        return {'labels': [], 'datasets': []}

    charts_data['edu_dist'] = get_pie_data('education', '学历', '人数')
    charts_data['age_dist'] = get_pie_data('age', '年龄段', '人数')
    charts_data['tenure_dist'] = get_pie_data('tenure', '司龄段', '人数')

    # 画像统计数据提取
    profile_stats = {'age': None, 'tenure': None}
    if 'age_stats' in profile_summary and not profile_summary['age_stats'].empty:
        df = profile_summary['age_stats'].set_index('指标')
        profile_stats['age'] = {'mean': float(df.loc['平均年龄', '值']) if '平均年龄' in df.index else 0}
    if 'tenure_stats' in profile_summary and not profile_summary['tenure_stats'].empty:
        df = profile_summary['tenure_stats'].set_index('指标')
        profile_stats['tenure'] = {'mean': float(df.loc['平均司龄', '值']) if '平均司龄' in df.index else 0}

    # 渲染上下文
    context = {
        'report_title': f'{year}年{month}月 人力资源数据分析月报',
        'report_month': f'{year}年{month}月',
        'generate_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'period_start': period_start,
        'period_end': period_end,
        'metrics': metrics,
        'attendance': attendance,
        'att_metrics': attendance, # Alias for HTML template
        'prev_month': prev_month,
        'prev_metrics': prev_metrics,
        'prev_attendance': prev_attendance,
        'mom': mom,
        'attendance_mom': attendance_mom, # full name
        'att_mom': attendance_mom, # Alias for HTML template
        'profile_summary': profile_summary,
        'profile_flags': profile_flags,
        'org_summary': org_summary,
        'trend_direction': trend_direction,
        'flow_status': flow_status,
        'hours_distribution_pattern': hours_distribution_pattern,
        # 新增深化维度
        'dept_turnover': dept_turnover,
        'function_turnover': function_turnover,
        'tenure_turnover': tenure_turnover,
        'waterfall_data': waterfall_data,
        # HTML 专用数据
        'charts': charts_data,
        'top_turnover_dept': top_turnover_dept,
        'profile_stats': profile_stats,
    }
    
    # 5. 保存 HTML 报告
    print("\n步骤 5/5: 保存 HTML 报告...")
    if output_path is None:
        output_path = REPORTS_DIR / f"report_{report_month}.html"
    else:
        output_path = Path(output_path)
        # 确保输出路径为 .html 后缀
        if output_path.suffix != '.html':
            output_path = output_path.with_suffix('.html')
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # 渲染并保存 HTML 报告
    template_html = env.get_template('report.html.jinja')
    html_content = template_html.render(context)
    output_path.write_text(html_content, encoding='utf-8')
    print(f"📄 HTML 网页报告: {output_path.absolute()}")
    
    print(f"\n{'='*60}")
    print(f"✅ 月报生成完成！")
    print(f"{'='*60}")
    print(f"📊 图表目录: {assets_month_dir.absolute()}")
    print(f"{'='*60}\n")


def main():
    """CLI 主入口"""
    args = parse_args()
    
    try:
        generate_report(
            report_month=args.month,
            output_path=Path(args.output) if args.output else None,
            use_cache=not args.no_cache
        )
    except Exception as e:
        print(f"\n❌ 错误: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
