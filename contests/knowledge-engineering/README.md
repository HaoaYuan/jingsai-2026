# 知识工程 · 项目台账

> 2026 届已比完，教材已归档到 `archive/2026/knowledge-engineering/`（只读，复用时复制到 `out/`）。两天课、冲刺课、纸笔模拟卷 A–E 与全题解析都留着。

## 1. 概况

| 项 | 内容 |
|---|---|
| 赛项 | 知识工程 |
| 当前届次 / 依据文件 | 2026 · 官方附件（初中组知识范围与分值结构）**待归档**到 `official-docs/2026/` |
| 比赛日期 | 待通知（已结束） |
| 参赛对象 / 组队 | 初中组（七年级） |
| 培训对象 | 零基础：2 × 90 分钟 + 40 分钟冲刺 |
| 比赛形式 | 现场纸笔作答：10 道选择 + 3 道问答（以官方附件为准） |
| 状态 | 已比完，待归档官方附件、待填 `复盘.md` |

## 2. 评分标准拆解

官方附件尚未放进仓库；放进来后逐条抄：知识范围、题型、分值。

## 3. 时间线与当前阶段

- 培训安排：见 `archive/2026/knowledge-engineering/training-plan/2026.md`
- 当前阶段：赛季结束
- 下一步：归档官方附件；填复盘；标注可复用

## 4. 交付清单

- 学生页：`archive/2026/knowledge-engineering/content/index.html`（两天课 + 冲刺课 + 模拟，由 `archive/2026/knowledge-engineering/src/build_course.py` 生成）、`archive/2026/knowledge-engineering/content/paper-logic-practice.html`（纸笔练习）
- 冲刺：`archive/2026/knowledge-engineering/content/市赛冲刺.html`、`archive/2026/knowledge-engineering/content/知识工程_市赛模拟卷A-E_学生版_A4.pdf`、`archive/2026/knowledge-engineering/content/knowledge-engineering-study-guide.pdf`
- 教师：`archive/2026/knowledge-engineering/content/teacher-guide.html`、`archive/2026/knowledge-engineering/content/teacher-tools/`（市赛冲刺参考作答、模拟卷全题答案与解析、参考作答 PDF）
- 源码：`archive/2026/knowledge-engineering/src/build_course.py` + `lesson-course.json` / `practice-bank.json` / `course-template.html`；`archive/2026/knowledge-engineering/src/生成市赛冲刺.py`、`archive/2026/knowledge-engineering/src/city_sprint_data.py`；`archive/2026/knowledge-engineering/src/导出市赛试卷PDF.py`

## 5. 结果与复盘

待登记（见 `复盘.md`）

## 6. 可复用资产

| 材料 | 路径 | 怎么复用 | 注意 |
|---|---|---|---|
| 两天课与冲刺课 | `archive/2026/knowledge-engineering/content/index.html`（源 `archive/2026/knowledge-engineering/src/lesson-course.json`） | 改 JSON 即改课 | 知识范围变了先对照官方附件 |
| 模拟卷 A–E | `archive/2026/knowledge-engineering/content/teacher-tools/知识工程_市赛模拟卷A-E_*` | 赛前纸笔模拟 |  |
| 100 题练习库 | `archive/2026/knowledge-engineering/src/practice-bank.json` | 客观题练习 |  |

## 7. 层级阈值

练习 0.8 / 模拟 0.6（默认）。官方附件到了按分值结构调整。

## 8. 怎么构建与检查

- `python contests/knowledge-engineering/src/build_course.py`（重建学生页并校验课时 / 题量）
- `python contests/knowledge-engineering/src/生成市赛冲刺.py`、`python contests/knowledge-engineering/src/导出市赛试卷PDF.py`
- 链接：`python engineering/scripts/check_links.py --orphans`
