"""
Linear DNG转换模块
将RGB图像转换为Linear DNG格式
Linear DNG存储的是去马赛克后的线性RGB数据
"""

import numpy as np
import tifffile
from datetime import datetime
from typing import Tuple, Optional, Dict, Any
import os
import unicodedata


def rgb_to_linear(
    rgb_image: np.ndarray,
    gamma_correction: bool = True
) -> np.ndarray:
    """
    将sRGB图像转换为线性RGB

    参数:
        rgb_image: sRGB图像，值范围[0, 1]
        gamma_correction: 是否应用gamma校正

    返回:
        线性RGB图像，值范围[0, 1]
    """
    if not gamma_correction:
        return rgb_image.copy()

    # sRGB到线性RGB的转换
    # 对于值 <= 0.04045: linear = value / 12.92
    # 对于值 > 0.04045: linear = ((value + 0.055) / 1.055) ** 2.4
    mask = rgb_image <= 0.04045
    linear = np.zeros_like(rgb_image)

    linear[mask] = rgb_image[mask] / 12.92
    linear[~mask] = ((rgb_image[~mask] + 0.055) / 1.055) ** 2.4

    return linear


def linear_to_srgb(
    linear_image: np.ndarray
) -> np.ndarray:
    """
    将线性RGB转换为sRGB

    参数:
        linear_image: 线性RGB图像，值范围[0, 1]

    返回:
        sRGB图像，值范围[0, 1]
    """
    # 线性RGB到sRGB的转换
    mask = linear_image <= 0.0031308
    srgb = np.zeros_like(linear_image)

    srgb[mask] = linear_image[mask] * 12.92
    srgb[~mask] = 1.055 * (linear_image[~mask] ** (1 / 2.4)) - 0.055

    return np.clip(srgb, 0, 1)


