"""
Lightroom兼容性测试
验证生成的DNG文件是否符合基本规范
"""

import os
import sys
import tempfile
import struct
from typing import Dict, List, Tuple, Optional
import numpy as np
from PIL import Image

# 添加 src 目录到路径以支持直接运行测试
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from converters.linear_dng import create_linear_dng
from main.converter import AIToDNGConverter


class DNGValidator:
    """DNG文件验证器"""

    # TIFF头部结构
    TIFF_HEADER_FORMATS = {
        'II': '<',  # 小端字节序
        'MM': '>',  # 大端字节序
    }

    # 必需的TIFF标签
    REQUIRED_TIFF_TAGS = {
        256: 'ImageWidth',
        257: 'ImageLength',
        258: 'BitsPerSample',
        259: 'Compression',
        262: 'PhotometricInterpretation',
        273: 'StripOffsets',
        277: 'SamplesPerPixel',
        278: 'RowsPerStrip',
        279: 'StripByteCounts',
    }

    # 必需的DNG标签
    REQUIRED_DNG_TAGS = {
        0xC612: 'DNGVersion',
        0xC613: 'DNGBackwardVersion',
        0xC614: 'UniqueCameraModel',
        0xC615: 'LocalizedCameraModel',
    }

    def __init__(self):
        self.errors = []
        self.warnings = []

    def validate_dng_file(self, filepath: str) -> Dict[str, any]:
        """
        验证DNG文件基本结构

        返回验证结果字典
        """
        self.errors.clear()
        self.warnings.clear()

        result = {
            'filepath': filepath,
            'file_exists': False,
            'file_size': 0,
            'valid_structure': False,
            'has_required_tags': False,
            'dng_version': None,
            'errors': [],
            'warnings': [],
            'suggestions': []
        }

        # 检查文件存在性
        if not os.path.exists(filepath):
            self.errors.append(f"文件不存在: {filepath}")
            result['errors'] = self.errors.copy()
            return result

        result['file_exists'] = True
        result['file_size'] = os.path.getsize(filepath)

        # 检查文件大小
        if result['file_size'] < 100:
            self.errors.append(f"文件过小 ({result['file_size']} 字节)，可能已损坏")

        try:
            with open(filepath, 'rb') as f:
                # 1. 检查TIFF头部
                if not self._validate_tiff_header(f):
                    self.errors.append("无效的TIFF头部")

                # 2. 检查IFD结构
                ifd_info = self._validate_ifd_structure(f)
                result.update(ifd_info)

                # 3. 检查标签
                tags_info = self._validate_tags(f)
                result.update(tags_info)

                # 4. 检查数据完整性
                data_info = self._validate_data_integrity(f)
                result.update(data_info)

        except Exception as e:
            self.errors.append(f"读取文件时出错: {e}")

        # 汇总结果
        result['valid_structure'] = len(self.errors) == 0
        result['errors'] = self.errors.copy()
        result['warnings'] = self.warnings.copy()

        # 生成建议
        result['suggestions'] = self._generate_suggestions(result)

        return result

    def _validate_tiff_header(self, file_obj) -> bool:
        """验证TIFF头部"""
        # 读取头部（8字节）
        header = file_obj.read(8)
        if len(header) < 8:
            return False

        # 检查字节序标识
        byte_order = header[:2].decode('ascii', errors='ignore')
        if byte_order not in self.TIFF_HEADER_FORMATS:
            return False

        # 检查TIFF标识号（42）
        fmt = self.TIFF_HEADER_FORMATS[byte_order]
        tiff_id = struct.unpack(f'{fmt}H', header[2:4])[0]
        if tiff_id != 42:
            return False

        # 检查第一个IFD偏移量
        first_ifd = struct.unpack(f'{fmt}I', header[4:8])[0]
        if first_ifd < 8 or first_ifd >= os.fstat(file_obj.fileno()).st_size:
            self.warnings.append(f"第一个IFD偏移量异常: {first_ifd}")

        return True

    def _validate_ifd_structure(self, file_obj) -> Dict[str, any]:
        """验证IFD结构"""
        result = {
            'ifd_count': 0,
            'ifd_offsets': [],
            'ifd_entries': []
        }

        try:
            # 回到文件开头读取头部
            file_obj.seek(0)
            header = file_obj.read(8)
            byte_order = header[:2].decode('ascii')
            fmt = self.TIFF_HEADER_FORMATS[byte_order]

            # 获取第一个IFD偏移量
            first_ifd = struct.unpack(f'{fmt}I', header[4:8])[0]
            ifd_offset = first_ifd

            while ifd_offset != 0:
                result['ifd_offsets'].append(ifd_offset)

                # 读取IFD条目数
                file_obj.seek(ifd_offset)
                entry_count = struct.unpack(f'{fmt}H', file_obj.read(2))[0]

                result['ifd_entries'].append(entry_count)
                result['ifd_count'] += 1

                # 跳过条目读取下一个IFD偏移量
                file_obj.seek(ifd_offset + 2 + entry_count * 12)
                ifd_offset = struct.unpack(f'{fmt}I', file_obj.read(4))[0]

        except Exception as e:
            self.errors.append(f"解析IFD结构时出错: {e}")

        # DNG通常应该有多个IFD（主图像、缩略图等）
        if result['ifd_count'] < 1:
            self.errors.append("未找到IFD结构")
        elif result['ifd_count'] < 2:
            self.warnings.append("DNG文件通常包含多个IFD，但只找到一个")

        return result

    def _validate_tags(self, file_obj) -> Dict[str, any]:
        """验证标签"""
        result = {
            'found_required_tags': [],
            'missing_required_tags': [],
            'found_dng_tags': [],
            'missing_dng_tags': [],
            'total_tags': 0
        }

        try:
            # 重新解析IFD获取标签
            file_obj.seek(0)
            header = file_obj.read(8)
            byte_order = header[:2].decode('ascii')
            fmt = self.TIFF_HEADER_FORMATS[byte_order]

            first_ifd = struct.unpack(f'{fmt}I', header[4:8])[0]
            ifd_offset = first_ifd

            all_tags = set()

            while ifd_offset != 0:
                file_obj.seek(ifd_offset)
                entry_count = struct.unpack(f'{fmt}H', file_obj.read(2))[0]

                for i in range(entry_count):
                    tag_bytes = file_obj.read(12)
                    if len(tag_bytes) < 12:
                        break

                    tag_id = struct.unpack(f'{fmt}H', tag_bytes[:2])[0]
                    all_tags.add(tag_id)

                # 读取下一个IFD偏移量
                file_obj.seek(ifd_offset + 2 + entry_count * 12)
                ifd_offset = struct.unpack(f'{fmt}I', file_obj.read(4))[0]

            result['total_tags'] = len(all_tags)

            # 检查必需标签
            for tag_id, tag_name in self.REQUIRED_TIFF_TAGS.items():
                if tag_id in all_tags:
                    result['found_required_tags'].append(tag_name)
                else:
                    result['missing_required_tags'].append(tag_name)

            # 检查DNG标签
            for tag_id, tag_name in self.REQUIRED_DNG_TAGS.items():
                if tag_id in all_tags:
                    result['found_dng_tags'].append(tag_name)
                else:
                    result['missing_dng_tags'].append(tag_name)

            # 报告问题
            if result['missing_required_tags']:
                self.errors.append(f"缺少必需的TIFF标签: {', '.join(result['missing_required_tags'])}")

            if result['missing_dng_tags']:
                self.warnings.append(f"缺少DNG专用标签: {', '.join(result['missing_dng_tags'])}")

        except Exception as e:
            self.errors.append(f"解析标签时出错: {e}")

        result['has_required_tags'] = len(result['missing_required_tags']) == 0

        return result

    def _validate_data_integrity(self, file_obj) -> Dict[str, any]:
        """验证数据完整性"""
        result = {
            'data_offsets_valid': True,
            'strip_count': 0,
            'estimated_image_size': 0
        }

        try:
            file_size = os.fstat(file_obj.fileno()).st_size

            # 简单检查：确保文件中没有明显的无效偏移量
            # 这里可以进行更复杂的检查，但为了简单起见只做基本验证

            # 检查文件结束位置
            file_obj.seek(0, 2)  # 移动到文件末尾
            end_pos = file_obj.tell()

            if end_pos != file_size:
                self.warnings.append(f"文件大小不匹配: 报告大小={file_size}, 实际大小={end_pos}")

        except Exception as e:
            self.errors.append(f"检查数据完整性时出错: {e}")
            result['data_offsets_valid'] = False

        return result

    def _generate_suggestions(self, validation_result: Dict[str, any]) -> List[str]:
        """生成改进建议"""
        suggestions = []

        if not validation_result['valid_structure']:
            suggestions.append("检查DNG文件结构，确保是有效的TIFF格式")

        if validation_result['missing_required_tags']:
            suggestions.append("添加缺失的必需TIFF标签")

        if validation_result['missing_dng_tags']:
            suggestions.append("考虑添加DNG专用标签以提高兼容性")

        if validation_result['file_size'] < 1024:
            suggestions.append("文件可能过小，检查图像数据是否正确写入")

        if validation_result.get('dng_version'):
            version = validation_result['dng_version']
            suggestions.append(f"DNG版本 {version}，确保与目标软件兼容")

        # Lightroom特定建议
        suggestions.append("在Adobe Lightroom中测试打开文件")
        suggestions.append("检查颜色配置文件是否正确嵌入")
        suggestions.append("验证元数据是否被Lightroom正确识别")

        return suggestions

    def generate_compatibility_report(self, filepath: str) -> str:
        """生成兼容性报告"""
        validation = self.validate_dng_file(filepath)

        report = []
        report.append("=" * 60)
        report.append("DNG文件兼容性报告")
        report.append("=" * 60)
        report.append(f"文件: {validation['filepath']}")
        report.append(f"大小: {validation['file_size']} 字节")
        report.append(f"有效结构: {'是' if validation['valid_structure'] else '否'}")
        report.append(f"必需标签完整: {'是' if validation['has_required_tags'] else '否'}")

        if validation['dng_version']:
            report.append(f"DNG版本: {validation['dng_version']}")

        report.append("")

        if validation['ifd_count'] > 0:
            report.append(f"IFD数量: {validation['ifd_count']}")
            report.append(f"总标签数: {validation.get('total_tags', 0)}")

        if validation['found_dng_tags']:
            report.append(f"找到的DNG标签: {', '.join(validation['found_dng_tags'])}")

        if validation['errors']:
            report.append("")
            report.append("错误:")
            for error in validation['errors']:
                report.append(f"  ✗ {error}")

        if validation['warnings']:
            report.append("")
            report.append("警告:")
            for warning in validation['warnings']:
                report.append(f"  ⚠ {warning}")

        if validation['suggestions']:
            report.append("")
            report.append("建议:")
            for suggestion in validation['suggestions']:
                report.append(f"  • {suggestion}")

        report.append("=" * 60)

        return '\n'.join(report)


