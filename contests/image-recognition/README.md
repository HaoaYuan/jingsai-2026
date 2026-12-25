# 图像识别 · 项目台账

> 2026 届已比完，教材已归档到 `archive/2026/image-recognition/`（只读，复用时复制到 `out/`）。16 讲系统课、36 节冲刺、四套模拟与完整程序都留着，明年可直接复用。

## 1. 概况

| 项 | 内容 |
|---|---|
| 赛项 | 图像识别 |
| 当前届次 / 依据文件 | 2026 · `official-docs/2026/图像识别.docx`；`official-docs/2026/last-year-live-tasks/`（2025 三组真题）；`official-docs/2026/past-tutorials/` |
| 比赛日期 | 2026-12（已结束） |
| 参赛对象 / 组队 | 初中组 |
| 培训对象 | 零基础初中生：16 讲 × 40 分钟 + 冲刺 36 节 × 40 分钟 |
| 比赛形式 | 现场题：点阵识别程序 + 客观题 + 流程图与答辩（以官方文件为准） |
| 状态 | 已比完，待填 `复盘.md` |

## 2. 评分标准拆解

官方规则在 `official-docs/2026/图像识别.docx`，评分维度尚未逐条抄进这里；排明年计划前先补。

## 3. 时间线与当前阶段

- 培训安排：见 `archive/2026/image-recognition/training-plan/2026.md`
- 当前阶段：赛季结束
- 下一步：填复盘；新文件到了重排计划

## 4. 交付清单

- 学生页：`archive/2026/image-recognition/content/index.html`、`archive/2026/image-recognition/content/图像识别全课程.html`（16 讲 + 冲刺 + 题库 + 拓展）
- 系统课：`archive/2026/image-recognition/content/course-16-lessons/`（01–15 讲 + 07 补充）
- 练习：`archive/2026/image-recognition/content/exercises-and-mocks/`（客观题练习、全真模拟试卷 ×2、拓展练习_多形与空心、`sprint-exercises/` 完整程序 + 默写骨架 + data）
- 冲刺讲义：`archive/2026/image-recognition/content/sprint-notes/`；完整程序：`archive/2026/image-recognition/content/00-full-programs/`
- 教师：`archive/2026/image-recognition/content/teacher-tools/`
- 源码：无（全课程生成器已删除，全课程页为手工维护）

## 5. 结果与复盘

待登记（见 `复盘.md`）

## 6. 可复用资产

| 材料 | 路径 | 怎么复用 | 注意 |
|---|---|---|---|
| 16 讲系统课 | `archive/2026/image-recognition/content/course-16-lessons/` | 零基础起步课，按新赛项裁剪 |  |
| 全真模拟试卷 ×2、客观题练习 | `archive/2026/image-recognition/content/exercises-and-mocks/` | 阶段模拟 | 题型若变需补 |
| 完整程序与默写骨架 | `archive/2026/image-recognition/content/exercises-and-mocks/sprint-exercises/` | 赛前背诵与默写 | 核对今年官方是否允许 numpy |
| 去年现场题目 | `official-docs/2026/last-year-live-tasks/` | 最接近真题的模拟 | 只读 |

## 7. 层级阈值

练习 0.8 / 模拟 0.6（默认）。排明年计划时按新评分标准调整并写在这里。

## 8. 怎么构建与检查

- 本项目没有生成器；全部页面为手写页，改动后跑 `python engineering/scripts/check_links.py --orphans`
- 链接：`python engineering/scripts/check_links.py --orphans`
