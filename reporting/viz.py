"""
可视化模块 - 使用 Matplotlib + Seaborn 生成高质量图表
"""
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.font_manager as fm
import seaborn as sns
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Optional, List, Tuple
import warnings
import os

from .config import VIZ_CONFIG

warnings.filterwarnings('ignore')


def get_chinese_font():
    """
    自动检测并返回系统中可用的中文字体
    优先级：Microsoft YaHei > SimHei > SimSun > KaiTi > FangSong
    """
    available_fonts = [f.name for f in fm.fontManager.ttflist]
    
    # 按优先级尝试字体
    preferred_fonts = [
        'Microsoft YaHei',
        'Microsoft YaHei UI',
        'SimHei',
        'SimSun',
        'KaiTi',
        'FangSong',
        'STSong',
        'STHeiti',
    ]
    
    for font in preferred_fonts:
        if font in available_fonts:
            try:
                font_path = fm.findfont(font, fallback_to_default=False)
                print(f"使用中文字体: {font}")
                return font, font_path
            except Exception:
                continue
    
    # 如果都找不到，尝试模糊匹配
    for font in available_fonts:
        if any(keyword in font.lower() for keyword in ['hei', 'yahei', 'song', 'kai', 'fang']):
            try:
                font_path = fm.findfont(font, fallback_to_default=False)
                print(f"使用中文字体（模糊匹配）: {font}")
                return font, font_path
            except Exception:
                continue
    
    print("警告: 未找到合适的中文字体，可能导致中文显示为方框")
    fallback = fm.findfont('DejaVu Sans')
    return 'DejaVu Sans', fallback


# 清除 matplotlib 字体缓存（解决字体更新问题）
try:
    cache_dir = fm._get_cachedir()
    cache_file = os.path.join(cache_dir, 'fontlist-v330.json')
    if os.path.exists(cache_file):
        os.remove(cache_file)
        print("已清除 matplotlib 字体缓存")
except Exception as e:
    pass  # 静默失败

# 配置中文字体与样式
chinese_font, chinese_font_path = get_chinese_font()
FONT_PROP = fm.FontProperties(fname=chinese_font_path)
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['font.sans-serif'] = [
    chinese_font,
    'Microsoft YaHei',
    'SimHei',
    'SimSun',
    'Arial',
    'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题
plt.rcParams['font.size'] = 10
sns.set_theme(style="whitegrid", context="talk")
sns.set_palette(VIZ_CONFIG['color_palette'])

# 现代化视觉参数
MODERN = {
    'bg': '#FFFFFF',
    'panel': '#F7F8FA',
    'grid': '#E6E9EF',
    'text': '#1F2937',
    'subtext': '#6B7280',
    'border': '#D0D5DD',
}

plt.rcParams['figure.facecolor'] = MODERN['bg']
plt.rcParams['axes.facecolor'] = MODERN['bg']
plt.rcParams['axes.edgecolor'] = MODERN['border']
plt.rcParams['grid.color'] = MODERN['grid']
plt.rcParams['grid.linewidth'] = 0.8
plt.rcParams['axes.titleweight'] = 'bold'
plt.rcParams['axes.labelcolor'] = MODERN['text']
plt.rcParams['xtick.color'] = MODERN['subtext']
plt.rcParams['ytick.color'] = MODERN['subtext']


def apply_modern_axes(ax, grid_axis: str = 'y'):
    """统一的现代化坐标轴样式"""
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color(MODERN['border'])
    ax.spines['bottom'].set_color(MODERN['border'])
    ax.grid(axis=grid_axis, alpha=0.6)
    apply_axis_font(ax)


def add_card_background(ax, accent: str):
    """添加带阴影的卡片背景"""
    shadow = mpatches.FancyBboxPatch(
        (0.08, 0.14), 0.84, 0.68,
        boxstyle="round,pad=0.02,rounding_size=0.04",
        linewidth=0,
        facecolor='black',
        alpha=0.08
    )
    card = mpatches.FancyBboxPatch(
        (0.06, 0.16), 0.84, 0.68,
        boxstyle="round,pad=0.02,rounding_size=0.04",
        linewidth=1.2,
        edgecolor=accent,
        facecolor=MODERN['panel']
    )
    ax.add_patch(shadow)
    ax.add_patch(card)
    ax.add_patch(
        mpatches.FancyBboxPatch(
            (0.06, 0.78), 0.84, 0.04,
            boxstyle="round,pad=0.0,rounding_size=0.02",
            linewidth=0,
            facecolor=accent,
            alpha=0.9
        )
    )


def apply_axis_font(ax):
    """统一设置坐标轴刻度与图例字体"""
    for label in ax.get_xticklabels():
        label.set_fontproperties(FONT_PROP)
    for label in ax.get_yticklabels():
        label.set_fontproperties(FONT_PROP)
    legend = ax.get_legend()
    if legend is not None:
        for text in legend.get_texts():
            text.set_fontproperties(FONT_PROP)
        if legend.get_title() is not None:
            legend.get_title().set_fontproperties(FONT_PROP)


def save_figure(fig, output_path: Path, dpi: int = None):
    """保存图表到文件"""
    dpi = dpi or VIZ_CONFIG['dpi']
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=dpi, bbox_inches='tight', facecolor='white')
    plt.close(fig)
    print(f"  图表已保存: {output_path.name}")


