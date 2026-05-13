"""
相机设备数据库
包含2015-2025年间中高端相机的规格和元数据模板
"""

import json
import os
import glob
import random
import string
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime

# 相机数据库
CAMERA_DATABASE = {
    # Sony相机
    "sony_a7iii": {
        "make": "SONY",
        "model": "ILCE-7M3",
        "year": 2018,
        "sensor": {
            "width": 6000,
            "height": 4000,
            "megapixels": 24.2,
            "cfa_pattern": "RGGB",
            "bit_depth": 14,
            "black_level": [512, 512, 512, 512],
            "white_level": 16383,
            "iso_range": [100, 51200],
            "dynamic_range": 15.0
        },
        "lens": {
            "mount": "Sony E-mount",
            "typical_lens": "FE 24-70mm F2.8 GM"
        },
        "features": {
            "in_body_stabilization": True,
            "max_shutter_speed": 1/8000,
            "max_fps": 10,
            "video_4k": True
        },
        "metadata_template": {
            "unique_camera_model": "ILCE-7M3",
            "localized_camera_model": "α7 III",
            "software": "ILCE-7M3 v4.00"
        }
    },

    "sony_a7iv": {
        "make": "SONY",
        "model": "ILCE-7M4",
        "year": 2021,
        "sensor": {
            "width": 7008,
            "height": 4672,
            "megapixels": 33.0,
            "cfa_pattern": "RGGB",
            "bit_depth": 14,
            "black_level": [512, 512, 512, 512],
            "white_level": 16383,
            "iso_range": [100, 51200],
            "dynamic_range": 15.5
        },
        "lens": {
            "mount": "Sony E-mount",
            "typical_lens": "FE 24-70mm F2.8 GM II"
        },
        "features": {
            "in_body_stabilization": True,
            "max_shutter_speed": 1/8000,
            "max_fps": 10,
            "video_4k": True
        },
        "metadata_template": {
            "unique_camera_model": "ILCE-7M4",
            "localized_camera_model": "α7 IV",
            "software": "ILCE-7M4 v1.10"
        }
    },

    # Canon相机
    "canon_eos_r5": {
        "make": "Canon",
        "model": "EOS R5",
        "year": 2020,
        "sensor": {
            "width": 8192,
            "height": 5464,
            "megapixels": 45.0,
            "cfa_pattern": "BGGR",  # Canon通常使用BGGR
            "bit_depth": 14,
            "black_level": [512, 512, 512, 512],
            "white_level": 16383,
            "iso_range": [100, 51200],
            "dynamic_range": 14.6
        },
        "lens": {
            "mount": "Canon RF",
            "typical_lens": "RF 24-70mm F2.8 L IS USM"
        },
        "features": {
            "in_body_stabilization": True,
            "max_shutter_speed": 1/8000,
            "max_fps": 20,
            "video_8k": True
        },
        "metadata_template": {
            "unique_camera_model": "Canon EOS R5",
            "localized_camera_model": "EOS R5",
            "software": "EOS R5 Firmware 1.8.1"
        }
    },

    "canon_eos_r6": {
        "make": "Canon",
        "model": "EOS R6",
        "year": 2020,
        "sensor": {
            "width": 5472,
            "height": 3648,
            "megapixels": 20.1,
            "cfa_pattern": "BGGR",
            "bit_depth": 14,
            "black_level": [512, 512, 512, 512],
            "white_level": 16383,
            "iso_range": [100, 102400],
            "dynamic_range": 14.3
        },
        "lens": {
            "mount": "Canon RF",
            "typical_lens": "RF 24-105mm F4 L IS USM"
        },
        "features": {
            "in_body_stabilization": True,
            "max_shutter_speed": 1/8000,
            "max_fps": 20,
            "video_4k": True
        },
        "metadata_template": {
            "unique_camera_model": "Canon EOS R6",
            "localized_camera_model": "EOS R6",
            "software": "EOS R6 Firmware 1.8.1"
        }
    },

    # Nikon相机
    "nikon_z7ii": {
        "make": "NIKON",
        "model": "Z 7II",
        "year": 2020,
        "sensor": {
            "width": 8256,
            "height": 5504,
            "megapixels": 45.7,
            "cfa_pattern": "RGGB",
            "bit_depth": 14,
            "black_level": [512, 512, 512, 512],
            "white_level": 16383,
            "iso_range": [64, 25600],
            "dynamic_range": 14.6
        },
        "lens": {
            "mount": "Nikon Z",
            "typical_lens": "NIKKOR Z 24-70mm f/2.8 S"
        },
        "features": {
            "in_body_stabilization": True,
            "max_shutter_speed": 1/8000,
            "max_fps": 10,
            "video_4k": True
        },
        "metadata_template": {
            "unique_camera_model": "NIKON Z 7II",
            "localized_camera_model": "Z 7II",
            "software": "Z 7II C Firmware 1.50"
        }
    },

    "nikon_z6ii": {
        "make": "NIKON",
        "model": "Z 6II",
        "year": 2020,
        "sensor": {
            "width": 6048,
            "height": 4024,
            "megapixels": 24.5,
            "cfa_pattern": "RGGB",
            "bit_depth": 14,
            "black_level": [512, 512, 512, 512],
            "white_level": 16383,
            "iso_range": [100, 51200],
            "dynamic_range": 14.3
        },
        "lens": {
            "mount": "Nikon Z",
            "typical_lens": "NIKKOR Z 24-70mm f/4 S"
        },
        "features": {
            "in_body_stabilization": True,
            "max_shutter_speed": 1/8000,
            "max_fps": 14,
            "video_4k": True
        },
        "metadata_template": {
            "unique_camera_model": "NIKON Z 6II",
            "localized_camera_model": "Z 6II",
            "software": "Z 6II C Firmware 1.50"
        }
    },

    # Fujifilm相机
    "fujifilm_x_t4": {
        "make": "FUJIFILM",
        "model": "X-T4",
        "year": 2020,
        "sensor": {
            "width": 6240,
            "height": 4160,
            "megapixels": 26.1,
            "cfa_pattern": "GRBG",  # X-Trans传感器使用特殊模式
            "bit_depth": 14,
            "black_level": [512, 512, 512, 512],
            "white_level": 16383,
            "iso_range": [160, 12800],
            "dynamic_range": 13.0
        },
        "lens": {
            "mount": "Fujifilm X",
            "typical_lens": "XF 16-55mm f/2.8 R LM WR"
        },
        "features": {
            "in_body_stabilization": True,
            "max_shutter_speed": 1/8000,
            "max_fps": 15,
            "video_4k": True
        },
        "metadata_template": {
            "unique_camera_model": "FUJIFILM X-T4",
            "localized_camera_model": "X-T4",
            "software": "X-T4 Firmware 1.80"
        }
    },

    # Panasonic相机
    "panasonic_s1r": {
        "make": "Panasonic",
        "model": "DC-S1R",
        "year": 2019,
        "sensor": {
            "width": 8368,
            "height": 5584,
            "megapixels": 47.3,
            "cfa_pattern": "RGGB",
            "bit_depth": 14,
            "black_level": [512, 512, 512, 512],
            "white_level": 16383,
            "iso_range": [100, 25600],
            "dynamic_range": 14.8
        },
        "lens": {
            "mount": "Leica L",
            "typical_lens": "LUMIX S PRO 24-70mm F2.8"
        },
        "features": {
            "in_body_stabilization": True,
            "max_shutter_speed": 1/8000,
            "max_fps": 9,
            "video_4k": True
        },
        "metadata_template": {
            "unique_camera_model": "Panasonic DC-S1R",
            "localized_camera_model": "LUMIX S1R",
            "software": "DC-S1R Firmware 2.0"
        }
    },
    "sony_a7rv": {
        "make": "SONY",
        "model": "ILCE-7RM5",
        "year": 2022,
        "sensor": {
            "width": 9504,
            "height": 6336,
            "megapixels": 61.0,
            "cfa_pattern": "RGGB",
            "bit_depth": 14,
            "black_level": [512, 512, 512, 512],
            "white_level": 16383,
            "iso_range": [100, 32000],
            "dynamic_range": 14.9
        },
        "lens": {
            "mount": "Sony E-mount",
            "typical_lens": "FE 24-70mm F2.8 GM II"
        },
        "features": {
            "in_body_stabilization": True,
            "max_shutter_speed": 1/8000,
            "max_fps": 10,
            "video_8k": False
        },
        "metadata_template": {
            "unique_camera_model": "ILCE-7RM5",
            "localized_camera_model": "α7R V",
            "software": "ILCE-7RM5 v2.00"
        }
    },
    "canon_eos_r7": {
        "make": "Canon",
        "model": "EOS R7",
        "year": 2022,
        "sensor": {
            "width": 6960,
            "height": 4640,
            "megapixels": 32.5,
            "cfa_pattern": "BGGR",
            "bit_depth": 14,
            "black_level": [512, 512, 512, 512],
            "white_level": 16383,
            "iso_range": [100, 32000],
            "dynamic_range": 14.0
        },
        "lens": {
            "mount": "Canon RF",
            "typical_lens": "RF-S 18-150mm F3.5-6.3 IS STM"
        },
        "features": {
            "in_body_stabilization": True,
            "max_shutter_speed": 1/8000,
            "max_fps": 30,
            "video_4k": True
        },
        "metadata_template": {
            "unique_camera_model": "Canon EOS R7",
            "localized_camera_model": "EOS R7",
            "software": "EOS R7 Firmware 1.8.0"
        }
    },
    "nikon_z8": {
        "make": "NIKON",
        "model": "Z 8",
        "year": 2023,
        "sensor": {
            "width": 8256,
            "height": 5504,
            "megapixels": 45.7,
            "cfa_pattern": "RGGB",
            "bit_depth": 14,
            "black_level": [512, 512, 512, 512],
            "white_level": 16383,
            "iso_range": [64, 25600],
            "dynamic_range": 14.7
        },
        "lens": {
            "mount": "Nikon Z",
            "typical_lens": "NIKKOR Z 24-70mm f/2.8 S"
        },
        "features": {
            "in_body_stabilization": True,
            "max_shutter_speed": 1/8000,
            "max_fps": 20,
            "video_8k": False
        },
        "metadata_template": {
            "unique_camera_model": "NIKON Z 8",
            "localized_camera_model": "Z 8",
            "software": "Z 8 Firmware 2.00"
        }
    },
    "fujifilm_x_h2": {
        "make": "FUJIFILM",
        "model": "X-H2",
        "year": 2022,
        "sensor": {
            "width": 7728,
            "height": 5152,
            "megapixels": 40.0,
            "cfa_pattern": "GRBG",
            "bit_depth": 14,
            "black_level": [512, 512, 512, 512],
            "white_level": 16383,
            "iso_range": [160, 12800],
            "dynamic_range": 13.5
        },
        "lens": {
            "mount": "Fujifilm X",
            "typical_lens": "XF 16-55mm f/2.8 R LM WR"
        },
        "features": {
            "in_body_stabilization": True,
            "max_shutter_speed": 1/8000,
            "max_fps": 15,
            "video_8k": True
        },
        "metadata_template": {
            "unique_camera_model": "FUJIFILM X-H2",
            "localized_camera_model": "X-H2",
            "software": "X-H2 Firmware 1.20"
        }
    },
    "panasonic_s5ii": {
        "make": "Panasonic",
        "model": "DC-S5M2",
        "year": 2023,
        "sensor": {
            "width": 6000,
            "height": 4000,
            "megapixels": 24.2,
            "cfa_pattern": "RGGB",
            "bit_depth": 14,
            "black_level": [512, 512, 512, 512],
            "white_level": 16383,
            "iso_range": [100, 51200],
            "dynamic_range": 14.5
        },
        "lens": {
            "mount": "Leica L",
            "typical_lens": "LUMIX S 24-105mm F4 MACRO OIS"
        },
        "features": {
            "in_body_stabilization": True,
            "max_shutter_speed": 1/8000,
            "max_fps": 30,
            "video_6k": True
        },
        "metadata_template": {
            "unique_camera_model": "Panasonic DC-S5M2",
            "localized_camera_model": "LUMIX S5 II",
            "software": "DC-S5M2 Firmware 2.1"
        }
    }
}

