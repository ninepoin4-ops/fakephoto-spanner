<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&height=240&text=FAKEPHOTO%20SPANNER&fontAlign=50&fontAlignY=40&color=0:050505,20:0f172a,55:0ea5e9,100:e2e8f0&fontColor=ffffff&desc=将普通图片注入专业数据%20%7C%20Inject%20professional%20photographic%20data%20into%20ordinary%20images&descAlignY=60&animation=fadeIn" />

<br />

<img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=20&duration=2200&pause=700&color=00D9FF&center=true&vCenter=true&width=900&lines=%E2%96%B6+Scanning+camera+footprints...;%E2%96%B6+Synthesizing+realistic+metadata...;%E2%96%B6+Injecting+professional+camera+parameters...;%E2%96%B6+Turning+everyday+shots+into+studio-grade+photos..." />

<br />

<img src="https://img.shields.io/badge/Status-Active-00D9FF?style=for-the-badge" />
<img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white" />
<img src="https://img.shields.io/badge/DNG-RAW%20metadata-111827?style=for-the-badge" />
<img src="https://img.shields.io/badge/License-Personal%20%26%20Non--Commercial-16A34A?style=for-the-badge" />

</div>

---

# fakephoto spanner

将 AI 生成的超拟真图片转换为带有各种镜头参数的 RAW 或 JPG 图片（自定义数据），制造“假的真图片”。

它的目标不是简单“转格式”，而是尽量补齐一套看起来合理的摄影语义：

* DNG 容器创建
* 拜耳阵列模拟
* 逼真 EXIF 元数据生成
* 厂商私有数据（MakerNotes）模拟
* AI 信息嵌入
* 智能参数联动

---

# 功能特性

## 核心功能

* DNG 容器创建：支持 Linear DNG 和 Bayer DNG 格式
* 拜耳阵列模拟：将 RGB 图像转换为拜耳阵列数据，模拟真实相机传感器
* 逼真元数据生成：自动生成符合摄影逻辑的 EXIF 元数据
* 厂商私有数据：模拟 Sony、Canon、Nikon 等品牌的 MakerNotes
* AI 信息嵌入：将 AI 生成信息嵌入到元数据中

## 智能参数生成

* 相机数据库：包含 2015-2025 年间中高端相机规格
* 景深逻辑：根据场景类型自动生成合理的景深参数
* 动态模糊：根据运动类型生成合适的快门速度
* 曝光逻辑：根据光照条件生成合理的光圈、快门、ISO 组合
* 参数关联：所有参数相互关联，避免一眼假

## 操作模式

* 普通模式：全自动生成所有参数
* 专业模式：用户手动指定关键参数
* 交互模式：逐步引导设置参数
* 批量模式：支持批量转换多个图像

---

# 安装

## 从源码安装

```bash
git clone https://github.com/yourusername/ai2dng.git
cd ai2dng
pip install -e .
```

## 依赖安装

```bash
pip install numpy tifffile Pillow piexif colour-demosaicing opencv-python-headless rawpy
```

---

# 使用方法

## 命令行界面

### 普通模式（自动生成参数）

```bash
# 单文件转换
ai2dng normal input.jpg -o output.dng

# 批量转换
ai2dng normal ./images -o ./output
```

### 专业模式（指定参数）

```bash
ai2dng pro input.jpg \
  --camera sony_a7iv \
  --focal-length 85 \
  --aperture 1.8 \
  --shutter-speed "1/125" \
  --iso 100 \
  --ai-model "Stable Diffusion 3.0" \
  --prompt "A beautiful portrait"
```

### 交互模式

```bash
ai2dng interactive input.jpg
```

### 列出可用资源

```bash
# 列出所有相机
ai2dng list-cameras

# 列出所有场景预设
ai2dng list-scenes
```

## Python API

```python
from src.main.converter import AIToDNGConverter

# 创建转换器
converter = AIToDNGConverter("config.json")

# 转换单张图像
result = converter.convert_image(
    "input.jpg",
    "output.dng",
    mode="auto",
    save_metadata=True
)

# 批量转换
results = converter.batch_convert(
    ["image1.jpg", "image2.jpg"],
    "./output"
)
```

---

# 项目结构