def create_kpi_cards(
    metrics: dict,
    output_path: Path
):
    """
    创建 KPI 卡片图（期末在职、入职、离职、离职率）
    
    Args:
        metrics: 指标字典，包含 eop_headcount, join_count, leave_count, turnover_rate
        output_path: 输出文件路径
    """
    fig, axes = plt.subplots(1, 4, figsize=(16, 4), facecolor=MODERN['bg'])
    
    kpis = [
        {
            'title': '期末在职人数',
            'value': f"{metrics['eop_headcount']:,}",
            'unit': '人',
            'color': '#1f77b4',
        },
        {
            'title': '当月入职',
            'value': f"{metrics['join_count']:,}",
            'unit': '人',
            'color': '#2ca02c',
        },
        {
            'title': '当月离职',
            'value': f"{metrics['leave_count']:,}",
            'unit': '人',
            'color': '#d62728',
        },
        {
            'title': '离职率',
            'value': f"{metrics['turnover_rate']:.2f}",
            'unit': '%',
            'color': '#ff7f0e',
        },
    ]
    
    for ax, kpi in zip(axes, kpis):
        ax.axis('off')
        add_card_background(ax, kpi['color'])

        ax.text(0.48, 0.72, kpi['title'],
            ha='center', va='center',
            fontsize=13, fontweight='medium',
            color=MODERN['subtext'], fontproperties=FONT_PROP)

        ax.text(0.48, 0.50, kpi['value'],
            ha='center', va='center',
            fontsize=30, fontweight='bold',
            color=MODERN['text'], fontproperties=FONT_PROP)

        ax.text(0.48, 0.32, kpi['unit'],
            ha='center', va='center',
            fontsize=11, fontweight='normal',
            color=MODERN['subtext'], fontproperties=FONT_PROP)

        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
    
    plt.tight_layout()
    save_figure(fig, output_path)