# 镜头数据库
LENS_DATABASE = {
    "standard_zoom": [
        {
            "make": "SONY",
            "model": "FE 24-70mm F2.8 GM II",
            "focal_length_range": [24, 70],
            "aperture_range": [2.8, 22],
            "lens_type": "zoom"
        },
        {
            "make": "Canon",
            "model": "RF 24-70mm F2.8 L IS USM",
            "focal_length_range": [24, 70],
            "aperture_range": [2.8, 22],
            "lens_type": "zoom"
        },
        {
            "make": "NIKON",
            "model": "NIKKOR Z 24-70mm f/2.8 S",
            "focal_length_range": [24, 70],
            "aperture_range": [2.8, 22],
            "lens_type": "zoom"
        }
    ],
    "standard_prime": [
        {
            "make": "SONY",
            "model": "FE 50mm F1.8",
            "focal_length_range": [50, 50],
            "aperture_range": [1.8, 22],
            "lens_type": "prime"
        },
        {
            "make": "Canon",
            "model": "RF 50mm F1.8 STM",
            "focal_length_range": [50, 50],
            "aperture_range": [1.8, 22],
            "lens_type": "prime"
        },
        {
            "make": "NIKON",
            "model": "NIKKOR Z 50mm f/1.8 S",
            "focal_length_range": [50, 50],
            "aperture_range": [1.8, 22],
            "lens_type": "prime"
        }
    ],
    "telephoto_zoom": [
        {
            "make": "SONY",
            "model": "FE 70-200mm F2.8 GM OSS II",
            "focal_length_range": [70, 200],
            "aperture_range": [2.8, 32],
            "lens_type": "zoom"
        },
        {
            "make": "Canon",
            "model": "RF 70-200mm F2.8 L IS USM",
            "focal_length_range": [70, 200],
            "aperture_range": [2.8, 32],
            "lens_type": "zoom"
        }
    ],
    "wide_angle": [
        {
            "make": "SONY",
            "model": "FE 16-35mm F2.8 GM",
            "focal_length_range": [16, 35],
            "aperture_range": [2.8, 22],
            "lens_type": "zoom"
        },
        {
            "make": "Canon",
            "model": "RF 15-35mm F2.8 L IS USM",
            "focal_length_range": [15, 35],
            "aperture_range": [2.8, 22],
            "lens_type": "zoom"
        }
    ]
}