```text
ai2dng/
├── src/
│   ├── cli/                    # 命令行界面
│   │   └── main.py
│   ├── main/                   # 主转换器
│   │   └── converter.py
│   ├── converters/             # 格式转换器
│   │   ├── bayer_dng.py        # 拜耳阵列转换
│   │   └── linear_dng.py       # Linear DNG 转换
│   └── metadata/               # 元数据生成器
│       ├── camera_database.py  # 相机数据库
│       ├── depth_of_field.py   # 景深逻辑
│       ├── motion_blur.py      # 动态模糊逻辑
│       ├── exposure_logic.py    # 曝光逻辑
│       └── makernotes.py       # MakerNotes 生成器
├── profiles/                   # 配置文件
│   ├── cameras/                # 相机配置文件
│   ├── makernotes_templates/   # MakerNotes 模板
│   └── ai_models/              # AI 模型配置
├── config.json                 # 主配置文件
├── setup.py                    # 安装配置
└── README.md                   # 说明文档
```

---

# 技术细节

## DNG 格式支持

* Linear DNG：已去马赛克的线性 RGB 数据，兼容性好
* Bayer DNG：原始拜耳阵列数据，更接近真实 RAW
* EXIF 元数据：完整的拍摄参数、相机信息、GPS 等
* MakerNotes：模拟厂商私有数据区

## 参数生成逻辑

1. 场景分析：基于文件名和内容推断场景类型
2. 光照评估：判断光照条件并计算曝光值（EV）
3. 相机选择：从数据库中选择合适的相机型号
4. 参数优化：确保光圈、快门、ISO 组合合理关联
5. 元数据注入：生成并注入所有必要的元数据

## 支持的相机品牌

* Sony（α7 系列、α9 系列）
* Canon（EOS R 系列、5D 系列）
* Nikon（Z 系列、D 系列）
* Fujifilm（X 系列、GFX 系列）
* Panasonic（S 系列）
* 其他主流品牌

---

# 配置文件

## 主配置（config.json）

```json
{
  "output_format": "linear_dng",
  "default_cfa_pattern": "RGGB",
  "default_bit_depth": 14,
  "add_sensor_noise": true,
  "inject_makernotes": true,
  "inject_ai_info": true,
  "auto_detect_scene": true,
  "quality_preset": "high",
  "compression": false,
  "output_directory": "output"
}
```

## 相机配置文件示例

```json
{
  "make": "SONY",
  "model": "ILCE-7M4",
  "year": 2021,
  "sensor": {
    "width": 7008,
    "height": 4672,
    "megapixels": 33.0,
    "cfa_pattern": "RGGB",
    "bit_depth": 14
  },
  "metadata_template": {
    "unique_camera_model": "ILCE-7M4",
    "localized_camera_model": "α7 IV"
  }
}
```

---

# 测试

运行测试套件：

```bash
# 运行所有测试
ai2dng test

# 或直接运行测试模块
python -m pytest tests/
```

---

# 注意事项

1. 真实性：生成的 DNG 文件包含模拟的 RAW 数据，虽能通过基本检验，但专业分析可能发现异常
2. 兼容性：生成的 DNG 文件应与 Adobe Lightroom、Capture One 等主流 RAW 处理软件兼容
3. 性能：大图像处理可能需要较多内存和计算资源
4. 伦理：请负责任地使用本工具，遵守相关法律法规和道德准则

---

# 路线图

* 添加更多相机型号和镜头数据
* 实现更精确的拜耳阵列模拟
* 添加图像内容分析（使用 AI 模型）
* 支持更多 RAW 格式输出
* 开发图形用户界面（GUI）
* 添加批量处理工作流
* 集成云存储和分享功能

---

# 许可证

This software is free to use for personal, non-commercial purposes only. 本软件仅供个人非商业用途使用。

Any commercial use (including but not limited to selling the software, using it in a commercial product, or using it for business operations) is strictly prohibited without written permission from the author.

* 未经作者书面许可，严禁任何商业用途（包括但不限于销售软件、在商业产品中使用或用于商业运营）。

For commercial licensing, please contact: [ninepoin4@gmail.com](mailto:ninepoin4@gmail.com) - 如需商业授权，请联系：[ninepoin4@gmail.com](mailto:ninepoin4@gmail.com) / 微信：ly2336520586

---

# 贡献

欢迎提交 Issue 和 Pull Request！

---

# 技术支持

如有问题或建议，请：

1. 查看文档
2. 提交 issues
3. 发送邮件至 [ninepoin4@gmail.com](mailto:ninepoin4@gmail.com)

---

> 免责声明：本工具仅供学习和研究使用。使用者需对自己的行为负责，遵守相关法律法规。

---

<div align="center">

# 「 FAKEPHOTO SPANNER 」

### 将普通图片注入专业数据，模仿摄影作品。

<img src="https://capsule-render.vercel.app/api?type=waving&height=120&section=footer&color=0:050505,50:0ea5e9,100:e2e8f0" />

</div>
