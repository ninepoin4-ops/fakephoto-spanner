"""
曝光逻辑（亮度逻辑）生成器
生成符合画面亮度的光圈、快门、ISO组合
曝光值（EV）计算和场景匹配
"""

import random
import math
from typing import Dict, List, Tuple, Optional, Literal
from enum import Enum

# 光照条件定义
class LightCondition(Enum):
    BRIGHT_SUN = "bright_sun"           # 明亮阳光
    CLOUDY = "cloudy"                   # 多云
    SHADE = "shade"                     # 阴影
    INDOOR_DAY = "indoor_day"           # 室内日光
    INDOOR_TUNGSTEN = "indoor_tungsten" # 室内钨丝灯
    SUNSET = "sunset"                   # 日落/日出
    NIGHT_CITY = "night_city"           # 城市夜景
    NIGHT_STARS = "night_stars"         # 星空
    VERY_DARK = "very_dark"             # 极暗环境

# 光照条件描述和典型EV值
LIGHT_CONDITIONS = {
    LightCondition.BRIGHT_SUN: {
        "description": "明亮阳光（正午）",
        "typical_ev": 15.0,
        "ev_range": (14.0, 16.0),
        "color_temperature": 5500,
        "examples": ["海滩", "雪景", "正午户外"]
    },
    LightCondition.CLOUDY: {
        "description": "多云天气",
        "typical_ev": 13.0,
        "ev_range": (12.0, 14.0),
        "color_temperature": 6500,
        "examples": ["阴天", "多云户外"]
    },
    LightCondition.SHADE: {
        "description": "阴影处",
        "typical_ev": 12.0,
        "ev_range": (11.0, 13.0),
        "color_temperature": 7500,
        "examples": ["树荫下", "建筑物阴影"]
    },
    LightCondition.INDOOR_DAY: {
        "description": "室内日光",
        "typical_ev": 10.0,
        "ev_range": (9.0, 11.0),
        "color_temperature": 5500,
        "examples": ["靠窗室内", "明亮室内"]
    },
    LightCondition.INDOOR_TUNGSTEN: {
        "description": "室内钨丝灯光",
        "typical_ev": 8.0,
        "ev_range": (7.0, 9.0),
        "color_temperature": 3200,
        "examples": ["家庭照明", "餐厅", "暖光室内"]
    },
    LightCondition.SUNSET: {
        "description": "日落/日出",
        "typical_ev": 9.0,
        "ev_range": (8.0, 10.0),
        "color_temperature": 3500,
        "examples": ["黄金时刻", "蓝色时刻", "日出日落"]
    },
    LightCondition.NIGHT_CITY: {
        "description": "城市夜景",
        "typical_ev": 5.0,
        "ev_range": (4.0, 6.0),
        "color_temperature": 4000,
        "examples": ["城市灯光", "霓虹灯", "夜间街道"]
    },
    LightCondition.NIGHT_STARS: {
        "description": "星空",
        "typical_ev": -2.0,
        "ev_range": (-3.0, -1.0),
        "color_temperature": 5000,
        "examples": ["星空", "银河", "极光"]
    },
    LightCondition.VERY_DARK: {
        "description": "极暗环境",
        "typical_ev": -4.0,
        "ev_range": (-5.0, -3.0),
        "color_temperature": 3500,
        "examples": ["月光", "无光环境", "黑暗室内"]
    }
}

# 标准光圈值序列（f-stop）
STANDARD_APERTURES = [1.4, 2.0, 2.8, 4.0, 5.6, 8.0, 11.0, 16.0, 22.0]

# 标准快门速度序列（秒）
STANDARD_SHUTTERS = [
    30, 15, 8, 4, 2, 1, 1/2, 1/4, 1/8, 1/15, 1/30, 1/60, 1/125,
    1/250, 1/500, 1/1000, 1/2000, 1/4000, 1/8000
]

# 标准ISO值序列
STANDARD_ISOS = [100, 200, 400, 800, 1600, 3200, 6400, 12800, 25600]