# 场景预设数据库
SCENE_PRESETS = {
    "portrait_daylight": {
        "description": "日光人像",
        "typical_settings": {
            "aperture": (18, 10),  # f/1.8
            "shutter_speed": (1, 250),  # 1/250秒
            "iso": 100,
            "white_balance": 5200,  # 日光
            "exposure_compensation": 0
        },
        "suitable_for": ["人像", "特写", "室外"]
    },
    "landscape": {
        "description": "风景",
        "typical_settings": {
            "aperture": (8, 1),  # f/8
            "shutter_speed": (1, 125),  # 1/125秒
            "iso": 100,
            "white_balance": 5500,
            "exposure_compensation": 0
        },
        "suitable_for": ["风景", "建筑", "室外"]
    },
    "action_sports": {
        "description": "运动/动作",
        "typical_settings": {
            "aperture": (28, 10),  # f/2.8
            "shutter_speed": (1, 1000),  # 1/1000秒
            "iso": 400,
            "white_balance": 5500,
            "exposure_compensation": 0
        },
        "suitable_for": ["运动", "动作", "野生动物"]
    },
    "low_light": {
        "description": "低光环境",
        "typical_settings": {
            "aperture": (14, 10),  # f/1.4
            "shutter_speed": (1, 60),  # 1/60秒
            "iso": 3200,
            "white_balance": 3200,  # 钨丝灯
            "exposure_compensation": 0
        },
        "suitable_for": ["室内", "夜景", "弱光"]
    },
    "macro": {
        "description": "微距",
        "typical_settings": {
            "aperture": (22, 10),  # f/2.2
            "shutter_speed": (1, 200),  # 1/200秒
            "iso": 200,
            "white_balance": 5500,
            "exposure_compensation": 0
        },
        "suitable_for": ["微距", "特写", "细节"]
    },
    "street_photography": {
        "description": "街头摄影",
        "typical_settings": {
            "aperture": (8, 1),  # f/8
            "shutter_speed": (1, 250),  # 1/250秒
            "iso": 400,
            "white_balance": 5500,
            "exposure_compensation": 0
        },
        "suitable_for": ["街头", "纪实", "城市"]
    }
}


