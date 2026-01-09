"""
主转换器模块
整合所有组件：将AI生成的RGB图像转换为带有逼真元数据的DNG文件
"""

import os
import sys
import json
import random
from typing import Dict, List, Tuple, Optional, Any
from datetime import datetime
import numpy as np
from PIL import Image
import shutil
import piexif

# 导入项目模块
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from converters.bayer_dng import rgb_to_bayer, CFA_PLANE_COLOR
from converters.linear_dng import create_linear_dng, load_and_convert_image
from metadata.camera_database import CameraDatabase
from metadata.depth_of_field import DepthOfFieldGenerator
from metadata.motion_blur import MotionBlurGenerator, MotionType
from metadata.exposure_logic import ExposureLogicGenerator, LightCondition
from metadata.makernotes import MakerNotesGenerator


class AIToDNGConverter:
    """AI图像转DNG主转换器"""

    def __init__(self, config_path: Optional[str] = None):
        """
        初始化转换器

        参数:
            config_path: 配置文件路径
        """
        # 初始化所有组件
        self.camera_db = CameraDatabase()
        self.dof_generator = DepthOfFieldGenerator()
        self.motion_generator = MotionBlurGenerator()
        self.exposure_generator = ExposureLogicGenerator()
        self.makernotes_generator = MakerNotesGenerator()

        # 加载配置
        self.config = self._load_config(config_path)
        self.config['inject_ai_info'] = False

        # 转换统计
        self.stats = {
            'total_conversions': 0,
            'successful_conversions': 0,
            'failed_conversions': 0,
            'last_conversion': None
        }

    def _load_config(self, config_path: Optional[str]) -> Dict[str, Any]:
        """加载配置文件"""
        default_config = {
            'output_format': 'linear_dng',
            'default_cfa_pattern': 'RGGB',
            'default_bit_depth': 14,
            'add_sensor_noise': True,
            'inject_makernotes': False,
            'inject_ai_info': False,
            'auto_detect_scene': True,
            'quality_preset': 'high',  # 'high', 'medium', 'low'
            'compression': False,
            'output_directory': 'output',
            'backup_original': True
        }

        if config_path and os.path.exists(config_path):
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    user_config = json.load(f)
                default_config.update(user_config)
                print(f"已加载配置文件: {config_path}")
            except Exception as e:
                print(f"加载配置文件失败: {e}，使用默认配置")

        return default_config

    def analyze_image(
        self,
        image_path: str,
        analyze_for: str = "all"  # "all", "scene", "light", "motion"
    ) -> Dict[str, Any]:
        """
        分析图像内容（简化版）

        在实际应用中，这里可以使用AI模型分析图像内容
        目前使用基于文件名的简单推断
        """
        analysis = {
            'filename': os.path.basename(image_path),
            'filesize': os.path.getsize(image_path) if os.path.exists(image_path) else 0,
            'analysis_time': datetime.now().isoformat()
        }

        # 从文件名推断场景
        filename_lower = analysis['filename'].lower()
        scene_keywords = {
            'portrait': ['portrait', 'face', 'person', '人像', '肖像'],
            'landscape': ['landscape', 'scenery', 'view', '风景', '山水'],
            'city': ['city', 'urban', 'street', '城市', '街头'],
            'nature': ['nature', 'forest', 'mountain', '自然', '森林'],
            'animal': ['animal', 'pet', 'dog', 'cat', '动物', '宠物'],
            'food': ['food', 'meal', 'dish', '食物', '美食'],
            'macro': ['macro', 'closeup', 'detail', '微距', '特写'],
            'night': ['night', 'evening', 'dark', '夜晚', '夜景']
        }

        detected_scenes = []
        for scene, keywords in scene_keywords.items():
            if any(keyword in filename_lower for keyword in keywords):
                detected_scenes.append(scene)

        analysis['detected_scenes'] = detected_scenes if detected_scenes else ['general']

        # 推断光照条件
        if any(word in filename_lower for word in ['night', 'dark', 'evening', '夜景']):
            analysis['inferred_light'] = 'night'
        elif any(word in filename_lower for word in ['sunset', 'sunrise', 'golden', '日落']):
            analysis['inferred_light'] = 'sunset'
        elif any(word in filename_lower for word in ['sunny', 'bright', 'beach', '阳光']):
            analysis['inferred_light'] = 'bright'
        else:
            analysis['inferred_light'] = 'general'

        # 推断运动类型
        if any(word in filename_lower for word in ['sports', 'action', 'running', '运动']):
            analysis['inferred_motion'] = 'fast'
        elif any(word in filename_lower for word in ['flowing', 'water', 'stream', '流水']):
            analysis['inferred_motion'] = 'slow'
        else:
            analysis['inferred_motion'] = 'static'

        return analysis

    def generate_metadata(
        self,
        image_analysis: Dict[str, Any],
        mode: str = "auto",  # "auto", "manual", "mixed"
        user_params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        生成逼真的元数据

        参数:
            image_analysis: 图像分析结果
            mode: 生成模式
            user_params: 用户提供的参数

        返回:
            完整的元数据字典
        """
        metadata = {
            'generation_mode': mode,
            'generation_timestamp': datetime.now().isoformat(),
            'image_analysis': image_analysis
        }

        # 默认用户参数
        if user_params is None:
            user_params = {}

        # 1. 选择相机和镜头
        # 优先使用用户指定相机（无论模式）
        if 'camera' in user_params and user_params['camera']:
            camera = user_params['camera']
            camera_data = self.camera_db.get_camera(camera) if isinstance(camera, str) else camera
            if not camera_data:
                camera_data = self.camera_db.get_random_camera()
        else:
            camera_data = self.camera_db.get_random_camera()

        metadata['camera'] = camera_data

        # 2. 生成拍摄参数
        scene_type = self.dof_generator.get_scene_type(
            image_analysis.get('detected_scenes', ['general'])[0]
        )

        # 景深参数
        dof_params = self.dof_generator.generate_dof_parameters(
            scene_type=scene_type,
            auto_detect=True
        )
        metadata['depth_of_field'] = dof_params

        # 运动模糊参数
        motion_type = self.motion_generator.detect_motion_type(
            scene_type if isinstance(scene_type, str) else scene_type.value,
            subject_speed=None
        )
        motion_params = self.motion_generator.generate_motion_parameters(
            scene_description=scene_type if isinstance(scene_type, str) else scene_type.value,
            focal_length=dof_params['focal_length_mm'],
            subject_distance=dof_params['subject_distance_m'],
            desired_effect="freeze"  # 默认冻结运动
        )
        metadata['motion_blur'] = motion_params

        # 曝光参数
        light_condition = self.exposure_generator.detect_light_condition(
            scene_type if isinstance(scene_type, str) else scene_type.value,
            time_of_day=image_analysis.get('inferred_light', 'general')
        )
        exposure_params = self.exposure_generator.generate_exposure_parameters(
            scene_description=scene_type if isinstance(scene_type, str) else scene_type.value,
            time_of_day=image_analysis.get('inferred_light', 'general'),
            scene_preset=user_params.get('scene_preset')
        )
        metadata['exposure'] = exposure_params

        # 3. 合并拍摄参数
        shooting_params = self._merge_shooting_parameters(
            dof_params, motion_params, exposure_params, user_params
        )
        metadata['shooting_parameters'] = shooting_params

        # 4. 生成MakerNotes
        if self.config['inject_makernotes']:
            makernotes_data = self._generate_makernotes_data(
                camera_data, shooting_params, image_analysis, user_params
            )
            metadata['makernotes'] = makernotes_data

        if False:
            pass

        return metadata

    def _merge_shooting_parameters(
        self,
        dof_params: Dict[str, Any],
        motion_params: Dict[str, Any],
        exposure_params: Dict[str, Any],
        user_params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """合并所有拍摄参数"""
        # 从各个组件获取参数
        merged = {}

        # 焦距和光圈（来自景深参数）
        merged['focal_length'] = dof_params['focal_length_mm']
        merged['aperture'] = dof_params['aperture_fnumber']

        # 快门速度（来自运动模糊参数）
        merged['shutter_speed'] = motion_params['shutter_speed_sec']

        # ISO（来自曝光参数）
        if exposure_params['exposure_options']:
            best_exposure = exposure_params['exposure_options'][0]
            merged['iso'] = best_exposure['iso']
        else:
            merged['iso'] = 100

        # 应用用户覆盖
        for key in ['focal_length', 'aperture', 'shutter_speed', 'iso']:
            if key in user_params:
                merged[key] = user_params[key]

        # 计算曝光值
        from metadata.exposure_logic import ExposureCalculator
        merged['ev'] = ExposureCalculator.calculate_ev(
            merged['aperture'], merged['shutter_speed'], merged['iso']
        )

        # 其他参数
        merged['white_balance'] = user_params.get('white_balance', 'auto')
        merged['exposure_compensation'] = user_params.get('exposure_compensation', 0)
        merged['metering_mode'] = user_params.get('metering_mode', 'multi-segment')
        merged['focus_mode'] = user_params.get('focus_mode', 'auto')

        return merged

    def _generate_makernotes_data(
        self,
        camera_data: Dict[str, Any],
        shooting_params: Dict[str, Any],
        image_analysis: Dict[str, Any],
        user_params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """生成MakerNotes数据"""
        # 准备AI信息
        ai_info = None
        if self.config['inject_ai_info']:
            ai_info = self._generate_ai_info(image_analysis, user_params)

        # 生成MakerNotes二进制数据
        makernotes_bytes = self.makernotes_generator.generate_makernotes(
            camera_make=camera_data.get('make', 'SONY'),
            camera_model=camera_data.get('model', ''),
            shooting_params=shooting_params,
            ai_generation_info=ai_info,
            include_ai_info=self.config['inject_ai_info']
        )

        return {
            'camera_make': camera_data.get('make', 'SONY'),
            'camera_model': camera_data.get('model', ''),
            'data_length': len(makernotes_bytes),
            'data_preview': makernotes_bytes[:20].hex(' ') if makernotes_bytes else ''
        }

    def _generate_ai_info(
        self,
        image_analysis: Dict[str, Any],
        user_params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """生成AI生成信息"""
        ai_info = self.makernotes_generator.create_ai_makernotes(
            ai_model=user_params.get('ai_model', 'Stable Diffusion 3.0'),
            prompt=user_params.get('prompt', 'AI generated image'),
            seed=user_params.get('seed', random.randint(1, 2**32 - 1)),
            steps=user_params.get('steps', 50),
            cfg_scale=user_params.get('cfg_scale', 7.5),
            width=user_params.get('width', 1024),
            height=user_params.get('height', 1024)
        )

        # 添加分析信息
        ai_info['source_analysis'] = {
            'detected_scenes': image_analysis.get('detected_scenes', []),
            'inferred_light': image_analysis.get('inferred_light', 'general'),
            'inferred_motion': image_analysis.get('inferred_motion', 'static')
        }

        return ai_info

    def convert_image(
        self,
        input_path: str,
        output_path: Optional[str] = None,
        mode: str = "auto",
        user_params: Optional[Dict[str, Any]] = None,
        save_metadata: bool = True
    ) -> Dict[str, Any]:
        """
        转换图像为DNG格式

        参数:
            input_path: 输入图像路径
            output_path: 输出DNG路径（如果为None则自动生成）
            mode: 转换模式 ("auto", "manual", "mixed")
            user_params: 用户参数
            save_metadata: 是否保存元数据JSON文件

        返回:
            转换结果字典
        """
        result = {
            'input_path': input_path,
            'output_path': output_path,
            'mode': mode,
            'success': False,
            'error': None,
            'warnings': [],
            'conversion_time': datetime.now().isoformat()
        }

        try:
            # 1. 验证输入文件
            if not os.path.exists(input_path):
                raise FileNotFoundError(f"输入文件不存在: {input_path}")

            analysis = self.analyze_image(input_path)
            result['image_analysis'] = analysis

            metadata = self.generate_metadata(analysis, mode, user_params or {})
            result['generated_metadata'] = metadata

            if output_path is None:
                output_dir = self.config.get('output_directory', 'output')
                os.makedirs(output_dir, exist_ok=True)
                base_name = os.path.splitext(os.path.basename(input_path))[0]
                if mode == 'metadata_only' or self.config.get('output_format') == 'metadata_only':
                    output_path = os.path.join(output_dir, f"{base_name}_meta.jpg")
                else:
                    output_path = os.path.join(output_dir, f"{base_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.dng")

            result['output_path'] = output_path

            if mode == 'metadata_only' or self.config.get('output_format') == 'metadata_only':
                ext_in = os.path.splitext(input_path)[1].lower()
                ext_out = os.path.splitext(output_path)[1].lower()
                img = Image.open(input_path)
                if img.mode not in ['RGB', 'L']:
                    img = img.convert('RGB')
                icc = img.info.get('icc_profile', None)
                params = {}
                if icc:
                    params['icc_profile'] = icc
                # 始终重新保存为JPEG以清除原EXIF并保证写入成功
                img.save(output_path, format='JPEG', quality=95, optimize=True, subsampling=0, **params)
                if ext_out in ['.jpg', '.jpeg', '.tif', '.tiff']:
                    exif_dict = {"0th": {}, "Exif": {}, "GPS": {}, "1st": {}, "thumbnail": None}
                    cam = metadata.get('camera', {})
                    shoot = metadata.get('shooting_parameters', {})
                    exif_dict["0th"][piexif.ImageIFD.Make] = str(cam.get('make', '')).encode('utf-8')
                    exif_dict["0th"][piexif.ImageIFD.Model] = str(cam.get('model', '')).encode('utf-8')
                    cam_sw = None
                    tmpl = cam.get('metadata_template') or {}
                    if isinstance(tmpl, dict):
                        cam_sw = tmpl.get('software')
                    if not cam_sw:
                        cam_sw = f"{cam.get('model','')}".strip()
                    exif_dict["0th"][piexif.ImageIFD.Software] = str(cam_sw).encode('utf-8')
                    exif_dict["Exif"][piexif.ExifIFD.ExposureTime] = self._format_exposure_time(shoot.get('shutter_speed', 1.0))
                    exif_dict["Exif"][piexif.ExifIFD.FNumber] = self._format_aperture(shoot.get('aperture', 2.8))
                    exif_dict["Exif"][piexif.ExifIFD.ISOSpeedRatings] = shoot.get('iso', 100)
                    exif_dict["Exif"][piexif.ExifIFD.FocalLength] = (int(shoot.get('focal_length', 50) * 10), 10)
                    lens_model = (user_params or {}).get('lens_model')
                    if lens_model:
                        try:
                            exif_dict["Exif"][piexif.ExifIFD.LensModel] = str(lens_model).encode('utf-8')
                        except:
                            pass
                    shoot_date = (user_params or {}).get('shoot_date')
                    shoot_time = (user_params or {}).get('shoot_time')
                    if shoot_date and shoot_time:
                        try:
                            dt = f"{shoot_date.replace('-', ':')} {shoot_time}:00"
                            exif_dict["Exif"][piexif.ExifIFD.DateTimeOriginal] = dt.encode('utf-8')
                        except:
                            pass
                    exp_mode = (user_params or {}).get('exposure_mode')
                    if exp_mode:
                        try:
                            m = exp_mode.strip().upper()
                            val = 1 if m.startswith("M") else 3 if m.startswith("A") else 4 if m.startswith("S") else 2
                            exif_dict["Exif"][piexif.ExifIFD.ExposureProgram] = val
                        except:
                            pass
                    mk_paste = (user_params or {}).get('maker_notes_paste')
                    if mk_paste:
                        try:
                            hex_str = mk_paste.replace(" ", "").replace("\n", "")
                            mn_bytes = bytes.fromhex(hex_str)
                            exif_dict["Exif"][piexif.ExifIFD.MakerNote] = mn_bytes
                        except:
                            pass
                    if self.config.get('inject_makernotes'):
                        try:
                            mn_bytes = self.makernotes_generator.generate_makernotes(
                                camera_make=cam.get('make', 'SONY'),
                                camera_model=cam.get('model', ''),
                                shooting_params=shoot,
                                ai_generation_info=None,
                                include_ai_info=False
                            )
                            exif_dict["Exif"][piexif.ExifIFD.MakerNote] = mn_bytes
                        except Exception as _:
                            pass
                    exif_bytes = piexif.dump(exif_dict)
                    piexif.insert(exif_bytes, output_path)
                result['file_info'] = {'type': 'metadata_only', 'output': output_path}
            else:
                img = Image.open(input_path)
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                    result['warnings'].append(f"图像已从 {img.mode} 转换为 RGB")
                img_array = np.array(img, dtype=np.float32) / 255.0
                if self.config['output_format'] == 'linear_dng':
                    dng_metadata = {
                        'make': metadata['camera'].get('make', 'AI Camera'),
                        'model': metadata['camera'].get('model', 'AI-Simulated'),
                        'software': (metadata['camera'].get('metadata_template', {}) or {}).get('software', metadata['camera'].get('model', '')),
                        'unique_camera_model': (metadata['camera'].get('metadata_template', {}) or {}).get('unique_camera_model', metadata['camera'].get('model', 'AI-Simulated')),
                        'localized_camera_model': (metadata['camera'].get('metadata_template', {}) or {}).get('localized_camera_model', metadata['camera'].get('model', 'AI-Simulated')),
                        'white_level': metadata['camera'].get('sensor', {}).get('white_level', (1 << 16) - 1),
                        'black_level': metadata['camera'].get('sensor', {}).get('black_level', [0, 0, 0]),
                        'gamma_correction': False,
                        'exposure_time': self._format_exposure_time(metadata['shooting_parameters']['shutter_speed']),
                        'f_number': self._format_aperture(metadata['shooting_parameters']['aperture']),
                        'iso': metadata['shooting_parameters']['iso'],
                        'focal_length': (int(metadata['shooting_parameters']['focal_length'] * 10), 10)
                    }
                    shoot_date = (user_params or {}).get('shoot_date')
                    shoot_time = (user_params or {}).get('shoot_time')
                    if shoot_date and shoot_time:
                        try:
                            dng_metadata['datetime'] = f"{shoot_date.replace('-', ':')} {shoot_time}:00"
                        except:
                            pass
                    lens_model = (user_params or {}).get('lens_model')
                    if lens_model:
                        dng_metadata['lens_model'] = lens_model
                    exp_mode = (user_params or {}).get('exposure_mode')
                    if exp_mode:
                        m = exp_mode.strip().upper()
                        dng_metadata['exposure_program'] = 1 if m.startswith("M") else 3 if m.startswith("A") else 4 if m.startswith("S") else 2
                    mk_paste = (user_params or {}).get('maker_notes_paste')
                    if mk_paste:
                        try:
                            hex_str = mk_paste.replace(" ", "").replace("\n", "")
                            dng_metadata['maker_note'] = bytes.fromhex(hex_str)
                        except:
                            pass
                    file_info = create_linear_dng(
                        img_array,
                        output_path,
                        metadata=dng_metadata,
                        bit_depth=16,
                        compression=self.config['compression']
                    )
                    result['file_info'] = file_info
                else:
                    result['warnings'].append("Bayer DNG转换当前为简化版，使用Linear DNG替代")
                    dng_metadata = {
                        'make': metadata['camera'].get('make', 'AI Camera'),
                        'model': metadata['camera'].get('model', 'AI-Simulated'),
                        'software': (metadata['camera'].get('metadata_template', {}) or {}).get('software', metadata['camera'].get('model', '')),
                    }
                    file_info = create_linear_dng(
                        img_array,
                        output_path,
                        metadata=dng_metadata,
                        bit_depth=16,
                        compression=self.config['compression']
                    )
                    result['file_info'] = file_info

            if save_metadata and not (mode == 'metadata_only' or self.config.get('output_format') == 'metadata_only'):
                metadata_path = os.path.splitext(output_path)[0] + '_metadata.json'
                self._save_metadata(metadata, metadata_path)
                result['metadata_path'] = metadata_path

            # 8. 更新统计
            self.stats['total_conversions'] += 1
            self.stats['successful_conversions'] += 1
            self.stats['last_conversion'] = datetime.now().isoformat()

            result['success'] = True
            result['message'] = f"转换成功: {input_path} -> {output_path}"

        except Exception as e:
            result['success'] = False
            result['error'] = str(e)
            self.stats['total_conversions'] += 1
            self.stats['failed_conversions'] += 1
            print(f"转换失败: {e}")

        return result

    def _format_exposure_time(self, shutter_speed: float) -> Tuple[int, int]:
        """格式化曝光时间为分数形式"""
        if shutter_speed >= 1:
            return (int(shutter_speed), 1)
        else:
            denominator = int(1 / shutter_speed)
            return (1, denominator)

    def _format_aperture(self, aperture: float) -> Tuple[int, int]:
        """格式化光圈值为分数形式"""
        # 转换为分数近似值
        from fractions import Fraction
        frac = Fraction(aperture).limit_denominator(10)
        return (frac.numerator, frac.denominator)

    def _save_metadata(self, metadata: Dict[str, Any], path: str):
        """保存元数据到JSON文件"""
        try:
            # 确保目录存在
            os.makedirs(os.path.dirname(path), exist_ok=True)

            # 序列化元数据
            def serialize(obj):
                if isinstance(obj, datetime):
                    return obj.isoformat()
                elif isinstance(obj, np.integer):
                    return int(obj)
                elif isinstance(obj, np.floating):
                    return float(obj)
                elif isinstance(obj, np.ndarray):
                    return obj.tolist()
                elif hasattr(obj, '__dict__'):
                    return obj.__dict__
                return str(obj)

            with open(path, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2, default=serialize, ensure_ascii=False)

            print(f"元数据已保存到: {path}")
        except Exception as e:
            print(f"保存元数据失败: {e}")

    def batch_convert(
        self,
        input_files: List[str],
        output_dir: Optional[str] = None,
        mode: str = "auto",
        user_params: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """批量转换图像"""
        results = []

        if output_dir:
            os.makedirs(output_dir, exist_ok=True)

        for i, input_file in enumerate(input_files):
            print(f"处理文件 {i+1}/{len(input_files)}: {input_file}")

            if output_dir:
                base_name = os.path.splitext(os.path.basename(input_file))[0]
                output_file = os.path.join(output_dir, f"{base_name}.dng")
            else:
                output_file = None

            result = self.convert_image(
                input_file,
                output_file,
                mode,
                user_params,
                save_metadata=True
            )

            results.append(result)

            if result['success']:
                print(f"  ✓ 成功: {result['output_path']}")
            else:
                print(f"  ✗ 失败: {result.get('error', '未知错误')}")

        return results

    def get_stats(self) -> Dict[str, Any]:
        """获取转换统计信息"""
        return self.stats.copy()

    def reset_stats(self):
        """重置统计信息"""
        self.stats = {
            'total_conversions': 0,
            'successful_conversions': 0,
            'failed_conversions': 0,
            'last_conversion': None
        }


def test_converter():
    """测试转换器"""
    import tempfile
    from PIL import Image

    print("=== AI图像转DNG转换器测试 ===\n")

    # 创建测试图像
    with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp:
        test_image_path = tmp.name
        # 创建简单测试图像
        img = Image.new('RGB', (800, 600), color='skyblue')
        img.save(test_image_path, 'JPEG')
        print(f"创建测试图像: {test_image_path}")

    try:
        # 创建转换器
        converter = AIToDNGConverter()

        print("\n1. 图像分析测试:")
        analysis = converter.analyze_image(test_image_path)
        print(f"   检测到的场景: {analysis.get('detected_scenes', [])}")
        print(f"   推断光照: {analysis.get('inferred_light', 'unknown')}")
        print(f"   推断运动: {analysis.get('inferred_motion', 'unknown')}")

        print("\n2. 元数据生成测试:")
        metadata = converter.generate_metadata(analysis, mode="auto")
        print(f"   选择的相机: {metadata['camera'].get('make', '未知')} {metadata['camera'].get('model', '未知')}")
        print(f"   焦距: {metadata['shooting_parameters'].get('focal_length', 0)}mm")
        print(f"   光圈: f/{metadata['shooting_parameters'].get('aperture', 0)}")
        print(f"   快门: 1/{int(1/metadata['shooting_parameters'].get('shutter_speed', 1))}秒")
        print(f"   ISO: {metadata['shooting_parameters'].get('iso', 0)}")

        print("\n3. 单张图像转换测试:")
        with tempfile.NamedTemporaryFile(suffix='.dng', delete=False) as tmp:
            output_path = tmp.name

        result = converter.convert_image(
            test_image_path,
            output_path,
            mode="auto",
            save_metadata=True
        )

        if result['success']:
            print(f"   ✓ 转换成功")
            print(f"   输出文件: {result['output_path']}")
            print(f"   文件大小: {os.path.getsize(result['output_path']) if os.path.exists(result['output_path']) else 0} 字节")

            if 'metadata_path' in result and os.path.exists(result['metadata_path']):
                print(f"   元数据文件: {result['metadata_path']}")
                metadata_size = os.path.getsize(result['metadata_path'])
                print(f"   元数据大小: {metadata_size} 字节")
        else:
            print(f"   ✗ 转换失败: {result.get('error', '未知错误')}")

        print("\n4. 统计信息:")
        stats = converter.get_stats()
        print(f"   总转换次数: {stats['total_conversions']}")
        print(f"   成功: {stats['successful_conversions']}")
        print(f"   失败: {stats['failed_conversions']}")

        print("\n5. 手动模式测试:")
        manual_params = {
            'camera': 'sony_a7iv',
            'focal_length': 85,
            'aperture': 1.8,
            'shutter_speed': 1/250,
            'iso': 200,
            'ai_model': 'Midjourney v6',
            'prompt': 'A beautiful portrait with soft lighting'
        }

        manual_result = converter.generate_metadata(analysis, mode="manual", user_params=manual_params)
        print(f"   手动选择相机: {manual_result['camera'].get('make', '未知')} {manual_result['camera'].get('model', '未知')}")
        print(f"   手动参数: {manual_result['shooting_parameters'].get('focal_length', 0)}mm, "
              f"f/{manual_result['shooting_parameters'].get('aperture', 0)}, "
              f"ISO{manual_result['shooting_parameters'].get('iso', 0)}")

        print("\n转换器测试完成！")

    finally:
        # 清理测试文件
        if os.path.exists(test_image_path):
            os.unlink(test_image_path)
        if 'output_path' in locals() and os.path.exists(output_path):
            os.unlink(output_path)
        if 'result' in locals() and 'metadata_path' in result and os.path.exists(result['metadata_path']):
            os.unlink(result['metadata_path'])


def main():
    """主函数（命令行接口）"""
    import argparse

    parser = argparse.ArgumentParser(description='将AI生成的图像转换为带有逼真元数据的DNG文件')
    parser.add_argument('input', help='输入图像文件或目录')
    parser.add_argument('-o', '--output', help='输出目录或文件')
    parser.add_argument('-m', '--mode', choices=['auto', 'manual', 'mixed'], default='auto',
                       help='转换模式：auto(自动)、manual(手动)、mixed(混合)')
    parser.add_argument('-c', '--config', help='配置文件路径')
    parser.add_argument('--batch', action='store_true', help='批量转换模式')
    parser.add_argument('--test', action='store_true', help='运行测试')

    args = parser.parse_args()

    if args.test:
        test_converter()
        return

    # 创建转换器
    converter = AIToDNGConverter(args.config)

    if args.batch or os.path.isdir(args.input):
        # 批量转换
        if os.path.isdir(args.input):
            input_files = [os.path.join(args.input, f) for f in os.listdir(args.input)
                          if f.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp', '.tiff'))]
        else:
            # 可能是文件列表
            with open(args.input, 'r') as f:
                input_files = [line.strip() for line in f if line.strip()]

        if not input_files:
            print("未找到输入文件")
            return

        print(f"找到 {len(input_files)} 个文件进行批量转换")
        results = converter.batch_convert(input_files, args.output, args.mode)

        # 打印摘要
        success_count = sum(1 for r in results if r['success'])
        print(f"\n批量转换完成: {success_count}/{len(results)} 成功")

    else:
        # 单文件转换
        result = converter.convert_image(args.input, args.output, args.mode)

        if result['success']:
            print(f"转换成功: {result['output_path']}")
            if 'metadata_path' in result:
                print(f"元数据: {result['metadata_path']}")
        else:
            print(f"转换失败: {result.get('error', '未知错误')}")


if __name__ == "__main__":
    # 测试模式
    test_converter()
