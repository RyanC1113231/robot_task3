# Task 3: 多目标定位和速度/方向控制 (Multi-target Localization & Speed Control)

## 项目概述

这是酒店服务机器人 Task 3 模块的完整 Prototype 实现。目标是在 PC 上验证多目标定位和避让控制逻辑，最后无修改地迁移到树莓派和 RDK S100。

## 文件结构

```
~/projects/robot_task3/
├── venv/                          # 虚拟环境（自动生成）
├── task3_core.py                  # 核心模块（硬件无关，纯逻辑）
├── task3_pc.py                    # PC 适配层（读 JSON 场景，输出结果）
├── generate_scenarios.py           # 测试场景生成器
├── requirements.txt                # 依赖列表
├── scenarios/                      # 测试场景（自动生成）
│   ├── scenario1_single_approach.json
│   ├── scenario2_left_approach.json
│   └── ...
├── results/                        # 输出结果（自动生成）
│   ├── results_scenario1.csv
│   └── ...
└── README.md                       # 本文件
```

## 快速开始

### 1. 环境设置

```bash
# WSL 中
cd ~/projects/robot_task3

# 创建虚拟环境（如果还没有）
python3 -m venv venv

# 激活虚拟环境
source venv/bin/activate

# 安装依赖（暂时只需要 Python 标准库）
pip install --upgrade pip
```

### 2. 生成测试场景

```bash
python generate_scenarios.py
```

这会在 `scenarios/` 文件夹生成 7 个不同的测试场景：

| 场景 | 描述 |
|------|------|
| scenario1_single_approach | 单个目标直线靠近 |
| scenario2_left_approach | 目标从左边靠近 |
| scenario3_right_approach | 目标从右边靠近 |
| scenario4_multi_targets | 3 个目标同时出现 |
| scenario5_zigzag | 目标左右摇晃靠近 |
| scenario6_no_targets | 没有目标 |
| scenario7_boundary_test | 边界值测试 |

### 3. 运行 Prototype

```bash
# 使用默认场景（scenario1）
python task3_pc.py --scenario scenarios/scenario1_single_approach.json

# 或指定其他场景
python task3_pc.py --scenario scenarios/scenario2_left_approach.json \
                   --output results/scenario2_results.csv
```

### 4. 查看结果

结果保存在 CSV 文件，包含每一帧的决策信息：

```csv
frame_id, timestamp, num_targets, closest_target_id, closest_distance, left_speed, right_speed, state, reason
0, 0.0, 1, 1, 4.0, 0.8, 0.8, forward, NORMAL: target 1 at 4.0m (safe, moving forward)
1, 0.033, 1, 1, 3.9, 0.8, 0.8, forward, NORMAL: target 1 at 3.9m (safe, moving forward)
...
20, 0.66, 1, 1, 2.0, 0.4, 0.4, slow_down, WARNING: target 1 at 2.0m (blocking, slowing down)
...
30, 0.99, 1, 1, 1.0, 0.0, 0.0, stop, DANGER: target 1 at 1.0m (blocking)
```

## 设计文档

### 核心概念

#### 1. 目标表示 (Target)

YOLO + SORT 输出目标的像素坐标，我们通过立体视觉转换为 3D 位置：

```python
@dataclass
class Target:
    target_id: int          # 目标唯一 ID（来自 SORT）
    pixel_x: float          # 像素坐标 X（0 ~ 640）
    pixel_y: float          # 像素坐标 Y（0 ~ 480）
    bbox_width: float       # 检测框宽度
    bbox_height: float      # 检测框高度 ← 用于推断距离
    confidence: float       # 置信度
    
    # 计算得出
    distance: float         # 距离（米）
    lateral_pos: float      # 横向位置（-1 左 ~ +1 右）
```

#### 2. 距离估计

**简化模型**（假设目标是人，身高 1.7m）：

$$distance = \frac{object\_height \times focal\_length}{bbox\_height}$$

参数：
- `object_height = 1.7m`（假设目标是人）
- `focal_length = 500px`（相机焦距，需根据实际标定调整）
- `bbox_height`：检测框高度（像素）

**例如**：bbox_height = 100px 时，distance = (1.7 × 500) / 100 = 8.5m

#### 3. 控制阈值

```python
DANGER_DISTANCE = 1.5m      # 危险距离（立即停止/转向）
WARNING_DISTANCE = 2.5m     # 警告距离（减速）
SAFE_DISTANCE = 4.0m        # 安全距离（正常前进）
LATERAL_THRESHOLD = 0.2     # 横向偏离判断（±0.2）
```