# 默认相机噪声参数（当 JSON 配置未提供时使用）
DEFAULT_READ_NOISE = 2.0
DEFAULT_SHOT_NOISE_FACTOR = 0.01


class CameraDatabase:
    """相机数据库管理类"""

    def __init__(self, database_path: Optional[str] = None, profiles_dir: Optional[str] = None):
        """
        初始化相机数据库

        参数:
            database_path: 外部数据库文件路径（JSON格式）
            profiles_dir: 相机配置文件目录，自动加载该目录下所有 JSON 文件
        """
        self.cameras = CAMERA_DATABASE.copy()
        self.lenses = LENS_DATABASE.copy()
        self.scenes = SCENE_PRESETS.copy()

        if database_path and os.path.exists(database_path):
            self.load_external_database(database_path)

        # 自动加载 JSON 相机配置文件
        if profiles_dir is None:
            # 默认从项目 profiles/cameras 目录加载
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            profiles_dir = os.path.join(base_dir, 'profiles', 'cameras')

        if os.path.exists(profiles_dir):
            self._load_camera_profiles(profiles_dir)

    def _load_camera_profiles(self, profiles_dir: str):
        """从 JSON 配置目录加载所有相机配置文件"""
        json_files = glob.glob(os.path.join(profiles_dir, '*.json'))
        loaded_count = 0
        for json_path in json_files:
            try:
                with open(json_path, 'r', encoding='utf-8') as f:
                    camera_data = json.load(f)
                # 使用文件名（不含扩展名）作为相机 ID
                camera_id = os.path.splitext(os.path.basename(json_path))[0]
                # JSON 配置覆盖/补充硬编码数据库
                self.cameras[camera_id] = camera_data
                loaded_count += 1
            except Exception as e:
                print(f"警告: 加载相机配置 {json_path} 失败: {e}")
        if loaded_count > 0:
            print(f"已加载 {loaded_count} 个相机配置文件")

    def load_external_database(self, path: str):
        """加载外部数据库文件"""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                external_data = json.load(f)

            if 'cameras' in external_data:
                self.cameras.update(external_data['cameras'])
            if 'lenses' in external_data:
                self.lenses.update(external_data['lenses'])
            if 'scenes' in external_data:
                self.scenes.update(external_data['scenes'])

            print(f"已加载外部数据库: {path}")
        except Exception as e:
            print(f"加载外部数据库失败: {e}")

    def get_camera_noise_params(self, camera_id: str) -> Dict[str, float]:
        """
        获取指定相机的传感器噪声参数

        参数:
            camera_id: 相机 ID（如 'sony_a7iv'）

        返回:
            {'read_noise': float, 'shot_noise_factor': float}
        """
        camera = self.cameras.get(camera_id, {})
        sensor = camera.get('sensor', {})
        return {
            'read_noise': sensor.get('read_noise_base', DEFAULT_READ_NOISE),
            'shot_noise_factor': sensor.get('shot_noise_factor', DEFAULT_SHOT_NOISE_FACTOR),
        }

    def get_camera_noise_params_from_make(self, camera_data: Dict[str, Any]) -> Dict[str, float]:
        """
        从相机数据字典中提取噪声参数

        参数:
            camera_data: 相机数据字典（get_camera / get_random_camera 返回值）

        返回:
            {'read_noise': float, 'shot_noise_factor': float}
        """
        sensor = camera_data.get('sensor', {})
        return {
            'read_noise': sensor.get('read_noise_base', DEFAULT_READ_NOISE),
            'shot_noise_factor': sensor.get('shot_noise_factor', DEFAULT_SHOT_NOISE_FACTOR),
        }

    def get_camera(self, camera_id: str) -> Optional[Dict[str, Any]]:
        """根据ID获取相机信息"""
        return self.cameras.get(camera_id)

    def get_random_camera(self) -> Dict[str, Any]:
        """随机获取一台相机"""
        camera_id = random.choice(list(self.cameras.keys()))
        camera = self.cameras[camera_id].copy()
        camera['id'] = camera_id
        return camera

    def get_cameras_by_year_range(self, start_year: int, end_year: int) -> List[Dict[str, Any]]:
        """获取指定年份范围内的相机"""
        result = []
        for cam_id, cam in self.cameras.items():
            if start_year <= cam['year'] <= end_year:
                cam_copy = cam.copy()
                cam_copy['id'] = cam_id
                result.append(cam_copy)
        return result

    def get_cameras_by_make(self, make: str) -> List[Dict[str, Any]]:
        """获取指定品牌的相机"""
        result = []
        for cam_id, cam in self.cameras.items():
            if cam['make'].lower() == make.lower():
                cam_copy = cam.copy()
                cam_copy['id'] = cam_id
                result.append(cam_copy)
        return result

    def get_lens(self, lens_type: str, index: int = 0) -> Optional[Dict[str, Any]]:
        """获取镜头信息"""
        lenses = self.lenses.get(lens_type, [])
        if 0 <= index < len(lenses):
            return lenses[index].copy()
        return None

    def get_random_lens(self, lens_type: Optional[str] = None) -> Dict[str, Any]:
        """随机获取镜头"""
        if lens_type and lens_type in self.lenses:
            lenses = self.lenses[lens_type]
        else:
            # 合并所有镜头类型
            lenses = []
            for lens_list in self.lenses.values():
                lenses.extend(lens_list)

        if not lenses:
            return {
                "make": "Generic",
                "model": "Standard 50mm f/1.8",
                "focal_length_range": [50, 50],
                "aperture_range": [1.8, 22],
                "lens_type": "prime"
            }

        lens = random.choice(lenses).copy()
        return lens

    def get_scene_preset(self, scene_id: str) -> Optional[Dict[str, Any]]:
        """获取场景预设"""
        return self.scenes.get(scene_id)

    def get_random_scene(self) -> Dict[str, Any]:
        """随机获取场景预设"""
        scene_id = random.choice(list(self.scenes.keys()))
        scene = self.scenes[scene_id].copy()
        scene['id'] = scene_id
        return scene

    def generate_camera_metadata(self, camera_id: str, **overrides) -> Dict[str, Any]:
        """生成相机元数据"""
        camera = self.get_camera(camera_id)
        if not camera:
            camera = self.get_random_camera()

        metadata = camera['metadata_template'].copy()
        metadata.update({
            'make': camera['make'],
            'model': camera['model'],
            'year': camera['year'],
            'sensor_width': camera['sensor']['width'],
            'sensor_height': camera['sensor']['height'],
            'cfa_pattern': camera['sensor']['cfa_pattern'],
            'bit_depth': camera['sensor']['bit_depth'],
        })

        # 应用覆盖
        metadata.update(overrides)

        return metadata

    def generate_shooting_metadata(
        self,
        scene_id: Optional[str] = None,
        lens_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """生成拍摄元数据"""
        # 获取场景预设
        if scene_id and scene_id in self.scenes:
            scene = self.scenes[scene_id]
        else:
            scene = self.get_random_scene()

        # 获取镜头
        lens = self.get_random_lens(lens_type)

        # 生成焦距（在镜头范围内随机）
        focal_range = lens['focal_length_range']
        if focal_range[0] == focal_range[1]:
            focal_length = focal_range[0]
        else:
            focal_length = random.randint(focal_range[0], focal_range[1])

        metadata = {
            'scene': scene['description'],
            'settings': scene['typical_settings'].copy(),
            'lens': lens.copy(),
            'focal_length': focal_length,
            'suitable_for': scene['suitable_for']
        }

        return metadata

    def generate_realistic_serial(self, make: str, camera_id: Optional[str] = None) -> str:
        """
        根据品牌生成符合真实格式的机身序列号

        各品牌序列号格式:
          Sony:    S + 7位数字 (S1234567)
          Canon:   0 + 10位数字 (01234567890)
          Nikon:   3 + 7位数字 (31234567)
          Fujifilm: 1 + 8位数字 + A (112345678A)
          Panasonic: X + 8位数字 (X12345678)
          Olympus:  B + 9位数字 (B123456789)
          Leica:    4 + 7位数字 (41234567)
          其他:    8位随机大写字母+数字
        """
        rng = random.Random()
        if camera_id:
            rng = random.Random(hash(camera_id) & 0xFFFFFFFF)
        make_upper = make.upper()

        if make_upper in ('SONY', 'S'):
            return f"S{rng.randint(1000000, 9999999)}"
        elif make_upper in ('CANON', 'C'):
            return f"0{rng.randint(1000000000, 9999999999)}"
        elif make_upper in ('NIKON', 'N'):
            return f"3{rng.randint(1000000, 9999999)}"
        elif make_upper in ('FUJIFILM', 'FUJI', 'F'):
            return f"1{rng.randint(10000000, 99999999)}A"
        elif make_upper in ('PANASONIC', 'P'):
            return f"X{rng.randint(10000000, 99999999)}"
        elif make_upper in ('OLYMPUS', 'O'):
            return f"B{rng.randint(100000000, 999999999)}"
        elif make_upper in ('LEICA', 'L'):
            return f"4{rng.randint(1000000, 9999999)}"
        elif make_upper in ('PENTAX',):
            return f"P{rng.randint(10000000, 99999999)}"
        else:
            chars = string.ascii_uppercase + string.digits
            return ''.join(rng.choice(chars) for _ in range(10))

    def save_to_file(self, path: str):
        """保存数据库到文件"""
        data = {
            'cameras': self.cameras,
            'lenses': self.lenses,
            'scenes': self.scenes,
            'generated_at': datetime.now().isoformat()
        }

        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            print(f"数据库已保存到: {path}")
        except Exception as e:
            print(f"保存数据库失败: {e}")

    def list_all_cameras(self) -> List[str]:
        """列出所有相机ID"""
        return list(self.cameras.keys())

    def list_all_scenes(self) -> List[str]:
        """列出所有场景ID"""
        return list(self.scenes.keys())


def test_camera_database():
    """测试相机数据库功能"""
    db = CameraDatabase()

    print("=== 相机数据库测试 ===")
    print(f"相机数量: {len(db.cameras)}")
    print(f"镜头类型: {list(db.lenses.keys())}")
    print(f"场景预设: {list(db.scenes.keys())}")

    print("\n1. 随机相机测试:")
    random_cam = db.get_random_camera()
    print(f"   品牌: {random_cam['make']}")
    print(f"   型号: {random_cam['model']}")
    print(f"   年份: {random_cam['year']}")

    print("\n2. 指定相机测试 (sony_a7iv):")
    sony_a7iv = db.get_camera('sony_a7iv')
    if sony_a7iv:
        print(f"   传感器: {sony_a7iv['sensor']['width']}x{sony_a7iv['sensor']['height']}")
        print(f"   CFA模式: {sony_a7iv['sensor']['cfa_pattern']}")

    print("\n3. 年份范围测试 (2020-2022):")
    recent_cams = db.get_cameras_by_year_range(2020, 2022)
    print(f"   找到 {len(recent_cams)} 台相机:")
    for cam in recent_cams:
        print(f"   - {cam['make']} {cam['model']} ({cam['year']})")

    print("\n4. 场景预设测试:")
    scene = db.get_random_scene()
    print(f"   场景: {scene['description']}")
    print(f"   设置: {scene['typical_settings']}")
    print(f"   适用: {', '.join(scene['suitable_for'])}")

    print("\n5. 元数据生成测试:")
    metadata = db.generate_camera_metadata('canon_eos_r5')
    print(f"   相机元数据: {list(metadata.keys())}")

    shooting_meta = db.generate_shooting_metadata('portrait_daylight', 'standard_prime')
    print(f"   拍摄元数据: 场景={shooting_meta['scene']}, 焦距={shooting_meta['focal_length']}mm")

    print("\n数据库测试完成！")


if __name__ == "__main__":
    test_camera_database()