# 场景预设（光圈优先考虑）
SCENE_PRESETS = {
    "portrait_shallow_dof": {
        "description": "人像浅景深",
        "priority": "aperture",
        "aperture_range": [1.4, 2.8],
        "shutter_limit": (1/125, 1/8000),
        "iso_limit": (100, 800)
    },
    "landscape_deep_dof": {
        "description": "风景大景深",
        "priority": "aperture",
        "aperture_range": [8.0, 16.0],
        "shutter_limit": (1/60, 1/500),
        "iso_limit": (100, 400)
    },
    "action_freezing": {
        "description": "运动冻结",
        "priority": "shutter",
        "aperture_range": [2.8, 8.0],
        "shutter_limit": (1/500, 1/8000),
        "iso_limit": (400, 6400)
    },
    "low_light": {
        "description": "低光环境",
        "priority": "exposure",
        "aperture_range": [1.4, 4.0],
        "shutter_limit": (1/30, 1/125),
        "iso_limit": (800, 25600)
    },
    "night_sky": {
        "description": "星空摄影",
        "priority": "shutter",
        "aperture_range": [1.4, 2.8],
        "shutter_limit": (15, 30),
        "iso_limit": (1600, 6400)
    },
    "macro": {
        "description": "微距摄影",
        "priority": "aperture",
        "aperture_range": [5.6, 11.0],
        "shutter_limit": (1/125, 1/500),
        "iso_limit": (200, 1600)
    }
}


