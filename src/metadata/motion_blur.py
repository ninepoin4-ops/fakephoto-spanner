"""
动态模糊逻辑生成器
根据运动类型生成合适的快门速度参数
"""

import random
import math
from typing import Dict, List, Tuple, Optional, Literal
from enum import Enum

# 运动类型定义
class MotionType(Enum):
    STATIC = "static"           # 静止
    SLOW_MOVEMENT = "slow"     # 慢速运动
    MODERATE_MOVEMENT = "moderate"  # 中速运动
    FAST_MOVEMENT = "fast"     # 快速运动
    VERY_FAST = "very_fast"    # 极快运动
    PANNING = "panning"        # 追随拍摄

# 运动类型描述
MOTION_DESCRIPTIONS = {
    MotionType.STATIC: "静止或基本不动的物体",
    MotionType.SLOW_MOVEMENT: "慢速运动（行走的人、流水）",
    MotionType.MODERATE_MOVEMENT: "中速运动（跑步、自行车）",
    MotionType.FAST_MOVEMENT: "快速运动（汽车、运动员）",
    MotionType.VERY_FAST: "极快运动（赛车、鸟类飞行）",
    MotionType.PANNING: "追随拍摄（运动物体保持清晰，背景模糊）"
}

# 快门速度预设（秒）
SHUTTER_SPEED_PRESETS = {
    MotionType.STATIC: [
        (1, 30), (1, 15), (1, 8), (1, 4),  # 慢速快门，适合三脚架
        (1, 60), (1, 125), (1, 250)        # 手持安全快门
    ],
    MotionType.SLOW_MOVEMENT: [
        (1, 125), (1, 250), (1, 500),      # 能冻结慢速运动
        (1, 60), (1, 30)                   # 轻微运动模糊
    ],
    MotionType.MODERATE_MOVEMENT: [
        (1, 500), (1, 1000), (1, 2000),    # 冻结中等速度运动
        (1, 250)                           # 轻微模糊表现动感
    ],
    MotionType.FAST_MOVEMENT: [
        (1, 1000), (1, 2000), (1, 4000),   # 冻结快速运动
        (1, 500)                           # 适度模糊
    ],
    MotionType.VERY_FAST: [
        (1, 4000), (1, 8000),              # 冻结极快运动
        (1, 2000)                          # 高速模糊
    ],
    MotionType.PANNING: [
        (1, 30), (1, 60), (1, 125),        # 慢速快门用于追随
        (1, 250)                           # 较快追随
    ]
}

# 焦距与安全快门关系（全画幅，1/焦距规则）
SAFE_SHUTTER_RULE = "1/焦距"  # 对于全画幅相机

# 运动速度参考（米/秒）
MOTION_SPEEDS = {
    MotionType.STATIC: (0.0, 0.5),
    MotionType.SLOW_MOVEMENT: (0.5, 2.0),
    MotionType.MODERATE_MOVEMENT: (2.0, 6.0),
    MotionType.FAST_MOVEMENT: (6.0, 15.0),
    MotionType.VERY_FAST: (15.0, 50.0),
    MotionType.PANNING: (2.0, 20.0)  # 取决于跟踪速度
}


