# -*- coding: utf-8 -*-
"""
2026 图像识别赛项 · 完整程序（路线 A：NumPy 轮廓边界 + 跨步点积数转角版）
-------------------------------------------------------------------------
算法流程：
  1. duqu(name)  -- 读取 0/1 点阵文本，转换为 NumPy 二维整型数组
  2. zbj(g)      -- 四邻域法提取边界像素，并以重心为中心按极角排成闭合一圈
  3. zj(m)       -- 跨步取前后向量，利用点积与反余弦计算转角，统计尖角个数
  4. 主程序      -- 按角点个数映射图形类别（0 -> 圆形，3 -> 等腰三角形，5 -> 正五边形）

配套资料：
  - 逐行背诵与原理图解 PDF：../exercises-and-mocks/print/image-recognition-program-guide.pdf
  - 网页交互演示与下载包：  ../teacher-tools/materials/image-recognition-code-guide.html

运行方式：
  在 00_完整程序 目录下执行：python program_numpy_corners.py
"""

from pathlib import Path
import numpy as np


def duqu(name):
    """把每个 0、1 字符转成整数，得到 NumPy 二维数组。"""
    with open(name, "r", encoding="utf-8") as file:
        lines = file.readlines()
    grid = []
    for line in lines:
        row = [int(digit) for digit in line.strip()]
        if row:
            grid.append(row)
    return np.array(grid)


def zbj(g):
    """找出前景坐标，把接触外部或背景的前景点存成边界，并按极角排序。"""
    points = np.argwhere(g == 1)
    rows, cols = g.shape
    boundary = []
    for r, c in points:
        neighbors = [(r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)]
        for nr, nc in neighbors:
            if nr < 0 or nr >= rows or nc < 0 or nc >= cols:
                boundary.append([r, c])
                break
            if g[nr, nc] == 0:
                boundary.append([r, c])
                break

    # 用边界坐标的平均值作中心，按每个点相对中心的极角排序
    h = np.array(boundary)
    center = np.mean(h, axis=0)
    diff = h - center
    angles = np.arctan2(diff[:, 0], diff[:, 1])
    return h[np.argsort(angles)]


def zj(m):
    """每次跨过 step 个点计算局部转向角，减弱像素锯齿台阶的影响。"""
    n = len(m)
    step = max(2, n // 25)
    corners = 0
    i = 0
    while i < n:
        # 用取模让前后索引绕回边界点列表的另一端
        p1 = m[(i - step) % n]
        p2 = m[i]
        p3 = m[(i + step) % n]
        v1 = p1 - p2
        v2 = p3 - p2

        # 点积公式求夹角，clip 将余弦值限定在 [-1, 1] 内防止浮点越界
        dot = np.dot(v1, v2)
        norm = np.linalg.norm(v1) * np.linalg.norm(v2)
        cos_angle = np.clip(dot / norm, -1.0, 1.0)
        angle = np.degrees(np.arccos(cos_angle))
        turn = 180 - angle
        if turn > 30:
            corners += 1
            i += step * 2  # 跳过该角点附近区域，避免同一顶点重复计数
        else:
            i += 1
    return corners


def main():
    base_dir = Path(__file__).resolve().parent
    data_dir = base_dir / "data"
    files = ["图形1.txt", "图形2.txt", "图形3.txt"]
    labels = {0: "圆形", 3: "等腰三角形", 5: "正五边形"}

    for name in files:
        g = duqu(data_dir / name)
        boundary = zbj(g)
        corners = zj(boundary)
        label = labels.get(corners, f"未识别（检测到 {corners} 个角）")
        print(f"{name}  识别为: {label}  （边界点={len(boundary)}，转角数={corners}）")


if __name__ == "__main__":
    main()
