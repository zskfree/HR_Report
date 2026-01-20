#!/bin/bash
# 示例运行脚本 - Bash
# 生成 2025 年 6 月的月报示例

echo "====================================="
echo "人力数据分析月报生成示例"
echo "====================================="
echo ""

# 检查 Python 环境
echo "检查 Python 环境..."
python3 --version
if [ $? -ne 0 ]; then
    echo "错误: 未找到 Python，请先安装 Python 3.8+"
    exit 1
fi

# 安装依赖
echo ""
echo "安装依赖包..."
pip3 install -r requirements.txt -q

# 运行报告生成（示例：2025-06）
echo ""
echo "生成示例月报（2025-06）..."
python3 -m reporting.generate_report --month 2025-06

if [ $? -eq 0 ]; then
    echo ""
    echo "====================================="
    echo "✅ 示例月报生成成功！"
    echo "====================================="
    echo ""
    echo "报告位置: reporting/report_2025-06.md"
    echo "图表位置: reporting/assets/2025-06/"
else
    echo ""
    echo "❌ 报告生成失败，请检查错误信息"
    exit 1
fi
