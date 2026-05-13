#!/usr/bin/env python3
"""
AI图像转DNG工具演示
"""

import os
import sys
import tempfile

# 添加 src 目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))

# 依赖检查
try:
    import numpy as np
    from PIL import Image
except ImportError as e:
    print(f"[错误] 缺少依赖: {e}")
    print()
    print(f"当前 Python: {sys.executable}")
    print(f"请运行: pip install -r requirements.txt")
    sys.exit(1)

from main.converter import AIToDNGConverter


def main():
    print("=" * 60)
    print("AI图像转DNG工具演示")
    print("=" * 60)

    # 创建测试图像
    print("\n1. 创建测试图像...")
    with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp:
        test_image_path = tmp.name
        img = Image.new('RGB', (800, 600), color='skyblue')

        # 添加一些简单图形
        from PIL import ImageDraw
        draw = ImageDraw.Draw(img)
        draw.rectangle([100, 100, 300, 300], fill='lightgreen')
        draw.ellipse([400, 200, 600, 400], fill='salmon')

        img.save(test_image_path, 'JPEG', quality=95)
        print(f"   测试图像已创建: {test_image_path}")
        print(f"   图像尺寸: 800x600 像素")

    # 创建输出目录
    output_dir = 'demo_output'
    os.makedirs(output_dir, exist_ok=True)

    try:
        # 创建转换器
        print("\n2. 创建AI图像转DNG转换器...")
        converter = AIToDNGConverter()
        print("   转换器已初始化")
        print(f"   相机数据库: {len(converter.camera_db.cameras)} 台相机")
        print(f"   场景预设: {len(converter.camera_db.scenes)} 个预设")

        # 分析图像
        print("\n3. 分析图像内容...")
        analysis = converter.analyze_image(test_image_path)
        print(f"   检测到的场景: {', '.join(analysis['detected_scenes'])}")
        print(f"   推断光照条件: {analysis['inferred_light']}")
        print(f"   推断运动类型: {analysis['inferred_motion']}")

        # 生成元数据（自动模式）
        print("\n4. 生成逼真的元数据（自动模式）...")
        metadata = converter.generate_metadata(analysis, mode="auto")

        camera = metadata['camera']
        params = metadata['shooting_parameters']

        print(f"   选择的相机: {camera.get('make', '未知')} {camera.get('model', '未知')}")
        print(f"   拍摄参数:")
        print(f"     - 焦距: {params.get('focal_length', 0)}mm")
        print(f"     - 光圈: f/{params.get('aperture', 0)}")
        print(f"     - 快门: 1/{int(1/params.get('shutter_speed', 1))}秒")
        print(f"     - ISO: {params.get('iso', 0)}")
        print(f"     - 曝光值: {params.get('ev', 0):.1f} EV")

        # 转换图像
        print("\n5. 转换图像为DNG格式...")
        output_path = os.path.join(output_dir, "demo_output.dng")

        result = converter.convert_image(
            test_image_path,
            output_path,
            mode="auto",
            save_metadata=True
        )

        if result['success']:
            print(f"   [OK] 转换成功!")
            print(f"   输出文件: {result['output_path']}")
            print(f"   文件大小: {os.path.getsize(result['output_path'])} 字节")

            if 'metadata_path' in result:
                print(f"   元数据文件: {result['metadata_path']}")
                metadata_size = os.path.getsize(result['metadata_path'])
                print(f"   元数据大小: {metadata_size} 字节")

            # 显示统计
            print(f"   注入标签数: {result.get('file_info', {}).get('tags_injected', '未知')}")
            print(f"   DNG版本: {result.get('file_info', {}).get('dng_version', '未知')}")
        else:
            print(f"   ✗ 转换失败: {result.get('error', '未知错误')}")

        # 专业模式演示
        print("\n6. 专业模式演示...")
        manual_params = {
            'camera': 'sony_a7iv',
            'focal_length': 85,
            'aperture': 1.8,
            'shutter_speed': 1/250,
            'iso': 200,
            'ai_model': 'Stable Diffusion 3.0',
            'prompt': 'A beautiful portrait with soft lighting, photorealistic'
        }

        manual_metadata = converter.generate_metadata(
            analysis,
            mode="manual",
            user_params=manual_params
        )

        manual_camera = manual_metadata['camera']
        manual_params_out = manual_metadata['shooting_parameters']

        print(f"   手动选择相机: {manual_camera.get('make', '未知')} {manual_camera.get('model', '未知')}")
        print(f"   手动参数:")
        print(f"     - 焦距: {manual_params_out.get('focal_length', 0)}mm")
        print(f"     - 光圈: f/{manual_params_out.get('aperture', 0)}")
        print(f"     - 快门: 1/{int(1/manual_params_out.get('shutter_speed', 1))}秒")
        print(f"     - ISO: {manual_params_out.get('iso', 0)}")

        # 批量转换演示（模拟）
        print("\n7. 批量转换演示...")
        print("   批量功能支持:")
        print("     - 处理整个目录的图像文件")
        print("     - 自动为每张图像生成不同的参数")
        print("     - 保持参数合理性和一致性")
        print("     - 生成详细的转换报告")

        # 工具功能总结
        print("\n8. 工具功能总结:")
        features = [
            "[OK] 支持Linear DNG和Bayer DNG格式",
            "[OK] 自动生成逼真的摄影参数",
            "[OK] 包含2015-2025年间中高端相机数据库",
            "[OK] 智能场景分析和参数适配",
            "[OK] 支持普通模式、专业模式和交互模式",
            "[OK] 注入厂商私有数据(MakerNotes)",
            "[OK] 嵌入AI生成信息",
            "[OK] 批量处理支持",
            "[OK] 完整的元数据导出"
        ]

        for feature in features:
            print(f"   {feature}")

        print("\n" + "=" * 60)
        print("演示完成!")
        print(f"输出文件保存在: {output_dir}")
        print("=" * 60)

        # 使用说明
        print("\n使用说明:")
        print("  命令行使用:")
        print("    ai2dng normal input.jpg -o output.dng")
        print("    ai2dng pro input.jpg --camera sony_a7iv --focal-length 85")
        print("    ai2dng interactive input.jpg")
        print("    ai2dng list-cameras")
        print("\n  Python API使用:")
        print("    from src.main.converter import AIToDNGConverter")
        print("    converter = AIToDNGConverter()")
        print("    result = converter.convert_image('input.jpg', 'output.dng')")

    finally:
        # 清理测试图像
        if os.path.exists(test_image_path):
            os.unlink(test_image_path)
            print(f"\n清理: 已删除测试图像 {test_image_path}")

    print("\n演示结束。感谢使用AI图像转DNG工具！")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n演示被用户中断")
    except Exception as e:
        print(f"\n演示出错: {e}")
        import traceback
        traceback.print_exc()