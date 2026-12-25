# -*- coding: utf-8 -*-
"""
2026 图像识别赛项 · 完整程序（路线 B：NumPy 特征量化编码 + 字典图库检索匹配版）
-------------------------------------------------------------------------------
紧扣 2026 官方新规则「表示 -- 推理 -- 搜索」三大核心维度：
  1. read_grid(path)          -- 读取二维二值点阵，执行基本尺寸与像素预处理
  2. features(grid)           -- 特征提取与量化编码（表示）：[顶行宽比, 平均宽比, 变窄行比]
  3. identify(grid, library)  -- 遍历标准字典图库计算曼哈顿距离并择优匹配（推理与搜索）
  4. 主程序                    -- 构建标准图库 library，对 data_mock2 待测点阵逐一识别并输出全过程数据

配套资料：
  - 学生逐段读代码网页（含 TODO 练习骨架）：../exercises-and-mocks/image-recognition-template-worksheet.html

运行方式：
  在 00_完整程序 目录下执行：python program_numpy_library.py
"""

from pathlib import Path
import numpy as np


def read_grid(path):
    """逐行读取 0/1 点阵文本并转换为 NumPy 二维整型数组。"""
    grid = []
    with open(path, "r", encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if line:
                row = [int(pixel) for pixel in line]
                grid.append(row)
    return np.array(grid, dtype=int)


def features(grid):
    """提取三维尺度不变比例特征编码：[顶行宽度比, 平均宽度比, 变窄比例]。"""
    widths = []
    for row in grid:
        width = int(np.count_nonzero(row))
        if width > 0:
            widths.append(width)
    if not widths:
        return None

    widest = max(widths)
    drops = 0
    for i in range(1, len(widths)):
        if widths[i] < widths[i - 1]:
            drops += 1

    # 量化编码：将不同尺寸图形压缩为 [0, 1] 区间内的三维比例向量
    top_ratio = widths[0] / widest
    average_ratio = sum(widths) / (len(widths) * widest)
    drop_ratio = drops / max(1, len(widths) - 1)
    return [top_ratio, average_ratio, drop_ratio]


def identify(grid, library):
    """遍历字典图库比对特征编码，返回最优匹配类别、待测特征及各模板距离明细。"""
    target = features(grid)
    if target is None:
        return "无法识别", None, {}

    best_name = "无法识别"
    best_distance = float("inf")
    distances = {}

    for name in library:
        sample = features(library[name])
        if sample is None:
            continue

        # 曼哈顿距离（L1 距离）：逐项累加绝对差，差值越小越相似
        distance = 0.0
        for i in range(len(target)):
            distance += abs(target[i] - sample[i])
        distances[name] = distance

        if distance < best_distance:
            best_distance = distance
            best_name = name

    return best_name, target, distances


def format_vec(vec):
    """将三维特征向量格式化为保留 4 位小数的字符串。"""
    return "[" + ", ".join(f"{v:.4f}" for v in vec) + "]"


def main():
    base_dir = Path(__file__).resolve().parent
    lib_dir = base_dir / "data"
    test_dir = base_dir / "data_mock2"

    # 1. 构建标准字典图库（模板名称 -> 二维点阵）
    library = {
        "圆形": read_grid(lib_dir / "图形1.txt"),
        "等腰三角形": read_grid(lib_dir / "图形2.txt"),
        "正五边形": read_grid(lib_dir / "图形3.txt"),
    }

    print("=== 标准图库特征编码（表示） ===")
    for name, template in library.items():
        vec = features(template)
        fg_count = int(np.count_nonzero(template))
        print(f"  模板 [{name}]  尺寸={template.shape}  前景像素={fg_count}  编码={format_vec(vec)}")

    print("\n=== 待测图形检索匹配结果（推理与搜索） ===")
    for i in range(1, 4):
        file_name = f"图形{i}.txt"
        grid = read_grid(test_dir / file_name)
        label, target, distances = identify(grid, library)
        fg_count = int(np.count_nonzero(grid))
        detail = " | ".join(f"{k}:{v:.4f}" for k, v in distances.items())
        print(f"{file_name}  识别为: {label}")
        print(f"  原始数据: 尺寸={grid.shape}, 前景像素={fg_count}")
        print(f"  特征编码: {format_vec(target)}")
        print(f"  匹配距离: {detail}")


if __name__ == "__main__":
    main()