class ExposureCalculator:
    """曝光计算器"""

    @staticmethod
    def calculate_ev(
        aperture: float,      # 光圈值（f-number）
        shutter_speed: float, # 快门速度（秒）
        iso: int             # ISO感光度
    ) -> float:
        """
        计算曝光值（EV）

        公式: EV = log2(N²/t) + log2(ISO/100)
        其中: N = 光圈值, t = 快门速度（秒）
        """
        if aperture <= 0 or shutter_speed <= 0 or iso <= 0:
            return 0.0

        ev = math.log2(aperture ** 2 / shutter_speed) + math.log2(iso / 100)
        return ev

    @staticmethod
    def calculate_ev_from_conditions(
        light_condition: LightCondition,
        subject_reflectance: float = 0.18  # 18%灰卡反射率
    ) -> float:
        """
        根据光照条件计算EV值

        使用测光表公式: EV = log2(N²/t) = log2(L × S / K)
        其中: L = 亮度(cd/m²), S = ISO感光度, K = 测光表常数(通常12.5)
        """
        condition_info = LIGHT_CONDITIONS[light_condition]
        base_ev = condition_info["typical_ev"]

        # 根据主体反射率调整（18%灰卡为标准）
        ev_adjustment = math.log2(subject_reflectance / 0.18)
        adjusted_ev = base_ev + ev_adjustment

        return adjusted_ev

    @staticmethod
    def find_exposure_combinations(
        target_ev: float,
        scene_preset: Optional[str] = None,
        aperture_constraint: Optional[float] = None,
        shutter_constraint: Optional[float] = None,
        iso_constraint: Optional[int] = None,
        max_combinations: int = 5
    ) -> List[Dict[str, any]]:
        """
        查找满足目标EV的曝光组合

        参数:
            target_ev: 目标曝光值
            scene_preset: 场景预设名称
            aperture_constraint: 固定光圈值（如果为None则在合理范围内选择）
            shutter_constraint: 固定快门速度（如果为None则在合理范围内选择）
            iso_constraint: 固定ISO值（如果为None则在合理范围内选择）

        返回:
            曝光组合列表
        """
        combinations = []

        # 确定参数范围
        if scene_preset and scene_preset in SCENE_PRESETS:
            preset = SCENE_PRESETS[scene_preset]
            aperture_range = preset["aperture_range"]
            shutter_min, shutter_max = preset["shutter_limit"]
            iso_min, iso_max = preset["iso_limit"]
            priority = preset["priority"]
        else:
            aperture_range = [1.4, 22.0]
            shutter_min, shutter_max = 30, 1/8000  # 30秒到1/8000秒
            iso_min, iso_max = 100, 25600
            priority = "balanced"

        # 如果有限制参数，使用限制值
        if aperture_constraint:
            aperture_range = [aperture_constraint, aperture_constraint]
        if shutter_constraint:
            shutter_min = shutter_max = shutter_constraint
        if iso_constraint:
            iso_min = iso_max = iso_constraint

        # 生成候选值
        aperture_candidates = [a for a in STANDARD_APERTURES if aperture_range[0] <= a <= aperture_range[1]]
        shutter_candidates = [s for s in STANDARD_SHUTTERS if shutter_min <= s <= shutter_max]
        iso_candidates = [i for i in STANDARD_ISOS if iso_min <= i <= iso_max]

        # 如果候选值太少，扩展范围
        if len(aperture_candidates) < 2:
            aperture_candidates = STANDARD_APERTURES
        if len(shutter_candidates) < 2:
            shutter_candidates = STANDARD_SHUTTERS
        if len(iso_candidates) < 2:
            iso_candidates = STANDARD_ISOS

        # 根据优先级确定搜索顺序
        if priority == "aperture":
            search_order = ["aperture", "shutter", "iso"]
        elif priority == "shutter":
            search_order = ["shutter", "aperture", "iso"]
        elif priority == "iso":
            search_order = ["iso", "aperture", "shutter"]
        else:  # "balanced"
            search_order = ["aperture", "shutter", "iso"]

        # 查找组合
        found_count = 0
        max_iterations = 1000
        iterations = 0

        while found_count < max_combinations and iterations < max_iterations:
            iterations += 1

            # 根据优先级选择参数
            if search_order[0] == "aperture":
                aperture = random.choice(aperture_candidates)
                shutter = random.choice(shutter_candidates)
                iso = random.choice(iso_candidates)
            elif search_order[0] == "shutter":
                shutter = random.choice(shutter_candidates)
                aperture = random.choice(aperture_candidates)
                iso = random.choice(iso_candidates)
            else:  # "iso"
                iso = random.choice(iso_candidates)
                aperture = random.choice(aperture_candidates)
                shutter = random.choice(shutter_candidates)

            # 计算EV值
            ev = ExposureCalculator.calculate_ev(aperture, shutter, iso)

            # 检查是否接近目标EV（允许±0.5EV的误差）
            if abs(ev - target_ev) <= 0.5:
                # 计算曝光偏差
                ev_diff = ev - target_ev

                # 评估组合质量
                quality_score = ExposureCalculator._evaluate_combination_quality(
                    aperture, shutter, iso, target_ev, scene_preset
                )

                combination = {
                    'aperture': aperture,
                    'shutter_speed': shutter,
                    'shutter_display': f"1/{int(1/shutter)}" if shutter < 1 else f"{shutter:.1f}",
                    'iso': iso,
                    'calculated_ev': ev,
                    'ev_diff': ev_diff,
                    'quality_score': quality_score,
                    'quality_assessment': ExposureCalculator._get_quality_assessment(quality_score)
                }

                # 检查是否已存在类似组合
                if not any(
                    abs(c['aperture'] - aperture) < 0.1 and
                    abs(c['shutter_speed'] - shutter) < 0.01 and
                    c['iso'] == iso
                    for c in combinations
                ):
                    combinations.append(combination)
                    found_count += 1

        # 按质量分数排序
        combinations.sort(key=lambda x: x['quality_score'], reverse=True)

        return combinations[:max_combinations]

    @staticmethod
    def _evaluate_combination_quality(
        aperture: float,
        shutter_speed: float,
        iso: int,
        target_ev: float,
        scene_preset: Optional[str]
    ) -> float:
        """评估曝光组合的质量分数（0-100）"""
        score = 100.0

        # 1. EV准确性（权重30%）
        ev = ExposureCalculator.calculate_ev(aperture, shutter_speed, iso)
        ev_accuracy = 1.0 - min(abs(ev - target_ev) / 2.0, 1.0)  # 允许±2EV误差
        score *= 0.3 + 0.7 * ev_accuracy

        # 2. ISO噪声考虑（权重25%）
        if iso <= 400:
            iso_score = 1.0
        elif iso <= 1600:
            iso_score = 0.8
        elif iso <= 6400:
            iso_score = 0.6
        elif iso <= 25600:
            iso_score = 0.4
        else:
            iso_score = 0.2
        score *= 0.25 + 0.75 * iso_score

        # 3. 快门速度合理性（权重25%）
        if shutter_speed >= 1:
            # 非常慢的快门
            shutter_score = 0.3 if shutter_speed > 2 else 0.6
        elif shutter_speed >= 1/30:
            # 手持可能
            shutter_score = 0.8
        elif shutter_speed >= 1/125:
            # 安全快门
            shutter_score = 1.0
        elif shutter_speed >= 1/1000:
            # 快速快门
            shutter_score = 0.9
        else:
            # 极快快门
            shutter_score = 0.7
        score *= 0.25 + 0.75 * shutter_score

        # 4. 光圈合理性（权重20%）
        if aperture <= 2.0:
            # 大光圈（浅景深）
            aperture_score = 0.9
        elif aperture <= 5.6:
            # 中等光圈
            aperture_score = 1.0
        elif aperture <= 11:
            # 小光圈（大景深）
            aperture_score = 0.9
        else:
            # 极小光圈（可能衍射）
            aperture_score = 0.7
        score *= 0.2 + 0.8 * aperture_score

        # 5. 场景预设匹配（额外考虑）
        if scene_preset and scene_preset in SCENE_PRESETS:
            preset = SCENE_PRESETS[scene_preset]
            preset_score = 1.0

            # 检查光圈范围
            if not (preset["aperture_range"][0] <= aperture <= preset["aperture_range"][1]):
                preset_score *= 0.7

            # 检查快门范围
            shutter_min, shutter_max = preset["shutter_limit"]
            if not (shutter_min <= shutter_speed <= shutter_max):
                preset_score *= 0.7

            # 检查ISO范围
            iso_min, iso_max = preset["iso_limit"]
            if not (iso_min <= iso <= iso_max):
                preset_score *= 0.7

            score *= 0.5 + 0.5 * preset_score

        return min(score, 100.0)

    @staticmethod
    def _get_quality_assessment(score: float) -> str:
        """根据质量分数获取评估描述"""
        if score >= 90:
            return "优秀 - 理想的曝光组合"
        elif score >= 80:
            return "良好 - 高质量的曝光选择"
        elif score >= 70:
            return "中等 - 可用的曝光组合"
        elif score >= 60:
            return "一般 - 有改进空间"
        else:
            return "较差 - 考虑其他组合"

    @staticmethod
    def get_recommendations(
        aperture: float,
        shutter_speed: float,
        iso: int,
        light_condition: LightCondition,
        scene_preset: Optional[str] = None
    ) -> List[str]:
        """获取曝光组合的建议"""
        recommendations = []

        # ISO建议
        if iso >= 6400:
            recommendations.append("高ISO可能引入明显噪点，考虑后期降噪")
        elif iso <= 200:
            recommendations.append("低ISO提供最佳画质")

        # 快门速度建议
        if shutter_speed < 1/60:
            recommendations.append("慢速快门，建议使用三脚架或图像稳定")
        elif shutter_speed > 1/1000:
            recommendations.append("高速快门，适合冻结快速运动")

        # 光圈建议
        if aperture < 2.0:
            recommendations.append("大光圈提供浅景深，适合突出主体")
        elif aperture > 11:
            recommendations.append("小光圈可能引起衍射，画质可能下降")

        # 场景特定建议
        if scene_preset:
            if scene_preset == "night_sky" and shutter_speed > 20:
                recommendations.append("星空摄影建议使用更短曝光避免星轨")
            elif scene_preset == "action_freezing" and shutter_speed < 1/500:
                recommendations.append("运动摄影建议使用更快快门冻结动作")

        # 光照条件建议
        condition_info = LIGHT_CONDITIONS[light_condition]
        if "night" in light_condition.value or "dark" in light_condition.value:
            recommendations.append("暗光环境，考虑使用RAW格式以获得更大后期空间")

        return recommendations


