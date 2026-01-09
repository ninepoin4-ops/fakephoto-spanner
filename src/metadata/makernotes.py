"""
MakerNotes模板生成器
生成相机厂商私有数据区的模拟模板
"""

import struct
import json
import random
from typing import Dict, List, Tuple, Optional, Any, Union
from datetime import datetime

# 厂商标识符
MAKER_IDENTIFIERS = {
    'SONY': b'SONY\0',
    'Canon': b'Canon\0',
    'NIKON': b'NIKON\0',
    'FUJIFILM': b'FUJIFILM\0',
    'Panasonic': b'Panasonic\0',
    'OLYMPUS': b'OLYMPUS\0',
    'PENTAX': b'PENTAX\0',
    'LEICA': b'LEICA\0'
}

# 通用MakerNotes模板
GENERIC_MAKERNOTES_TEMPLATES = {
    'SONY': {
        'header': b'SONY\0',
        'version': 0x0100,
        'quality': 0x02,  # RAW
        'white_balance': 0x02,  # Auto
        'focus_mode': 0x03,  # AF-C
        'metering_mode': 0x03,  # Multi-segment
        'drive_mode': 0x01,  # Single
        'flash_mode': 0x00,  # Off
        'picture_effect': 0x00,  # Off
        'creative_style': 0x01,  # Standard
        'contrast': 0x00,
        'saturation': 0x00,
        'sharpness': 0x00,
        'iso': 100,
        'exposure_compensation': 0,
        'focal_length': 50,
        'aperture': 18,  # f/1.8 * 10
        'shutter_speed': 125,
        'serial_number': '1234567890',
        'firmware_version': '1.00'
    },
    'Canon': {
        'header': b'Canon\0',
        'version': 0x0200,
        'quality': 0x02,  # RAW
        'white_balance': 0x00,  # Auto
        'focus_mode': 0x03,  # AI Servo AF
        'metering_mode': 0x03,  # Evaluative
        'drive_mode': 0x01,  # Single
        'flash_mode': 0x00,  # Off
        'picture_style': 0x01,  # Standard
        'contrast': 0x00,
        'saturation': 0x00,
        'sharpness': 0x00,
        'color_tone': 0x00,
        'iso': 100,
        'exposure_compensation': 0,
        'focal_length': 50,
        'aperture': 18,  # f/1.8 * 10
        'shutter_speed': 125,
        'serial_number': 'CANON123456',
        'firmware_version': '1.0.0'
    },
    'NIKON': {
        'header': b'NIKON\0',
        'version': 0x0100,
        'quality': 0x02,  # RAW
        'white_balance': 0x00,  # Auto
        'focus_mode': 0x01,  # AF-C
        'metering_mode': 0x03,  # Matrix
        'drive_mode': 0x01,  # Single
        'flash_mode': 0x00,  # Off
        'picture_control': 0x01,  # Standard
        'contrast': 0x00,
        'saturation': 0x00,
        'sharpness': 0x00,
        'hue': 0x00,
        'iso': 100,
        'exposure_compensation': 0,
        'focal_length': 50,
        'aperture': 18,
        'shutter_speed': 125,
        'serial_number': '3001234',
        'firmware_version': '1.00'
    },
    'FUJIFILM': {
        'header': b'FUJIFILM\0',
        'version': 0x0100,
        'quality': 0x02,  # RAW
        'white_balance': 0x00,  # Auto
        'focus_mode': 0x01,  # AF-C
        'metering_mode': 0x03,  # Multi
        'drive_mode': 0x01,  # Single
        'flash_mode': 0x00,  # Off
        'film_simulation': 0x01,  # Provia/Standard
        'dynamic_range': 0x64,  # 100%
        'highlight_tone': 0x00,
        'shadow_tone': 0x00,
        'color': 0x00,
        'sharpness': 0x00,
        'noise_reduction': 0x00,
        'iso': 200,
        'exposure_compensation': 0,
        'focal_length': 35,
        'aperture': 16,
        'shutter_speed': 125,
        'serial_number': '12345678',
        'firmware_version': '1.00'
    }
}

