"""
配置文件 - 数据路径、样式设置与常量定义
"""
import os
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
REPORTING_DIR = PROJECT_ROOT / "reporting"
REPORTS_DIR = PROJECT_ROOT / "reports"
ASSETS_DIR = REPORTING_DIR / "assets"
TEMPLATES_DIR = REPORTING_DIR / "templates"

# 数据文件路径
DATA_FILES = {
    "job": DATA_DIR / "模拟数据_员工职务信息.csv",
    "person": DATA_DIR / "模拟数据_人员信息集.csv",
    "attendance": DATA_DIR / "模拟数据_员工打卡.csv",
    "org": DATA_DIR / "模拟数据_组织架构.csv",
}

# 可视化样式配置
VIZ_CONFIG = {
    "dpi": 300,
    "figsize_wide": (14, 6),
    "figsize_square": (10, 8),
    "figsize_small": (8, 5),
    "color_palette": [
        "#1f77b4",  # 蓝色
        "#ff7f0e",  # 橙色
        "#2ca02c",  # 绿色
        "#d62728",  # 红色
        "#9467bd",  # 紫色
        "#8c564b",  # 棕色
        "#e377c2",  # 粉色
        "#7f7f7f",  # 灰色
    ],
    "font_family": "Microsoft YaHei",  # 微软雅黑（Windows 系统默认中文字体）
    "title_fontsize": 16,
    "label_fontsize": 12,
    "tick_fontsize": 10,
}

# 业务规则常量
BUSINESS_RULES = {
    "active_hr_status": "A",  # 在职状态标识
    "normal_work_hours_per_day": 8,  # 标准工作时长（小时）
    "working_days_per_month": 22,  # 标准工作日数量
}

# SCD 字段映射
SCD_FIELDS = {
    "start_time": "开始时间",
    "end_time": "结束时间",
    "hr_status": "hr状态",
}

# 关键字段名称
KEY_FIELDS = {
    "um_account": "UM账号",
    "employee_um": "员工um",
    "dept_id": "部门id",
    "dept_name": "部门名称",
    "org_code": "架构长编码",  # 组织架构表中的列名
    "org_code_job": "当前架构长编码",  # 职务信息表中的列名
    "join_date": "入司日期",
    "leave_date": "离司日期",
    "attendance_date": "打卡日期",
    "full_attendance": "是否完整打卡",
    "on_time_leave": "是否准时下班",
    "work_hours": "工作时长",
    "function_category": "职能大类名称",  # 职能维度字段
    "tenure": "司龄",  # 司龄字段（年）
}

# 工龄分层配置（用于离职率分析）
TENURE_BUCKETS = {
    "bins": [0, 0.5, 1, 3, 5, 8, 100],  # 0-6个月, 6个月-1年, 1-3年, 3-5年, 5-8年, 8年+
    "labels": ["0-6个月", "6个月-1年", "1-3年", "3-5年", "5-8年", "8年+"],
}

# 组织/职能分析维度字段
ANALYSIS_DIMENSIONS = {
    "dept": KEY_FIELDS["dept_name"],  # 部门维度
    "function": KEY_FIELDS["function_category"],  # 职能维度
}