class ExposureLogicGenerator:
    """曝光逻辑生成器"""

    def __init__(self):
        self.calculator = ExposureCalculator()
        self._random_seed: Optional[int] = None

    def set_seed(self, seed: int):
        """设置随机种子使结果可复现"""
        self._random_seed = seed
        random.seed(seed)

    def detect_light_condition(
        self,
        scene_description: str,
        time_of_day: Optional[str] = None,
        weather: Optional[str] = None
    ) -> LightCondition:
        """根据场景描述检测光照条件"""
        scene_lower = scene_description.lower()

        # 基于时间
        if time_of_day:
            time_lower = time_of_day.lower()
            if "night" in time_lower or "evening" in time_lower:
                if any(word in scene_lower for word in ['city', 'street', 'neon', 'light']):
                    return LightCondition.NIGHT_CITY
                elif any(word in scene_lower for word in ['star', 'sky', 'moon', 'galaxy']):
                    return LightCondition.NIGHT_STARS
                else:
                    return LightCondition.VERY_DARK
            elif "sunset" in time_lower or "sunrise" in time_lower or "golden" in time_lower:
                return LightCondition.SUNSET
            elif "noon" in time_lower or "midday" in time_lower:
                return LightCondition.BRIGHT_SUN

        # 基于天气
        if weather:
            weather_lower = weather.lower()
            if "sunny" in weather_lower or "clear" in weather_lower:
                return LightCondition.BRIGHT_SUN
            elif "cloudy" in weather_lower or "overcast" in weather_lower:
                return LightCondition.CLOUDY
            elif "shade" in weather_lower or "shadow" in weather_lower:
                return LightCondition.SHADE

        # 基于场景关键词
        if any(word in scene_lower for word in ['bright', 'sunny', 'beach', 'snow']):
            return LightCondition.BRIGHT_SUN
        elif any(word in scene_lower for word in ['cloud', 'overcast', 'fog']):
            return LightCondition.CLOUDY
        elif any(word in scene_lower for word in ['shade', 'shadow', 'under']):
            return LightCondition.SHADE
        elif any(word in scene_lower for word in ['indoor', 'room', 'inside']):
            if any(word in scene_lower for word in ['window', 'daylight']):
                return LightCondition.INDOOR_DAY
            else:
                return LightCondition.INDOOR_TUNGSTEN
        elif any(word in scene_lower for word in ['sunset', 'sunrise', 'golden hour', 'blue hour']):
            return LightCondition.SUNSET
        elif any(word in scene_lower for word in ['night', 'city', 'street', 'neon']):
            return LightCondition.NIGHT_CITY
        elif any(word in scene_lower for word in ['star', 'sky', 'galaxy', 'aurora']):
            return LightCondition.NIGHT_STARS
        elif any(word in scene_lower for word in ['dark', 'moon', 'low light']):
            return LightCondition.VERY_DARK
        else:
            # 随机选择常见条件
            common_conditions = [
                LightCondition.BRIGHT_SUN,
                LightCondition.CLOUDY,
                LightCondition.INDOOR_DAY,
                LightCondition.SUNSET
            ]
            return random.choice(common_conditions)

    def detect_scene_preset(self, scene_description: str) -> Optional[str]:
        """根据场景描述检测场景预设"""
        scene_lower = scene_description.lower()

        if any(word in scene_lower for word in ['portrait', 'face', 'person', '人像']):
            return "portrait_shallow_dof"
        elif any(word in scene_lower for word in ['landscape', 'scenery', 'view', '风景']):
            return "landscape_deep_dof"
        elif any(word in scene_lower for word in ['sports', 'action', 'movement', '运动']):
            return "action_freezing"
        elif any(word in scene_lower for word in ['low light', 'dark', 'night', '低光']):
            return "low_light"
        elif any(word in scene_lower for word in ['star', 'sky', 'galaxy', '星空']):
            return "night_sky"
        elif any(word in scene_lower for word in ['macro', 'close-up', 'detail', '微距']):
            return "macro"
        else:
            return None

    def generate_exposure_parameters(
        self,
        scene_description: str,
        time_of_day: Optional[str] = None,
        weather: Optional[str] = None,
        subject_brightness: float = 0.18,  # 18%灰卡标准
        scene_preset: Optional[str] = None,
        max_options: int = 3
    ) -> Dict[str, any]:
        """
        生成曝光参数

        参数:
            scene_description: 场景描述
            time_of_day: 时间（如"noon", "sunset", "night"）
            weather: 天气（如"sunny", "cloudy"）
            subject_brightness: 主体亮度（0-1，0.18为标准灰卡）
            scene_preset: 场景预设名称
            max_options: 最大选项数量

        返回:
            包含曝光参数的字典
        """
        # 检测光照条件
        light_condition = self.detect_light_condition(scene_description, time_of_day, weather)
        condition_info = LIGHT_CONDITIONS[light_condition]

        # 检测场景预设（如果没有提供）
        if not scene_preset:
            scene_preset = self.detect_scene_preset(scene_description)

        # 计算目标EV值
        target_ev = self.calculator.calculate_ev_from_conditions(light_condition, subject_brightness)

        # 查找曝光组合
        combinations = self.calculator.find_exposure_combinations(
            target_ev, scene_preset, max_combinations=max_options
        )

        # 如果没有找到组合，使用默认组合
        if not combinations:
            combinations = [{
                'aperture': 8.0,
                'shutter_speed': 1/125,
                'shutter_display': "1/125",
                'iso': 200,
                'calculated_ev': target_ev,
                'ev_diff': 0.0,
                'quality_score': 80.0,
                'quality_assessment': "默认组合"
            }]

        # 为每个组合生成建议
        for combo in combinations:
            combo['recommendations'] = self.calculator.get_recommendations(
                combo['aperture'], combo['shutter_speed'], combo['iso'],
                light_condition, scene_preset
            )

        # 构建结果
        result = {
            'scene_description': scene_description,
            'light_condition': light_condition.value,
            'light_description': condition_info["description"],
            'target_ev': target_ev,
            'scene_preset': scene_preset,
            'subject_brightness': subject_brightness,
            'exposure_options': combinations,
            'technical_notes': self._generate_technical_notes(light_condition, target_ev)
        }

        return result

    def _generate_technical_notes(
        self,
        light_condition: LightCondition,
        target_ev: float
    ) -> List[str]:
        """生成技术说明"""
        notes = []
        condition_info = LIGHT_CONDITIONS[light_condition]

        notes.append(f"光照条件: {condition_info['description']} (EV{target_ev:.1f})")
        notes.append(f"色温参考: {condition_info['color_temperature']}K")

        # 曝光补偿建议
        if light_condition in [LightCondition.BRIGHT_SUN, LightCondition.BRIGHT_SUN]:
            notes.append("明亮场景可能需要-0.5到-1EV曝光补偿")
        elif light_condition in [LightCondition.VERY_DARK, LightCondition.NIGHT_STARS]:
            notes.append("暗光场景可能需要+1到+2EV曝光补偿或使用长时间曝光")

        # 动态范围考虑
        if light_condition == LightCondition.BRIGHT_SUN:
            notes.append("高对比度场景，注意高光和阴影细节")
        elif light_condition == LightCondition.NIGHT_CITY:
            notes.append("城市夜景有高光区域，注意曝光平衡")

        return notes

    def generate_scene_presets(
        self,
        light_condition: LightCondition,
        count: int = 3
    ) -> List[Dict[str, any]]:
        """为特定光照条件生成多个场景预设"""
        presets = []

        # 获取适合该光照条件的场景预设
        suitable_presets = []
        for preset_name, preset_info in SCENE_PRESETS.items():
            # 检查预设是否适合当前光照条件
            if self._is_preset_suitable_for_light(preset_name, light_condition):
                suitable_presets.append(preset_name)

        # 如果没有合适的预设，使用所有预设
        if not suitable_presets:
            suitable_presets = list(SCENE_PRESETS.keys())

        # 生成预设（不超过请求数量）
        for i in range(min(count, len(suitable_presets))):
            preset_name = suitable_presets[i] if i < len(suitable_presets) else random.choice(suitable_presets)
            preset_info = SCENE_PRESETS[preset_name]

            # 为目标EV生成曝光组合
            target_ev = LIGHT_CONDITIONS[light_condition]["typical_ev"]
            combinations = self.calculator.find_exposure_combinations(
                target_ev, preset_name, max_combinations=1
            )

            if combinations:
                presets.append({
                    'preset_name': preset_name,
                    'description': preset_info['description'],
                    'priority': preset_info['priority'],
                    'example_combination': combinations[0]
                })

        return presets

    def _is_preset_suitable_for_light(
        self,
        preset_name: str,
        light_condition: LightCondition
    ) -> bool:
        """检查预设是否适合光照条件"""
        # 简单规则：某些预设只适合特定光照条件
        unsuitable_pairs = [
            ("night_sky", [LightCondition.BRIGHT_SUN, LightCondition.CLOUDY, LightCondition.INDOOR_DAY]),
            ("landscape_deep_dof", [LightCondition.VERY_DARK, LightCondition.NIGHT_STARS]),
            ("action_freezing", [LightCondition.VERY_DARK])  # 极暗环境很难冻结运动
        ]

        for preset, unsuitable_lights in unsuitable_pairs:
            if preset_name == preset and light_condition in unsuitable_lights:
                return False

        return True