class MotionBlurCalculator:
    """动态模糊计算器"""

    @staticmethod
    def calculate_blur_amount(
        shutter_speed: float,      # 快门速度（秒）
        subject_speed: float,      # 主体速度（米/秒）
        subject_distance: float,   # 主体距离（米）
        focal_length: float,       # 焦距（mm）
        sensor_width: float = 36.0  # 传感器宽度（mm），全画幅
    ) -> Dict[str, float]:
        """
        计算动态模糊量

        参数:
            shutter_speed: 快门速度（秒）
            subject_speed: 主体速度（米/秒）
            subject_distance: 主体距离（米）
            focal_length: 焦距（mm）
            sensor_width: 传感器宽度（mm）

        返回:
            包含模糊量的字典
        """
        # 计算主体在传感器上的移动距离
        # 角度速度 = 速度 / 距离 (弧度/秒)
        angular_speed = subject_speed / subject_distance if subject_distance > 0 else 0

        # 传感器上的移动距离 = 焦距 * 角度速度 * 快门时间
        movement_on_sensor = focal_length * angular_speed * shutter_speed  # mm

        # 转换为像素（假设典型像素大小）
        # 对于2400万像素全画幅传感器：6000x4000像素，36mm宽
        pixels_per_mm = 6000 / 36.0  # 约166.7像素/mm
        movement_in_pixels = movement_on_sensor * pixels_per_mm

        # 计算模糊百分比（相对于图像宽度）
        blur_percentage = (movement_on_sensor / sensor_width) * 100

        # 模糊程度分类
        if movement_in_pixels < 1:
            blur_level = "无模糊"
        elif movement_in_pixels < 3:
            blur_level = "轻微模糊"
        elif movement_in_pixels < 10:
            blur_level = "适度模糊"
        elif movement_in_pixels < 30:
            blur_level = "明显模糊"
        else:
            blur_level = "严重模糊"

        return {
            'shutter_speed_sec': shutter_speed,
            'shutter_speed_fraction': f"1/{int(1/shutter_speed)}" if shutter_speed < 1 else f"{shutter_speed:.1f}",
            'subject_speed_mps': subject_speed,
            'movement_on_sensor_mm': movement_on_sensor,
            'movement_in_pixels': movement_in_pixels,
            'blur_percentage': blur_percentage,
            'blur_level': blur_level,
            'angular_speed_rad_per_sec': angular_speed
        }

    @staticmethod
    def calculate_shutter_for_desired_blur(
        subject_speed: float,
        subject_distance: float,
        focal_length: float,
        max_pixel_movement: float = 5.0,  # 允许的最大像素移动
        sensor_width: float = 36.0
    ) -> float:
        """
        根据期望的模糊程度计算所需快门速度

        参数:
            max_pixel_movement: 允许的最大像素移动量
        """
        if subject_distance <= 0 or subject_speed <= 0:
            return 1/250  # 默认值

        # 计算所需快门速度
        pixels_per_mm = 6000 / 36.0
        max_movement_mm = max_pixel_movement / pixels_per_mm

        angular_speed = subject_speed / subject_distance
        required_shutter = max_movement_mm / (focal_length * angular_speed)

        # 限制到合理的快门速度范围
        required_shutter = max(1/8000, min(required_shutter, 30.0))

        return required_shutter

    @staticmethod
    def get_safe_shutter_speed(focal_length: float, crop_factor: float = 1.0) -> float:
        """
        计算安全快门速度（避免相机抖动）

        规则: 1/(焦距 * 裁切系数)
        对于全画幅: 1/焦距
        对于APS-C (裁切系数1.5): 1/(焦距*1.5)
        """
        safe_shutter = 1 / (focal_length * crop_factor)
        # 限制范围
        safe_shutter = max(1/8000, min(safe_shutter, 1.0))
        return safe_shutter


