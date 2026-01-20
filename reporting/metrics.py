"""
指标计算模块 - SCD 切片、入离职、考勤聚合等核心业务逻辑
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Tuple, Optional
import warnings

from .config import (
    DATA_FILES,
    BUSINESS_RULES,
    SCD_FIELDS,
    KEY_FIELDS,
    TENURE_BUCKETS,
    ANALYSIS_DIMENSIONS,
)

warnings.filterwarnings('ignore')

FAR_FUTURE = pd.Timestamp('2262-04-11')  # pandas 可支持的最大日期附近


def get_month_range(report_month: str) -> Tuple[pd.Timestamp, pd.Timestamp]:
    """获取报告月起止日期"""
    year, month = map(int, report_month.split('-'))
    month_start = pd.Timestamp(year, month, 1)
    if month == 12:
        month_end = pd.Timestamp(year + 1, 1, 1) - timedelta(days=1)
    else:
        month_end = pd.Timestamp(year, month + 1, 1) - timedelta(days=1)
    return month_start, month_end


def get_prev_month(report_month: str) -> str:
    """获取上一个月份（YYYY-MM）"""
    year, month = map(int, report_month.split('-'))
    if month == 1:
        return f"{year - 1:04d}-12"
    return f"{year:04d}-{month - 1:02d}"


def load_data(use_cache: bool = True) -> Dict[str, pd.DataFrame]:
    """
    加载所有数据文件
    
    Args:
        use_cache: 是否使用 Parquet 缓存（如存在）
        
    Returns:
        包含所有数据表的字典 {'job', 'person', 'attendance', 'org'}
    """
    data = {}
    
    for key, filepath in DATA_FILES.items():
        # 检查是否有 parquet 缓存
        parquet_path = filepath.with_suffix('.parquet')
        
        if use_cache and parquet_path.exists():
            print(f"加载 {key} 数据（Parquet 缓存）...")
            df = pd.read_parquet(parquet_path)
        else:
            print(f"加载 {key} 数据（CSV）...")
            df = pd.read_csv(filepath, encoding='utf-8-sig')
            
            # 创建 Parquet 缓存以加速后续加载
            if key == 'attendance':  # 考勤数据较大，优先缓存
                print(f"  创建 Parquet 缓存...")
                df.to_parquet(parquet_path, index=False)
        
        # 日期字段转换
        date_cols = []
        if key == 'job':
            date_cols = ['开始时间', '结束时间', '入司日期', '离司日期']
        elif key == 'person':
            date_cols = ['离职日期', '入司日期']
        elif key == 'attendance':
            date_cols = ['打卡日期']
        
        for col in date_cols:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors='coerce')
        
        data[key] = df
        print(f"  加载完成，记录数: {len(df):,}")
    
    return data


def get_scd_slice(
    df_job: pd.DataFrame,
    report_date: str,
    slice_type: str = "eop"
) -> pd.DataFrame:
    """
    按 SCD 规则进行时间切片
    
    Args:
        df_job: 员工职务信息表（SCD 表）
        report_date: 报告日期，格式 'YYYY-MM' 或 'YYYY-MM-DD'
        slice_type: 切片类型
            - 'eop': 期末在职（End of Period）
            - 'join': 当月入职
            - 'leave': 当月离职
            
    Returns:
        切片后的 DataFrame
        
    业务规则：
        在职判定：开始时间 <= 月末 AND 结束时间 >= 月初 AND hr状态 == 'A'
        入职判定：入司日期在报告月区间内
        离职判定：离司日期在报告月区间内
    """
    # 解析报告日期
    if len(report_date) == 7:  # 'YYYY-MM'
        month_start, month_end = get_month_range(report_date)
    else:
        raise ValueError(f"报告日期格式错误，应为 'YYYY-MM'，实际: {report_date}")
    
    start_col = SCD_FIELDS["start_time"]
    end_col = SCD_FIELDS["end_time"]
    status_col = SCD_FIELDS["hr_status"]

    # 处理结束时间为空的记录（视为仍在职）
    end_series = df_job[end_col].fillna(FAR_FUTURE)
    
    if slice_type == "eop":
        # 期末在职：SCD 时间区间覆盖报告月且状态为 A
        result = df_job[
            (df_job[start_col] <= month_end) &
            (end_series >= month_start) &
            (df_job[status_col] == BUSINESS_RULES["active_hr_status"])
        ].copy()
        
    elif slice_type == "join":
        # 当月入职：入司日期在报告月区间内
        join_col = KEY_FIELDS["join_date"]
        result = df_job[
            (df_job[join_col] >= month_start) &
            (df_job[join_col] <= month_end)
        ].copy()
        
    elif slice_type == "leave":
        # 当月离职：离司日期在报告月区间内
        leave_col = KEY_FIELDS["leave_date"]
        result = df_job[
            (df_job[leave_col] >= month_start) &
            (df_job[leave_col] <= month_end) &
            (df_job[leave_col].notna())
        ].copy()
        
    else:
        raise ValueError(f"不支持的切片类型: {slice_type}")
    
    return result


def calculate_headcount_metrics(
    df_job: pd.DataFrame,
    report_date: str
) -> Dict[str, float]:
    """
    计算人力规模指标
    
    Returns:
        {
            'eop_headcount': 期末在职人数,
            'join_count': 当月入职人数,
            'leave_count': 当月离职人数,
            'turnover_rate': 离职率 (%),
            'net_change': 净增人数,
        }
    """
    eop_df = get_scd_slice(df_job, report_date, "eop")
    join_df = get_scd_slice(df_job, report_date, "join")
    leave_df = get_scd_slice(df_job, report_date, "leave")
    
    eop_count = len(eop_df[KEY_FIELDS["um_account"]].unique())
    join_count = len(join_df[KEY_FIELDS["um_account"]].unique())
    leave_count = len(leave_df[KEY_FIELDS["um_account"]].unique())
    
    # 离职率 = 离职人数 / 期末在职人数
    turnover_rate = (leave_count / eop_count * 100) if eop_count > 0 else 0.0
    
    return {
        "eop_headcount": eop_count,
        "join_count": join_count,
        "leave_count": leave_count,
        "turnover_rate": round(turnover_rate, 2),
        "net_change": join_count - leave_count,
    }


def aggregate_attendance(
    df_attendance: pd.DataFrame,
    report_date: str
) -> Dict[str, any]:
    """
    聚合考勤数据
    
    Returns:
        {
            'total_days': 总出勤天数,
            'avg_work_hours': 人均工作时长,
            'incomplete_rate': 打卡不完整率 (%),
            'late_leave_rate': 非准时下班率 (%),
            'detail_by_employee': 按员工汇总的考勤明细 DataFrame,
        }
    """
    # 解析报告月
    month_start, month_end = get_month_range(report_date)
    
    # 按月过滤考勤记录
    date_col = KEY_FIELDS["attendance_date"]
    df_month = df_attendance[
        (df_attendance[date_col] >= month_start) &
        (df_attendance[date_col] <= month_end)
    ].copy()
    
    if len(df_month) == 0:
        return {
            "total_days": 0,
            "avg_work_hours": 0.0,
            "incomplete_rate": 0.0,
            "late_leave_rate": 0.0,
            "detail_by_employee": pd.DataFrame(),
        }
    
    # 按员工汇总
    um_col = KEY_FIELDS["employee_um"]
    
    # 转换布尔字段
    full_col = KEY_FIELDS["full_attendance"]
    ontime_col = KEY_FIELDS["on_time_leave"]
    hours_col = KEY_FIELDS["work_hours"]
    
    # 处理是否字段（可能是字符串或布尔）
    df_month[full_col] = df_month[full_col].astype(str).str.strip().isin(['是', 'True', '1', 'Y'])
    df_month[ontime_col] = df_month[ontime_col].astype(str).str.strip().isin(['是', 'True', '1', 'Y'])
    
    agg_dict = {
        date_col: 'count',  # 出勤天数
        hours_col: 'sum',    # 总工作时长
        full_col: lambda x: (~x).sum(),     # 不完整打卡次数
        ontime_col: lambda x: (~x).sum(),   # 非准时下班次数
    }
    
    detail = df_month.groupby(um_col).agg(agg_dict).reset_index()
    detail.columns = [um_col, '出勤天数', '总工作时长', '打卡不完整次数', '非准时下班次数']
    
    # 计算人均指标
    total_days = detail['出勤天数'].sum()
    total_hours = detail['总工作时长'].sum()
    avg_hours = total_hours / len(detail) if len(detail) > 0 else 0.0
    
    incomplete_count = detail['打卡不完整次数'].sum()
    late_leave_count = detail['非准时下班次数'].sum()
    
    incomplete_rate = (incomplete_count / total_days * 100) if total_days > 0 else 0.0
    late_leave_rate = (late_leave_count / total_days * 100) if total_days > 0 else 0.0
    
    return {
        "total_days": int(total_days),
        "avg_work_hours": round(avg_hours, 2),
        "incomplete_rate": round(incomplete_rate, 2),
        "late_leave_rate": round(late_leave_rate, 2),
        "detail_by_employee": detail,
    }


def calculate_mom_changes(current: Dict[str, float], previous: Dict[str, float]) -> Dict[str, float]:
    """计算环比变化（数值与百分比）"""
    def change(cur, prev):
        delta = cur - prev
        rate = (delta / prev * 100) if prev not in [0, None] else 0.0
        return round(delta, 2), round(rate, 2)

    return {
        "eop_headcount_delta": change(current.get("eop_headcount", 0), previous.get("eop_headcount", 0))[0],
        "eop_headcount_rate": change(current.get("eop_headcount", 0), previous.get("eop_headcount", 0))[1],
        "join_count_delta": change(current.get("join_count", 0), previous.get("join_count", 0))[0],
        "join_count_rate": change(current.get("join_count", 0), previous.get("join_count", 0))[1],
        "leave_count_delta": change(current.get("leave_count", 0), previous.get("leave_count", 0))[0],
        "leave_count_rate": change(current.get("leave_count", 0), previous.get("leave_count", 0))[1],
        "turnover_rate_delta": change(current.get("turnover_rate", 0), previous.get("turnover_rate", 0))[0],
        "turnover_rate_rate": change(current.get("turnover_rate", 0), previous.get("turnover_rate", 0))[1],
    }


def calculate_attendance_mom(current: Dict[str, float], previous: Dict[str, float]) -> Dict[str, float]:
    """考勤环比变化"""
    def change(cur, prev):
        delta = cur - prev
        rate = (delta / prev * 100) if prev not in [0, None] else 0.0
        return round(delta, 2), round(rate, 2)

    return {
        "avg_work_hours_delta": change(current.get("avg_work_hours", 0), previous.get("avg_work_hours", 0))[0],
        "avg_work_hours_rate": change(current.get("avg_work_hours", 0), previous.get("avg_work_hours", 0))[1],
        "incomplete_rate_delta": change(current.get("incomplete_rate", 0), previous.get("incomplete_rate", 0))[0],
        "incomplete_rate_rate": change(current.get("incomplete_rate", 0), previous.get("incomplete_rate", 0))[1],
        "late_leave_rate_delta": change(current.get("late_leave_rate", 0), previous.get("late_leave_rate", 0))[0],
        "late_leave_rate_rate": change(current.get("late_leave_rate", 0), previous.get("late_leave_rate", 0))[1],
    }


def build_current_profile(
    df_job: pd.DataFrame,
    df_person: pd.DataFrame,
    report_month: str
) -> pd.DataFrame:
    """构建当月在职人员画像数据（按 UM 账号关联）"""
    eop_df = get_scd_slice(df_job, report_month, "eop")
    eop_accounts = eop_df[[KEY_FIELDS["um_account"]]].drop_duplicates()
    profile = eop_accounts.merge(
        df_person,
        left_on=KEY_FIELDS["um_account"],
        right_on=KEY_FIELDS["um_account"],
        how='left'
    )
    return profile


def summarize_profile(profile: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    """汇总人员画像分布数据"""
    result = {}

    # 学历分布
    if "最高学历" in profile.columns:
        edu = profile["最高学历"].fillna("未知").value_counts().head(8)
        edu_df = edu.reset_index()
        edu_df.columns = ["学历", "人数"]
        result["education"] = edu_df

    # 职能大类分布
    if "职能大类名称" in profile.columns:
        func = profile["职能大类名称"].fillna("未知").value_counts().head(8)
        func_df = func.reset_index()
        func_df.columns = ["职能大类", "人数"]
        result["function"] = func_df

    # 城市分布
    if "工作城市" in profile.columns:
        city = profile["工作城市"].fillna("未知").value_counts().head(8)
        city_df = city.reset_index()
        city_df.columns = ["城市", "人数"]
        result["city"] = city_df

    # 年龄分布
    if "年龄" in profile.columns:
        age = pd.to_numeric(profile["年龄"], errors='coerce').dropna()
        if len(age) > 0:
            bins = [0, 25, 30, 35, 40, 45, 50, 60, 100]
            labels = ["<=25", "26-30", "31-35", "36-40", "41-45", "46-50", "51-60", ">60"]
            age_bucket = pd.cut(age, bins=bins, labels=labels, right=True)
            age_dist = age_bucket.value_counts().reindex(labels).fillna(0).astype(int)
            age_df = age_dist.reset_index()
            age_df.columns = ["年龄段", "人数"]
            result["age"] = age_df
            result["age_stats"] = pd.DataFrame({
                "指标": ["平均年龄", "中位数年龄"],
                "值": [round(age.mean(), 1), round(age.median(), 1)]
            })

    # 司龄分布
    if "司龄" in profile.columns:
        tenure = pd.to_numeric(profile["司龄"], errors='coerce').dropna()
        if len(tenure) > 0:
            bins = [0, 1, 3, 5, 8, 10, 15, 30]
            labels = ["<=1年", "1-3年", "3-5年", "5-8年", "8-10年", "10-15年", ">15年"]
            ten_bucket = pd.cut(tenure, bins=bins, labels=labels, right=True)
            ten_dist = ten_bucket.value_counts().reindex(labels).fillna(0).astype(int)
            ten_df = ten_dist.reset_index()
            ten_df.columns = ["司龄段", "人数"]
            result["tenure"] = ten_df
            result["tenure_stats"] = pd.DataFrame({
                "指标": ["平均司龄", "中位数司龄"],
                "值": [round(tenure.mean(), 1), round(tenure.median(), 1)]
            })

    return result


def aggregate_by_org(
    df_job: pd.DataFrame,
    df_org: pd.DataFrame,
    report_date: str,
    top_n: int = 10
) -> pd.DataFrame:
    """
    按组织架构汇总人力指标（使用架构长编码前缀匹配）
    
    Returns:
        DataFrame with columns: ['部门名称', '期末在职', '入职', '离职', '离职率%']
    """
    eop_df = get_scd_slice(df_job, report_date, "eop")
    join_df = get_scd_slice(df_job, report_date, "join")
    leave_df = get_scd_slice(df_job, report_date, "leave")
    
    org_code_col = KEY_FIELDS["org_code"]  # 组织架构表中的列名
    org_code_job_col = KEY_FIELDS["org_code_job"]  # 职务信息表中的列名
    
    # 准备组织层级数据
    org_summary = []
    
    for _, org_row in df_org.iterrows():
        org_code = org_row[org_code_col]
        org_name = org_row[KEY_FIELDS["dept_name"]]
        
        # 使用前缀匹配统计（架构长编码以该组织编码开头）
        eop_count = len(eop_df[eop_df[org_code_job_col].str.startswith(org_code, na=False)])
        join_count = len(join_df[join_df[org_code_job_col].str.startswith(org_code, na=False)])
        leave_count = len(leave_df[leave_df[org_code_job_col].str.startswith(org_code, na=False)])
        
        turnover_rate = (leave_count / eop_count * 100) if eop_count > 0 else 0.0
        
        org_summary.append({
            '部门名称': org_name,
            '期末在职': eop_count,
            '入职': join_count,
            '离职': leave_count,
            '离职率%': round(turnover_rate, 2),
        })
    
    result_df = pd.DataFrame(org_summary)
    # 按期末在职人数排序，取 Top N
    result_df = result_df.sort_values('期末在职', ascending=False).head(top_n)
    
    return result_df


def calculate_monthly_trend(
    df_job: pd.DataFrame,
    end_month: str,
    periods: int = 6
) -> pd.DataFrame:
    """
    计算多月趋势（用于趋势图）
    
    Args:
        df_job: 职务信息表
        end_month: 截止月份 'YYYY-MM'
        periods: 回溯月数
        
    Returns:
        DataFrame with columns: ['月份', '期末在职', '入职', '离职']
    """
    year, month = map(int, end_month.split('-'))
    
    trends = []
    for i in range(periods - 1, -1, -1):
        # 计算目标月份
        target_month = month - i
        target_year = year
        while target_month <= 0:
            target_month += 12
            target_year -= 1
        
        report_date = f"{target_year:04d}-{target_month:02d}"
        
        try:
            metrics = calculate_headcount_metrics(df_job, report_date)
            trends.append({
                '月份': report_date,
                '期末在职': metrics['eop_headcount'],
                '入职': metrics['join_count'],
                '离职': metrics['leave_count'],
            })
        except Exception as e:
            print(f"警告：计算 {report_date} 趋势时出错: {e}")
            continue
    
    return pd.DataFrame(trends)


def calculate_turnover_by_dimension(
    df_job: pd.DataFrame,
    df_person: pd.DataFrame,
    report_date: str,
    dimension: str = "dept",
    top_n: int = 10
) -> pd.DataFrame:
    """
    按指定维度（部门/职能）计算入离职率及环比
    
    Args:
        df_job: 职务信息表
        df_person: 人员信息表
        report_date: 报告月份 'YYYY-MM'
        dimension: 分析维度 'dept' 或 'function'
        top_n: 返回 Top N 维度
        
    Returns:
        DataFrame with columns: ['维度名称', '期末在职', '入职', '离职', '离职率%', '入职率%']
    """
    eop_df = get_scd_slice(df_job, report_date, "eop")
    join_df = get_scd_slice(df_job, report_date, "join")
    leave_df = get_scd_slice(df_job, report_date, "leave")
    
    # 获取维度字段名
    if dimension not in ANALYSIS_DIMENSIONS:
        raise ValueError(f"不支持的维度: {dimension}，支持: {list(ANALYSIS_DIMENSIONS.keys())}")
    
    dim_field = ANALYSIS_DIMENSIONS[dimension]
    
    # 如果是职能维度，需要关联 person 表
    if dimension == "function":
        eop_df = eop_df.merge(
            df_person[[KEY_FIELDS["um_account"], dim_field]],
            on=KEY_FIELDS["um_account"],
            how="left"
        )
        join_df = join_df.merge(
            df_person[[KEY_FIELDS["um_account"], dim_field]],
            on=KEY_FIELDS["um_account"],
            how="left"
        )
        leave_df = leave_df.merge(
            df_person[[KEY_FIELDS["um_account"], dim_field]],
            on=KEY_FIELDS["um_account"],
            how="left"
        )
    
    # 统计各维度的人数
    summary = []
    
    dim_values = pd.concat([
        eop_df[dim_field],
        join_df[dim_field],
        leave_df[dim_field]
    ]).dropna().unique()
    
    for dim_val in dim_values:
        eop_count = len(eop_df[eop_df[dim_field] == dim_val])
        join_count = len(join_df[join_df[dim_field] == dim_val])
        leave_count = len(leave_df[leave_df[dim_field] == dim_val])
        
        turnover_rate = (leave_count / eop_count * 100) if eop_count > 0 else 0.0
        join_rate = (join_count / eop_count * 100) if eop_count > 0 else 0.0
        
        summary.append({
            '维度名称': dim_val,
            '期末在职': eop_count,
            '入职': join_count,
            '离职': leave_count,
            '离职率%': round(turnover_rate, 2),
            '入职率%': round(join_rate, 2),
        })
    
    result_df = pd.DataFrame(summary)
    # 按期末在职人数排序
    result_df = result_df.sort_values('期末在职', ascending=False).head(top_n)
    
    return result_df


def calculate_turnover_by_tenure(
    df_job: pd.DataFrame,
    df_person: pd.DataFrame,
    report_date: str
) -> pd.DataFrame:
    """
    按工龄分层计算离职率（cohort by tenure）
    
    Args:
        df_job: 职务信息表
        df_person: 人员信息表
        report_date: 报告月份 'YYYY-MM'
        
    Returns:
        DataFrame with columns: ['工龄段', '在职人数', '离职人数', '离职率%']
    """
    # 获取期末在职和离职人员
    eop_df = get_scd_slice(df_job, report_date, "eop")
    leave_df = get_scd_slice(df_job, report_date, "leave")
    
    tenure_field = KEY_FIELDS["tenure"]
    
    # 关联 person 表获取司龄
    eop_df = eop_df.merge(
        df_person[[KEY_FIELDS["um_account"], tenure_field]],
        on=KEY_FIELDS["um_account"],
        how="left"
    )
    leave_df = leave_df.merge(
        df_person[[KEY_FIELDS["um_account"], tenure_field]],
        on=KEY_FIELDS["um_account"],
        how="left"
    )
    
    # 转换司龄为数值
    eop_df[tenure_field] = pd.to_numeric(eop_df[tenure_field], errors='coerce')
    leave_df[tenure_field] = pd.to_numeric(leave_df[tenure_field], errors='coerce')
    
    # 删除缺失值
    eop_df = eop_df.dropna(subset=[tenure_field])
    leave_df = leave_df.dropna(subset=[tenure_field])
    
    # 分桶
    bins = TENURE_BUCKETS["bins"]
    labels = TENURE_BUCKETS["labels"]
    
    eop_df['工龄段'] = pd.cut(eop_df[tenure_field], bins=bins, labels=labels, right=False)
    leave_df['工龄段'] = pd.cut(leave_df[tenure_field], bins=bins, labels=labels, right=False)
    
    # 统计各工龄段的在职与离职人数
    eop_counts = eop_df['工龄段'].value_counts().reindex(labels, fill_value=0)
    leave_counts = leave_df['工龄段'].value_counts().reindex(labels, fill_value=0)
    
    # 计算离职率
    result = pd.DataFrame({
        '工龄段': labels,
        '在职人数': eop_counts.values,
        '离职人数': leave_counts.values,
    })
    
    result['离职率%'] = result.apply(
        lambda row: round(row['离职人数'] / row['在职人数'] * 100, 2) if row['在职人数'] > 0 else 0.0,
        axis=1
    )
    
    return result


def calculate_net_change_waterfall(
    df_job: pd.DataFrame,
    report_date: str,
    periods: int = 6
) -> pd.DataFrame:
    """
    计算月度净增长数据（用于瀑布图）
    
    Args:
        df_job: 职务信息表
        report_date: 截止月份 'YYYY-MM'
        periods: 回溯月数
        
    Returns:
        DataFrame with columns: ['月份', '入职', '离职', '净增长', '期末在职']
    """
    year, month = map(int, report_date.split('-'))
    
    results = []
    for i in range(periods - 1, -1, -1):
        target_month = month - i
        target_year = year
        while target_month <= 0:
            target_month += 12
            target_year -= 1
        
        month_str = f"{target_year:04d}-{target_month:02d}"
        
        try:
            metrics = calculate_headcount_metrics(df_job, month_str)
            results.append({
                '月份': month_str,
                '入职': metrics['join_count'],
                '离职': -metrics['leave_count'],  # 负数表示减少
                '净增长': metrics['net_change'],
                '期末在职': metrics['eop_headcount'],
            })
        except Exception as e:
            print(f"警告：计算 {month_str} 净增长时出错: {e}")
            continue
    
    return pd.DataFrame(results)
