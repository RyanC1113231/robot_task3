"""
Task 3 测试场景生成器
快速创建各种硬编码的测试场景，用于 prototype 验证

使用方法：
    python generate_scenarios.py
    # 生成 scenario1.json, scenario2.json, 等等
"""

import json
import math
from pathlib import Path


def generate_scenario_single_approach():
    """场景 1: 单个目标直线靠近"""
    scenario = {
        "description": "单个目标从 4m 距离逐渐靠近到 1m",
        "frames": []
    }
    
    # 距离从 4m 递减到 1m，每帧减少 0.1m
    for frame_id in range(31):
        distance = 4.0 - frame_id * 0.1
        # 根据距离推算 bbox_height
        # distance = (OBJECT_HEIGHT * FOCAL_LENGTH) / bbox_height
        # => bbox_height = (OBJECT_HEIGHT * FOCAL_LENGTH) / distance
        OBJECT_HEIGHT = 1.7
        FOCAL_LENGTH = 500
        bbox_height = (OBJECT_HEIGHT * FOCAL_LENGTH) / distance
        
        scenario['frames'].append({
            'frame_id': frame_id,
            'timestamp': frame_id * 0.033,
            'targets': [{
                'target_id': 1,
                'pixel_x': 320,      # 图像中心（640/2）
                'pixel_y': 240,
                'bbox_width': 80,
                'bbox_height': bbox_height,
                'confidence': 0.95
            }]
        })
    
    return scenario


def generate_scenario_left_approach():
    """场景 2: 目标从左边靠近"""
    scenario = {
        "description": "目标从左边 4m 距离靠近到 1m，pixel_x=200（左侧）",
        "frames": []
    }
    
    for frame_id in range(31):
        distance = 4.0 - frame_id * 0.1
        bbox_height = (1.7 * 500) / distance
        
        scenario['frames'].append({
            'frame_id': frame_id,
            'timestamp': frame_id * 0.033,
            'targets': [{
                'target_id': 1,
                'pixel_x': 200,       # 左侧（图像中心=320）
                'pixel_y': 240,
                'bbox_width': 80,
                'bbox_height': bbox_height,
                'confidence': 0.95
            }]
        })
    
    return scenario


def generate_scenario_right_approach():
    """场景 3: 目标从右边靠近"""
    scenario = {
        "description": "目标从右边 4m 距离靠近到 1m，pixel_x=440（右侧）",
        "frames": []
    }
    
    for frame_id in range(31):
        distance = 4.0 - frame_id * 0.1
        bbox_height = (1.7 * 500) / distance
        
        scenario['frames'].append({
            'frame_id': frame_id,
            'timestamp': frame_id * 0.033,
            'targets': [{
                'target_id': 1,
                'pixel_x': 440,       # 右侧
                'pixel_y': 240,
                'bbox_width': 80,
                'bbox_height': bbox_height,
                'confidence': 0.95
            }]
        })
    
    return scenario


def generate_scenario_multi_targets():
    """场景 4: 多个目标，不同距离和位置"""
    scenario = {
        "description": "3个目标同时出现：左2.0m、中1.5m、右2.5m",
        "frames": []
    }
    
    # 所有目标同时存在 50 帧，然后逐个消失
    for frame_id in range(60):
        targets = []
        
        if frame_id < 50:
            # 目标 1（左侧，2.0m）
            targets.append({
                'target_id': 1,
                'pixel_x': 150,
                'pixel_y': 240,
                'bbox_width': 80,
                'bbox_height': (1.7 * 500) / 2.0,
                'confidence': 0.95
            })
            
            # 目标 2（中心，1.5m）
            targets.append({
                'target_id': 2,
                'pixel_x': 320,
                'pixel_y': 240,
                'bbox_width': 80,
                'bbox_height': (1.7 * 500) / 1.5,
                'confidence': 0.95
            })
            
            # 目标 3（右侧，2.5m）
            targets.append({
                'target_id': 3,
                'pixel_x': 490,
                'pixel_y': 240,
                'bbox_width': 80,
                'bbox_height': (1.7 * 500) / 2.5,
                'confidence': 0.95
            })
        elif frame_id < 55:
            # 移除最近的目标（ID=2）
            targets.append({
                'target_id': 1,
                'pixel_x': 150,
                'pixel_y': 240,
                'bbox_width': 80,
                'bbox_height': (1.7 * 500) / 2.0,
                'confidence': 0.95
            })
            targets.append({
                'target_id': 3,
                'pixel_x': 490,
                'pixel_y': 240,
                'bbox_width': 80,
                'bbox_height': (1.7 * 500) / 2.5,
                'confidence': 0.95
            })
        
        scenario['frames'].append({
            'frame_id': frame_id,
            'timestamp': frame_id * 0.033,
            'targets': targets
        })
    
    return scenario


