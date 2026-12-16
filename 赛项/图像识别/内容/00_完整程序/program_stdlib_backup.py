# -*- coding: utf-8 -*-
"""
2026 图像识别赛项 · 纯 Python 标准库备选兜底程序（27 行行宽规则版）
-------------------------------------------------------------------
适用场景：
  2026 官方规则明确要求「全程禁止调用 OpenCV、PIL 等第三方图像处理库，
  仅可使用 Python 基础内置语法与基础模块」。若赛场机房严格未安装或禁止使用
  numpy，可直接使用本纯标准库版本作为零依赖兜底方案。

算法流程：
  1. load(path)         -- 读入二维 0/1 字符串列表
  2. row_widths(g)      -- 截取有前景像素的连续行并统计每行 '1' 的数量
  3. classify(widths)   -- 三条直观几何特征规则完成分类（正五边形 / 圆形 / 等腰三角形）

运行方式：
  在 00_完整程序 目录下执行：python program_stdlib_backup.py
"""

from pathlib import Path


def load(path):
    """读取点阵文本，返回去除空行后的字符串列表。"""
    grid = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                grid.append(line)
    return grid


def row_widths(g):
    """统计图形从首有效行到末有效行之间每一行的前景像素数。"""
    rows = []
    for r in range(len(g)):
        if "1" in g[r]:
            rows.append(r)
    widths = []
    for r in range(rows[0], rows[-1] + 1):
        widths.append(g[r].count("1"))
    return widths


def classify(widths):
    """依据顶行宽度与行宽单调性判断图形类别。"""
    if widths[0] >= 10:
        return "正五边形"
    for i in range(len(widths) - 1):
        if widths[i] > widths[i + 1]:
            return "圆形"
    return "等腰三角形"


def main():
    data_dir = Path(__file__).resolve().parent / "data"
    for i in (1, 2, 3):
        name = "图形" + str(i) + ".txt"
        print(name + "  识别为: " + classify(row_widths(load(data_dir / name))))


if __name__ == "__main__":
    main()
