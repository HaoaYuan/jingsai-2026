# 第 11 讲 教师参考：三个样例的特征与简单规则
def read_grid(path):
    grid = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                grid.append(line)
    return grid


def count_ones(grid):
    total = 0
    for row in grid:
        for ch in row:
            if ch == "1":
                total += 1
    return total


def bbox(grid):
    top = len(grid)
    bottom = -1
    left = len(grid[0])
    right = -1
    for i in range(len(grid)):
        for j in range(len(grid[i])):
            if grid[i][j] == "1":
                if i < top:
                    top = i
                if i > bottom:
                    bottom = i
                if j < left:
                    left = j
                if j > right:
                    right = j
    return top, bottom, left, right


def row_widths(grid):
    top, bottom, left, right = bbox(grid)
    widths = []
    for i in range(top, bottom + 1):
        count = 0
        for ch in grid[i]:
            if ch == "1":
                count += 1
        widths.append(count)
    return widths

def is_increasing(widths):
    for i in range(len(widths) - 1):
        if widths[i] > widths[i+1]:
            return False
    return True

def classify(top_width, widths):
    if top_width >= 10:
        return "正五边形"
    if is_increasing(widths):
        return "等腰三角形"
    return "圆形"

for name in ["图形1.txt", "图形2.txt", "图形3.txt"]:
    grid = read_grid("data-cn/" + name)
    top, bottom, left, right = bbox(grid)
    widths = row_widths(grid)
    print(name, "面积", count_ones(grid), "外接框", (top, bottom, left, right), "填充率", round(count_ones(grid) / ((bottom-top+1)*(right-left+1)), 3), "首行宽", widths[0], "行宽增", is_increasing(widths), "判断", classify(widths[0], widths))