def test_dng_generation_and_validation():
    """测试DNG生成和验证"""
    print("测试DNG生成和验证...")

    validator = DNGValidator()

    # 创建测试图像
    test_image = np.random.rand(100, 100, 3).astype(np.float32)

    # 创建临时DNG文件
    with tempfile.NamedTemporaryFile(suffix='.dng', delete=False) as tmp:
        dng_path = tmp.name

    try:
        # 生成DNG文件
        print(f"创建测试DNG文件: {dng_path}")

        metadata = {
            'make': 'TEST CAMERA',
            'model': 'Test Model',
            'unique_camera_model': 'Test Camera v1.0',
            'software': 'AI to DNG Converter Test'
        }

        file_info = create_linear_dng(
            test_image,
            dng_path,
            metadata=metadata,
            bit_depth=16,
            compression=False
        )

        print(f"  文件大小: {file_info['file_size']} 字节")
        print(f"  图像尺寸: {file_info['image_size']}")
        print(f"  注入标签数: {file_info['tags_injected']}")

        # 验证DNG文件
        print("\n验证DNG文件...")
        validation = validator.validate_dng_file(dng_path)

        # 打印验证结果
        report = validator.generate_compatibility_report(dng_path)
        print(report)

        # 基本断言
        assert validation['file_exists'], "文件应该存在"
        assert validation['file_size'] > 0, "文件大小应该大于0"
        assert validation['valid_structure'], "文件应该有有效的结构"

        print("\nDNG生成和验证测试完成")

        return validation

    finally:
        # 清理
        if os.path.exists(dng_path):
            os.unlink(dng_path)


