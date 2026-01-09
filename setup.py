#!/usr/bin/env python3
"""
AI图像转DNG工具安装配置
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="ai2dng",
    version="1.0.0",
    author="AI Imaging Lab",
    author_email="ai@example.com",
    description="将AI生成的图像转换为带有逼真元数据的DNG文件",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/ai2dng",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Photography Enthusiasts",
        "Topic :: Multimedia :: Graphics :: Graphics Conversion",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.8",
    install_requires=[
        "numpy>=1.21.0",
        "tifffile>=2022.5.4",
        "Pillow>=9.0.0",
        "piexif>=1.1.3",
        "colour-demosaicing>=0.2.6",
        "opencv-python-headless>=4.5.0",
        "rawpy>=0.17.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
            "black>=22.0.0",
            "flake8>=5.0.0",
            "mypy>=0.991",
        ],
        "gui": [
            "PyQt5>=5.15.0",
            "pyqtgraph>=0.13.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "ai2dng=cli.main:main",
        ],
    },
    package_data={
        "": [
            "profiles/cameras/*.json",
            "profiles/makernotes_templates/*.json",
            "profiles/ai_models/*.json",
            "config.json",
        ],
    },
    include_package_data=True,
    project_urls={
        "Bug Reports": "https://github.com/yourusername/ai2dng/issues",
        "Source": "https://github.com/yourusername/ai2dng",
    },
)