# AI生成信息模板
AI_GENERATION_TEMPLATE = {
    'ai_model': 'Stable Diffusion 3.0',
    'ai_version': '3.0',
    'generation_date': '',
    'prompt': '',
    'negative_prompt': '',
    'seed': 0,
    'steps': 50,
    'cfg_scale': 7.5,
    'sampler': 'DPM++ 2M Karras',
    'width': 1024,
    'height': 1024,
    'guidance_rescale': 0.7,
    'clip_skip': 2,
    'hires_upscale': 1.5,
    'hires_steps': 20,
    'denoising_strength': 0.7
}


class MakerNotesGenerator:
    """MakerNotes生成器"""

    def __init__(self):
        self.templates = GENERIC_MAKERNOTES_TEMPLATES

    def generate_makernotes(
        self,
        camera_make: str,
        camera_model: Optional[str] = None,
        shooting_params: Optional[Dict[str, Any]] = None,
        ai_generation_info: Optional[Dict[str, Any]] = None,
        include_ai_info: bool = True
    ) -> bytes:
        """
        生成MakerNotes数据

        参数:
            camera_make: 相机品牌
            camera_model: 相机型号
            shooting_params: 拍摄参数
            ai_generation_info: AI生成信息
            include_ai_info: 是否包含AI生成信息

        返回:
            MakerNotes二进制数据
        """
        # 获取基础模板
        if camera_make.upper() in ['SONY', 'Canon', 'NIKON', 'FUJIFILM']:
            make_key = camera_make.upper() if camera_make.upper() != 'NIKON' else 'NIKON'
            template = self.templates.get(make_key, self.templates['SONY']).copy()
        else:
            template = self.templates['SONY'].copy()

        # 更新拍摄参数
        if shooting_params:
            template.update(self._convert_shooting_params(shooting_params))

        # 设置相机型号
        if camera_model:
            template['camera_model'] = camera_model.encode('utf-8')

        # 生成AI信息
        if include_ai_info:
            ai_data = self._generate_ai_info(ai_generation_info)
            template['ai_generation_info'] = ai_data

        # 序列化为二进制
        makernotes_bytes = self._serialize_makernotes(template, camera_make)

        return makernotes_bytes

    def _convert_shooting_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """转换拍摄参数为MakerNotes格式"""
        converted = {}

        if 'iso' in params:
            converted['iso'] = params['iso']

        if 'focal_length' in params:
            # 焦距通常以毫米为单位存储
            focal = params['focal_length']
            if isinstance(focal, (int, float)):
                converted['focal_length'] = int(focal)

        if 'aperture' in params:
            # 光圈值通常乘以10存储（f/1.8 -> 18）
            aperture = params['aperture']
            if isinstance(aperture, (int, float)):
                converted['aperture'] = int(aperture * 10)

        if 'shutter_speed' in params:
            # 快门速度通常以分母存储（1/125 -> 125）
            shutter = params['shutter_speed']
            if isinstance(shutter, (int, float)):
                if shutter < 1:
                    converted['shutter_speed'] = int(1 / shutter)
                else:
                    converted['shutter_speed'] = int(shutter)

        if 'exposure_compensation' in params:
            ev = params['exposure_compensation']
            # EV通常以1/3EV步进存储
            converted['exposure_compensation'] = int(ev * 3)

        if 'white_balance' in params:
            wb = params['white_balance']
            if isinstance(wb, str):
                wb_map = {
                    'auto': 0, 'daylight': 1, 'cloudy': 2, 'shade': 3,
                    'tungsten': 4, 'fluorescent': 5, 'flash': 6
                }
                converted['white_balance'] = wb_map.get(wb.lower(), 0)

        return converted

    def _generate_ai_info(self, user_info: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """生成AI生成信息"""
        ai_info = AI_GENERATION_TEMPLATE.copy()

        # 更新用户提供的信息
        if user_info:
            ai_info.update(user_info)

        # 设置生成日期
        if 'generation_date' not in ai_info or not ai_info['generation_date']:
            ai_info['generation_date'] = datetime.now().isoformat()

        # 生成随机种子（如果未提供）
        if 'seed' not in ai_info or ai_info['seed'] == 0:
            ai_info['seed'] = random.randint(1, 2**32 - 1)

        return ai_info

    def _serialize_makernotes(
        self,
        template: Dict[str, Any],
        camera_make: str
    ) -> bytes:
        """
        序列化MakerNotes为二进制数据

        注意：真实的MakerNotes格式是厂商私有的，这里使用简化版本
        """
        parts = []

        # 1. 头部标识符
        header = template.get('header', MAKER_IDENTIFIERS.get(camera_make, b'UNKNOWN\0'))
        parts.append(header)

        # 2. 版本信息
        version = template.get('version', 0x0100)
        parts.append(struct.pack('<H', version))

        # 3. 相机设置
        settings = [
            template.get('quality', 0x02),
            template.get('white_balance', 0x00),
            template.get('focus_mode', 0x01),
            template.get('metering_mode', 0x03),
            template.get('drive_mode', 0x01),
            template.get('flash_mode', 0x00)
        ]

        # 品牌特定设置
        if camera_make.upper() == 'SONY':
            settings.extend([
                template.get('picture_effect', 0x00),
                template.get('creative_style', 0x01),
                template.get('contrast', 0x00),
                template.get('saturation', 0x00),
                template.get('sharpness', 0x00)
            ])
        elif camera_make.upper() == 'Canon':
            settings.extend([
                template.get('picture_style', 0x01),
                template.get('contrast', 0x00),
                template.get('saturation', 0x00),
                template.get('sharpness', 0x00),
                template.get('color_tone', 0x00)
            ])
        elif camera_make.upper() == 'NIKON':
            settings.extend([
                template.get('picture_control', 0x01),
                template.get('contrast', 0x00),
                template.get('saturation', 0x00),
                template.get('sharpness', 0x00),
                template.get('hue', 0x00)
            ])

        # 打包设置
        for setting in settings:
            parts.append(struct.pack('<B', setting))

        # 4. 拍摄参数
        shooting_params = [
            template.get('iso', 100),
            template.get('exposure_compensation', 0),
            template.get('focal_length', 50),
            template.get('aperture', 18),
            template.get('shutter_speed', 125)
        ]

        for param in shooting_params:
            parts.append(struct.pack('<H', param))

        # 5. 序列号和固件版本
        serial = template.get('serial_number', '1234567890').encode('utf-8')
        firmware = template.get('firmware_version', '1.00').encode('utf-8')

        # 添加长度前缀
        parts.append(struct.pack('<B', len(serial)))
        parts.append(serial)
        parts.append(struct.pack('<B', len(firmware)))
        parts.append(firmware)

        # 6. AI生成信息（如果有）
        if 'ai_generation_info' in template:
            ai_info = template['ai_generation_info']
            ai_json = json.dumps(ai_info, ensure_ascii=False).encode('utf-8')
            parts.append(b'AIINFO')
            parts.append(struct.pack('<I', len(ai_json)))
            parts.append(ai_json)

        # 7. 相机型号（如果有）
        if 'camera_model' in template:
            model = template['camera_model']
            parts.append(b'MODEL')
            parts.append(struct.pack('<B', len(model)))
            parts.append(model)

        # 合并所有部分
        makernotes = b''.join(parts)

        return makernotes

    def parse_makernotes(self, data: bytes, camera_make: str) -> Dict[str, Any]:
        """
        解析MakerNotes数据（简化版）

        注意：真实解析需要厂商特定知识
        """
        result = {
            'camera_make': camera_make,
            'data_length': len(data),
            'parsed_data': {}
        }

        try:
            # 检查头部标识符
            for maker_id in MAKER_IDENTIFIERS.values():
                if data.startswith(maker_id):
                    result['header_match'] = True
                    result['identified_make'] = maker_id.decode('utf-8').strip('\0')
                    break
            else:
                result['header_match'] = False

            # 尝试提取基本信息
            if len(data) >= 10:
                # 前4-5字节是头部，然后是版本
                header_end = data.find(b'\0')
                if header_end > 0 and header_end + 2 < len(data):
                    version = struct.unpack('<H', data[header_end+1:header_end+3])[0]
                    result['parsed_data']['version'] = f"0x{version:04X}"

            # 查找AI信息
            if b'AIINFO' in data:
                ai_start = data.find(b'AIINFO') + 6
                if ai_start + 4 < len(data):
                    ai_length = struct.unpack('<I', data[ai_start:ai_start+4])[0]
                    if ai_start + 4 + ai_length <= len(data):
                        ai_json = data[ai_start+4:ai_start+4+ai_length]
                        try:
                            ai_info = json.loads(ai_json.decode('utf-8'))
                            result['parsed_data']['ai_generation_info'] = ai_info
                        except:
                            result['parsed_data']['ai_generation_info'] = '无法解析'

        except Exception as e:
            result['parse_error'] = str(e)

        return result

    def generate_makernotes_for_camera_profile(
        self,
        camera_profile: Dict[str, Any],
        shooting_params: Optional[Dict[str, Any]] = None
    ) -> bytes:
        """根据相机配置文件生成MakerNotes"""
        camera_make = camera_profile.get('make', 'SONY')
        camera_model = camera_profile.get('model', '')

        # 从配置文件中获取MakerNotes模板
        makernotes_template = camera_profile.get('makernotes_template', {})

        # 合并模板
        base_template = self.templates.get(camera_make.upper(), self.templates['SONY']).copy()
        base_template.update(makernotes_template)

        # 生成MakerNotes
        makernotes = self.generate_makernotes(
            camera_make=camera_make,
            camera_model=camera_model,
            shooting_params=shooting_params,
            ai_generation_info=None,  # 不在相机配置中包含AI信息
            include_ai_info=False
        )

        return makernotes

    def create_ai_makernotes(
        self,
        ai_model: str = "Stable Diffusion 3.0",
        prompt: str = "",
        seed: Optional[int] = None,
        steps: int = 50,
        cfg_scale: float = 7.5,
        width: int = 1024,
        height: int = 1024
    ) -> Dict[str, Any]:
        """创建专门的AI生成MakerNotes信息"""
        ai_info = {
            'ai_model': ai_model,
            'ai_version': '3.0',
            'generation_date': datetime.now().isoformat(),
            'prompt': prompt[:500],  # 限制长度
            'seed': seed or random.randint(1, 2**32 - 1),
            'steps': steps,
            'cfg_scale': cfg_scale,
            'sampler': 'DPM++ 2M Karras',
            'width': width,
            'height': height,
            'guidance_rescale': 0.7,
            'clip_skip': 2,
            'hires_upscale': 1.5,
            'hires_steps': 20,
            'denoising_strength': 0.7,
            'note': 'This image was AI-generated and converted to simulated RAW format.'
        }

        return ai_info


def test_makernotes_generator():
    """测试MakerNotes生成器"""
    generator = MakerNotesGenerator()

    print("=== MakerNotes生成器测试 ===\n")

    # 测试不同品牌的MakerNotes生成
    test_cameras = [
        ('SONY', 'ILCE-7M4'),
        ('Canon', 'EOS R5'),
        ('NIKON', 'Z 7II'),
        ('FUJIFILM', 'X-T4')
    ]

    shooting_params = {
        'iso': 200,
        'focal_length': 85,
        'aperture': 1.8,
        'shutter_speed': 1/250,
        'white_balance': 'daylight',
        'exposure_compensation': 0
    }

    ai_info = generator.create_ai_makernotes(
        prompt="A beautiful landscape at sunset, photorealistic",
        seed=1234567890
    )

    print("1. 生成不同品牌的MakerNotes:")
    for make, model in test_cameras:
        makernotes = generator.generate_makernotes(
            camera_make=make,
            camera_model=model,
            shooting_params=shooting_params,
            ai_generation_info=ai_info
        )
        print(f"   {make} {model}: {len(makernotes)} 字节")
        print(f"     头部: {makernotes[:10].hex(' ')}...")

        # 测试解析
        parsed = generator.parse_makernotes(makernotes, make)
        print(f"     解析: 头部匹配={parsed.get('header_match', False)}")
        if 'ai_generation_info' in parsed.get('parsed_data', {}):
            print(f"     包含AI信息: 模型={parsed['parsed_data']['ai_generation_info'].get('ai_model', '未知')}")

    print("\n2. 测试相机配置文件生成:")
    # 加载相机配置文件
    import json
    import os

    # 创建测试相机配置文件
    test_profile = {
        'make': 'SONY',
        'model': 'ILCE-7M4',
        'makernotes_template': {
            'header': b'SONY\0',
            'version': 0x0100,
            'firmware': '1.10',
            'serial_number': 'TEST123456'
        }
    }

    makernotes_from_profile = generator.generate_makernotes_for_camera_profile(
        test_profile, shooting_params
    )
    print(f"   从配置文件生成: {len(makernotes_from_profile)} 字节")

    print("\n3. AI信息生成测试:")
    ai_info_detailed = generator.create_ai_makernotes(
        ai_model="Midjourney v6",
        prompt="A futuristic city with flying cars, cyberpunk style, neon lights, 8k resolution",
        seed=987654321,
        steps=75,
        cfg_scale=8.0,
        width=2048,
        height=1152
    )

    print(f"   AI模型: {ai_info_detailed['ai_model']}")
    print(f"   提示词长度: {len(ai_info_detailed['prompt'])} 字符")
    print(f"   种子: {ai_info_detailed['seed']}")
    print(f"   步骤: {ai_info_detailed['steps']}")
    print(f"   尺寸: {ai_info_detailed['width']}x{ai_info_detailed['height']}")

    print("\n4. MakerNotes结构分析:")
    # 生成示例并分析
    example = generator.generate_makernotes('SONY', 'ILCE-7M4', shooting_params)
    print(f"   示例大小: {len(example)} 字节")
    print(f"   十六进制预览: {example[:20].hex(' ')}...")

    # 检查关键部分
    if example.startswith(b'SONY'):
        print("   ✓ 头部标识符正确")
    else:
        print("   ✗ 头部标识符不正确")

    # 检查AI信息
    if b'AIINFO' in example:
        print("   ✓ 包含AI信息标记")
    else:
        print("   ✗ 未找到AI信息标记")

    print("\n5. 错误处理测试:")
    try:
        # 测试无效输入
        invalid = generator.generate_makernotes('UNKNOWN', None, None)
        print(f"   未知品牌处理: {len(invalid)} 字节生成")
    except Exception as e:
        print(f"   错误: {e}")

    print("\nMakerNotes生成器测试完成！")


def create_makernotes_templates():
    """创建MakerNotes模板文件"""
    generator = MakerNotesGenerator()

    # 创建模板目录
    import os
    template_dir = "profiles/makernotes_templates"
    os.makedirs(template_dir, exist_ok=True)

    # 保存各品牌模板
    for make, template in GENERIC_MAKERNOTES_TEMPLATES.items():
        # 转换为可序列化格式
        serializable = {}
        for key, value in template.items():
            if isinstance(value, bytes):
                serializable[key] = value.hex()
            else:
                serializable[key] = value

        file_path = os.path.join(template_dir, f"{make.lower()}_template.json")
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(serializable, f, indent=2, ensure_ascii=False)

        print(f"已创建模板: {file_path}")

    # 创建AI信息模板
    ai_template = generator.create_ai_makernotes()
    ai_template_path = os.path.join(template_dir, "ai_generation_template.json")
    with open(ai_template_path, 'w', encoding='utf-8') as f:
        json.dump(ai_template, f, indent=2, ensure_ascii=False)

    print(f"已创建AI模板: {ai_template_path}")

    return template_dir


if __name__ == "__main__":
    test_makernotes_generator()
    print("\n" + "="*50 + "\n")
    print("创建MakerNotes模板文件...")
    template_dir = create_makernotes_templates()
    print(f"模板文件已保存到: {template_dir}")