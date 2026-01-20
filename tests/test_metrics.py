"""
单元测试 - 指标计算模块
"""
import unittest
import pandas as pd
from datetime import datetime, timedelta
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from reporting.metrics import (
    get_scd_slice,
    calculate_headcount_metrics,
    aggregate_attendance,
    calculate_turnover_by_dimension,
    calculate_turnover_by_tenure,
    calculate_net_change_waterfall,
)
from reporting.config import SCD_FIELDS, KEY_FIELDS


class TestSCDSlice(unittest.TestCase):
    """测试 SCD 切片逻辑"""
    
    def setUp(self):
        """准备测试数据"""
        self.df_job = pd.DataFrame({
            KEY_FIELDS["um_account"]: ['UM001', 'UM002', 'UM003', 'UM004'],
            SCD_FIELDS["start_time"]: pd.to_datetime([
                '2025-01-01', '2025-05-15', '2025-06-01', '2025-05-01'
            ]),
            SCD_FIELDS["end_time"]: pd.to_datetime([
                '2025-12-31', '2025-12-31', '2025-06-15', '2025-05-31'
            ]),
            SCD_FIELDS["hr_status"]: ['A', 'A', 'A', 'A'],
            KEY_FIELDS["join_date"]: pd.to_datetime([
                '2025-01-01', '2025-05-15', '2025-06-01', '2025-05-01'
            ]),
            KEY_FIELDS["leave_date"]: pd.to_datetime([
                pd.NaT, pd.NaT, '2025-06-15', pd.NaT
            ]),
        })
    
    def test_eop_slice(self):
        """测试期末在职切片"""
        result = get_scd_slice(self.df_job, '2025-06', 'eop')
        # UM001: 全年在职 ✓
        # UM002: 5月15日入职，6月在职 ✓
        # UM003: 6月1日入职，6月15日离职，SCD 覆盖 6月 ✓
        # UM004: 5月在职，6月不在职 ✗
        self.assertEqual(len(result), 3)
        self.assertIn('UM001', result[KEY_FIELDS["um_account"]].values)
        self.assertIn('UM002', result[KEY_FIELDS["um_account"]].values)
        self.assertIn('UM003', result[KEY_FIELDS["um_account"]].values)
    
    def test_join_slice(self):
        """测试入职切片"""
        result = get_scd_slice(self.df_job, '2025-06', 'join')
        # 仅 UM003 在 6 月入职
        self.assertEqual(len(result), 1)
        self.assertEqual(result.iloc[0][KEY_FIELDS["um_account"]], 'UM003')
    
    def test_leave_slice(self):
        """测试离职切片"""
        result = get_scd_slice(self.df_job, '2025-06', 'leave')
        # 仅 UM003 在 6 月离职
        self.assertEqual(len(result), 1)
        self.assertEqual(result.iloc[0][KEY_FIELDS["um_account"]], 'UM003')


class TestHeadcountMetrics(unittest.TestCase):
    """测试人力指标计算"""
    
    def setUp(self):
        """准备测试数据"""
        self.df_job = pd.DataFrame({
            KEY_FIELDS["um_account"]: ['UM001', 'UM002', 'UM003', 'UM004', 'UM005'],
            SCD_FIELDS["start_time"]: pd.to_datetime([
                '2025-01-01', '2025-06-10', '2025-05-01', '2025-01-01', '2025-06-01'
            ]),
            SCD_FIELDS["end_time"]: pd.to_datetime([
                '2025-12-31', '2025-12-31', '2025-12-31', '2025-06-20', '2025-06-25'
            ]),
            SCD_FIELDS["hr_status"]: ['A', 'A', 'A', 'A', 'A'],
            KEY_FIELDS["join_date"]: pd.to_datetime([
                '2025-01-01', '2025-06-10', '2025-05-01', '2025-01-01', '2025-06-01'
            ]),
            KEY_FIELDS["leave_date"]: pd.to_datetime([
                pd.NaT, pd.NaT, pd.NaT, '2025-06-20', '2025-06-25'
            ]),
        })
    
    def test_calculate_metrics(self):
        """测试指标计算"""
        metrics = calculate_headcount_metrics(self.df_job, '2025-06')
        
        # 期末在职: UM001, UM002, UM003, UM004 (覆盖6月), UM005 (覆盖6月) = 5 人
        self.assertEqual(metrics['eop_headcount'], 5)
        
        # 入职: UM002, UM005 = 2 人
        self.assertEqual(metrics['join_count'], 2)
        
        # 离职: UM004, UM005 = 2 人
        self.assertEqual(metrics['leave_count'], 2)
        
        # 离职率: 2/5 * 100 = 40%
        self.assertEqual(metrics['turnover_rate'], 40.0)
        
        # 净增: 2 - 2 = 0
        self.assertEqual(metrics['net_change'], 0)


class TestAttendanceAggregation(unittest.TestCase):
    """测试考勤聚合"""
    
    def setUp(self):
        """准备测试数据"""
        self.df_attendance = pd.DataFrame({
            KEY_FIELDS["attendance_date"]: pd.to_datetime([
                '2025-06-01', '2025-06-02', '2025-06-03',
                '2025-06-01', '2025-06-02',
            ]),
            KEY_FIELDS["employee_um"]: ['UM001', 'UM001', 'UM001', 'UM002', 'UM002'],
            KEY_FIELDS["work_hours"]: [8.5, 9.0, 8.0, 8.5, 10.0],
            KEY_FIELDS["full_attendance"]: ['是', '是', '否', '是', '是'],
            KEY_FIELDS["on_time_leave"]: ['是', '否', '是', '是', '否'],
        })
    
    def test_aggregate(self):
        """测试考勤聚合"""
        result = aggregate_attendance(self.df_attendance, '2025-06')
        
        # 总出勤天数: 5
        self.assertEqual(result['total_days'], 5)
        
        # 人均工时: (8.5+9.0+8.0+8.5+10.0) / 2 = 22.0
        self.assertEqual(result['avg_work_hours'], 22.0)
        
        # 打卡不完整次数: 1, 不完整率: 1/5 * 100 = 20%
        self.assertEqual(result['incomplete_rate'], 20.0)
        
        # 非准时下班次数: 2, 非准时率: 2/5 * 100 = 40%
        self.assertEqual(result['late_leave_rate'], 40.0)


