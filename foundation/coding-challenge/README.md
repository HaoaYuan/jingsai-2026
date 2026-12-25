# 编程闯关 · 项目台账

> 没有官方比赛文件的内功项目：用 8 关大纲练 Python 基础。2026 届教材已归档到 `archive/2026/coding-challenge/`（只读）。2026-11-30 比过一次，关卡、模拟和每日训练都留着继续用。

## 1. 概况

| 项 | 内容 |
|---|---|
| 赛项 | 编程闯关 |
| 当前届次 / 依据文件 | 无官方文件；大纲 = 8 关（见 `archive/2026/coding-challenge/content/index.html`） |
| 比赛日期 | 2026-11-30（已结束） |
| 参赛对象 / 组队 | 零基础初中生 |
| 培训对象 | 3 周课堂 × 40 分钟 + 课后闯关 + 12 天每日训练 |
| 比赛形式 | 上机闯关（2026 为比赛形式，之后作为常规训练） |
| 状态 | 持续训练；待按现有作答补一轮错因补练 |

## 2. 评分标准拆解

无官方评分标准。以关卡通关与模拟卷正确率为尺子：模拟 ≥ 60 分及格、≥ 80 分优秀（可在第 7 节改）。

## 3. 时间线与当前阶段

- 培训安排：见 `archive/2026/coding-challenge/training-plan/2026.md`（11.10–11.30 三周）
- 当前阶段：常规训练
- 下一步：用学情分析器看现有作答，按错因配补练

## 4. 交付清单

- 学生页：`archive/2026/coding-challenge/content/index.html`（闯关地图）、`archive/2026/coding-challenge/content/编程闯关全课程.html`
- 练习：`archive/2026/coding-challenge/content/exercises-and-mocks/`（8 关、加练卷、每日模拟 ×2、拓展卷、final、每日训练 D01–D12、与或非讲义练习）
- 教师：`archive/2026/coding-challenge/content/teacher-and-lessons/`（制作规范、课程总览、分发包）
- 源码：`archive/2026/coding-challenge/src/生成关卡.py`（生成 21 页并调用每日训练脚本）

## 5. 结果与复盘

2026 比赛结果待登记（匿名）

## 6. 可复用资产

| 材料 | 路径 | 怎么复用 | 注意 |
|---|---|---|---|
| 8 关课程 | `archive/2026/coding-challenge/content/exercises-and-mocks/level01–08.html` | 任何零基础学生的第一站 |  |
| 每日训练 D01–D12 | `archive/2026/coding-challenge/content/exercises-and-mocks/`（每日生成） | 按天发 | 改题改脚本数据区 |
| 全真模拟与拓展卷 | `archive/2026/coding-challenge/content/exercises-and-mocks/final.html`、`ext01.html` | 阶段测 |  |

## 7. 层级阈值

模拟 0.6 及格、0.8 优秀；练习 0.8。

## 8. 怎么构建与检查

- `python foundation/coding-challenge/src/生成关卡.py --selftest`（8/8）、`--verify-only`（50 份参考解）
- 链接：`python engineering/scripts/check_links.py --orphans`
