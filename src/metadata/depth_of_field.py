"""
景深逻辑生成器
生成与场景类型匹配的景深参数
"""

import random
import math
from typing import Dict, List, Tuple, Optional, Literal

# 场景类型定义
SceneType = Literal['portrait', 'landscape', 'macro', 'street', 'sports', 'wildlife', 'architecture', 'night']

# 景深预设配置
DOF_PRESETS = {
    'portrait': {
        'description': '人像摄影 - 浅景深突出主体',
        'typical_apertures': [1.2, 1.4, 1.8, 2.0, 2.8],
        'typical_subject_distance': 2.0,  # 米
        'depth_of_field': 'shallow',
        'blur_intensity': 'high',
        'applications': ['人像', '特写', '半身像']
    },
    'landscape': {
        'description': '风景摄影 - 大景深保持全景清晰',
        'typical_apertures': [8.0, 11.0, 16.0, 22.0],
        'typical_subject_distance': 10.0,  # 米
        'depth_of_field': 'deep',
        'blur_intensity': 'none',
        'applications': ['风景', '建筑', '城市景观']
    },
    'macro': {
        'description': '微距摄影 - 极浅景深',
        'typical_apertures': [2.8, 4.0, 5.6, 8.0],
        'typical_subject_distance': 0.3,  # 米
        'depth_of_field': 'very_shallow',
        'blur_intensity': 'very_high',
        'applications': ['微距', '细节', '昆虫', '花朵']
    },
    'street': {
        'description': '街头摄影 - 中等景深',
        'typical_apertures': [5.6, 8.0, 11.0],
        'typical_subject_distance': 5.0,  # 米
        'depth_of_field': 'medium',
        'blur_intensity': 'low',
        'applications': ['街头', '纪实', '日常生活']
    },
    'sports': {
        'description': '运动摄影 - 根据动作速度调整',
        'typical_apertures': [2.8, 4.0, 5.6],
        'typical_subject_distance': 15.0,  # 米
        'depth_of_field': 'medium_shallow',
        'blur_intensity': 'medium',
        'applications': ['运动', '动作', '赛事']
    },
    'wildlife': {
        'description': '野生动物摄影 - 长焦浅景深',
        'typical_apertures': [4.0, 5.6, 8.0],
        'typical_subject_distance': 20.0,  # 米
        'depth_of_field': 'shallow',
        'blur_intensity': 'high',
        'applications': ['野生动物', '鸟类', '动物']
    },
    'architecture': {
        'description': '建筑摄影 - 全景深',
        'typical_apertures': [11.0, 16.0, 22.0],
        'typical_subject_distance': 8.0,  # 米
        'depth_of_field': 'very_deep',
        'blur_intensity': 'none',
        'applications': ['建筑', '室内', '结构']
    },
    'night': {
        'description': '夜景摄影 - 大光圈低光',
        'typical_apertures': [1.4, 1.8, 2.0, 2.8],
        'typical_subject_distance': 5.0,  # 米
        'depth_of_field': 'shallow',
        'blur_intensity': 'medium',
        'applications': ['夜景', '低光', '城市夜景']
    }
}