class MotionBlurGenerator:
    """动态模糊逻辑生成器"""

    def __init__(self):
        self.calculator = MotionBlurCalculator()
        self._random_seed: Optional[int] = None

    def set_seed(self, seed: int):
        """设置随机种子使结果可复现"""
        self._random_seed = seed
        random.seed(seed)

    def detect_motion_type(
        self,
        scene_description: str,
        subject_speed: Optional[float] = None
    ) -> MotionType:
        """根据场景描述或速度检测运动类型"""
        if subject_speed is not None:
            # 根据速度判断
            if subject_speed < 0.5:
                return MotionType.STATIC
            elif subject_speed < 2.0:
                return MotionType.SLOW_MOVEMENT
            elif subject_speed < 6.0:
                return MotionType.MODERATE_MOVEMENT
            elif subject_speed < 15.0:
                return MotionType.FAST_MOVEMENT
            else:
                return MotionType.VERY_FAST

        # 根据场景描述判断
        scene_lower = scene_description.lower()

        if any(word in scene_lower for word in ['静止', '静态', '风景', '建筑', 'still', 'static']):
            return MotionType.STATIC
        elif any(word in scene_lower for word in ['慢速', '行走', '流水', 'slow', 'walking']):
            return MotionType.SLOW_MOVEMENT
        elif any(word in scene_lower for word in ['中速', '跑步', '自行车', 'moderate', 'running', 'bicycle']):
            return MotionType.MODERATE_MOVEMENT
        elif any(word in scene_lower for word in ['快速', '汽车', '运动', 'fast', 'car', 'sports']):
            return MotionType.FAST_MOVEMENT
        elif any(word in scene_lower for word in ['极快', '赛车', '鸟类', '飞行', 'very fast', 'racing', 'bird']):
            return MotionType.VERY_FAST
        elif any(word in scene_lower for word in ['追随', '摇拍', 'panning']):
            return MotionType.PANNING
        else:
            # 随机选择（排除静止和极快）
            choices = [t for t in MotionType if t not in [MotionType.STATIC, MotionType.VERY_FAST]]
            return random.choice(choices)

    def generate_shutter_speed(
        self,
        motion_type: MotionType,
        focal_length: Optional[float] = None,
        desired_effect: str = "freeze",  # "freeze"冻结运动, "blur"运动模糊, "creative"创意模糊
        subject_speed: Optional[float] = None,
        subject_distance: Optional[float] = None
    ) -> Tuple[float, str]:
        """
        生成合适的快门速度

        参数:
            motion_type: 运动类型
            focal_length: 焦距（mm），用于安全快门计算
            desired_effect: 期望效果
            subject_speed: 主体速度（米/秒）
            subject_distance: 主体距离（米）

        返回:
            (快门速度（秒）, 描述)
        """
        # 获取该运动类型的预设快门速度
        presets = SHUTTER_SPEED_PRESETS[motion_type]

        # 根据期望效果选择快门速度范围
        if desired_effect == "freeze":
            # 选择较快的快门速度（冻结运动）
            selected_presets = [p for p in presets if p[0]/p[1] <= 1/250]
            if not selected_presets:
                selected_presets = presets[-3:]  # 取最快的三个
        elif desired_effect == "blur":
            # 选择较慢的快门速度（表现运动模糊）
            selected_presets = [p for p in presets if p[0]/p[1] >= 1/125]
            if not selected_presets:
                selected_presets = presets[:3]  # 取最慢的三个
        else:  # "creative"
            # 随机选择，用于创意效果
            selected_presets = presets

        # 随机选择一个快门速度
        numerator, denominator = random.choice(selected_presets)
        shutter_speed = numerator / denominator

        # 考虑安全快门规则（如果提供了焦距）
        if focal_length is not None and motion_type != MotionType.PANNING:
            safe_shutter = self.calculator.get_safe_shutter_speed(focal_length)
            if shutter_speed < safe_shutter:
                # 如果选择的快门比安全快门慢，有50%几率调整为安全快门
                if random.random() < 0.5:
                    shutter_speed = safe_shutter

        # 如果有主体速度和距离信息，可以进一步优化
        if subject_speed is not None and subject_distance is not None:
            # 计算当前快门下的模糊程度
            blur_info = self.calculator.calculate_blur_amount(
                shutter_speed, subject_speed, subject_distance,
                focal_length or 50.0
            )

            # 根据期望效果调整
            if desired_effect == "freeze" and blur_info['movement_in_pixels'] > 3:
                # 模糊太大，需要更快的快门
                required_shutter = self.calculator.calculate_shutter_for_desired_blur(
                    subject_speed, subject_distance, focal_length or 50.0, max_pixel_movement=2.0
                )
                shutter_speed = min(shutter_speed, required_shutter)
            elif desired_effect == "blur" and blur_info['movement_in_pixels'] < 10:
                # 模糊不够，需要更慢的快门
                # 简单地将快门速度加倍，最多到1/15秒
                shutter_speed = min(shutter_speed * 2, 1/15)

        # 生成描述
        if shutter_speed >= 1:
            description = f"{shutter_speed:.1f}秒"
        else:
            description = f"1/{int(1/shutter_speed)}秒"

        return shutter_speed, description

    def generate_motion_parameters(
        self,
        scene_description: str,
        focal_length: Optional[float] = None,
        subject_distance: Optional[float] = None,
        desired_effect: str = "freeze"
    ) -> Dict[str, any]:
        """
        生成完整的运动模糊参数

        参数:
            scene_description: 场景描述
            focal_length: 焦距（mm）
            subject_distance: 主体距离（米）
            desired_effect: 期望效果

        返回:
            包含运动参数的字典
        """
        # 检测运动类型
        motion_type = self.detect_motion_type(scene_description)

        # 生成主体速度（基于运动类型）
        speed_range = MOTION_SPEEDS[motion_type]
        subject_speed = random.uniform(speed_range[0], speed_range[1])

        # 如果未提供距离，生成合理的距离
        if subject_distance is None:
            # 根据运动类型生成典型距离
            typical_distances = {
                MotionType.STATIC: random.uniform(2, 10),
                MotionType.SLOW_MOVEMENT: random.uniform(3, 8),
                MotionType.MODERATE_MOVEMENT: random.uniform(5, 15),
                MotionType.FAST_MOVEMENT: random.uniform(10, 30),
                MotionType.VERY_FAST: random.uniform(20, 50),
                MotionType.PANNING: random.uniform(5, 20)
            }
            subject_distance = typical_distances[motion_type]

        # 生成快门速度
        shutter_speed, shutter_description = self.generate_shutter_speed(
            motion_type, focal_length, desired_effect, subject_speed, subject_distance
        )

        # 计算模糊信息
        blur_info = self.calculator.calculate_blur_amount(
            shutter_speed, subject_speed, subject_distance,
            focal_length or 50.0
        )

        # 生成建议
        recommendations = self._generate_recommendations(
            motion_type, blur_info, desired_effect, focal_length
        )

        # 构建结果
        result = {
            'motion_type': motion_type.value,
            'motion_description': MOTION_DESCRIPTIONS[motion_type],
            'subject_speed_mps': subject_speed,
            'subject_distance_m': subject_distance,
            'shutter_speed_sec': shutter_speed,
            'shutter_speed_display': shutter_description,
            'desired_effect': desired_effect,
            'blur_analysis': blur_info,
            'recommendations': recommendations,
            'technical_notes': self._generate_technical_notes(motion_type, shutter_speed, focal_length)
        }

        return result

    def _generate_recommendations(
        self,
        motion_type: MotionType,
        blur_info: Dict[str, float],
        desired_effect: str,
        focal_length: Optional[float]
    ) -> List[str]:
        """生成拍摄建议"""
        recommendations = []

        movement_pixels = blur_info['movement_in_pixels']
        shutter_speed = blur_info['shutter_speed_sec']

        # 基于模糊程度的建议
        if desired_effect == "freeze":
            if movement_pixels < 2:
                recommendations.append("快门速度足够快，能完全冻结运动")
            elif movement_pixels < 5:
                recommendations.append("运动基本被冻结，有轻微模糊")
            else:
                recommendations.append("运动模糊明显，考虑使用更快的快门速度")
        elif desired_effect == "blur":
            if movement_pixels < 5:
                recommendations.append("运动模糊不足，考虑使用更慢的快门速度")
            elif movement_pixels < 15:
                recommendations.append("适度的运动模糊，很好地表现了动感")
            else:
                recommendations.append("强烈的运动模糊，创意效果突出")

        # 基于运动类型的建议
        if motion_type == MotionType.PANNING:
            recommendations.append("使用追随拍摄技巧，相机随主体移动")
            recommendations.append("保持平滑的相机移动，按下快门时不要停止")
        elif motion_type in [MotionType.VERY_FAST, MotionType.FAST_MOVEMENT]:
            recommendations.append("考虑使用连拍模式捕捉最佳瞬间")
            recommendations.append("预对焦在主体将经过的位置")
        elif shutter_speed < 1/60 and focal_length and focal_length > 50:
            recommendations.append("快门速度较慢，建议使用三脚架或图像稳定功能")

        # 通用建议
        if shutter_speed < 1/30:
            recommendations.append("慢速快门，确保相机稳定或使用三脚架")
        if movement_pixels > 20:
            recommendations.append("强烈运动模糊，主体可能难以辨认")

        return recommendations

    def _generate_technical_notes(
        self,
        motion_type: MotionType,
        shutter_speed: float,
        focal_length: Optional[float]
    ) -> List[str]:
        """生成技术说明"""
        notes = []

        # 安全快门说明
        if focal_length:
            safe_shutter = self.calculator.get_safe_shutter_speed(focal_length)
            if shutter_speed < safe_shutter:
                notes.append(f"注意：快门速度 {1/shutter_speed:.0f} 慢于安全快门 1/{1/safe_shutter:.0f}，可能需要图像稳定或三脚架")
            else:
                notes.append(f"快门速度 {1/shutter_speed:.0f} 快于安全快门 1/{1/safe_shutter:.0f}，适合手持拍摄")

        # 运动类型说明
        if motion_type == MotionType.PANNING:
            notes.append("追随拍摄时，尝试快门速度在 1/30秒 到 1/125秒 之间")
        elif motion_type == MotionType.VERY_FAST:
            notes.append("对于极快运动，可能需要 1/4000秒 或更快的快门速度")

        # 曝光考虑
        if shutter_speed > 1/1000:
            notes.append("高速快门可能需要较大光圈或较高ISO以保证曝光")
        elif shutter_speed < 1/30:
            notes.append("慢速快门可能需要较小光圈或低ISO避免过曝")

        return notes

    def generate_multiple_options(
        self,
        scene_description: str,
        count: int = 3
    ) -> List[Dict[str, any]]:
        """为同一场景生成多个不同的快门速度选项"""
        options = []
        effects = ["freeze", "freeze", "blur", "creative"]  # 权重不同

        for i in range(count):
            effect = random.choice(effects)
            params = self.generate_motion_parameters(
                scene_description=scene_description,
                desired_effect=effect
            )
            params['option_id'] = i + 1
            options.append(params)

        return options


