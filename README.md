# 面向比赛的社团训练工程

这是一个**竞赛训练工程**：2026 届的教材已整体归档为原始材料，新培训按同一套流程从零开始——官方文件进项目，计划按天排，产出页发给学生在网页上作答、导出 JSON，极域回收后用分析器出三份文档。

## 一条工作流

```
官方文件（按年归档） → 培训计划（按天） → 产出页（out/，带编号）
   → 学生作答、导出 JSON → 极域回收 → 学情分析器 → 培训记录 / 学情卡 / 备赛看板 → 复盘、改计划
```

每一步的目录、模板和检查命令见 [engineering/workflows/README.md](engineering/workflows/README.md)。

## 目录怎么读

```
教学竞赛/
├── index.html / practice.html / teacher-practice.html    门户（总入口、学生练习目录、教师资料目录）
│
├── contests/                      有官方比赛文件的项目（计划与源头在这里，不放教材）
│   ├── _template/                  新赛项脚手架，复制即可开坑
│   ├── factorization/  image-recognition/  knowledge-engineering/     2026 届已收官，等新一届文件
│   ├── creative-making/  agent-design/             筹备中，待官方文件
│   └── <项目>/
│       ├── README.md         项目台账（概况、评分标准拆解、时间线、可复用资产、层级阈值）
│       ├── official-docs/<年份>/    规则、评分标准、真题，按年更新
│       ├── training-plan/           按天：<年份>.md
│       ├── learner-profiles/              极域回收的原始 JSON（只存本机，不入库）
│       └── 复盘.md
│
├── foundation/                      没有比赛文件、自有大纲的训练项目（编程闯关、数学原理），结构同上
│
├── out/                       新培训的产出，按项目分目录（学生页 + teacher-tools/）
│   └── math-principles/topics/          I1 费马小定理起，按专题页规范逐个产出
│
├── archive/2026/                 2026 届全部教材、题目、源码、旧门户（只读）
│
└── engineering/               工程层：workflows · templates · 分析工具 · json规范.md · scripts · plans
```

## 项目状态（2026-12-17）

| 项目 | 类型 | 状态 | 下一步 |
|---|---|---|---|
| 大数分解 / 图像识别 / 知识工程 | 赛项 | 2026 届教材已归档 | 等新一届官方文件 → 复制计划重排 → 复用归档材料（复制到 out/ 再改） |
| 编程闯关 / 数学原理 | 内功 | 训练中 | 数学原理专题页按规范逐个产出（I1 已完成）；编程闯关待新计划 |
| 创意制作 / 智能体设计 | 赛项 | 待官方文件 | 收齐启动清单 → 填台账第 1、2 节 → 排计划 |

## 三件最常用的事

- **加一个新赛项**：复制 `contests/_template/` → `contests/<名字>/`，官方文件放 `official-docs/<年份>/`，然后按 [新增赛项](engineering/workflows/新增赛项.md) 走。
- **做一个新产出页**：计划里有编号后，按 [做产出页](engineering/workflows/做学生网页.md) 把页面做到 `out/<项目>/`，学生做完导出 JSON。
- **收回作答出文档**：极域回收后打开 `engineering/analysis-tools/学情分析器.html`，选回收目录，导出培训记录、学情卡、备赛看板。

## 复用往届材料

归档区只读。看中某份讲义、题目或模拟卷，复制到 `out/<项目>/` 再改；生成器留在归档区作参考，不要重新运行。

## 规则与红线

见 [AGENTS.md](AGENTS.md)：学生页离线单文件、ES2017、答案不进学生页；学生原始 JSON 不入库；归档区不改；发布、删除、推送等操作先确认。

## 检查命令

```bash
python engineering/scripts/check_all.py              # 全仓链接与无入口页面
python engineering/scripts/check_links.py --orphans
```

变更记录见 [ROADMAP.md](ROADMAP.md)。

## 目录命名规范（2026-12-24 起）

所有目录名一律使用英文，对应关系：

| 旧名 | 新名 | 旧名 | 新名 |
|---|---|---|---|
| 赛项 | contests | 内功 | foundation |
| 归档 | archive | 官方文件 | official-docs |
| 培训计划 | training-plan | 学情 | learner-profiles |
| 内容 | content | _模板 | _template |
| 教师工具 | teacher-tools | 练习与模拟 | exercises-and-mocks |
| 系统课程16讲 | course-16-lessons | 冲刺讲义与速记 | sprint-notes |
| 午间学习单 | noon-worksheets | 每周一页 | weekly-page |
| 周课 | weekly-lessons | 专题 | topics |
| 数据（讲义内） | data-cn | 门户 | portal |

课程讲次目录：`第NN讲_××` → `lesson-NN-英文短名`（如 `第01讲_你好Python` → `lesson-01-hello-python`）。新建目录请直接用英文。