#### 4. 决策流程

```
输入：目标列表
  ↓
按距离排序，取最近的目标
  ↓
判断距离阈值
  ├─ distance < 1.5m   → 危险，停止或转向
  ├─ 1.5m ≤ dist < 2.5m → 警告，减速
  └─ distance ≥ 2.5m   → 安全，正常前进
  
  对于每个状态：
    └─ 判断横向位置（±0.2）
       ├─ 偏离大 → 转向或微调
       └─ 居中 → 直线
  ↓
输出：电机指令 (left_speed, right_speed)
```

### 差分驱动控制

机器人采用**差分驱动**（两个轮子独立控制）：

- **正常前进**: `left=0.8, right=0.8`
- **减速**: `left=0.4, right=0.4`
- **停止**: `left=0.0, right=0.0`
- **向右转**: `left=0.6, right=0.2`（左轮快，右轮慢）
- **向左转**: `left=0.2, right=0.6`（左轮慢，右轮快）

### 速度定义

所有速度值范围：`[-1.0, 1.0]`

- `1.0`：最大前进速度
- `0.0`：停止
- `-1.0`：最大后退速度（暂不使用）

## 下一步

### 短期（本周）

- [ ] 调整控制参数（距离阈值、速度、转向灵敏度）
- [ ] 运行更多边界测试，验证逻辑鲁棒性
- [ ] 生成 `requirements.txt`

### 中期（迁移到树莓派）

1. 复制 `task3_core.py` 到树莓派（无需修改）
2. 编写树莓派适配层（`task3_pi.py`）：
   - 接收 UDP socket（来自桌面 YOLO）
   - 调用 `Task3Controller`
   - 输出 GPIO 控制电机
3. 集成 Team 2 的 YOLO + SORT 输出

### 长期（部署到 RDK S100）

- `task3_core.py` 再次无修改迁移
- 更新树莓派适配层为 RDK S100 适配层（GPIO/UART 接口可能不同）

## 参数调整指南

### 如果机器人转向太急

减小 `TURN_SPEED`：

```python
TURN_SPEED = 0.4  # 从 0.6 改到 0.4
```

### 如果机器人响应太慢

增加转向灵敏度（减小阈值）：

```python
LATERAL_THRESHOLD = 0.15  # 从 0.2 改到 0.15
```

### 如果停止距离太远

减小 `DANGER_DISTANCE`：

```python
DANGER_DISTANCE = 1.2  # 从 1.5m 改到 1.2m
```

## 调试技巧

### 打印详细日志

运行时观察每一帧的决策：

```bash
python task3_pc.py --scenario scenarios/scenario1_single_approach.json
```

输出示例：
```
Frame   0 | Targets: 1 | Distance: 4.0m | Speed: L= +0.80 R= +0.80 | forward
Frame   1 | Targets: 1 | Distance: 3.9m | Speed: L= +0.80 R= +0.80 | forward
...
Frame  20 | Targets: 1 | Distance: 2.0m | Speed: L= +0.40 R= +0.40 | slow_down
Frame  30 | Targets: 1 | Distance: 1.0m | Speed: L= +0.00 R= +0.00 | stop
```

### 分析 CSV 结果

```bash
# 用 Python 分析结果
python -c "
import pandas as pd
df = pd.read_csv('results/results.csv')
print(df[['frame_id', 'closest_distance', 'state']].head(10))
"
```

## 常见问题

**Q: 为什么距离计算不准确？**

A: 简化模型假设目标是人（1.7m）。实际应用中需要：
1. 相机标定（获取准确的 `focal_length`）
2. 如果目标不是人，调整 `OBJECT_HEIGHT`
3. 使用立体视觉视差（如果有两个摄像头）

**Q: 为什么转向时没有反应？**

A: 检查 `LATERAL_THRESHOLD`，如果设置太大，小的横向偏移会被忽略。

**Q: 如何测试边界条件？**

A: 使用 `scenario7_boundary_test.json`，它在控制阈值附近测试。

## 相关文件参考

- **树莓派 GPIO 控制**：见 `task3_pi.py`（待实现）
- **UDP 通信**：见 Team 2 的网络模块
- **RDK S100 适配**：部署时参考硬件文档

---

**最后修改**: 2026-04-02
**作者**: aa（UBC 机器人项目）