def create_trend_chart(
    df_trend: pd.DataFrame,
    output_path: Path
):
    """
    创建人力趋势图（折线图 + 柱状图组合）
    
    Args:
        df_trend: 趋势数据，列：['月份', '期末在职', '入职', '离职']
        output_path: 输出文件路径
    """
    fig, ax1 = plt.subplots(figsize=VIZ_CONFIG['figsize_wide'])
    
    # 左轴：期末在职（折线）
    color1 = VIZ_CONFIG['color_palette'][0]
    ax1.set_xlabel('月份', fontsize=VIZ_CONFIG['label_fontsize'], fontproperties=FONT_PROP)
    ax1.set_ylabel('期末在职人数', fontsize=VIZ_CONFIG['label_fontsize'], color=color1, fontproperties=FONT_PROP)
    x = np.arange(len(df_trend))
    line1 = ax1.plot(x, df_trend['期末在职'],
                     color=color1, marker='o', linewidth=2.8,
                     markersize=7, label='期末在职')
    ax1.fill_between(x, df_trend['期末在职'],
                     color=color1, alpha=0.12)
    ax1.tick_params(axis='y', labelcolor=color1, labelsize=VIZ_CONFIG['tick_fontsize'])
    ax1.tick_params(axis='x', rotation=45, labelsize=VIZ_CONFIG['tick_fontsize'])
    ax1.grid(True, alpha=0.6)
    
    # 右轴：入职/离职（柱状图）
    ax2 = ax1.twinx()
    color2 = VIZ_CONFIG['color_palette'][1]
    color3 = VIZ_CONFIG['color_palette'][3]
    ax2.set_ylabel('入职/离职人数', fontsize=VIZ_CONFIG['label_fontsize'], fontproperties=FONT_PROP)
    
    width = 0.35
    bars1 = ax2.bar(x - width/2, df_trend['入职'], width,
                    label='入职', color=color2, alpha=0.85, edgecolor='white', linewidth=0.6)
    bars2 = ax2.bar(x + width/2, df_trend['离职'], width,
                    label='离职', color=color3, alpha=0.85, edgecolor='white', linewidth=0.6)
    ax2.tick_params(axis='y', labelsize=VIZ_CONFIG['tick_fontsize'])
    
    # 合并图例
    lines = line1
    bars = [bars1, bars2]
    labels = ['期末在职', '入职', '离职']
    ax1.set_xticks(x)
    ax1.set_xticklabels(df_trend['月份'], rotation=45, fontsize=VIZ_CONFIG['tick_fontsize'], fontproperties=FONT_PROP)
    ax1.legend(lines + bars, labels, loc='upper left', fontsize=10, prop=FONT_PROP)
    
    plt.title('人力规模趋势（近6个月）', fontsize=VIZ_CONFIG['title_fontsize'], 
              fontweight='bold', pad=20, fontproperties=FONT_PROP)
    apply_modern_axes(ax1, grid_axis='y')
    apply_modern_axes(ax2, grid_axis='y')
    plt.tight_layout()
    save_figure(fig, output_path)


def create_org_stacked_bar(
    df_org: pd.DataFrame,
    output_path: Path
):
    """
    创建组织维度堆叠柱状图（期末在职、入职、离职）
    
    Args:
        df_org: 组织汇总数据，列：['部门名称', '期末在职', '入职', '离职', '离职率%']
        output_path: 输出文件路径
    """
    fig, ax = plt.subplots(figsize=VIZ_CONFIG['figsize_wide'])

    # 准备数据（降序排列）
    df_plot = df_org.sort_values('期末在职', ascending=True).tail(10)

    x = np.arange(len(df_plot))
    width = 0.26

    colors = VIZ_CONFIG['color_palette'][:3]

    ax.barh(x - width, df_plot['期末在职'], width, label='期末在职',
        color=colors[0], alpha=0.9, edgecolor='white', linewidth=0.6)
    ax.barh(x, df_plot['入职'], width, label='入职',
        color=colors[1], alpha=0.9, edgecolor='white', linewidth=0.6)
    ax.barh(x + width, df_plot['离职'], width, label='离职',
        color=colors[2], alpha=0.9, edgecolor='white', linewidth=0.6)
    
    ax.set_yticks(x)
    ax.set_yticklabels(df_plot['部门名称'], fontsize=VIZ_CONFIG['tick_fontsize'], fontproperties=FONT_PROP)
    ax.set_xlabel('人数', fontsize=VIZ_CONFIG['label_fontsize'], fontproperties=FONT_PROP)
    ax.set_title('Top 10 部门人力分布', fontsize=VIZ_CONFIG['title_fontsize'], 
                 fontweight='bold', pad=20, fontproperties=FONT_PROP)
    ax.legend(loc='lower right', fontsize=10, prop=FONT_PROP)
    ax.grid(axis='x', alpha=0.6)
    apply_modern_axes(ax, grid_axis='x')
    
    plt.tight_layout()
    save_figure(fig, output_path)