class DepthOfFieldCalculator:
    """景深计算器"""

    @staticmethod
    def calculate_dof(
        focal_length: float,      # 焦距（mm）
        aperture: float,          # 光圈值（f-number）
        subject_distance: float,  # 对焦距离（米）
        circle_of_confusion: float = 0.030  # 弥散圆直径（mm），全画幅典型值
    ) -> Dict[str, float]:
        """
        计算景深参数

        公式:
        前景深 = (H * D) / (H + D - f)
        后景深 = (H * D) / (H - D + f)
        超焦距 = f^2 / (N * c) + f

        其中:
        f = 焦距（mm）
        N = 光圈值
        D = 对焦距离（mm）
        c = 弥散圆直径（mm）
        H = 超焦距（mm）
        """
        # 转换为毫米
        f = focal_length
        N = aperture
        D = subject_distance * 1000  # 米转毫米
        c = circle_of_confusion

        # 计算超焦距
        H = (f ** 2) / (N * c) + f

        # 计算前景深和后景深
        if D <= H:
            near_limit = (H * D) / (H + D - f)
            far_limit = (H * D) / (H - D + f) if D < H else float('inf')
        else:
            near_limit = (H * D) / (H + D - f)
            far_limit = (H * D) / (H - D + f)

        # 计算总景深
        total_dof = far_limit - near_limit

        # 转换为米
        near_limit_m = near_limit / 1000
        far_limit_m = far_limit / 1000 if far_limit != float('inf') else float('inf')
        total_dof_m = total_dof / 1000

        return {
            'hyperfocal_distance': H / 1000,  # 米
            'near_limit': near_limit_m,       # 米
            'far_limit': far_limit_m,         # 米
            'total_dof': total_dof_m,         # 米
            'in_focus_range': (near_limit_m, far_limit_m),
            'circle_of_confusion': c
        }

    @staticmethod
    def calculate_aperture_for_desired_dof(
        focal_length: float,
        subject_distance: float,
        desired_dof: float,  # 期望的景深（米）
        circle_of_confusion: float = 0.030
    ) -> float:
        """
        根据期望景深计算所需光圈值

        简化计算：使用近似公式
        """
        f = focal_length
        D = subject_distance * 1000  # 米转毫米
        desired_dof_mm = desired_dof * 1000

        # 近似公式：景深 ≈ 2 * N * c * (D/f)^2
        # 其中 N 是光圈值
        # 重排得到：N ≈ (景深 * f^2) / (2 * c * D^2)

        if D == 0:
            return 8.0  # 默认值

        N_approx = (desired_dof_mm * f ** 2) / (2 * circle_of_confusion * D ** 2)

        # 限制到合理的光圈值范围
        N_approx = max(1.4, min(N_approx, 22.0))

        # 取最接近的标准光圈值
        standard_apertures = [1.4, 2.0, 2.8, 4.0, 5.6, 8.0, 11.0, 16.0, 22.0]
        closest = min(standard_apertures, key=lambda x: abs(x - N_approx))

        return closest


