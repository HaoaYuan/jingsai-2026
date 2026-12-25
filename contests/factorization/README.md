# 大数分解 · 项目台账

> 2026 届已比完，教材已归档到 `archive/2026/factorization/`（只读，复用时复制到 `out/`）。五讲课程、每日训练、模拟卷和报告模板都留着，明年换官方文件后重排计划即可复用。

## 1. 概况

| 项 | 内容 |
|---|---|
| 赛项 | 大数分解 |
| 当前届次 / 依据文件 | 2026 · `official-docs/2026/大数分解.doc`（另附素材索引与辅导策略 PDF） |
| 比赛日期 | 2026-12（已结束） |
| 参赛对象 / 组队 | 初中组，1–2 人一队 |
| 培训对象 | 零基础初中生：5 讲 + 8 天每日训练 |
| 比赛形式 | 现场 120 分钟：分解程序 + 两种算法效率对比 + 报告与陈述（以官方文件为准） |
| 状态 | 已比完，待填 `复盘.md` |

## 2. 评分标准拆解

官方评分表在 `official-docs/2026/大数分解.doc`，还没逐条抄进这里；排明年计划前先补这张表（维度 / 分值 / 要求要点 / 对应网页）。

## 3. 时间线与当前阶段

- 培训安排：见 `archive/2026/factorization/training-plan/2026.md`
- 当前阶段：赛季结束
- 下一步：填复盘；标注可复用材料；新文件到了复制计划重排

## 4. 交付清单

- 学生页：`archive/2026/factorization/content/index.html`（主页）、`archive/2026/factorization/content/大数分解全课程.html`（单页全套）、`archive/2026/factorization/content/大数分解.html`（讲义单页）
- 练习：`archive/2026/factorization/content/exercises-and-mocks/`（五讲练习页、模拟卷01、拓展卷01、每日训练与教师下发清单、课件、冲刺卷）
- 教师：`archive/2026/factorization/content/teacher-tools/`（参考解、辅导讲义、素材）
- 报告：`archive/2026/factorization/content/大数分解_6页PPT报告模板.pptx`、`archive/2026/factorization/content/大数分解_流程图与代码速记.pdf`
- 源码：`archive/2026/factorization/src/生成练习页.py`（主页、全课程、练习页、模拟卷）、`archive/2026/factorization/src/生成课件.py`、`archive/2026/factorization/src/生成PPT模板.py`、`archive/2026/factorization/src/生成流程图与代码PDF.py`

## 5. 结果与复盘

待登记（见 `复盘.md`）

## 6. 可复用资产

| 材料 | 路径 | 怎么复用 | 注意 |
|---|---|---|---|
| 五讲课件与练习 | `archive/2026/factorization/content/exercises-and-mocks/第0N讲_*/` | 新规则若仍考分解与效率，直接复用 | 先对照新评分标准筛一遍 |
| 模拟卷 01 / 拓展卷 01 | `archive/2026/factorization/content/exercises-and-mocks/` | 阶段模拟 | 按新题型补一套 |
| PPT 报告模板 | `archive/2026/factorization/content/大数分解_6页PPT报告模板.pptx` | 学生报告骨架 | 改封面与赛项名 |
| 流程图与代码速记 | `archive/2026/factorization/content/大数分解_流程图与代码速记.pdf` | 赛前发放 | 算法不变可原样用 |
| 历史训练与拓展素材 | `archive/2026/factorization/content/past-training-extras/` | 质数算法、费马小定理等讲义 | docx 为往年材料，用前校对 |

## 7. 层级阈值

练习 0.8 / 模拟 0.6（默认）。排明年计划时按新评分标准调整并写在这里。

## 8. 怎么构建与检查

- `python contests/factorization/src/生成练习页.py --selftest`（18/18）、`--verify`（17/17）
- `python contests/factorization/src/生成课件.py`（课件 pptx）
- 链接：`python engineering/scripts/check_links.py --orphans`