def create_attendance_pie(
    attendance_metrics: dict,
    output_path: Path
):
    """
    创建考勤异常分布饼图
    
    Args:
        attendance_metrics: 考勤指标，包含 total_days, incomplete_rate, late_leave_rate
        output_path: 输出文件路径
    """
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    
    # 左图：打卡完整率
    incomplete_rate = attendance_metrics['incomplete_rate']
    complete_rate = 100 - incomplete_rate
    
    sizes1 = [complete_rate, incomplete_rate]
    labels1 = [f'完整打卡\n{complete_rate:.1f}%', f'打卡不完整\n{incomplete_rate:.1f}%']
    colors1 = [VIZ_CONFIG['color_palette'][2], VIZ_CONFIG['color_palette'][3]]
    explode1 = (0, 0.1) if incomplete_rate > 5 else (0, 0)
    
    axes[0].pie(
        sizes1,
        labels=labels1,
        colors=colors1,
        autopct='',
        startangle=90,
        explode=explode1,
        textprops={'fontsize': 11, 'fontproperties': FONT_PROP},
        wedgeprops={'width': 0.38, 'edgecolor': 'white'}
    )
    axes[0].text(0, 0, f"{complete_rate:.1f}%\n完整",
                 ha='center', va='center', fontsize=13,
                 color=MODERN['text'], fontproperties=FONT_PROP)
    axes[0].set_title('打卡完整率', fontsize=VIZ_CONFIG['title_fontsize'], 
                      fontweight='bold', pad=20, fontproperties=FONT_PROP)
    
    # 右图：准时下班率
    late_rate = attendance_metrics['late_leave_rate']
    ontime_rate = 100 - late_rate
    
    sizes2 = [ontime_rate, late_rate]
    labels2 = [f'准时下班\n{ontime_rate:.1f}%', f'非准时下班\n{late_rate:.1f}%']
    colors2 = [VIZ_CONFIG['color_palette'][2], VIZ_CONFIG['color_palette'][1]]
    explode2 = (0, 0.1) if late_rate > 5 else (0, 0)
    
    axes[1].pie(
        sizes2,
        labels=labels2,
        colors=colors2,
        autopct='',
        startangle=90,
        explode=explode2,
        textprops={'fontsize': 11, 'fontproperties': FONT_PROP},
        wedgeprops={'width': 0.38, 'edgecolor': 'white'}
    )
    axes[1].text(0, 0, f"{ontime_rate:.1f}%\n准时",
                 ha='center', va='center', fontsize=13,
                 color=MODERN['text'], fontproperties=FONT_PROP)
    axes[1].set_title('准时下班率', fontsize=VIZ_CONFIG['title_fontsize'], 
                      fontweight='bold', pad=20, fontproperties=FONT_PROP)
    
    plt.tight_layout()
    save_figure(fig, output_path)


def create_work_hours_distribution(
    df_detail: pd.DataFrame,
    output_path: Path
):
    """
    创建工作时长分布直方图
    
    Args:
        df_detail: 员工考勤明细，包含 '总工作时长' 列
        output_path: 输出文件路径
    """
    if df_detail.empty or '总工作时长' not in df_detail.columns:
        print("  警告：考勤明细为空，跳过工作时长分布图")
        return
    
    fig, ax = plt.subplots(figsize=VIZ_CONFIG['figsize_square'])

    data = df_detail['总工作时长'].dropna()

    sns.histplot(
        data,
        bins=30,
        kde=True,
        color=VIZ_CONFIG['color_palette'][0],
        alpha=0.6,
        edgecolor='white',
        linewidth=0.6,
        ax=ax
    )
    
    # 添加均值线
    mean_val = data.mean()
    ax.axvline(mean_val, color='red', linestyle='--', linewidth=2, 
               label=f'平均值: {mean_val:.1f}h')
    
    ax.set_xlabel('月总工作时长（小时）', fontsize=VIZ_CONFIG['label_fontsize'], fontproperties=FONT_PROP)
    ax.set_ylabel('员工人数', fontsize=VIZ_CONFIG['label_fontsize'], fontproperties=FONT_PROP)
    ax.set_title('员工工作时长分布', fontsize=VIZ_CONFIG['title_fontsize'], 
                 fontweight='bold', pad=20, fontproperties=FONT_PROP)
    ax.legend(fontsize=11, prop=FONT_PROP)
    ax.grid(axis='y', alpha=0.6)
    apply_modern_axes(ax, grid_axis='y')
    
    plt.tight_layout()
    save_figure(fig, output_path)