class DepthOfFieldGenerator:
    """景深逻辑生成器"""

    def __init__(self):
        self.calculator = DepthOfFieldCalculator()
        self.presets = DOF_PRESETS
        self._random_seed: Optional[int] = None

    def set_seed(self, seed: int):
        """设置随机种子使结果可复现"""
        self._random_seed = seed
        random.seed(seed)

    def get_scene_type(self, scene_description: str) -> SceneType:
        """根据描述推断场景类型"""
        scene_lower = scene_description.lower()

        if any(word in scene_lower for word in ['portrait', '人像', 'face', '特写']):
            return 'portrait'
        elif any(word in scene_lower for word in ['landscape', '风景', '山水', '自然']):
            return 'landscape'
        elif any(word in scene_lower for word in ['macro', '微距', 'close-up', '细节']):
            return 'macro'
        elif any(word in scene_lower for word in ['street', '街头', '纪实', '城市']):
            return 'street'
        elif any(word in scene_lower for word in ['sports', '运动', '体育', '动作']):
            return 'sports'
        elif any(word in scene_lower for word in ['wildlife', '野生动物', '动物', '鸟类']):
            return 'wildlife'
        elif any(word in scene_lower for word in ['architecture', '建筑', '室内', '房屋']):
            return 'architecture'
        elif any(word in scene_lower for word in ['night', '夜景', '夜晚', '低光']):
            return 'night'
        else:
            # 随机选择
            return random.choice(list(self.presets.keys()))

    def generate_dof_parameters(
        self,
        scene_type: Optional[SceneType] = None,
        focal_length: Optional[float] = None,
        subject_distance: Optional[float] = None,
        auto_detect: bool = True
    ) -> Dict[str, any]:
        """
        生成景深参数

        参数:
            scene_type: 场景类型
            focal_length: 焦距（mm），如果为None则随机生成
            subject_distance: 对焦距离（米），如果为None则使用预设
            auto_detect: 是否自动检测和调整参数

        返回:
            包含景深参数的字典
        """
        # 如果没有指定场景类型，随机选择一个
        if scene_type is None or scene_type not in self.presets:
            scene_type = random.choice(list(self.presets.keys()))

        preset = self.presets[scene_type]

        # 生成焦距（如果没有提供）
        if focal_length is None:
            # 根据场景类型选择典型的焦距范围
            focal_ranges = {
                'portrait': [50, 85, 135],
                'landscape': [24, 35, 50],
                'macro': [60, 90, 100],
                'street': [35, 50],
                'sports': [70, 135, 200],
                'wildlife': [200, 300, 400],
                'architecture': [24, 35],
                'night': [24, 35, 50]
            }
            focal_length = random.choice(focal_ranges.get(scene_type, [50]))

        # 生成对焦距离（如果没有提供）
        if subject_distance is None:
            base_distance = preset['typical_subject_distance']
            # 添加一些随机变化
            subject_distance = random.uniform(base_distance * 0.7, base_distance * 1.3)

        # 生成光圈值
        typical_apertures = preset['typical_apertures']
        aperture = random.choice(typical_apertures)

        # 如果需要自动检测，调整参数以确保合理性
        if auto_detect:
            aperture = self._auto_adjust_aperture(
                scene_type, focal_length, subject_distance, aperture
            )

        # 计算景深
        dof_calculation = self.calculator.calculate_dof(
            focal_length, aperture, subject_distance
        )

        # 构建结果
        result = {
            'scene_type': scene_type,
            'scene_description': preset['description'],
            'focal_length_mm': focal_length,
            'aperture_fnumber': aperture,
            'subject_distance_m': subject_distance,
            'depth_of_field_quality': preset['depth_of_field'],
            'background_blur_intensity': preset['blur_intensity'],
            'applications': preset['applications'],
            'dof_calculation': dof_calculation,
            'recommendations': self._generate_recommendations(scene_type, dof_calculation)
        }

        return result

    def _auto_adjust_aperture(
        self,
        scene_type: SceneType,
        focal_length: float,
        subject_distance: float,
        initial_aperture: float
    ) -> float:
        """自动调整光圈值以确保合理的景深"""
        # 计算当前设置的景深
        dof_info = self.calculator.calculate_dof(
            focal_length, initial_aperture, subject_distance
        )

        total_dof = dof_info['total_dof']

        # 根据场景类型检查景深是否合理
        expected_dof_ranges = {
            'portrait': (0.1, 2.0),      # 浅景深：0.1-2米
            'landscape': (10.0, 1000.0), # 大景深：10米到无限远
            'macro': (0.01, 0.1),        # 极浅景深：1-10厘米
            'street': (2.0, 20.0),       # 中等景深：2-20米
            'sports': (2.0, 30.0),       # 中等景深：2-30米
            'wildlife': (1.0, 20.0),     # 浅到中等景深：1-20米
            'architecture': (20.0, 1000.0), # 大景深：20米到无限远
            'night': (0.5, 10.0)         # 浅到中等景深：0.5-10米
        }

        min_dof, max_dof = expected_dof_ranges.get(scene_type, (0.1, 100.0))

        # 如果景深不在合理范围内，调整光圈
        if total_dof < min_dof:
            # 景深太小，需要缩小光圈（增大f-number）
            adjustment_factor = min_dof / max(total_dof, 0.001)
            new_aperture = initial_aperture * math.sqrt(adjustment_factor)
        elif total_dof > max_dof:
            # 景深太大，需要开大光圈（减小f-number）
            adjustment_factor = total_dof / max_dof
            new_aperture = initial_aperture / math.sqrt(adjustment_factor)
        else:
            # 景深在合理范围内，保持原光圈
            return initial_aperture

        # 限制到合理的光圈值范围
        new_aperture = max(1.4, min(new_aperture, 22.0))

        # 取最接近的标准光圈值
        standard_apertures = [1.4, 2.0, 2.8, 4.0, 5.6, 8.0, 11.0, 16.0, 22.0]
        closest = min(standard_apertures, key=lambda x: abs(x - new_aperture))

        return closest

    def _generate_recommendations(
        self,
        scene_type: SceneType,
        dof_info: Dict[str, float]
    ) -> List[str]:
        """生成拍摄建议"""
        recommendations = []

        total_dof = dof_info['total_dof']
        near_limit = dof_info['near_limit']
        far_limit = dof_info['far_limit']

        # 通用建议
        if scene_type == 'portrait':
            if total_dof < 0.5:
                recommendations.append("浅景深非常适合人像，能很好地分离主体和背景")
            elif total_dof < 2.0:
                recommendations.append("中等景深，主体清晰，背景有一定虚化")
            else:
                recommendations.append("景深较深，考虑使用更大光圈以获得更好的背景虚化")

        elif scene_type == 'landscape':
            if far_limit == float('inf'):
                recommendations.append("超焦距设置，从前景到无限远都在焦点内")
            elif total_dof > 50:
                recommendations.append("大景深，适合拍摄广阔的风景")
            else:
                recommendations.append("考虑使用更小的光圈（f/11-f/16）以获得更大景深")

        elif scene_type == 'macro':
            if total_dof < 0.02:
                recommendations.append("极浅景深，对焦需要非常精确")
                recommendations.append("建议使用三脚架和微距轨道")
            else:
                recommendations.append("考虑使用焦点堆栈技术以获得更大景深")

        elif scene_type == 'street':
            if total_dof > 10:
                recommendations.append("大景深设置，适合街头快拍")
            else:
                recommendations.append("中等景深，主体突出同时保留环境信息")

        # 技术建议
        if near_limit < 1.0:
            recommendations.append("注意前景非常近，可能需要精确对焦")
        if far_limit == float('inf'):
            recommendations.append("使用超焦距技巧，将对焦点设在超焦距位置")
        elif far_limit - near_limit < 5.0:
            recommendations.append("景深有限，注意对焦准确性")

        return recommendations

    def generate_multiple_presets(
        self,
        scene_type: SceneType,
        count: int = 3
    ) -> List[Dict[str, any]]:
        """为同一场景生成多个不同的景深预设"""
        presets = []
        for i in range(count):
            # 为每个预设稍微改变参数
            focal_length_variation = random.uniform(0.8, 1.2)
            distance_variation = random.uniform(0.7, 1.3)

            preset = self.generate_dof_parameters(
                scene_type=scene_type,
                focal_length=None,  # 让函数自己生成
                subject_distance=None,
                auto_detect=True
            )
            presets.append(preset)

        return presets