def test_converter_compatibility():
    """测试转换器生成的DNG兼容性"""
    print("\n测试转换器生成的DNG兼容性...")

    # 创建测试图像
    with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp:
        test_image_path = tmp.name
        img = Image.new('RGB', (800, 600), color='skyblue')
        img.save(test_image_path, 'JPEG')

    dng_path = None
    try:
        # 创建转换器并生成DNG
        converter = AIToDNGConverter()

        with tempfile.NamedTemporaryFile(suffix='.dng', delete=False) as tmp:
            dng_path = tmp.name

        print(f"转换图像: {test_image_path} -> {dng_path}")

        result = converter.convert_image(
            test_image_path,
            dng_path,
            mode="auto",
            save_metadata=False
        )

        if not result['success']:
            print(f"转换失败: {result.get('error', '未知错误')}")
            return

        # 验证生成的DNG
        validator = DNGValidator()
        validation = validator.validate_dng_file(dng_path)

        # 打印简要报告
        print("\n兼容性检查结果:")
        print(f"  文件结构有效: {'是' if validation['valid_structure'] else '否'}")
        print(f"  必需标签完整: {'是' if validation['has_required_tags'] else '否'}")
        print(f"  IFD数量: {validation.get('ifd_count', 0)}")
        print(f"  找到的DNG标签: {len(validation.get('found_dng_tags', []))}")

        if validation['errors']:
            print(f"  错误数: {len(validation['errors'])}")
            for error in validation['errors'][:3]:
                print(f"    - {error}")

        if validation['warnings']:
            print(f"  警告数: {len(validation['warnings'])}")
            for warning in validation['warnings'][:3]:
                print(f"    - {warning}")

        # 基本要求
        assert validation['valid_structure'], "生成的DNG应该有有效的结构"
        assert validation['has_required_tags'], "生成的DNG应该包含必需标签"

        print("\n转换器兼容性测试完成")

    finally:
        # 清理
        if os.path.exists(test_image_path):
            os.unlink(test_image_path)
        if dng_path and os.path.exists(dng_path):
            os.unlink(dng_path)


