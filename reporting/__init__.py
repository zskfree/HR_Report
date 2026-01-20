"""
人力数据分析月报自动化生成工具

该模块提供自动化月报生成功能，包括：
- SCD（缓慢变化维度）切片与指标计算
- 考勤数据聚合与异常分析
- 高质量可视化图表生成（Matplotlib + Seaborn）
- Markdown 格式月报输出

依赖：
    pandas, numpy, matplotlib, seaborn, jinja2, pyarrow (可选)
"""

__version__ = "1.0.0"
__author__ = "HR Analytics Team"
