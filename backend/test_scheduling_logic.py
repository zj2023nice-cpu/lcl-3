"""
测试排期冲突检测算法的核心逻辑
不依赖数据库和外部库，纯算法测试
"""
import sys
from datetime import datetime, timedelta

print("=" * 60)
print("排期算法核心逻辑测试")
print("=" * 60)

def test_time_overlap_detection():
    """测试时间重叠检测算法"""
    print("\n1. 测试时间重叠检测算法")
    print("-" * 40)
    
    def check_time_overlap(start1, end1, start2, end2):
        """检测两个时间段是否重叠"""
        return start1 < end2 and start2 < end1
    
    now = datetime.now()
    cases = [
        (now, now + timedelta(days=5), now + timedelta(days=3), now + timedelta(days=10), True, "完全包含重叠"),
        (now, now + timedelta(days=5), now + timedelta(days=6), now + timedelta(days=10), False, "完全不重叠"),
        (now, now + timedelta(days=5), now + timedelta(days=2), now + timedelta(days=3), True, "部分重叠"),
        (now, now + timedelta(days=5), now, now + timedelta(days=5), True, "完全相同"),
        (now, now + timedelta(days=5), now + timedelta(days=5), now + timedelta(days=10), False, "端点相接不重叠"),
    ]
    
    all_passed = True
    for i, (s1, e1, s2, e2, expected, desc) in enumerate(cases):
        result = check_time_overlap(s1, e1, s2, e2)
        status = "PASS" if result == expected else "FAIL"
        print(f"  测试{i+1}: [{status}] {desc}")
        if result != expected:
            print(f"       期望: {expected}, 实际: {result}")
            all_passed = False
    
    return all_passed

def test_capacity_check():
    """测试设备容量检查"""
    print("\n2. 测试设备容量检查")
    print("-" * 40)
    
    def check_capacity(equipment_capacity, batch_volume, safety_margin=0.9):
        """检查设备容量是否足够"""
        return batch_volume <= equipment_capacity * safety_margin
    
    cases = [
        (500, 450, True, "容量充足"),
        (500, 500, False, "容量刚好，安全边际不足"),
        (500, 550, False, "容量不足"),
        (1000, 800, True, "大容量设备"),
    ]
    
    all_passed = True
    for i, (cap, vol, expected, desc) in enumerate(cases):
        result = check_capacity(cap, vol)
        status = "PASS" if result == expected else "FAIL"
        print(f"  测试{i+1}: [{status}] {desc}: {vol}L / {cap}L")
        if result != expected:
            all_passed = False
    
    return all_passed

def test_alternative_score():
    """测试备选方案评分算法"""
    print("\n3. 测试备选方案评分算法")
    print("-" * 40)
    
    def calculate_score(wait_hours, utilization):
        """
        评分算法:
        - 等待时间越短，分数越高（每小时扣0.5分）
        - 设备利用率越高，分数越高（乘以0.3权重）
        """
        base_score = 100
        wait_penalty = wait_hours * 0.5
        utilization_bonus = utilization * 0.3
        return base_score - wait_penalty + utilization_bonus
    
    cases = [
        (0, 80, 124, "立即开始，高利用率"),
        (24, 70, 109, "等待1天，中利用率"),
        (72, 60, 82, "等待3天，低利用率"),
        (48, 90, 103, "等待2天，高利用率"),
    ]
    
    all_passed = True
    for i, (wait_hours, util, expected, desc) in enumerate(cases):
        score = calculate_score(wait_hours, util)
        status = "PASS" if abs(score - expected) < 0.1 else "FAIL"
        print(f"  测试{i+1}: [{status}] {desc}")
        print(f"       等待: {wait_hours}h, 利用率: {util}%, 分数: {score:.1f}, 期望: {expected}")
        if abs(score - expected) >= 0.1:
            all_passed = False
    
    return all_passed

def test_utilization_calculation():
    """测试设备利用率计算"""
    print("\n4. 测试设备利用率计算")
    print("-" * 40)
    
    def calculate_utilization(busy_hours, total_hours):
        """计算设备利用率"""
        if total_hours <= 0:
            return 0
        return min(100, (busy_hours / total_hours) * 100)
    
    cases = [
        (12, 24, 50, "半天使用"),
        (24, 24, 100, "全天使用"),
        (0, 24, 0, "空闲"),
        (48, 24, 100, "超过全天使用（封顶）"),
    ]
    
    all_passed = True
    for i, (busy, total, expected, desc) in enumerate(cases):
        util = calculate_utilization(busy, total)
        status = "PASS" if abs(util - expected) < 0.1 else "FAIL"
        print(f"  测试{i+1}: [{status}] {desc}: {busy}h / {total}h = {util:.1f}%")
        if abs(util - expected) >= 0.1:
            all_passed = False
    
    return all_passed