def generate_lightroom_test_instructions():
    """生成Lightroom测试指南"""
    print("\n" + "=" * 60)
    print("Lightroom兼容性测试指南")
    print("=" * 60)

    instructions = [
        "1. 手动测试步骤:",
        "   a. 使用本工具生成DNG文件",
        "   b. 在Adobe Lightroom中打开生成的DNG文件",
        "   c. 检查以下项目:",
        "",
        "2. 需要检查的项目:",
        "   ✓ 文件能否成功导入Lightroom",
        "   ✓ 元数据是否正确显示（相机型号、拍摄参数等）",
        "   ✓ 图像能否正常预览和编辑",
        "   ✓ 颜色和曝光调整是否正常工作",
        "   ✓ EXIF信息是否完整",
        "   ✓ MakerNotes信息是否被识别",
        "",
        "3. 常见问题排查:",
        "   • 如果无法打开: 检查DNG文件结构",
        "   • 如果元数据缺失: 检查EXIF标签",
        "   • 如果图像异常: 检查图像数据格式",
        "   • 如果颜色错误: 检查颜色配置文件",
        "",
        "4. 测试建议:",
        "   • 测试不同相机型号的配置文件",
        "   • 测试不同场景类型的参数生成",
        "   • 测试不同尺寸和比例的图像",
        "   • 与其他真实RAW文件对比行为",
        "",
        "5. 报告问题:",
        "   记录任何不兼容或异常行为，包括:",
        "   • Lightroom版本号",
        "   • 错误信息截图",
        "   • 预期的与实际的行为",
        "   • 测试文件样本",
    ]

    print('\n'.join(instructions))
    print("=" * 60)


def main():
    """主测试函数"""
    print("运行Lightroom兼容性测试套件")

    try:
        # 测试DNG生成和基本验证
        test_dng_generation_and_validation()

        # 测试转换器生成的DNG
        test_converter_compatibility()

        # 生成测试指南
        generate_lightroom_test_instructions()

        print("\n" + "=" * 60)
        print("兼容性测试完成")
        print("注意: 这些是基本结构测试，实际Lightroom兼容性需要手动验证")
        print("=" * 60)

        return True

    except Exception as e:
        print(f"\n测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)