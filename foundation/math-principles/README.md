# 数学原理 · 项目台账

> 没有官方比赛文件的内功项目：四阶 64 周 + 20 个补充专题，给各赛项打数学底子。2026 届教材已归档到 `archive/2026/math-principles/`（只读），新专题页产出到 `out/math-principles/topics/`。午间卷从 2026-12-15 起按 16 周小学计划逐周出。

## 1. 概况

| 项 | 内容 |
|---|---|
| 赛项 | 数学原理 |
| 当前届次 / 依据文件 | 无官方文件；大纲 = `archive/2026/math-principles/content/roadmap.html` 四阶路线（小学数学 → 编程数学 → 奥数逻辑 → 竞赛进阶） |
| 比赛日期 | 不参赛 |
| 参赛对象 / 组队 | 编程初学者到备赛学生 |
| 培训对象 | 按起点选阶；午间训练按培训计划第 1 周起逐周 |
| 比赛形式 | 训练项目，不比赛 |
| 状态 | 持续训练：午间卷已出到 07（计划第 1 周），下一份 08 = 第 2 周「数的分与合」 |

## 2. 评分标准拆解

无官方评分标准。午间卷基础 100 分（例 20 + 周三 40 + 周四 40，挑战加 20）；达标线按培训计划的阶段检查点。

## 3. 时间线与当前阶段

- 培训安排：总体结构见 [training-plan/数学原理总体教学计划.md](training-plan/数学原理总体教学计划.md)（四阶 64 周 + 20 补充、信息学知识点对照与缺口、六条推荐路线）；全部该练什么与 69 个新专题规划见 [training-plan/内功内容全景图.md](training-plan/内功内容全景图.md)；2026 届课时见 `archive/2026/math-principles/training-plan/2026.md`
- 当前阶段：小学数学原理第 1 周
- 下一步：出午间卷 08（第 2 周 数的分与合）

## 4. 交付清单

- 总览：`archive/2026/math-principles/content/roadmap.html`、`archive/2026/math-principles/content/index.html`（第 1 阶）、`general.html`、`olympiad.html`、`archive.html`（第 4 阶）
- 周页：`archive/2026/math-principles/content/elementary-math/`、`coding-math/`、`olympiad/`、`weekly-page/`（各 16 周 + 20 补充）
- 午间卷：`archive/2026/math-principles/content/noon-worksheets/`（01–07，试卷风格从 06 起；07 起按计划周节奏：一例 + 2 + 2 + 挑战）
- 教师：`archive/2026/math-principles/content/teacher-tools/`（四阶参考解、午间卷参考解答 01–07）
- 归档全文：`archive/2026/math-principles/content/数学原理与编程实现.html`、`archive/2026/math-principles/content/数学原理泛化练习.html`
- 源码：`archive/2026/math-principles/src/生成数学原理网页.py` + 课程 Markdown（lessons / exercises 各阶一对）+ `assets/`

## 5. 结果与复盘

不参赛；训练表现见学情分析器

## 6. 可复用资产

| 材料 | 路径 | 怎么复用 | 注意 |
|---|---|---|---|
| 四阶周课 368 题 | `archive/2026/math-principles/content/`各阶目录 | 任何需要数学底子的赛项 | 按起点选阶 |
| 午间卷模板与出卷法 | `archive/2026/math-principles/content/noon-worksheets/学习单07_*`、`engineering/templates/` | 任何项目的中午训练卷 | 一例 + 2 + 2 + 挑战 |
| 第 4 阶数论 / 算法 | `archive/2026/math-principles/content/weekly-page/` | 大数分解、编程类赛项的直接前置 |  |

## 7. 层级阈值

午间卷：正确率 0.8 达标。

## 8. 怎么构建与检查

- `python foundation/math-principles/src/生成数学原理网页.py --selftest`（40/40）、`--verify`（8/8）
- 链接：`python engineering/scripts/check_links.py --orphans`