def create_linear_dng(
    rgb_image: np.ndarray,
    output_path: str,
    metadata: Optional[Dict[str, Any]] = None,
    bit_depth: int = 16,
    compression: bool = False
) -> Dict[str, Any]:
    """
    从RGB图像创建Linear DNG文件

    参数:
        rgb_image: RGB图像数组，形状为(H, W, 3)，值范围[0, 1]
        output_path: 输出DNG文件路径
        metadata: 可选的元数据字典
        bit_depth: 输出位深度（通常为16）
        compression: 是否使用压缩

    返回:
        包含文件信息的字典
    """
    # 参数验证
    if rgb_image.ndim != 3 or rgb_image.shape[2] != 3:
        raise ValueError("输入图像必须是(H, W, 3)形状的RGB图像")

    H, W, _ = rgb_image.shape

    # 转换到目标空间（可选线性化）
    linear_rgb = rgb_to_linear(rgb_image, gamma_correction=metadata.get('gamma_correction', False))

    # 转换为目标位深度
    max_value = (1 << bit_depth) - 1
    linear_uint = np.clip(linear_rgb * max_value, 0, max_value)

    # 选择合适的数据类型
    if bit_depth <= 8:
        dtype = np.uint8
    elif bit_depth <= 16:
        dtype = np.uint16
    else:
        dtype = np.uint32

    image_data = linear_uint.astype(dtype)

    # 准备元数据
    if metadata is None:
        metadata = {}

    # 基础TIFF/EXIF标签
    exif_tags = {
        256: W,  # ImageWidth
        257: H,  # ImageLength
        258: (bit_depth, bit_depth, bit_depth),  # BitsPerSample
        259: 1 if not compression else 5,  # Compression: 1=none, 5=LZW
        262: 2,  # PhotometricInterpretation: 2=RGB
        277: 3,  # SamplesPerPixel
        284: 1,  # PlanarConfiguration: 1=chunky (RGBRGB...)
        305: metadata.get('software', ''),  # Software
        306: metadata.get('datetime', datetime.now().strftime('%Y:%m:%d %H:%M:%S')),  # DateTime
    }
    if 'lens_model' in metadata:
        exif_tags[42036] = metadata['lens_model']
    if 'maker_note' in metadata and isinstance(metadata['maker_note'], (bytes, bytearray)):
        exif_tags[37500] = metadata['maker_note']

    # 相机信息
    camera_tags = {
        271: metadata.get('make', 'AI Camera Corp.'),  # Make
        272: metadata.get('model', 'AI-Simulated DSLR'),  # Model
        305: metadata.get('software', ''),  # Software
        0xC6A5: metadata.get('body_serial_number', ''),  # BodySerialNumber
        315: metadata.get('artist', ''),  # Artist
        33432: metadata.get('copyright', ''),  # Copyright
    }

    # DNG专用标签
    dng_tags = {
        0xC612: b'\x01\x04\x00\x00',  # DNGVersion 1.4.0.0
        0xC613: b'\x01\x01\x00\x00',  # DNGBackwardVersion 1.1.0.0
        0xC614: metadata.get('unique_camera_model', 'AI-Generated Camera'),  # UniqueCameraModel
        0xC615: metadata.get('localized_camera_model', 'AI-Generated Camera'),  # LocalizedCameraModel
        0xC61A: metadata.get('white_level', max_value),  # WhiteLevel
        0xC61D: metadata.get('calibration_illuminant1', 1),  # CalibrationIlluminant1: Daylight
        0xC61E: metadata.get('calibration_illuminant2', 2),  # CalibrationIlluminant2: Tungsten
        0xC61B: metadata.get('black_level', [0, 0, 0]),  # BlackLevel (per-channel)
        0xC628: metadata.get('as_shot_neutral', [(1, 1), (1, 1), (1, 1)]),  # AsShotNeutral
        0xC621: metadata.get('color_matrix1', [(1, 1), (0, 1), (0, 1),
                                               (0, 1), (1, 1), (0, 1),
                                               (0, 1), (0, 1), (1, 1)]),  # ColorMatrix1 (identity)
        0xC622: metadata.get('color_matrix2', [(1, 1), (0, 1), (0, 1),
                                               (0, 1), (1, 1), (0, 1),
                                               (0, 1), (0, 1), (1, 1)]),  # ColorMatrix2 (identity)
        0xC62A: metadata.get('baseline_exposure', (0, 1)),  # BaselineExposure
        0xC6F2: metadata.get('profile_name', 'sRGB' if not metadata.get('gamma_correction', False) else 'Linear sRGB'),  # ProfileName
    }

    # 拍摄参数
    shooting_tags = {}
    if 'exposure_time' in metadata:
        # 曝光时间以分数形式存储（分子，分母）
        exposure = metadata['exposure_time']
        if isinstance(exposure, tuple) and len(exposure) == 2:
            shooting_tags[33434] = exposure  # ExposureTime
        elif isinstance(exposure, (int, float)):
            # 转换为分数近似值
            from fractions import Fraction
            frac = Fraction(exposure).limit_denominator(10000)
            shooting_tags[33434] = (frac.numerator, frac.denominator)

    if 'f_number' in metadata:
        fnum = metadata['f_number']
        if isinstance(fnum, tuple) and len(fnum) == 2:
            shooting_tags[33437] = fnum  # FNumber
        elif isinstance(fnum, (int, float)):
            # 转换为分数近似值
            from fractions import Fraction
            frac = Fraction(fnum).limit_denominator(100)
            shooting_tags[33437] = (frac.numerator, frac.denominator)

    if 'iso' in metadata:
        shooting_tags[34855] = metadata['iso']  # ISOSpeedRatings
    if 'exposure_program' in metadata:
        shooting_tags[34850] = int(metadata['exposure_program'])

    if 'focal_length' in metadata:
        focal = metadata['focal_length']
        if isinstance(focal, tuple) and len(focal) == 2:
            shooting_tags[37386] = focal  # FocalLength
        elif isinstance(focal, (int, float)):
            shooting_tags[37386] = (int(focal * 100), 100)

    # 合并所有标签
    all_tags = {**exif_tags, **camera_tags, **dng_tags, **shooting_tags}

    def _sanitize_ascii(s: str) -> str:
        try:
            s.encode('ascii')
            return s
        except:
            return s.encode('ascii', errors='ignore').decode('ascii')

    extratags = []
    for tag, value in all_tags.items():
        if isinstance(value, bytes):
            extratags.append((tag, 'B', len(value), value))
        elif isinstance(value, str):
            safe = _sanitize_ascii(value)
            extratags.append((tag, 's', len(safe) + 1, safe + '\0'))
        elif isinstance(value, tuple):
            if tag == 258:
                extratags.append((tag, 'H', len(value), list(value)))
            elif len(value) == 2 and all(isinstance(v, int) for v in value):
                extratags.append((tag, '2I', 1, value))
            else:
                extratags.append((tag, 'I', len(value), list(value)))
        elif isinstance(value, list):
            if all(isinstance(v, int) for v in value):
                extratags.append((tag, 'I', len(value), value))
            elif all(isinstance(v, tuple) and len(v) == 2 and all(isinstance(x, int) for x in v) for v in value):
                # 列表形式的有理数数组（如 ColorMatrix 或 AsShotNeutral）
                flat = []
                for num, den in value:
                    flat.extend([num, den])
                extratags.append((tag, '2I', len(value), flat))
            elif all(isinstance(v, str) for v in value):
                joined = ','.join(_sanitize_ascii(v) for v in value)
                extratags.append((tag, 's', len(joined) + 1, joined + '\0'))
            else:
                str_val = ','.join(str(v) for v in value)
                extratags.append((tag, 's', len(str_val) + 1, str_val + '\0'))
        elif isinstance(value, int):
            extratags.append((tag, 'I', 1, value))
        else:
            try:
                int_val = int(value)
                extratags.append((tag, 'I', 1, int_val))
            except:
                str_val = str(value)
                extratags.append((tag, 's', len(str_val) + 1, str_val + '\0'))

    # ---- exif_overrides (直接注入，保持正确类型码) ----
    if 'exif_overrides' in metadata and isinstance(metadata['exif_overrides'], dict):
        exif_override_map = {
            'ExposureProgram':         (0x8822, 'H'),
            'MeteringMode':            (0x9207, 'H'),
            'LightSource':             (0x9208, 'H'),
            'Flash':                   (0x9209, 'H'),
            'SensingMethod':           (0x9213, 'H'),
            'FileSource':              (0xA300, 'B'),
            'SceneType':               (0xA301, 'B'),
            'CustomRendered':          (0xA401, 'H'),
            'ExposureMode':            (0xA402, 'H'),
            'WhiteBalance':            (0xA403, 'H'),
            'DigitalZoomRatio':        (0xA404, '2I'),
            'FocalLengthIn35mmFilm':   (0xA405, 'H'),
            'SceneCaptureType':        (0xA406, 'H'),
            'GainControl':             (0xA407, 'H'),
            'Contrast':                (0xA408, 'H'),
            'Saturation':              (0xA409, 'H'),
            'Sharpness':               (0xA40A, 'H'),
        }
        for key, (tag, ttype) in exif_override_map.items():
            raw = metadata['exif_overrides'].get(key)
            if raw is not None:
                try:
                    if ttype == 'B':
                        extratags.append((tag, 'B', 1, [int(raw)]))
                    elif ttype == '2I':
                        vi = int(raw)
                        extratags.append((tag, '2I', 1, [vi, 1]))
                    elif ttype == 'H':
                        extratags.append((tag, 'H', 1, [int(raw)]))
                except (ValueError, TypeError):
                    pass

    # 写入DNG文件
    with tifffile.TiffWriter(output_path) as tif:
        tif.write(
            image_data,
            photometric='rgb',
            
            extratags=extratags
        )

    # 返回文件信息
    file_info = {
        'output_path': output_path,
        'image_size': (W, H),
        'bit_depth': bit_depth,
        'compression': 'none' if not compression else 'LZW',
        'file_size': os.path.getsize(output_path),
        'tags_injected': len(all_tags),
        'dng_version': '1.4.0.0'
    }

    return file_info


