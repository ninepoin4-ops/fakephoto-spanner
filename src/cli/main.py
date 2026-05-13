"""
命令行界面主模块
支持普通模式和专业模式
"""

import os
import sys
import json
import argparse
from typing import Optional, List, Dict, Any
import tempfile

# 确保 src 目录在导入路径中（同时支持直接运行和 pip install）
_src_path = os.path.join(os.path.dirname(__file__), '..')
if _src_path not in sys.path:
    sys.path.insert(0, _src_path)

from main.converter import AIToDNGConverter


class CLI:
    """命令行界面"""

    def __init__(self):
        self.converter = None
        self.config_path = None

    def load_config(self, config_path: Optional[str] = None) -> bool:
        """加载配置"""
        if config_path and os.path.exists(config_path):
            self.config_path = config_path
        else:
            # 查找默认配置文件
            default_paths = [
                'config.json',
                os.path.join(os.path.dirname(__file__), '..', 'config.json'),
                os.path.expanduser('~/.ai2dng/config.json')
            ]

            for path in default_paths:
                if os.path.exists(path):
                    self.config_path = path
                    break

        try:
            self.converter = AIToDNGConverter(self.config_path)
            if self.config_path:
                print(f"已加载配置文件: {self.config_path}")
            return True
        except Exception as e:
            print(f"加载配置失败: {e}")
            return False

    def run_normal_mode(self, args):
        """普通模式：自动生成所有参数"""
        if not self.load_config(args.config):
            print("使用默认配置继续...")
            self.converter = AIToDNGConverter()

        if os.path.isdir(args.input):
            # 批量转换
            input_files = self._get_image_files(args.input)
            if not input_files:
                print(f"在目录中未找到图像文件: {args.input}")
                return

            print(f"找到 {len(input_files)} 个图像文件")
            print("模式: 普通模式（自动生成参数）")

            results = self.converter.batch_convert(
                input_files,
                args.output,
                mode="auto"
            )

            self._print_batch_summary(results)

        else:
            # 单文件转换
            if not os.path.exists(args.input):
                print(f"文件不存在: {args.input}")
                return

            print("模式: 普通模式（自动生成参数）")
            print(f"输入文件: {args.input}")

            result = self.converter.convert_image(
                args.input,
                args.output,
                mode="auto",
                save_metadata=True
            )

            self._print_single_result(result)

    def run_professional_mode(self, args):
        """专业模式：用户指定参数"""
        if not self.load_config(args.config):
            print("使用默认配置继续...")
            self.converter = AIToDNGConverter()

        # 收集用户参数
        user_params = {}

        # 相机选择
        if args.camera:
            user_params['camera'] = args.camera

        # 拍摄参数
        if args.focal_length:
            user_params['focal_length'] = args.focal_length
        if args.aperture:
            user_params['aperture'] = args.aperture
        if args.shutter_speed:
            user_params['shutter_speed'] = self._parse_shutter_speed(args.shutter_speed)
        if args.iso:
            user_params['iso'] = args.iso
        if args.white_balance:
            user_params['white_balance'] = args.white_balance

        # AI生成信息
        if args.ai_model:
            user_params['ai_model'] = args.ai_model
        if args.prompt:
            user_params['prompt'] = args.prompt
        if args.seed:
            user_params['seed'] = args.seed

        # 场景预设
        if args.scene_preset:
            user_params['scene_preset'] = args.scene_preset

        if os.path.isdir(args.input):
            # 批量转换
            input_files = self._get_image_files(args.input)
            if not input_files:
                print(f"在目录中未找到图像文件: {args.input}")
                return

            print(f"找到 {len(input_files)} 个图像文件")
            print("模式: 专业模式（用户指定参数）")
            print(f"参数: {json.dumps(user_params, indent=2, ensure_ascii=False)}")

            results = self.converter.batch_convert(
                input_files,
                args.output,
                mode="manual" if user_params else "mixed",
                user_params=user_params
            )

            self._print_batch_summary(results)

        else:
            # 单文件转换
            if not os.path.exists(args.input):
                print(f"文件不存在: {args.input}")
                return

            print("模式: 专业模式（用户指定参数）")
            print(f"输入文件: {args.input}")
            print(f"参数: {json.dumps(user_params, indent=2, ensure_ascii=False)}")

            result = self.converter.convert_image(
                args.input,
                args.output,
                mode="manual" if user_params else "mixed",
                user_params=user_params,
                save_metadata=True
            )

            self._print_single_result(result)

    def run_interactive_mode(self, args):
        """交互模式：逐步询问参数"""
        if not self.load_config(args.config):
            print("使用默认配置继续...")
            self.converter = AIToDNGConverter()

        print("=== AI图像转DNG交互模式 ===\n")

        # 获取输入文件
        input_path = args.input
        if not input_path or not os.path.exists(input_path):
            input_path = input("请输入图像文件路径: ").strip()
            if not os.path.exists(input_path):
                print("文件不存在")
                return

        # 分析图像
        print(f"\n分析图像: {input_path}")
        analysis = self.converter.analyze_image(input_path)
        print(f"检测到的场景: {', '.join(analysis.get('detected_scenes', []))}")
        print(f"推断光照: {analysis.get('inferred_light', '未知')}")
        print(f"推断运动: {analysis.get('inferred_motion', '未知')}")

        # 选择模式
        print("\n选择模式:")
        print("  1. 自动模式（推荐）")
        print("  2. 手动模式")
        print("  3. 混合模式（自动+手动调整）")

        mode_choice = input("请选择 (1-3, 默认为1): ").strip()
        if mode_choice == '2':
            mode = "manual"
        elif mode_choice == '3':
            mode = "mixed"
        else:
            mode = "auto"

        user_params = {}

        if mode in ["manual", "mixed"]:
            print("\n=== 手动参数设置 ===")

            # 相机选择
            print("\n可用相机:")
            cameras = self.converter.camera_db.list_all_cameras()
            for i, cam_id in enumerate(cameras[:10], 1):  # 显示前10个
                camera = self.converter.camera_db.get_camera(cam_id)
                print(f"  {i}. {camera.get('make', '未知')} {camera.get('model', '未知')}")

            print(f"  ... 共 {len(cameras)} 个相机")
            cam_choice = input(f"选择相机 (1-{min(10, len(cameras))}, 或输入ID, 回车自动选择): ").strip()

            if cam_choice:
                if cam_choice.isdigit():
                    idx = int(cam_choice) - 1
                    if 0 <= idx < len(cameras):
                        user_params['camera'] = cameras[idx]
                else:
                    user_params['camera'] = cam_choice

            # 拍摄参数
            print("\n拍摄参数 (留空使用自动推荐):")
            focal = input("焦距 (mm, 如 50): ").strip()
            if focal:
                user_params['focal_length'] = float(focal)

            aperture = input("光圈 (f值, 如 1.8): ").strip()
            if aperture:
                user_params['aperture'] = float(aperture)

            shutter = input("快门速度 (如 1/125 或 0.5): ").strip()
            if shutter:
                user_params['shutter_speed'] = self._parse_shutter_speed(shutter)

            iso = input("ISO (如 100): ").strip()
            if iso:
                user_params['iso'] = int(iso)

            # AI信息
            print("\nAI生成信息:")
            prompt = input("生成提示词 (可选): ").strip()
            if prompt:
                user_params['prompt'] = prompt

            seed = input("种子 (可选): ").strip()
            if seed:
                user_params['seed'] = int(seed)

        # 生成预览
        print(f"\n生成元数据预览...")
        metadata = self.converter.generate_metadata(analysis, mode, user_params)

        print("\n=== 生成的参数预览 ===")
        print(f"相机: {metadata['camera'].get('make', '未知')} {metadata['camera'].get('model', '未知')}")
        print(f"焦距: {metadata['shooting_parameters'].get('focal_length', 0)}mm")
        print(f"光圈: f/{metadata['shooting_parameters'].get('aperture', 0)}")
        print(f"快门: 1/{int(1/metadata['shooting_parameters'].get('shutter_speed', 1))}秒")
        print(f"ISO: {metadata['shooting_parameters'].get('iso', 0)}")

        # 确认转换
        confirm = input("\n是否开始转换? (y/n, 默认为y): ").strip().lower()
        if confirm and confirm not in ['y', 'yes', '是']:
            print("转换已取消")
            return

        # 执行转换
        output_path = args.output
        if not output_path:
            base_name = os.path.splitext(os.path.basename(input_path))[0]
            output_dir = self.converter.config.get('output_directory', 'output')
            output_path = os.path.join(output_dir, f"{base_name}.dng")

        print(f"\n开始转换...")
        result = self.converter.convert_image(
            input_path,
            output_path,
            mode,
            user_params,
            save_metadata=True
        )

        self._print_single_result(result)

    def run_list_cameras(self, args):
        """列出所有可用相机"""
        if not self.load_config(args.config):
            self.converter = AIToDNGConverter()

        cameras = self.converter.camera_db.list_all_cameras()
        print(f"可用相机 ({len(cameras)} 台):\n")

        for cam_id in cameras:
            camera = self.converter.camera_db.get_camera(cam_id)
            make = camera.get('make', '未知')
            model = camera.get('model', '未知')
            year = camera.get('year', '未知')
            sensor = camera.get('sensor', {})
            megapixels = sensor.get('megapixels', 0)

            print(f"  {cam_id}:")
            print(f"    品牌: {make}")
            print(f"    型号: {model}")
            print(f"    年份: {year}")
            print(f"    传感器: {megapixels}MP")
            print()

    def run_list_scenes(self, args):
        """列出所有场景预设"""
        if not self.load_config(args.config):
            self.converter = AIToDNGConverter()

        scenes = self.converter.camera_db.list_all_scenes()
        print(f"可用场景预设 ({len(scenes)} 个):\n")

        for scene_id in scenes:
            scene = self.converter.camera_db.get_scene_preset(scene_id)
            description = scene.get('description', '未知')
            applications = scene.get('suitable_for', [])

            print(f"  {scene_id}:")
            print(f"    描述: {description}")
            print(f"    适用: {', '.join(applications)}")
            print()

    def run_test(self, args):
        """运行测试"""
        from main.converter import test_converter
        test_converter()

    def _get_image_files(self, directory: str) -> List[str]:
        """获取目录中的所有图像文件"""
        extensions = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif', '.webp']
        files = []

        for root, _, filenames in os.walk(directory):
            for filename in filenames:
                if any(filename.lower().endswith(ext) for ext in extensions):
                    files.append(os.path.join(root, filename))

        return files

    def _parse_shutter_speed(self, shutter_str: str) -> float:
        """解析快门速度字符串"""
        shutter_str = shutter_str.strip()

        if '/' in shutter_str:
            # 分数形式: "1/125"
            parts = shutter_str.split('/')
            if len(parts) == 2:
                try:
                    numerator = float(parts[0])
                    denominator = float(parts[1])
                    return numerator / denominator
                except:
                    pass

        # 小数形式
        try:
            return float(shutter_str)
        except:
            return 1/125  # 默认值

    def _print_single_result(self, result: Dict[str, Any]):
        """打印单文件转换结果"""
        print("\n" + "="*50)
        if result['success']:
            print("✓ 转换成功")
            print(f"  输出文件: {result['output_path']}")
            print(f"  文件大小: {os.path.getsize(result['output_path']) if os.path.exists(result['output_path']) else 0} 字节")

            if 'metadata_path' in result:
                print(f"  元数据: {result['metadata_path']}")

            if 'warnings' in result and result['warnings']:
                print(f"  警告: {len(result['warnings'])} 个")
                for warning in result['warnings'][:3]:  # 只显示前3个
                    print(f"    • {warning}")
        else:
            print("✗ 转换失败")
            print(f"  错误: {result.get('error', '未知错误')}")

        print("="*50)

    def _print_batch_summary(self, results: List[Dict[str, Any]]):
        """打印批量转换摘要"""
        print("\n" + "="*50)
        print("批量转换完成")

        success_count = sum(1 for r in results if r['success'])
        fail_count = len(results) - success_count

        print(f"  总计: {len(results)} 个文件")
        print(f"  成功: {success_count}")
        print(f"  失败: {fail_count}")

        if fail_count > 0:
            print("\n失败文件:")
            for result in results:
                if not result['success']:
                    print(f"  • {result['input_path']}: {result.get('error', '未知错误')}")

        # 显示统计
        if self.converter:
            stats = self.converter.get_stats()
            print(f"\n统计信息:")
            print(f"  总转换次数: {stats['total_conversions']}")
            print(f"  历史成功: {stats['successful_conversions']}")
            print(f"  历史失败: {stats['failed_conversions']}")

        print("="*50)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='AI图像转DNG工具 - 将AI生成的图像转换为带有逼真元数据的DNG文件',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 普通模式（自动生成参数）
  ai2dng normal input.jpg -o output.dng

  # 专业模式（指定参数）
  ai2dng pro input.jpg --camera sony_a7iv --focal-length 85 --aperture 1.8

  # 交互模式
  ai2dng interactive input.jpg

  # 批量转换
  ai2dng normal ./images -o ./output

  # 列出可用相机
  ai2dng list-cameras

  # 列出场景预设
  ai2dng list-scenes

  # 运行测试
  ai2dng test
        """
    )

    # 子命令
    subparsers = parser.add_subparsers(dest='command', help='命令')

    # 普通模式
    normal_parser = subparsers.add_parser('normal', help='普通模式：自动生成所有参数')
    normal_parser.add_argument('input', help='输入图像文件或目录')
    normal_parser.add_argument('-o', '--output', help='输出文件或目录')
    normal_parser.add_argument('-c', '--config', help='配置文件路径')

    # 专业模式
    pro_parser = subparsers.add_parser('pro', help='专业模式：用户指定参数')
    pro_parser.add_argument('input', help='输入图像文件或目录')
    pro_parser.add_argument('-o', '--output', help='输出文件或目录')
    pro_parser.add_argument('-c', '--config', help='配置文件路径')
    pro_parser.add_argument('--camera', help='相机型号ID')
    pro_parser.add_argument('--focal-length', type=float, help='焦距 (mm)')
    pro_parser.add_argument('--aperture', type=float, help='光圈值 (f-number)')
    pro_parser.add_argument('--shutter-speed', help='快门速度 (如 "1/125" 或 "0.5")')
    pro_parser.add_argument('--iso', type=int, help='ISO感光度')
    pro_parser.add_argument('--white-balance', help='白平衡设置')
    pro_parser.add_argument('--ai-model', help='AI模型名称')
    pro_parser.add_argument('--prompt', help='AI生成提示词')
    pro_parser.add_argument('--seed', type=int, help='随机种子')
    pro_parser.add_argument('--scene-preset', help='场景预设ID')

    # 交互模式
    interactive_parser = subparsers.add_parser('interactive', help='交互模式：逐步询问参数')
    interactive_parser.add_argument('input', nargs='?', help='输入图像文件')
    interactive_parser.add_argument('-o', '--output', help='输出文件')
    interactive_parser.add_argument('-c', '--config', help='配置文件路径')

    # 列表命令
    list_cameras_parser = subparsers.add_parser('list-cameras', help='列出所有可用相机')
    list_cameras_parser.add_argument('-c', '--config', help='配置文件路径')

    list_scenes_parser = subparsers.add_parser('list-scenes', help='列出所有场景预设')
    list_scenes_parser.add_argument('-c', '--config', help='配置文件路径')

    # 测试命令
    test_parser = subparsers.add_parser('test', help='运行测试')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    cli = CLI()

    try:
        if args.command == 'normal':
            cli.run_normal_mode(args)
        elif args.command == 'pro':
            cli.run_professional_mode(args)
        elif args.command == 'interactive':
            cli.run_interactive_mode(args)
        elif args.command == 'list-cameras':
            cli.run_list_cameras(args)
        elif args.command == 'list-scenes':
            cli.run_list_scenes(args)
        elif args.command == 'test':
            cli.run_test(args)
        else:
            parser.print_help()

    except KeyboardInterrupt:
        print("\n\n操作被用户中断")
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()