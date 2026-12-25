# 00 完整程序（图像识别开箱即跑主入口）

本目录集中存放 **图像识别赛项可直接运行的 3 套完整 Python 程序** 及配套标准点阵数据，方便教师备课演示与学生上机对照，不再需要在各子目录之间翻找。

## 文件清单与路线对比

| 文件名 | 技术路线 | 是否需要 `numpy` | 对标重点 | 运行命令 |
|---|---|---|---|---|
| `program_numpy_corners.py` | **路线 A：轮廓边界 + 极角排序 + 点积数转角**（`duqu` / `zbj` / `zj`） | 是 | 几何原理通用性强（数角识别圆、三角、五边形），与背诵 PDF 完全一致 | `python program_numpy_corners.py` |
| `program_numpy_library.py` | **路线 B：三维特征量化编码 + 字典图库检索匹配**（`read_grid` / `features` / `identify`） | 是 | **紧扣 2026 官方新规则「表示 -- 推理 -- 搜索」**，完整打印特征编码与模板距离 | `python program_numpy_library.py` |
| `program_stdlib_backup.py` | **备选兜底：纯 Python 27 行行宽规则版**（`load` / `row_widths` / `classify`） | 否（零依赖） | 应对赛场严格限制第三方库（禁用 `numpy`）时的保底方案 | `python program_stdlib_backup.py` |
| `data/` | 去年现场标准点阵三件套（`图形1.txt` 圆形、`图形2.txt` 等腰三角形、`图形3.txt` 正五边形） | -- | 路线 A、兜底版直接读取；路线 B 用作标准字典图库 | -- |
| `data_mock2/` | 模拟二待测点阵三件套（尺寸缩放与顺序打乱） | -- | 路线 B 用作待测点阵，预期依次输出：等腰三角形、正五边形、圆形 | -- |

## 配套打印与网页资料

- **路线 B（字典图库匹配版）完整代码教学与背诵网页（HTML）**：`program-numpy-library.html`（含完整运行版 + 考场精简背诵版、一键复制、挖空默写与真实距离比对交互）
- **NumPy 数转角版逐行背诵 PDF（7 页 A4）**：`../exercises-and-mocks/print/image-recognition-program-guide.pdf`
- **路线 A 交互演示与代码拆解页**：`../teacher-tools/materials/image-recognition-code-guide.html`
- **路线 B 学生逐段读代码练习页**：`../exercises-and-mocks/image-recognition-template-worksheet.html`
- **2026 官方规则原文**：`../官方规则与真题archive/图像识别.docx`

## 赛前重要提醒（2026 规则口径）

1. **赛场环境核实**：2026 官方规则写明「全程禁止调用 OpenCV、PIL 等第三方图像处理库，仅可使用 Python 基础内置语法与基础模块」。赛前请务必向主办方确认赛场是否允许使用 `numpy`：
   - 允许使用 `numpy`：优先采用 **路线 B（字典图库匹配）** 契合 2026 规则，或将 **路线 A（数转角）** 作为特征编码加入图库匹配；
   - 严禁第三方库：可将路线 B 中的 `np.count_nonzero(row)` 替换为 `row.count(1)`（零改动逻辑即可纯标准库运行），或直接使用 `program_stdlib_backup.py` 兜底。
2. **输出完整度**：2026 规则评分表「特征提取与识别」占 35 分，建议程序输出时不仅打印图形名称，还同时打印原始点阵尺寸、前景像素数、特征编码与各模板匹配距离（参见 `program_numpy_library.py` 的输出格式）。