def load_and_convert_image(
    input_path: str,
    output_path: str,
    **metadata_kwargs
) -> Dict[str, Any]:
    """
    加载图像文件并转换为Linear DNG

    参数:
        input_path: 输入图像路径
        output_path: 输出DNG路径
        **metadata_kwargs: 传递给create_linear_dng的元数据参数

    返回:
        包含转换信息的字典
    """
    from PIL import Image

    # 加载图像
    img = Image.open(input_path)
    if img.mode != 'RGB':
        img = img.convert('RGB')

    # 转换为numpy数组
    rgb_array = np.array(img, dtype=np.float32) / 255.0

    # 创建DNG
    result = create_linear_dng(
        rgb_array,
        output_path,
        metadata=metadata_kwargs
    )

    return result


def test_linear_dng():
    """测试Linear DNG创建功能"""
    import tempfile
    import os

    # 创建测试图像
    H, W = 512, 512
    rgb_test = np.random.rand(H, W, 3).astype(np.float32)

    # 测试元数据
    test_metadata = {
        'make': 'SONY',
        'model': 'ILCE-7M4',
        'software': 'AI to DNG Converter Test',
        'exposure_time': (1, 125),  # 1/125秒
        'f_number': (18, 10),       # f/1.8
        'iso': 100,
        'focal_length': (35, 1),    # 35mm
        'unique_camera_model': 'SONY ILCE-7M4 (Simulated)',
    }

    # 创建临时文件
    with tempfile.NamedTemporaryFile(suffix='.dng', delete=False) as tmp:
        tmp_path = tmp.name

    try:
        # 创建DNG
        result = create_linear_dng(rgb_test, tmp_path, test_metadata)

        print("Linear DNG创建测试:")
        print(f"  输出文件: {result['output_path']}")
        print(f"  图像尺寸: {result['image_size']}")
        print(f"  位深度: {result['bit_depth']}")
        print(f"  文件大小: {result['file_size']} 字节")
        print(f"  注入标签数: {result['tags_injected']}")
        print(f"  DNG版本: {result['dng_version']}")

        # 验证文件存在
        if os.path.exists(tmp_path):
            print(f"  文件验证: 存在，可读")
        else:
            print(f"  文件验证: 失败 - 文件未创建")

    finally:
        # 清理临时文件
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
            print(f"  临时文件已清理")

    print("Linear DNG测试完成！")


if __name__ == "__main__":
    test_linear_dng()
