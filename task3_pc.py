"""
Task 3 PC 版本 - 多目标定位控制的 Prototype
从 JSON 文件读取模拟的 YOLO + SORT 输出，测试控制逻辑

使用方法：
    python task3_pc.py --scenario scenario1.json --output results.csv
"""

import json
import csv
import argparse
from pathlib import Path
from task3_core import Task3Controller, Target


def load_scenario(scenario_file: str) -> dict:
    """
    加载测试场景 JSON 文件
    
    预期格式：
    {
        "description": "场景描述",
        "frames": [
            {
                "frame_id": 0,
                "timestamp": 0.0,
                "targets": [
                    {
                        "target_id": 1,
                        "pixel_x": 320,
                        "pixel_y": 240,
                        "bbox_width": 80,
                        "bbox_height": 100,
                        "confidence": 0.95
                    }
                ]
            }
        ]
    }
    """
    with open(scenario_file, 'r') as f:
        return json.load(f)


def run_simulation(scenario: dict, controller: Task3Controller) -> list:
    """
    运行模拟：逐帧处理目标，记录决策结果
    
    Returns:
        results: 包含每帧决策的列表
    """
    results = []
    
    for frame_data in scenario['frames']:
        frame_id = frame_data['frame_id']
        targets_data = frame_data.get('targets', [])
        
        # 转换为 Target 对象
        targets = [
            Target(
                target_id=t['target_id'],
                pixel_x=t['pixel_x'],
                pixel_y=t['pixel_y'],
                bbox_width=t['bbox_width'],
                bbox_height=t['bbox_height'],
                confidence=t['confidence']
            )
            for t in targets_data
        ]
        
        # 调用控制器
        command = controller.process(targets)
        
        # 记录结果
        result = {
            'frame_id': frame_id,
            'timestamp': frame_data.get('timestamp', frame_id * 0.033),  # 30 FPS
            'num_targets': len(targets),
            'closest_target_id': targets[0].target_id if targets else None,
            'closest_distance': round(targets[0].distance, 2) if targets else None,
            'left_speed': round(command.left_speed, 3),
            'right_speed': round(command.right_speed, 3),
            'state': command.state.value,
            'reason': command.reason
        }
        results.append(result)
        
        # 实时打印（便于调试）
        print(f"Frame {frame_id:3d} | Targets: {len(targets)} | "
              f"Distance: {result['closest_distance']}m | "
              f"Speed: L={command.left_speed:+.2f} R={command.right_speed:+.2f} | "
              f"{command.state.value}")
    
    return results


def save_results(results: list, output_file: str):
    """将结果保存为 CSV"""
    if not results:
        print("No results to save")
        return
    
    # 确保输出目录存在
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    csv_fields = results[0].keys()
    
    with open(output_file, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=csv_fields)
        writer.writeheader()
        writer.writerows(results)
    
    print(f"\n✓ Results saved to {output_file}")


def main():
    parser = argparse.ArgumentParser(description="Task 3 PC Prototype Simulator")
    parser.add_argument('--scenario', default='scenario1.json', 
                        help='Path to scenario JSON file')
    parser.add_argument('--output', default='results.csv',
                        help='Output CSV file for results')
    args = parser.parse_args()
    
    # 检查场景文件是否存在
    if not Path(args.scenario).exists():
        print(f"✗ Scenario file not found: {args.scenario}")
        print("\n请先创建测试场景文件。示例：")
        print("""
python -c "
import json
scenario = {
    'description': '单个目标逐渐靠近',
    'frames': [
        {'frame_id': 0, 'timestamp': 0.0, 'targets': [
            {'target_id': 1, 'pixel_x': 320, 'pixel_y': 240, 'bbox_width': 80, 'bbox_height': 50, 'confidence': 0.95}
        ]},
        {'frame_id': 1, 'timestamp': 0.033, 'targets': [
            {'target_id': 1, 'pixel_x': 320, 'pixel_y': 240, 'bbox_width': 80, 'bbox_height': 60, 'confidence': 0.95}
        ]},
        # ... 更多帧
    ]
}
with open('scenario1.json', 'w') as f:
    json.dump(scenario, f, indent=2)
"
        """)
        return
    
    # 加载场景
    print(f"Loading scenario: {args.scenario}")
    scenario = load_scenario(args.scenario)
    print(f"Scenario: {scenario.get('description', 'N/A')}")
    print(f"Total frames: {len(scenario['frames'])}\n")
    
    # 初始化控制器
    controller = Task3Controller()
    
    # 运行模拟
    print("=" * 100)
    results = run_simulation(scenario, controller)
    print("=" * 100)
    
    # 保存结果
    save_results(results, args.output)
    
    # 统计信息
    print(f"\n统计信息：")
    print(f"  总帧数: {len(results)}")
    print(f"  停止次数: {sum(1 for r in results if r['state'] == 'stop')}")
    print(f"  减速次数: {sum(1 for r in results if r['state'] == 'slow_down')}")
    print(f"  转向次数: {sum(1 for r in results if 'turn' in r['state'])}")
    print(f"  正常行驶: {sum(1 for r in results if r['state'] == 'forward')}")


if __name__ == "__main__":
    main()
