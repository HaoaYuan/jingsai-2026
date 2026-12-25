# Repository Guidelines

面向比赛的社团训练工程（原「2026 青少年人工智能素养提升实践活动备赛知识库」）。本文件是规范真源，只记长期稳定的规则；流程细节在 `engineering/workflows/`，变更在 `ROADMAP.md`。

## 1. 项目结构与放置规则

```
门户（根目录）   index.html · practice.html · teacher-practice.html
contests/            有官方比赛文件的项目：_模板、大数分解、图像识别、知识工程、创意制作、智能体设计
foundation/            无比赛文件、自有大纲的训练项目：编程闯关、数学原理
out/             新培训的产出，按项目分目录：<项目>/topics/、<项目>/teacher-tools/ 等
archive/2026/       2026 届全部教材、源码、旧门户，只读
engineering/     workflows · templates · 分析工具 · json规范.md · scripts · plans
```

项目目录（赛项或内功）只放四样：`README.md`（台账）· `official-docs/<年份>/`（内功项目用大纲代替）· `training-plan/` · `learner-profiles/`（不入库）· `复盘.md`。**教材和产出不放在项目目录里，统一放 `out/`。**

- **计划先行**：任何产出都对应 `training-plan/` 里的一行，网页编号 = 计划里的编号；没有计划不做内容。
- **产出去 out/**：学生页放 `out/<项目>/`（专题页放 `out/<项目>/topics/`），教师材料放 `out/<项目>/teacher-tools/`。
- **归档只读**：`archive/2026/` 是原始材料，不修改、不重新运行其中的生成器；要复用就复制到 `out/` 再改。
- **源随项目走**：新写的生成器放在 `out/<项目>/src/` 或 `engineering/scripts/`（公用），顶部一行定位输出目录，不写死别的路径。
- **教师与学生分离**：学生页只放题面、提示、预期输出；参考解放 `teacher-tools/`。
- **官方文件按年归档**：新一届文件放 `official-docs/<年份>/`，旧年份不删；培训计划每条标注依据的文件。
- **临时产物**：一律放 `.tmp/<task>/`（已 ignore），完成后只清本次的。

## 2. 工作流（细节见 engineering/workflows/）

官方文件 → 培训计划（按天） → 产出页（out/） → 学生作答导出 JSON → 极域回收 → 学情分析器 → 培训记录 / 学情卡 / 备赛看板 → 复盘。

- 新赛项：复制 `contests/_template/`，先收齐启动清单，再填台账第 1、2 节，再排计划。
- 做产出页：**所有新建与 `out/` 下的学生单（专题页 / 练习页 / 午间学习单）与教师讲义 / 参考解答，统一采用「一屏一课」模板体系**。专题页走 `engineering/workflows/做专题页.md`（从 `engineering/templates/专题页模板.html` 复制）；练习页 / 午间学习单走 `engineering/workflows/做学生网页.md`（从 `engineering/templates/单页练习模板.html` 复制）；教师讲义 / 参考解答统一从 `engineering/templates/教师讲义模板.html` 复制。都放到 `out/<项目>/`，学生页导出必须符合 `engineering/json规范.md`。新专题按 `foundation/math-principles/training-plan/内功内容全景图.md` 第六节「三年排期」从简单（第 1 年上）起推进。
- 收 JSON：极域按「桌面 `*.json`」回收；一人一文件，文件名 `作答_<网页编号>_<姓名>.json`。
- 出文档：`engineering/analysis-tools/学情分析器.html`，原始 JSON 只存项目 `learner-profiles/`，入库的只有匿名汇总。

## 3. 学生网页技术规范

- **离线单文件**：CSS/JS 全部内嵌，零外部请求（不得出现 `http://`、`https://`、`<script src=`、`<link `）；兼容 ES2017（不用 `?.`、`??`、`.flat()`、`Object.fromEntries`）。
- **可打印**：有 `@media print`，实验台/交互在打印时隐藏，提示可打印。
- **命名**：`<网页编号>_<主题>.html` 或沿用既有下发名；**不改已下发页面的路径和文件名**（迁移除外，需全仓链接重写并跑检查）。
- **localStorage 键不改**：`ck_progress_v1` / `ck_draft_*`、`ds{NN}_practice_v1`、`py{NN}_practice_v1`、`py_all_course_v1`、`qbank_imgrec_v1`、`imgrec_mock2_v1`、`imgrec_ext1_v1`、`mp_progress_v1` / `mp_settings_v1`、`mp_sheet03_v1`、`mp_sheet05_v1`、`knowledge_engineering_course_v1`。
- **数据格式**（`图形N.txt`）：`'0'`/`'1'` 稠密网格，ASCII 无 BOM，CRLF。
- **数学课程代码约定**：练习的 `print` 行用 `# => <预期输出>` 标注；入门参考解独立运行，有 `text` 代码块时作为 stdin。
- **作答 JSON**：按 `engineering/json规范.md`（schema `jiaoxue-xunlian/v1`），字段、乱填信号、层级口径以该文件为准。

## 4. 验证命令

```bash
python engineering/scripts/check_all.py               # 全仓链接、无入口页面与一屏一课全页体检
python engineering/scripts/check_links.py --orphans
python engineering/scripts/check_topic.py             # 学生单、教师讲义与三份模板专项体检
```

归档区的生成器与自检已冻结，不纳入日常检查，也不要重新运行（它们按 2026 年的目录布局输出链接）。新写生成器时，自检命令写进对应工作流并加入 `check_all.py`。

## 5. 红线（与全局规范一致，这里只列项目相关）

- 学生页不得出现参考答案、教师材料或外部请求。
- 学生原始 JSON、姓名、成绩等隐私只存本机 `learner-profiles/`，不入库、不外发；入库的分析结果只允许匿名汇总。
- 删除文件/目录、覆盖用户数据、改写历史、force-push、公开发布，一律先说明影响与恢复方式再等确认。
- 不编造：官方规则、评分标准、成绩、学生表现缺失时写「待收 / 待登记」。

## 6. Git

- 默认 `main`；`.gitignore` 只排除缓存/临时/锁文件/IDE 配置，成品一律入库，保证 fresh clone 可用。
- 只在明确要求时 `add` / `commit` / `push`；按具体路径暂存本会话的纯净改动（禁用 `-A`、`.`、`-u`、`-a`），同文件混有无关改动则跳过并说明。
- 提交信息用中文写清改动、原因与影响，前缀 `init:` `feat:` `fix:` `refactor:` `docs:` `chore:`，不加 `Co-Authored-By`。
- 生成器与其成品一起提交；任务结束前 `git status --short` 不得有未入库的成品（`out/` 是成品，入库；`learner-profiles/` 不入库）。

## 7. 文档维护

- `README.md` 只写当前真实状态；`ROADMAP.md` 「最近完成」倒序最多 20 条，以北京时间 `YYYY-MM-DD HH:MM` 开头并注明验证方式与结果，超出的移到 `engineering/plans/ROADMAP-archive.md`。
- 项目台账（各 `README.md`）在阶段变化、交付增减时更新；训练与验收记录只写匿名汇总。
- 改了本文件描述的内容，就同步更新本文件。
