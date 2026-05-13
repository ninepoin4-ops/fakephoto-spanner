"""
拜耳阵列转换模块
将RGB图像转换为拜耳阵列数据，模拟真实相机传感器
"""

import numpy as np
from typing import Tuple, Literal, Optional

# CFA模式类型定义
CFAPattern = Literal['RGGB', 'BGGR', 'GRBG', 'GBRG']

# CFA模式到颜色通道的映射
# 每个模式对应一个2x2网格，数字表示通道索引：0=R, 1=G, 2=B
CFA_MAPS = {
    'RGGB': [[0, 1], [1, 2]],  # RG/GB
    'BGGR': [[2, 1], [1, 0]],  # BG/GR
    'GRBG': [[1, 0], [2, 1]],  # GR/BG
    'GBRG': [[1, 2], [0, 1]],  # GB/RG
}

# CFA平面颜色映射（DNG标签0xC616）
CFA_PLANE_COLOR = {
    'RGGB': [0, 1, 1, 2],  # R=0, G=1, B=2
    'BGGR': [2, 1, 1, 0],
    'GRBG': [1, 0, 2, 1],
    'GBRG': [1, 2, 0, 1],
}


def rgb_to_bayer(
    rgb_image: np.ndarray,
    cfa_pattern: CFAPattern = 'RGGB',
    bit_depth: int = 16
) -> np.ndarray:
    """
    将RGB图像转换为拜耳阵列

    参数:
        rgb_image: RGB图像数组，形状为(H, W, 3)，值范围[0, 1]
        cfa_pattern: CFA模式，可选'RGGB', 'BGGR', 'GRBG', 'GBRG'
        bit_depth: 输出位深度（8, 12, 14, 16）

    返回:
        拜耳阵列数据，形状为(H, W)，数据类型根据位深度确定
    """
    if rgb_image.ndim != 3 or rgb_image.shape[2] != 3:
        raise ValueError("输入图像必须是(H, W, 3)形状的RGB图像")

    H, W, _ = rgb_image.shape

    # 获取CFA映射
    cfa_map = CFA_MAPS[cfa_pattern]

    # 创建拜耳阵列
    bayer = np.zeros((H, W), dtype=np.float32)

    # 使用向量化操作提高性能
    # 创建行和列的索引网格
    rows, cols = np.indices((H, W))

    # 根据CFA模式分配像素
    # 行索引模2决定第一维度，列索引模2决定第二维度
    row_mod = rows % 2
    col_mod = cols % 2

    # 为每个位置选择正确的通道
    for r in range(2):
        for c in range(2):
            mask = (row_mod == r) & (col_mod == c)
            channel = cfa_map[r][c]
            bayer[mask] = rgb_image[mask, channel]

    # 转换为目标位深度
    max_value = (1 << bit_depth) - 1
    bayer_uint = np.clip(bayer * max_value, 0, max_value)

    # 选择合适的数据类型
    if bit_depth <= 8:
        dtype = np.uint8
    elif bit_depth <= 16:
        dtype = np.uint16
    else:
        dtype = np.uint32

    return bayer_uint.astype(dtype)


def add_bayer_noise(
    bayer_data: np.ndarray,
    bit_depth: int = 14,
    read_noise: float = 2.0,
    shot_noise_factor: float = 0.01,
    random_seed: Optional[int] = None
) -> np.ndarray:
    """
    向拜耳数据添加模拟的传感器噪声

    参数:
        bayer_data: 拜耳阵列数据
        bit_depth: 原始位深度
        read_noise: 读取噪声（以DN为单位），不同传感器差异较大
        shot_noise_factor: 散粒噪声因子
        random_seed: 随机种子（设为固定值可复现结果）

    返回:
        添加噪声后的拜耳数据
    """
    if random_seed is not None:
        np.random.seed(random_seed)
    data_float = bayer_data.astype(np.float32)
    max_value = (1 << bit_depth) - 1

    # 添加散粒噪声（泊松噪声）
    shot_noise = np.sqrt(np.maximum(data_float, 0)) * shot_noise_factor * max_value / 100

    # 添加读取噪声（高斯噪声）
    read_noise_array = np.random.normal(0, read_noise, data_float.shape)

    # 添加暗电流（轻微偏移）
    dark_current = np.random.uniform(0, 0.5, data_float.shape)

    # 合并所有噪声
    noisy_data = data_float + shot_noise + read_noise_array + dark_current

    # 裁剪到有效范围
    noisy_data = np.clip(noisy_data, 0, max_value)

    return noisy_data.astype(bayer_data.dtype)