def create_summary_table_image(
    df: pd.DataFrame,
    output_path: Path,
    title: str = "数据汇总表"
):
    """
    将 DataFrame 渲染为表格图片
    
    Args:
        df: 数据表
        output_path: 输出路径
        title: 表格标题
    """
    fig, ax = plt.subplots(figsize=(12, max(6, len(df) * 0.42)))
    ax.axis('off')
    
    # 创建表格
    table = ax.table(
        cellText=df.values,
        colLabels=df.columns,
        cellLoc='center',
        loc='center',
        colWidths=[0.15] * len(df.columns)
    )
    
    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1, 2)
    
    # 设置字体（显式指定，避免中文方框）
    for key, cell in table.get_celld().items():
        cell.get_text().set_fontproperties(FONT_PROP)

    # 设置表头样式
    for i in range(len(df.columns)):
        cell = table[(0, i)]
        cell.set_facecolor('#3B82F6')
        cell.set_text_props(weight='bold', color='white')
    
    # 设置行颜色交替
    for i in range(1, len(df) + 1):
        for j in range(len(df.columns)):
            cell = table[(i, j)]
            if i % 2 == 0:
                cell.set_facecolor('#F5F7FA')
            else:
                cell.set_facecolor('white')
    
    ax.set_title(title, fontsize=VIZ_CONFIG['title_fontsize'], 
                 fontweight='bold', pad=20, fontproperties=FONT_PROP)
    
    plt.tight_layout()
    save_figure(fig, output_path)


def create_categorical_bar(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    title: str,
    output_path: Path
):
    """创建分类分布条形图"""
    if df is None or df.empty:
        print(f"  警告：{title} 数据为空，跳过图表")
        return

    fig, ax = plt.subplots(figsize=VIZ_CONFIG['figsize_wide'])
    df_plot = df.copy()

    bars = ax.bar(df_plot[x_col], df_plot[y_col], color=VIZ_CONFIG['color_palette'][0],
                  alpha=0.9, edgecolor='white', linewidth=0.6)
    ax.set_xlabel(x_col, fontsize=VIZ_CONFIG['label_fontsize'], fontproperties=FONT_PROP)
    ax.set_ylabel("人数", fontsize=VIZ_CONFIG['label_fontsize'], fontproperties=FONT_PROP)
    ax.set_title(title, fontsize=VIZ_CONFIG['title_fontsize'], fontweight='bold', pad=20, fontproperties=FONT_PROP)
    ax.tick_params(axis='x', rotation=30)
    for bar in bars:
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height(),
            f"{int(bar.get_height())}",
            ha='center', va='bottom', fontsize=9,
            color=MODERN['subtext'], fontproperties=FONT_PROP
        )
    ax.grid(axis='y', alpha=0.6)
    apply_modern_axes(ax, grid_axis='y')

    plt.tight_layout()
    save_figure(fig, output_path)


def create_bucket_bar(
    df: pd.DataFrame,
    bucket_col: str,
    count_col: str,
    title: str,
    output_path: Path
):
    """创建分布区间条形图（年龄/司龄段）"""
    if df is None or df.empty:
        print(f"  警告：{title} 数据为空，跳过图表")
        return

    fig, ax = plt.subplots(figsize=VIZ_CONFIG['figsize_wide'])
    bars = ax.bar(df[bucket_col], df[count_col], color=VIZ_CONFIG['color_palette'][2],
                  alpha=0.9, edgecolor='white', linewidth=0.6)
    ax.set_xlabel(bucket_col, fontsize=VIZ_CONFIG['label_fontsize'], fontproperties=FONT_PROP)
    ax.set_ylabel("人数", fontsize=VIZ_CONFIG['label_fontsize'], fontproperties=FONT_PROP)
    ax.set_title(title, fontsize=VIZ_CONFIG['title_fontsize'], fontweight='bold', pad=20, fontproperties=FONT_PROP)
    ax.tick_params(axis='x', rotation=0)
    for bar in bars:
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height(),
            f"{int(bar.get_height())}",
            ha='center', va='bottom', fontsize=9,
            color=MODERN['subtext'], fontproperties=FONT_PROP
        )
    ax.grid(axis='y', alpha=0.6)
    apply_modern_axes(ax, grid_axis='y')

    plt.tight_layout()
    save_figure(fig, output_path)


