#!/usr/bin/env python3
"""
创建MakerNotes模板文件
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))

from metadata.makernotes import create_makernotes_templates

if __name__ == "__main__":
    print("创建MakerNotes模板文件...")
    template_dir = create_makernotes_templates()
    print(f"模板文件已保存到: {template_dir}")
    print("完成！")