def simulate_cfa_response(
    rgb_image: np.ndarray,
    cfa_pattern: CFAPattern = 'RGGB',
    spectral_response: Optional[dict] = None
) -> np.ndarray:
    """
    模拟CFA光谱响应（简化版）

    真实相机的CFA滤镜有不同的光谱透射率，这会影响颜色响应。
    此函数模拟这种效应。

    参数:
        rgb_image: RGB图像
        cfa_pattern: CFA模式
        spectral_response: 可选的光谱响应系数

    返回:
        经过CFA响应调整后的RGB图像
    """
    if spectral_response is None:
        # 默认响应系数（模拟典型拜耳滤镜）
        spectral_response = {
            'RGGB': {
                'R': [1.0, 0.1, 0.05],   # R滤镜主要透射红光
                'G': [0.2, 0.9, 0.15],   # G滤镜主要透射绿光
                'B': [0.05, 0.1, 0.95],  # B滤镜主要透射蓝光
            }
        }[cfa_pattern]

    H, W, _ = rgb_image.shape
    adjusted = np.zeros_like(rgb_image)

    # 应用光谱响应矩阵
    for i in range(3):
        channel = ['R', 'G', 'B'][i]
        coeffs = spectral_response[channel]
        adjusted[:, :, i] = (
            rgb_image[:, :, 0] * coeffs[0] +
            rgb_image[:, :, 1] * coeffs[1] +
            rgb_image[:, :, 2] * coeffs[2]
        )

    # 重新归一化
    adjusted = np.clip(adjusted, 0, 1)
    return adjusted


def create_bayer_from_rgb(
    rgb_path: str,
    output_path: str,
    cfa_pattern: CFAPattern = 'RGGB',
    bit_depth: int = 14,
    add_noise: bool = True,
    read_noise: float = 2.0,
    shot_noise_factor: float = 0.01,
    random_seed: Optional[int] = None
) -> dict:
    """
    从RGB图像文件创建拜耳阵列并保存为numpy文件

    参数:
        rgb_path: 输入RGB图像路径
        output_path: 输出numpy文件路径
        cfa_pattern: CFA模式
        bit_depth: 输出位深度
        add_noise: 是否添加传感器噪声
        read_noise: 读取噪声（以DN为单位），不同传感器差异较大
        shot_noise_factor: 散粒噪声因子
        random_seed: 随机种子（设为固定值可复现结果）

    返回:
        包含元数据的字典
    """
    from PIL import Image
    import os

    # 加载图像
    img = Image.open(rgb_path)
    if img.mode != 'RGB':
        img = img.convert('RGB')

    # 转换为numpy数组
    rgb_array = np.array(img, dtype=np.float32) / 255.0

    # 模拟CFA光谱响应
    rgb_adjusted = simulate_cfa_response(rgb_array, cfa_pattern)

    # 转换为拜耳阵列
    bayer_data = rgb_to_bayer(rgb_adjusted, cfa_pattern, bit_depth)

    # 添加噪声（使用指定的相机噪声参数）
    if add_noise:
        bayer_data = add_bayer_noise(
            bayer_data, bit_depth,
            read_noise=read_noise,
            shot_noise_factor=shot_noise_factor,
            random_seed=random_seed
        )

    # 保存为numpy文件
    np.save(output_path, bayer_data)

    # 返回元数据
    metadata = {
        'original_shape': rgb_array.shape[:2],
        'cfa_pattern': cfa_pattern,
        'bit_depth': bit_depth,
        'dtype': str(bayer_data.dtype),
        'has_noise': add_noise,
        'file_size': os.path.getsize(output_path)
    }

    return metadata


def test_bayer_conversion():
    """测试拜耳转换功能"""
    # 创建测试图像（渐变）
    H, W = 256, 256
    rgb_test = np.zeros((H, W, 3), dtype=np.float32)

    # 创建红色渐变
    rgb_test[:, :, 0] = np.linspace(0, 1, W).reshape(1, -1)  # 水平红色渐变
    rgb_test[:, :, 1] = np.linspace(0, 1, H).reshape(-1, 1)  # 垂直绿色渐变
    rgb_test[:, :, 2] = 0.5  # 恒定蓝色

    # 测试不同CFA模式
    for pattern in ['RGGB', 'BGGR', 'GRBG', 'GBRG']:
        bayer = rgb_to_bayer(rgb_test, pattern, 14)
        print(f"CFA模式 {pattern}: 形状={bayer.shape}, 数据类型={bayer.dtype}, "
              f"范围=[{bayer.min():.1f}, {bayer.max():.1f}]")

        # 验证CFA模式
        # 检查左上角2x2像素是否符合模式
        top_left = bayer[:2, :2]
        print(f"  左上角2x2像素值:\n{top_left}")

    print("拜耳转换测试完成！")


if __name__ == "__main__":
    test_bayer_conversion()