def create_dimension_turnover_chart(
    df: pd.DataFrame,
    dimension_name: str,
    output_path: Path
):
    """
    创建按维度（部门/职能）的入离职率组合图
    
    Args:
        df: 维度分析数据，列：['维度名称', '期末在职', '入职', '离职', '离职率%', '入职率%']
        dimension_name: 维度名称（如"部门"、"职能"）
        output_path: 输出路径
    """
    if df is None or df.empty:
        print(f"  警告：{dimension_name}维度数据为空，跳过图表")
        return
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
    
    # 左图：期末在职、入职、离职（堆叠柱状图）
    df_plot = df.sort_values('期末在职', ascending=True).tail(10)
    x = np.arange(len(df_plot))
    width = 0.25
    
    colors = VIZ_CONFIG['color_palette']
    ax1.barh(x - width, df_plot['期末在职'], width, label='期末在职',
             color=colors[0], alpha=0.9, edgecolor='white', linewidth=0.6)
    ax1.barh(x, df_plot['入职'], width, label='入职',
             color=colors[1], alpha=0.9, edgecolor='white', linewidth=0.6)
    ax1.barh(x + width, df_plot['离职'], width, label='离职',
             color=colors[3], alpha=0.9, edgecolor='white', linewidth=0.6)
    
    ax1.set_yticks(x)
    ax1.set_yticklabels(df_plot['维度名称'], fontsize=VIZ_CONFIG['tick_fontsize'], fontproperties=FONT_PROP)
    ax1.set_xlabel('人数', fontsize=VIZ_CONFIG['label_fontsize'], fontproperties=FONT_PROP)
    ax1.set_title(f'{dimension_name}人力分布（Top 10）', fontsize=VIZ_CONFIG['title_fontsize'], 
                  fontweight='bold', pad=20, fontproperties=FONT_PROP)
    ax1.legend(loc='lower right', fontsize=10, prop=FONT_PROP)
    ax1.grid(axis='x', alpha=0.6)
    apply_modern_axes(ax1, grid_axis='x')
    
    # 右图：入职率与离职率（双柱状图）
    x2 = np.arange(len(df_plot))
    width2 = 0.35
    
    ax2.barh(x2 - width2/2, df_plot['入职率%'], width2, label='入职率',
             color=colors[1], alpha=0.9, edgecolor='white', linewidth=0.6)
    ax2.barh(x2 + width2/2, df_plot['离职率%'], width2, label='离职率',
             color=colors[3], alpha=0.9, edgecolor='white', linewidth=0.6)
    
    ax2.set_yticks(x2)
    ax2.set_yticklabels(df_plot['维度名称'], fontsize=VIZ_CONFIG['tick_fontsize'], fontproperties=FONT_PROP)
    ax2.set_xlabel('比率 (%)', fontsize=VIZ_CONFIG['label_fontsize'], fontproperties=FONT_PROP)
    ax2.set_title(f'{dimension_name}入离职率对比', fontsize=VIZ_CONFIG['title_fontsize'], 
                  fontweight='bold', pad=20, fontproperties=FONT_PROP)
    ax2.legend(loc='lower right', fontsize=10, prop=FONT_PROP)
    ax2.grid(axis='x', alpha=0.6)
    apply_modern_axes(ax2, grid_axis='x')
    
    plt.tight_layout()
    save_figure(fig, output_path)


def create_tenure_turnover_chart(
    df: pd.DataFrame,
    output_path: Path
):
    """
    创建工龄分层离职率图（双轴柱状图+折线图）
    
    Args:
        df: 工龄分析数据，列：['工龄段', '在职人数', '离职人数', '离职率%']
        output_path: 输出路径
    """
    if df is None or df.empty:
        print("  警告：工龄分层数据为空，跳过图表")
        return
    
    fig, ax1 = plt.subplots(figsize=VIZ_CONFIG['figsize_wide'])
    
    x = np.arange(len(df))
    width = 0.35
    
    colors = VIZ_CONFIG['color_palette']
    
    # 左轴：在职与离职人数（柱状图）
    ax1.bar(x - width/2, df['在职人数'], width, label='在职人数',
        color=colors[0], alpha=0.9, edgecolor='white', linewidth=0.6)
    ax1.bar(x + width/2, df['离职人数'], width, label='离职人数',
        color=colors[3], alpha=0.9, edgecolor='white', linewidth=0.6)
    
    ax1.set_xlabel('工龄段', fontsize=VIZ_CONFIG['label_fontsize'], fontproperties=FONT_PROP)
    ax1.set_ylabel('人数', fontsize=VIZ_CONFIG['label_fontsize'], fontproperties=FONT_PROP)
    ax1.set_xticks(x)
    ax1.set_xticklabels(df['工龄段'], fontsize=VIZ_CONFIG['tick_fontsize'], fontproperties=FONT_PROP)
    ax1.tick_params(axis='y', labelsize=VIZ_CONFIG['tick_fontsize'])
    ax1.grid(axis='y', alpha=0.6)
    
    # 右轴：离职率（折线图）
    ax2 = ax1.twinx()
    line = ax2.plot(x, df['离职率%'], color=colors[1], marker='o', linewidth=2.6,
                    markersize=7, label='离职率%')
    ax2.fill_between(x, df['离职率%'], color=colors[1], alpha=0.12)
    ax2.set_ylabel('离职率 (%)', fontsize=VIZ_CONFIG['label_fontsize'], 
                   color=colors[1], fontproperties=FONT_PROP)
    ax2.tick_params(axis='y', labelcolor=colors[1], labelsize=VIZ_CONFIG['tick_fontsize'])
    
    # 合并图例
    bars = ax1.containers
    lines = line
    labels = ['在职人数', '离职人数', '离职率%']
    ax1.legend([bars[0], bars[1], lines[0]], labels, loc='upper left', fontsize=10, prop=FONT_PROP)
    
    plt.title('工龄分层离职率分析', fontsize=VIZ_CONFIG['title_fontsize'], 
              fontweight='bold', pad=20, fontproperties=FONT_PROP)
    apply_modern_axes(ax1, grid_axis='y')
    apply_modern_axes(ax2, grid_axis='y')
    
    plt.tight_layout()
    save_figure(fig, output_path)


