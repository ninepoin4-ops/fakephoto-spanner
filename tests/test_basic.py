"""
基本测试
"""

import os
import sys
import tempfile
import numpy as np
from PIL import Image

# 添加项目根目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.converters.bayer_dng import rgb_to_bayer
from src.converters.linear_dng import create_linear_dng
from src.metadata.camera_database import CameraDatabase
from src.metadata.depth_of_field import DepthOfFieldGenerator
from src.metadata.motion_blur import MotionBlurGenerator, MotionType
from src.metadata.exposure_logic import ExposureLogicGenerator
from src.metadata.makernotes import MakerNotesGenerator
from src.main.converter import AIToDNGConverter


def test_bayer_conversion():
    """测试拜耳阵列转换"""
    print("测试拜耳阵列转换...")

    # 创建测试图像
    test_image = np.random.rand(100, 100, 3).astype(np.float32)

    # 测试不同CFA模式
    for pattern in ['RGGB', 'BGGR', 'GRBG', 'GBRG']:
        bayer = rgb_to_bayer(test_image, pattern, 14)
        assert bayer.shape == (100, 100)
        assert bayer.dtype in [np.uint8, np.uint16, np.uint32]
        print(f"  {pattern}: 通过")

    print("拜耳转换测试完成")


def test_camera_database():
    """测试相机数据库"""
    print("测试相机数据库...")

    db = CameraDatabase()

    # 测试获取相机
    cameras = db.list_all_cameras()
    assert len(cameras) >= 6  # 至少6台相机

    # 测试随机相机
    random_cam = db.get_random_camera()
    assert 'make' in random_cam
    assert 'model' in random_cam

    # 测试按年份筛选
    recent_cams = db.get_cameras_by_year_range(2020, 2025)
    assert len(recent_cams) > 0

    print(f"相机数据库测试完成: {len(cameras)} 台相机")


def test_dof_generator():
    """测试景深生成器"""
    print("测试景深生成器...")

    generator = DepthOfFieldGenerator()

    # 测试不同场景类型
    test_scenes = ['portrait', 'landscape', 'macro', 'street']

    for scene in test_scenes:
        params = generator.generate_dof_parameters(scene_type=scene)
        assert 'focal_length_mm' in params
        assert 'aperture_fnumber' in params
        assert 'subject_distance_m' in params
        print(f"  {scene}: 焦距{params['focal_length_mm']}mm, "
              f"光圈f/{params['aperture_fnumber']}")

    print("景深生成器测试完成")


def test_motion_blur_generator():
    """测试动态模糊生成器"""
    print("测试动态模糊生成器...")

    generator = MotionBlurGenerator()

    # 测试运动类型检测
    test_descriptions = [
        ("风景照片", MotionType.STATIC),
        ("跑步的人", MotionType.MODERATE_MOVEMENT),
        ("赛车比赛", MotionType.FAST_MOVEMENT),
        ("流水慢门", MotionType.SLOW_MOVEMENT)
    ]

    for desc, expected_type in test_descriptions:
        detected = generator.detect_motion_type(desc)
        print(f"  '{desc}' -> {detected.value} (期望: {expected_type.value})")

    # 测试快门速度生成
    for motion in [MotionType.STATIC, MotionType.FAST_MOVEMENT]:
        shutter, desc = generator.generate_shutter_speed(motion, 50, "freeze")
        assert shutter > 0
        print(f"  {motion.value}: {desc}")

    print("动态模糊生成器测试完成")


def test_exposure_generator():
    """测试曝光生成器"""
    print("测试曝光生成器...")

    generator = ExposureLogicGenerator()

    # 测试光照条件检测
    test_cases = [
        ("正午海滩", "bright_sun"),
        ("阴天风景", "cloudy"),
        ("室内人像", "indoor_day"),
        ("城市夜景", "night_city")
    ]

    for scene, expected_condition in test_cases:
        condition = generator.detect_light_condition(scene)
        print(f"  '{scene}' -> {condition.value}")

    # 测试曝光参数生成
    params = generator.generate_exposure_parameters("海滩人像", "noon", "sunny")
    assert 'target_ev' in params
    assert 'exposure_options' in params
    assert len(params['exposure_options']) > 0

    print(f"曝光生成器测试完成: EV{params['target_ev']:.1f}")


def test_makernotes_generator():
    """测试MakerNotes生成器"""
    print("测试MakerNotes生成器...")

    generator = MakerNotesGenerator()

    # 测试不同品牌的MakerNotes生成
    test_brands = ['SONY', 'Canon', 'NIKON']

    for brand in test_brands:
        makernotes = generator.generate_makernotes(
            camera_make=brand,
            camera_model="Test Model",
            shooting_params={'iso': 100, 'focal_length': 50}
        )
        assert len(makernotes) > 0
        print(f"  {brand}: {len(makernotes)} 字节")

    # 测试AI信息生成
    ai_info = generator.create_ai_makernotes(
        prompt="测试图像",
        seed=12345
    )
    assert 'ai_model' in ai_info
    assert 'seed' in ai_info

    print("MakerNotes生成器测试完成")


def test_main_converter():
    """测试主转换器"""
    print("测试主转换器...")

    # 创建测试图像
    with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp:
        test_image_path = tmp.name
        img = Image.new('RGB', (800, 600), color='skyblue')
        img.save(test_image_path, 'JPEG')

    try:
        # 创建转换器
        converter = AIToDNGConverter()

        # 测试图像分析
        analysis = converter.analyze_image(test_image_path)
        assert 'detected_scenes' in analysis

        # 测试元数据生成
        metadata = converter.generate_metadata(analysis, mode="auto")
        assert 'camera' in metadata
        assert 'shooting_parameters' in metadata

        print(f"  相机: {metadata['camera'].get('make')} {metadata['camera'].get('model')}")
        print(f"  参数: 焦距{metadata['shooting_parameters'].get('focal_length', 0)}mm, "
              f"光圈f/{metadata['shooting_parameters'].get('aperture', 0)}, "
              f"ISO{metadata['shooting_parameters'].get('iso', 0)}")

        # 测试转换（简化版，不实际生成文件）
        print("  转换测试: 跳过实际文件生成")

        print("主转换器测试完成")

    finally:
        # 清理
        if os.path.exists(test_image_path):
            os.unlink(test_image_path)


def run_all_tests():
    """运行所有测试"""
    print("=" * 60)
    print("开始运行AI图像转DNG工具测试套件")
    print("=" * 60)

    tests = [
        test_bayer_conversion,
        test_camera_database,
        test_dof_generator,
        test_motion_blur_generator,
        test_exposure_generator,
        test_makernotes_generator,
        test_main_converter,
    ]

    passed = 0
    failed = 0

    for test_func in tests:
        try:
            test_func()
            passed += 1
        except Exception as e:
            failed += 1
            print(f"  ✗ 测试失败: {test_func.__name__} - {e}")
            import traceback
            traceback.print_exc()

    print("=" * 60)
    print(f"测试完成: {passed} 通过, {failed} 失败")
    print("=" * 60)

    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