def test_find_empty_slots():
    """测试空档查找算法"""
    print("\n5. 测试空档查找算法")
    print("-" * 40)
    
    def find_empty_slots(occupied_periods, search_start, search_end, min_duration_hours):
        """在已占用时间段中查找空档"""
        empty_slots = []
        current_start = search_start
        
        sorted_periods = sorted(occupied_periods, key=lambda x: x[0])
        
        for period_start, period_end in sorted_periods:
            if period_start > current_start:
                gap_hours = (period_start - current_start).total_seconds() / 3600
                if gap_hours >= min_duration_hours:
                    empty_slots.append((current_start, period_start))
            current_start = max(current_start, period_end)
        
        if search_end > current_start:
            gap_hours = (search_end - current_start).total_seconds() / 3600
            if gap_hours >= min_duration_hours:
                empty_slots.append((current_start, search_end))
        
        return empty_slots
    
    now = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    search_start = now
    search_end = now + timedelta(days=30)
    
    occupied = [
        (now + timedelta(days=2), now + timedelta(days=5)),
        (now + timedelta(days=7), now + timedelta(days=10)),
        (now + timedelta(days=15), now + timedelta(days=20)),
    ]
    
    slots = find_empty_slots(occupied, search_start, search_end, 24 * 3)
    
    print(f"  搜索范围: {search_start.date()} ~ {search_end.date()}")
    print(f"  已占用时间段: {len(occupied)}个")
    print(f"  找到空档: {len(slots)}个")
    
    expected_slots = 2  # 5天空档(10-15日) 和 10天空档(20日之后)，其余空档小于3天被排除
    status = "PASS" if len(slots) == expected_slots else "FAIL"
    print(f"  测试: [{status}] 期望找到 {expected_slots} 个空档")
    
    for i, (start, end) in enumerate(slots):
        duration = (end - start).total_seconds() / 3600 / 24
        print(f"    空档{i+1}: {start.date()} ~ {end.date()} ({duration:.1f}天)")
    
    return len(slots) == expected_slots

def test_bottleneck_detection():
    """测试产能瓶颈检测"""
    print("\n6. 测试产能瓶颈检测")
    print("-" * 40)
    
    def detect_bottlenecks(equipment_utilization, threshold=80):
        """检测产能瓶颈，返回利用率超过阈值的设备"""
        bottlenecks = []
        for equipment_name, util in equipment_utilization.items():
            if util >= threshold:
                level = "high" if util >= 95 else "medium"
                bottlenecks.append({
                    "equipment": equipment_name,
                    "utilization": util,
                    "level": level
                })
        return sorted(bottlenecks, key=lambda x: x["utilization"], reverse=True)
    
    equipment_data = {
        "发酵罐F1 (500L)": 85,
        "发酵罐F2 (500L)": 70,
        "发酵罐F3 (1000L)": 95,
        "清酒罐B1": 50,
        "清酒罐B2": 65,
    }
    
    bottlenecks = detect_bottlenecks(equipment_data)
    
    print(f"  设备总数: {len(equipment_data)}")
    print(f"  瓶颈设备: {len(bottlenecks)}个")
    
    expected_bottlenecks = 2  # F1(85%), F3(95%)
    status = "PASS" if len(bottlenecks) == expected_bottlenecks else "FAIL"
    print(f"  测试: [{status}] 期望找到 {expected_bottlenecks} 个瓶颈")
    
    for i, b in enumerate(bottlenecks):
        print(f"    {i+1}. {b['equipment']}: {b['utilization']}% - 等级: {b['level']}")
    
    return len(bottlenecks) == expected_bottlenecks

# 运行所有测试
all_tests = []
all_tests.append(test_time_overlap_detection())
all_tests.append(test_capacity_check())
all_tests.append(test_alternative_score())
all_tests.append(test_utilization_calculation())
all_tests.append(test_find_empty_slots())
all_tests.append(test_bottleneck_detection())

print("\n" + "=" * 60)
passed = sum(all_tests)
total = len(all_tests)
print(f"测试结果: {passed}/{total} 测试通过")

if all(all_tests):
    print("\n[OK] 所有核心算法测试通过！")
    sys.exit(0)
else:
    print("\n[ERROR] 部分测试失败，请检查代码逻辑")
    sys.exit(1)