def test_dof_generator():
    """测试景深生成器"""
    generator = DepthOfFieldGenerator()
    calculator = DepthOfFieldCalculator()

    print("=== 景深逻辑生成器测试 ===\n")

    # 测试场景类型推断
    test_scenes = ['人像摄影', '风景照片', '微距特写', '街头纪实', '体育赛事']
    for scene in test_scenes:
        scene_type = generator.get_scene_type(scene)
        print(f"场景描述: '{scene}' -> 推断类型: {scene_type}")

    print("\n=== 不同场景的景深参数 ===")

    test_scene_types = ['portrait', 'landscape', 'macro', 'street', 'sports']
    for scene_type in test_scene_types:
        print(f"\n--- {scene_type.upper()} ---")
        params = generator.generate_dof_parameters(scene_type=scene_type)

        print(f"描述: {params['scene_description']}")
        print(f"焦距: {params['focal_length_mm']}mm")
        print(f"光圈: f/{params['aperture_fnumber']}")
        print(f"对焦距离: {params['subject_distance_m']:.1f}米")
        print(f"景深质量: {params['depth_of_field_quality']}")
        print(f"背景虚化强度: {params['background_blur_intensity']}")

        dof = params['dof_calculation']
        print(f"前景深: {dof['near_limit']:.2f}米")
        print(f"后景深: {dof['far_limit']:.2f}米" if dof['far_limit'] != float('inf') else "后景深: 无限远")
        print(f"总景深: {dof['total_dof']:.2f}米")

        if params['recommendations']:
            print("建议:")
            for rec in params['recommendations'][:2]:  # 只显示前2条
                print(f"  • {rec}")

    print("\n=== 景深计算测试 ===")
    # 测试景深计算
    test_cases = [
        (50, 1.8, 2.0),   # 人像
        (35, 8.0, 10.0),  # 风景
        (100, 4.0, 0.3),  # 微距
    ]

    for f, a, d in test_cases:
        dof = calculator.calculate_dof(f, a, d)
        print(f"\n焦距 {f}mm, 光圈 f/{a}, 对焦距离 {d}米:")
        print(f"  超焦距: {dof['hyperfocal_distance']:.1f}米")
        print(f"  清晰范围: {dof['near_limit']:.2f}米 到 ", end="")
        if dof['far_limit'] == float('inf'):
            print("无限远")
        else:
            print(f"{dof['far_limit']:.2f}米")
        print(f"  总景深: {dof['total_dof']:.2f}米")

    print("\n=== 多个预设生成测试 ===")
    portrait_presets = generator.generate_multiple_presets('portrait', 3)
    print(f"生成 {len(portrait_presets)} 个人像预设:")
    for i, preset in enumerate(portrait_presets, 1):
        print(f"  预设 {i}: {preset['focal_length_mm']}mm, f/{preset['aperture_fnumber']}, "
              f"景深 {preset['dof_calculation']['total_dof']:.2f}米")

    print("\n景深逻辑生成器测试完成！")


if __name__ == "__main__":
    test_dof_generator()