def generate_scenario_zigzag():
    """场景 5: 目标以之字形靠近（需要反复转向）"""
    scenario = {
        "description": "目标靠近时左右摇晃，需要多次转向",
        "frames": []
    }
    
    for frame_id in range(50):
        distance = 4.0 - frame_id * 0.08
        bbox_height = (1.7 * 500) / max(distance, 0.5)
        
        # 以正弦波左右摇晃
        oscillation = 80 * math.sin(frame_id * 0.3)  # 左右摇晃幅度：±80 像素
        pixel_x = 320 + oscillation
        
        scenario['frames'].append({
            'frame_id': frame_id,
            'timestamp': frame_id * 0.033,
            'targets': [{
                'target_id': 1,
                'pixel_x': pixel_x,
                'pixel_y': 240,
                'bbox_width': 80,
                'bbox_height': bbox_height,
                'confidence': 0.95
            }]
        })
    
    return scenario


def generate_scenario_no_targets():
    """场景 6: 没有目标（机器人应该正常前进）"""
    scenario = {
        "description": "画面中没有目标，机器人应正常前进",
        "frames": []
    }
    
    for frame_id in range(30):
        scenario['frames'].append({
            'frame_id': frame_id,
            'timestamp': frame_id * 0.033,
            'targets': []
        })
    
    return scenario


def generate_scenario_boundary_test():
    """场景 7: 边界值测试（接近阈值）"""
    scenario = {
        "description": "测试控制阈值：1.5m, 2.5m, 0.2 横向位置",
        "frames": []
    }
    
    frame_id = 0
    
    # 在 DANGER_DISTANCE (1.5m) 边界附近
    for i in range(10):
        distance = 1.5 + 0.05 - i * 0.01  # 1.5m ~ 1.4m
        bbox_height = (1.7 * 500) / distance
        scenario['frames'].append({
            'frame_id': frame_id,
            'timestamp': frame_id * 0.033,
            'targets': [{
                'target_id': 1,
                'pixel_x': 320,
                'pixel_y': 240,
                'bbox_width': 80,
                'bbox_height': bbox_height,
                'confidence': 0.95
            }]
        })
        frame_id += 1
    
    # 在 WARNING_DISTANCE (2.5m) 边界附近
    for i in range(10):
        distance = 2.5 + 0.05 - i * 0.01  # 2.5m ~ 2.4m
        bbox_height = (1.7 * 500) / distance
        scenario['frames'].append({
            'frame_id': frame_id,
            'timestamp': frame_id * 0.033,
            'targets': [{
                'target_id': 1,
                'pixel_x': 320,
                'pixel_y': 240,
                'bbox_width': 80,
                'bbox_height': bbox_height,
                'confidence': 0.95
            }]
        })
        frame_id += 1
    
    # 横向位置边界（±0.2）
    for i in range(10):
        lateral = 0.2 - i * 0.01  # 0.2 ~ 0.1
        pixel_x = 320 + lateral * 320  # 转换为像素
        scenario['frames'].append({
            'frame_id': frame_id,
            'timestamp': frame_id * 0.033,
            'targets': [{
                'target_id': 1,
                'pixel_x': pixel_x,
                'pixel_y': 240,
                'bbox_width': 80,
                'bbox_height': (1.7 * 500) / 2.0,
                'confidence': 0.95
            }]
        })
        frame_id += 1
    
    return scenario


def main():
    """生成所有测试场景"""
    scenarios = [
        ('scenario1_single_approach.json', generate_scenario_single_approach()),
        ('scenario2_left_approach.json', generate_scenario_left_approach()),
        ('scenario3_right_approach.json', generate_scenario_right_approach()),
        ('scenario4_multi_targets.json', generate_scenario_multi_targets()),
        ('scenario5_zigzag.json', generate_scenario_zigzag()),
        ('scenario6_no_targets.json', generate_scenario_no_targets()),
        ('scenario7_boundary_test.json', generate_scenario_boundary_test()),
    ]
    
    # 创建 scenarios 文件夹
    Path('scenarios').mkdir(exist_ok=True)
    
    for filename, scenario in scenarios:
        filepath = Path('scenarios') / filename
        with open(filepath, 'w') as f:
            json.dump(scenario, f, indent=2)
        print(f"✓ Generated: {filepath}")
        print(f"  Description: {scenario['description']}")
        print(f"  Frames: {len(scenario['frames'])}\n")


if __name__ == "__main__":
    main()