def create_waterfall_chart(
    df: pd.DataFrame,
    output_path: Path
):
    """
    创建月度净增长瀑布图
    
    Args:
        df: 净增长数据，列：['月份', '入职', '离职', '净增长', '期末在职']
        output_path: 输出路径
    """
    if df is None or df.empty:
        print("  警告：净增长数据为空，跳过瀑布图")
        return
    
    fig, ax = plt.subplots(figsize=VIZ_CONFIG['figsize_wide'])
    
    colors = VIZ_CONFIG['color_palette']
    x = np.arange(len(df))
    
    # 绘制入职（正向）和离职（负向）
    ax.bar(x, df['入职'], label='入职', color=colors[1], alpha=0.9, edgecolor='white', linewidth=0.6)
    ax.bar(x, df['离职'], label='离职', color=colors[3], alpha=0.9, edgecolor='white', linewidth=0.6)
    
    # 叠加期末在职折线
    ax2 = ax.twinx()
    line = ax2.plot(x, df['期末在职'], color=colors[0], marker='o',
                    linewidth=2.6, markersize=7, label='期末在职')
    ax2.fill_between(x, df['期末在职'], color=colors[0], alpha=0.12)
    ax2.set_ylabel('期末在职人数', fontsize=VIZ_CONFIG['label_fontsize'], 
                   color=colors[0], fontproperties=FONT_PROP)
    ax2.tick_params(axis='y', labelcolor=colors[0], labelsize=VIZ_CONFIG['tick_fontsize'])
    
    # 设置 x 轴
    ax.set_xlabel('月份', fontsize=VIZ_CONFIG['label_fontsize'], fontproperties=FONT_PROP)
    ax.set_ylabel('入职/离职人数', fontsize=VIZ_CONFIG['label_fontsize'], fontproperties=FONT_PROP)
    ax.set_xticks(x)
    ax.set_xticklabels(df['月份'], fontsize=VIZ_CONFIG['tick_fontsize'], 
                       rotation=45, fontproperties=FONT_PROP)
    ax.tick_params(axis='y', labelsize=VIZ_CONFIG['tick_fontsize'])
    ax.axhline(0, color='black', linewidth=0.8, linestyle='--')
    ax.grid(axis='y', alpha=0.6)
    
    # 合并图例
    bars = ax.containers
    labels = ['入职', '离职', '期末在职']
    ax.legend([bars[0], bars[1], line[0]], labels, loc='upper left', fontsize=10, prop=FONT_PROP)
    
    plt.title('月度净增长趋势（瀑布图）', fontsize=VIZ_CONFIG['title_fontsize'], 
              fontweight='bold', pad=20, fontproperties=FONT_PROP)
    apply_modern_axes(ax, grid_axis='y')
    apply_modern_axes(ax2, grid_axis='y')
    
    plt.tight_layout()
    save_figure(fig, output_path)
