# 示例运行脚本 - PowerShell
# 生成 2025 年 6 月的月报示例

Write-Host "=====================================" -ForegroundColor Cyan
Write-Host "人力数据分析月报生成示例" -ForegroundColor Cyan
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host ""

# 检查 Python 环境
Write-Host "检查 Python 环境..." -ForegroundColor Yellow
python --version
if ($LASTEXITCODE -ne 0) {
    Write-Host "错误: 未找到 Python，请先安装 Python 3.8+" -ForegroundColor Red
    exit 1
}

# 安装依赖
Write-Host ""
Write-Host "安装依赖包..." -ForegroundColor Yellow
pip install -r requirements.txt -q

if ($LASTEXITCODE -ne 0) {
    Write-Host "警告: 部分依赖安装失败，尝试继续..." -ForegroundColor Yellow
}

# 运行报告生成（示例：2025-06）
Write-Host ""
Write-Host "生成示例月报（2025-06）..." -ForegroundColor Green
python -m reporting.generate_report --month 2025-06

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "=====================================" -ForegroundColor Green
    Write-Host "✅ 示例月报生成成功！" -ForegroundColor Green
    Write-Host "=====================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "报告位置: reporting\report_2025-06.md" -ForegroundColor Cyan
    Write-Host "图表位置: reporting\assets\2025-06\" -ForegroundColor Cyan
} else {
    Write-Host ""
    Write-Host "❌ 报告生成失败，请检查错误信息" -ForegroundColor Red
    exit 1
}