def test_exposure_generator():
    """测试曝光逻辑生成器"""
    generator = ExposureLogicGenerator()
    calculator = ExposureCalculator()

    print("=== 曝光逻辑生成器测试 ===\n")

    # 测试光照条件检测
    test_scenes = [
        ("正午海滩", "noon", "sunny"),
        ("阴天风景", "afternoon", "cloudy"),
        ("室内人像", None, None),
        ("城市夜景", "night", None),
        ("星空摄影", "night", "clear")
    ]

    print("场景描述 -> 光照条件:")
    for scene, time, weather in test_scenes:
        condition = generator.detect_light_condition(scene, time, weather)
        info = LIGHT_CONDITIONS[condition]
        print(f"  '{scene}' -> {condition.value} ({info['description']})")

    print("\n=== 不同光照条件的曝光参数 ===")

    test_conditions = [
        LightCondition.BRIGHT_SUN,
        LightCondition.CLOUDY,
        LightCondition.INDOOR_TUNGSTEN,
        LightCondition.NIGHT_CITY
    ]

    for condition in test_conditions:
        info = LIGHT_CONDITIONS[condition]
        print(f"\n--- {condition.value.upper()} ---")
        print(f"描述: {info['description']}")
        print(f"典型EV: {info['typical_ev']}")

        # 计算目标EV
        target_ev = calculator.calculate_ev_from_conditions(condition)
        print(f"计算EV: {target_ev:.1f}")

        # 查找曝光组合
        combos = calculator.find_exposure_combinations(target_ev, max_combinations=2)
        for i, combo in enumerate(combos, 1):
            print(f"  组合{i}: f/{combo['aperture']}, {combo['shutter_display']}秒, ISO{combo['iso']}")
            print(f"    计算EV: {combo['calculated_ev']:.1f}, 质量: {combo['quality_assessment']}")

    print("\n=== 完整曝光参数生成 ===")

    test_cases = [
        ("海滩人像", "noon", "sunny"),
        ("阴天街头", "afternoon", "cloudy"),
        ("餐厅美食", "night", None),
        ("日落风景", "sunset", "clear")
    ]

    for scene, time, weather in test_cases:
        print(f"\n场景: {scene} (时间: {time}, 天气: {weather})")
        params = generator.generate_exposure_parameters(scene, time, weather)

        print(f"  光照条件: {params['light_description']}")
        print(f"  目标EV: {params['target_ev']:.1f}")

        if params['exposure_options']:
            best = params['exposure_options'][0]
            print(f"  推荐组合: f/{best['aperture']}, {best['shutter_display']}秒, ISO{best['iso']}")
            print(f"  质量: {best['quality_assessment']}")
            if best['recommendations']:
                print(f"  建议: {best['recommendations'][0]}")

    print("\n=== 场景预设生成 ===")
    presets = generator.generate_scene_presets(LightCondition.BRIGHT_SUN, 3)
    print(f"明亮阳光下的场景预设:")
    for preset in presets:
        combo = preset['example_combination']
        print(f"  {preset['description']}: f/{combo['aperture']}, {combo['shutter_display']}秒, ISO{combo['iso']}")

    print("\n=== EV计算测试 ===")
    # 测试EV计算
    test_combinations = [
        (2.8, 1/125, 100),
        (8.0, 1/60, 400),
        (1.8, 1/30, 3200),
        (11.0, 1/1000, 100)
    ]

    for aperture, shutter, iso in test_combinations:
        ev = calculator.calculate_ev(aperture, shutter, iso)
        print(f"f/{aperture}, 1/{int(1/shutter)}秒, ISO{iso} -> EV{ev:.1f}")

    print("\n曝光逻辑生成器测试完成！")


if __name__ == "__main__":
    test_exposure_generator()