def test_motion_blur_generator():
    """测试动态模糊生成器"""
    generator = MotionBlurGenerator()
    calculator = MotionBlurCalculator()

    print("=== 动态模糊逻辑生成器测试 ===\n")

    # 测试运动类型检测
    test_scenes = [
        ("风景照片", None),
        ("跑步的人", None),
        ("赛车比赛", None),
        ("流水慢门", None),
        ("追随拍摄汽车", None)
    ]

    print("场景描述 -> 运动类型:")
    for scene, speed in test_scenes:
        motion_type = generator.detect_motion_type(scene, speed)
        print(f"  '{scene}' -> {motion_type.value} ({MOTION_DESCRIPTIONS[motion_type]})")

    print("\n=== 不同运动类型的快门速度 ===")

    test_motions = [
        MotionType.STATIC,
        MotionType.SLOW_MOVEMENT,
        MotionType.MODERATE_MOVEMENT,
        MotionType.FAST_MOVEMENT
    ]

    for motion in test_motions:
        print(f"\n--- {motion.value.upper()} ---")
        print(f"描述: {MOTION_DESCRIPTIONS[motion]}")

        # 生成不同效果的快门速度
        for effect in ["freeze", "blur", "creative"]:
            shutter, desc = generator.generate_shutter_speed(motion, 50, effect)
            print(f"  {effect}: {desc} ({shutter:.6f}秒)")

    print("\n=== 完整运动参数生成 ===")

    test_cases = [
        ("人像摄影", 85, 2.0),
        ("街头自行车", 35, 5.0),
        ("体育赛事", 200, 20.0),
        ("夜景车流", 24, 10.0)
    ]

    for scene, focal, distance in test_cases:
        print(f"\n场景: {scene} (焦距 {focal}mm, 距离 {distance}米)")

        # 冻结效果
        params_freeze = generator.generate_motion_parameters(
            scene, focal, distance, "freeze"
        )
        print(f"  冻结效果: {params_freeze['shutter_speed_display']}")
        print(f"  模糊程度: {params_freeze['blur_analysis']['blur_level']}")
        print(f"  建议: {params_freeze['recommendations'][0] if params_freeze['recommendations'] else '无'}")

        # 模糊效果
        params_blur = generator.generate_motion_parameters(
            scene, focal, distance, "blur"
        )
        print(f"  模糊效果: {params_blur['shutter_speed_display']}")
        print(f"  模糊程度: {params_blur['blur_analysis']['blur_level']}")

    print("\n=== 模糊计算测试 ===")
    # 测试模糊计算
    test_calculations = [
        (1/500, 10.0, 20.0, 200),  # 快速运动远距离
        (1/60, 1.5, 5.0, 50),      # 慢速运动近距离
        (1/2000, 20.0, 10.0, 100), # 极快运动中等距离
    ]

    for shutter, speed, distance, focal in test_calculations:
        blur = calculator.calculate_blur_amount(shutter, speed, distance, focal)
        print(f"\n快门 1/{int(1/shutter)}秒, 速度 {speed}米/秒, 距离 {distance}米, 焦距 {focal}mm:")
        print(f"  传感器移动: {blur['movement_on_sensor_mm']:.3f}mm")
        print(f"  像素移动: {blur['movement_in_pixels']:.1f}像素")
        print(f"  模糊程度: {blur['blur_level']}")

    print("\n=== 多个选项生成 ===")
    options = generator.generate_multiple_options("运动摄影", 3)
    print(f"为'运动摄影'生成 {len(options)} 个选项:")
    for opt in options:
        print(f"  选项 {opt['option_id']}: {opt['shutter_speed_display']} ({opt['desired_effect']}), "
              f"模糊: {opt['blur_analysis']['blur_level']}")

    print("\n动态模糊逻辑生成器测试完成！")


if __name__ == "__main__":
    test_motion_blur_generator()