class TestDimensionTurnover(unittest.TestCase):
    """测试维度离职率分析"""
    
    def setUp(self):
        """准备测试数据"""
        self.df_job = pd.DataFrame({
            KEY_FIELDS["um_account"]: ['UM001', 'UM002', 'UM003', 'UM004', 'UM005'],
            SCD_FIELDS["start_time"]: pd.to_datetime(['2025-01-01'] * 5),
            SCD_FIELDS["end_time"]: pd.to_datetime(['2025-12-31'] * 5),
            SCD_FIELDS["hr_status"]: ['A'] * 5,
            KEY_FIELDS["join_date"]: pd.to_datetime(['2025-01-01', '2025-06-10', '2025-01-01', '2025-01-01', '2025-06-01']),
            KEY_FIELDS["leave_date"]: pd.to_datetime([pd.NaT, pd.NaT, pd.NaT, '2025-06-20', '2025-06-25']),
            KEY_FIELDS["dept_name"]: ['研发部', '研发部', '市场部', '研发部', '市场部'],
        })
        
        self.df_person = pd.DataFrame({
            KEY_FIELDS["um_account"]: ['UM001', 'UM002', 'UM003', 'UM004', 'UM005'],
            KEY_FIELDS["function_category"]: ['技术', '技术', '运营', '技术', '运营'],
            KEY_FIELDS["tenure"]: [3.5, 0.3, 5.0, 2.0, 0.2],
        })
    
    def test_dept_turnover(self):
        """测试部门维度离职率"""
        result = calculate_turnover_by_dimension(self.df_job, self.df_person, '2025-06', dimension='dept')
        self.assertGreater(len(result), 0)
        self.assertIn('维度名称', result.columns)
        self.assertIn('离职率%', result.columns)
    
    def test_function_turnover(self):
        """测试职能维度离职率"""
        result = calculate_turnover_by_dimension(self.df_job, self.df_person, '2025-06', dimension='function')
        self.assertGreater(len(result), 0)
        self.assertIn('维度名称', result.columns)
        self.assertIn('离职率%', result.columns)


class TestTenureTurnover(unittest.TestCase):
    """测试工龄分层离职率"""
    
    def setUp(self):
        """准备测试数据"""
        self.df_job = pd.DataFrame({
            KEY_FIELDS["um_account"]: ['UM001', 'UM002', 'UM003', 'UM004', 'UM005'],
            SCD_FIELDS["start_time"]: pd.to_datetime(['2025-01-01'] * 5),
            SCD_FIELDS["end_time"]: pd.to_datetime(['2025-12-31'] * 5),
            SCD_FIELDS["hr_status"]: ['A'] * 5,
            KEY_FIELDS["join_date"]: pd.to_datetime(['2025-01-01'] * 5),
            KEY_FIELDS["leave_date"]: pd.to_datetime([pd.NaT, pd.NaT, pd.NaT, '2025-06-20', '2025-06-25']),
        })
        
        self.df_person = pd.DataFrame({
            KEY_FIELDS["um_account"]: ['UM001', 'UM002', 'UM003', 'UM004', 'UM005'],
            KEY_FIELDS["tenure"]: [3.5, 0.3, 5.0, 2.0, 0.2],  # 不同工龄段
        })
    
    def test_tenure_buckets(self):
        """测试工龄分桶"""
        result = calculate_turnover_by_tenure(self.df_job, self.df_person, '2025-06')
        self.assertGreater(len(result), 0)
        self.assertIn('工龄段', result.columns)
        self.assertIn('在职人数', result.columns)
        self.assertIn('离职人数', result.columns)
        self.assertIn('离职率%', result.columns)


class TestWaterfallData(unittest.TestCase):
    """测试瀑布图数据"""
    
    def setUp(self):
        """准备测试数据"""
        self.df_job = pd.DataFrame({
            KEY_FIELDS["um_account"]: ['UM001', 'UM002', 'UM003'],
            SCD_FIELDS["start_time"]: pd.to_datetime(['2025-01-01', '2025-06-10', '2025-05-01']),
            SCD_FIELDS["end_time"]: pd.to_datetime(['2025-12-31', '2025-12-31', '2025-12-31']),
            SCD_FIELDS["hr_status"]: ['A', 'A', 'A'],
            KEY_FIELDS["join_date"]: pd.to_datetime(['2025-01-01', '2025-06-10', '2025-05-01']),
            KEY_FIELDS["leave_date"]: pd.to_datetime([pd.NaT, pd.NaT, pd.NaT]),
        })
    
    def test_waterfall_structure(self):
        """测试瀑布图数据结构"""
        result = calculate_net_change_waterfall(self.df_job, '2025-06', periods=3)
        self.assertGreater(len(result), 0)
        self.assertIn('月份', result.columns)
        self.assertIn('入职', result.columns)
        self.assertIn('离职', result.columns)
        self.assertIn('净增长', result.columns)
        self.assertIn('期末在职', result.columns)


if __name__ == '__main__':
    unittest.main()
