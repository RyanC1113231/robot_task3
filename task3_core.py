"""
Task 3: Multi-target Localization and Speed/Direction Control
核心模块 - 与硬件无关，可直接部署到树莓派或 RDK S100

设计思路：
1. 输入来自 YOLO + SORT：像素坐标 + 目标 ID
2. 通过立体视觉（stereo camera）转换为 3D 位置（距离、角度）
3. 基于优先级规则做出避让决策
4. 输出电机控制指令（左右轮速度）
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional
import math


class RobotState(Enum):
    """机器人状态"""
    MOVING_FORWARD = "forward"
    SLOWING_DOWN = "slow_down"
    STOPPING = "stop"
    TURNING_LEFT = "turn_left"
    TURNING_RIGHT = "turn_right"
    WAITING = "waiting"


@dataclass
class Target:
    """目标对象 - 来自 YOLO + SORT"""
    target_id: int                    # 目标唯一 ID
    pixel_x: float                    # 像素坐标 X（0 ~ 640）
    pixel_y: float                    # 像素坐标 Y（0 ~ 480）
    bbox_width: float                 # 检测框宽度（像素）
    bbox_height: float                # 检测框高度（像素）
    confidence: float                 # 置信度（0 ~ 1）
    
    # 通过立体视觉计算得出
    distance: float = 0.0             # 距离（米）
    lateral_pos: float = 0.0          # 横向位置（-1 左 ~ +1 右，相对图像中心）
    
    def __post_init__(self):
        """初始化后自动计算距离和横向位置"""
        self._compute_spatial_info()
    
    def _compute_spatial_info(self):
        """
        根据像素坐标和检测框大小推断 3D 位置
        
        简化模型：
        - 使用 bbox_height 推断距离（物体越大，越近）
        - 使用 pixel_x 推断横向位置（左/右偏移）
        """
        # 参数（需根据实际相机标定调整）
        FOCAL_LENGTH = 500            # 相机焦距（像素）
        OBJECT_HEIGHT_M = 1.7         # 假设目标（人）身高 1.7m
        IMAGE_WIDTH = 640             # 图像宽度
        IMAGE_CENTER_X = IMAGE_WIDTH / 2
        
        # 距离计算：distance = (object_height * focal_length) / bbox_height
        if self.bbox_height > 0:
            self.distance = (OBJECT_HEIGHT_M * FOCAL_LENGTH) / self.bbox_height
        else:
            self.distance = float('inf')
        
        # 横向位置：从 [-1, 1] 映射像素坐标
        self.lateral_pos = (self.pixel_x - IMAGE_CENTER_X) / IMAGE_CENTER_X
        self.lateral_pos = max(-1.0, min(1.0, self.lateral_pos))  # 限制范围


@dataclass
class MotorCommand:
    """电机控制指令 - 输出到树莓派"""
    left_speed: float                 # 左轮速度（-1.0 ~ 1.0）
    right_speed: float                # 右轮速度（-1.0 ~ 1.0）
    state: RobotState = RobotState.MOVING_FORWARD
    reason: str = ""                  # 决策原因（用于调试）
    
    def __str__(self):
        return (f"MotorCommand(left={self.left_speed:.2f}, right={self.right_speed:.2f}, "
                f"state={self.state.value}, reason='{self.reason}')")


class Task3Controller:
    """
    多目标定位和控制模块
    
    核心逻辑：
    1. 接收目标列表（按距离排序）
    2. 评估威胁程度（距离 + 位置）
    3. 根据优先级规则生成电机指令
    """
    
    # ==================== 参数定义（可调） ====================
    
    # 距离阈值（单位：米）
    DANGER_DISTANCE = 1.5             # 危险距离（立即停止/转向）
    WARNING_DISTANCE = 2.5            # 警告距离（开始减速）
    SAFE_DISTANCE = 4.0               # 安全距离（正常行驶）
    
    # 速度控制
    NORMAL_SPEED = 0.8                # 正常前进速度
    SLOW_SPEED = 0.4                  # 减速速度
    STOP_SPEED = 0.0                  # 停止
    
    # 转向灵敏度
    LATERAL_THRESHOLD = 0.2           # 横向偏离阈值（判断左/右转）
    TURN_SPEED = 0.6                  # 转向时的速度
    
    # 超时（秒）- 如果等待太久则继续前进
    WAIT_TIMEOUT = 5.0
    
    # ==================== 初始化 ====================
    
    def __init__(self):
        self.last_command = None
        self.wait_start_time = None
        self.tracked_targets = {}
    
    # ==================== 主处理函数 ====================
    
    def process(self, targets: List[Target]) -> MotorCommand:
        """
        处理目标列表，返回电机指令
        
        Args:
            targets: 目标列表（推荐按距离升序排序）
        
        Returns:
            MotorCommand: 电机控制指令
        """
        
        if not targets:
            # 没有目标，正常前进
            return self._make_command(
                self.NORMAL_SPEED, self.NORMAL_SPEED,
                RobotState.MOVING_FORWARD,
                "No targets detected"
            )
        
        # 按距离排序，最近的目标优先处理
        closest_target = min(targets, key=lambda t: t.distance)
        
        # ==================== 决策逻辑 ====================
        
        # 1. 危险距离 - 立即停止或转向
        if closest_target.distance < self.DANGER_DISTANCE:
            return self._handle_danger(closest_target)
        
        # 2. 警告距离 - 减速并评估转向
        elif closest_target.distance < self.WARNING_DISTANCE:
            return self._handle_warning(closest_target)
        
        # 3. 安全距离 - 正常前进或轻微调整
        else:
            return self._handle_normal(closest_target)
    
    # ==================== 分场景处理 ====================
    
    def _handle_danger(self, target: Target) -> MotorCommand:
        """危险距离（< 1.5m）：停止或转向"""
        
        # 如果目标在中心，停止
        if abs(target.lateral_pos) < self.LATERAL_THRESHOLD:
            return self._make_command(
                self.STOP_SPEED, self.STOP_SPEED,
                RobotState.STOPPING,
                f"DANGER: target {target.target_id} at {target.distance:.2f}m (blocking)"
            )
        
        # 目标偏向左侧，向右转
        elif target.lateral_pos < 0:
            left, right = self._differential_turn(right_bias=True)
            return self._make_command(
                left, right,
                RobotState.TURNING_RIGHT,
                f"DANGER: target {target.target_id} at {target.distance:.2f}m (left, turning right)"
            )
        
        # 目标偏向右侧，向左转
        else:
            left, right = self._differential_turn(right_bias=False)
            return self._make_command(
                left, right,
                RobotState.TURNING_LEFT,
                f"DANGER: target {target.target_id} at {target.distance:.2f}m (right, turning left)"
            )
    
    def _handle_warning(self, target: Target) -> MotorCommand:
        """警告距离（1.5m ~ 2.5m）：减速并评估转向"""
        
        # 如果目标在中心偏离不多，减速前进
        if abs(target.lateral_pos) < self.LATERAL_THRESHOLD:
            return self._make_command(
                self.SLOW_SPEED, self.SLOW_SPEED,
                RobotState.SLOWING_DOWN,
                f"WARNING: target {target.target_id} at {target.distance:.2f}m (blocking, slowing down)"
            )
        
        # 目标偏向，减速并朝相反方向微调
        elif target.lateral_pos < 0:  # 目标在左边
            left = self.SLOW_SPEED * 0.6
            right = self.SLOW_SPEED
            return self._make_command(
                left, right,
                RobotState.SLOWING_DOWN,
                f"WARNING: target {target.target_id} at {target.distance:.2f}m (left, turning right slightly)"
            )
        else:  # 目标在右边
            left = self.SLOW_SPEED
            right = self.SLOW_SPEED * 0.6
            return self._make_command(
                left, right,
                RobotState.SLOWING_DOWN,
                f"WARNING: target {target.target_id} at {target.distance:.2f}m (right, turning left slightly)"
            )
    
    def _handle_normal(self, target: Target) -> MotorCommand:
        """安全距离（> 2.5m）：正常前进，可选择微调转向"""
        
        # 目标偏离较大，轻微转向补正
        if abs(target.lateral_pos) > self.LATERAL_THRESHOLD:
            if target.lateral_pos < 0:  # 目标在左边，微调向右
                left = self.NORMAL_SPEED * 0.9
                right = self.NORMAL_SPEED
            else:  # 目标在右边，微调向左
                left = self.NORMAL_SPEED
                right = self.NORMAL_SPEED * 0.9
            
            return self._make_command(
                left, right,
                RobotState.MOVING_FORWARD,
                f"NORMAL: target {target.target_id} at {target.distance:.2f}m (safe, adjusting direction)"
            )
        
        # 目标在中心，正常前进
        return self._make_command(
            self.NORMAL_SPEED, self.NORMAL_SPEED,
            RobotState.MOVING_FORWARD,
            f"NORMAL: target {target.target_id} at {target.distance:.2f}m (safe, moving forward)"
        )
    
    # ==================== 辅助函数 ====================
    
    def _differential_turn(self, right_bias: bool = True) -> tuple:
        """
        差分驱动转向
        
        Args:
            right_bias: True 表示右转（降低右轮速度），False 表示左转
        
        Returns:
            (left_speed, right_speed)
        """
        if right_bias:
            # 右转：左轮快，右轮慢
            return (self.TURN_SPEED, self.TURN_SPEED * 0.3)
        else:
            # 左转：右轮快，左轮慢
            return (self.TURN_SPEED * 0.3, self.TURN_SPEED)
    
    def _make_command(self, left: float, right: float, 
                      state: RobotState, reason: str) -> MotorCommand:
        """创建电机指令对象"""
        # 限制速度范围
        left = max(-1.0, min(1.0, left))
        right = max(-1.0, min(1.0, right))
        
        return MotorCommand(
            left_speed=left,
            right_speed=right,
            state=state,
            reason=reason
        )


if __name__ == "__main__":
    # 简单测试
    controller = Task3Controller()
    
    # 测试场景：单个目标靠近
    target = Target(
        target_id=1,
        pixel_x=320,      # 图像中心
        pixel_y=240,
        bbox_height=100,  # 根据 bbox_height 计算距离
        bbox_width=80,
        confidence=0.95
    )
    
    cmd = controller.process([target])
    print(cmd)
