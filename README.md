# 人力数据分析月报自动化工具

自动化生成人力资源数据分析月报，输出交互式 HTML 网页报告（含 Chart.js 动态图表）。

## ✨ 功能特性

- 📊 **SCD 切片**: 精确计算期末在职、入离职人数
- 📈 **可视化**: 6 种高质量图表（KPI 卡、趋势图、组织图、考勤分析等）
- 📄 **HTML 交互式报告**: 支持 Tabs 切换、Chart.js 动态图表、响应式布局
- ⚡ **性能优化**: Parquet 缓存，加速大文件加载
- 🔔 **智能预警**: 自动检测离职率/工时异常

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 生成月报

```bash
# 生成 2025 年 6 月的月报
python -m reporting.generate_report --month 2025-06
```

### 3. 查看输出

```txt
reporting/
└── assets/
    └── 2025-06/           # 图表素材（PNG 图片用于备份）
reports/
└── report_2025-06.html    # HTML 交互式报告

```

## 📖 详细文档

- [报告规格文档](doc/REPORT_SPEC.md) - 功能说明、使用方法、自定义配置
- [月报制作指南](doc/月报制作指南.md) - 业务规则与口径说明
- [数据描述](data/数据描述.md) - 数据字典与字段定义

## 🎯 示例运行

**Windows (PowerShell)**:

```powershell
.\reporting\examples\run_example.ps1
```

**Linux/macOS**:

```bash
bash reporting/examples/run_example.sh
```

## 📊 报告预览

月报包含以下内容：

1. **执行摘要** - KPI 卡片（期末在职、入离职、离职率）
2. **趋势分析** - 近 6 个月人力规模变化
3. **组织分析** - Top 10 部门人力分布
4. **考勤分析** - 打卡完整率、工时分布、异常统计
5. **智能预警** - 自动检测异常指标并提示

## 🛠️ 技术栈

- **数据处理**: Pandas, NumPy, PyArrow
- **可视化**: Matplotlib, Seaborn (300 DPI 高分辨率)
- **模板**: Jinja2

## 📅 自动化部署

项目包含 GitHub Actions 配置，支持：

- 每月 1 号自动生成上月报告
- 手动触发（自定义月份）
- 产物自动归档（保留 90 天）

详见 [`.github/workflows/report-ci.yml`](.github/workflows/report-ci.yml)

## 🧪 测试

```bash
# 运行单元测试
python -m pytest tests/
```

## 📝 版本历史

- **v1.0.0** (2026-01-19) - 初始版本发布

## 📧 联系方式

如有问题或建议，请提交 Issue 或联系 HR Analytics Team。

---
