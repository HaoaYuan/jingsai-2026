# ROADMAP 归档

超过「最近完成」20 条上限的旧条目，按时间倒序。只读，不再修改。

- 2026-12-03 09:04 数学原理新增[午间学习单 02 · 奇偶不变量](../../archive/2026/math-principles/content/noon-worksheets/学习单02_奇偶不变量_2026-12-03.html)（学生版，60 分钟：10 分钟读原理——七个杯子游戏、不变量、反证法、做题三步、三个坑——后做判断 4 题、选择 2 题、证明 2 题、构造 1 题、找错 1 题、读程序 1 题、出题 1 题，★ 至 ★★★ 分层选做，含 8×8 棋盘染色示意图；课后 4 道编程题：奇偶校验位、加减号的奇偶剪枝 + product 枚举、翻相邻两枚的广度优先可达状态、棋盘染色的不变量 + 回溯；`localStorage` 键 `mp_sheet02_v1`）与[参考解答](../../archive/2026/math-principles/content/teacher-tools/学习单02_奇偶不变量_参考解答_2026-12-03.html)（答案速查、评分与常见错误、Gomory 定理延伸、4 段参考程序）。与学习单 01 构成「一定有 / 不可能」一对，已接入总入口、学生练习目录和教师目录。

- 2026-12-02 11:59 抽屉原理午间学习单新增[第六部分编程题](../../archive/2026/math-principles/content/noon-worksheets/学习单01_抽屉原理_2026-12-02.html#code)：第 15 题最不利公式（含 -1 与追问「`n * (k - 1) + 1` 错在哪」）、第 16 题余数做抽屉找同余对、第 17 题生日月份计数与向上取整、第 18 题用 combinations 枚举「3 只不够、4 只够」，均为「读入 → 处理 → 输出」格式，带起手代码、测试组与预期输出、两级提示、横线作答区；课后或机房约 20 分钟，15–17 必做、18 选做。[参考解答](../../archive/2026/math-principles/content/teacher-tools/学习单01_抽屉原理_参考解答_2026-12-02.html#code)补 4 段参考程序、评分与常见错误。

- 2026-12-02 10:11 数学原理新增[午间学习单 01 · 抽屉原理](../../archive/2026/math-principles/content/noon-worksheets/学习单01_抽屉原理_2026-12-02.html)（学生版，60 分钟：10 分钟读原理与动笔验证 → 判断 4 题、选择 2 题、填空 1 题、证明 1 题、构造 1 题、找错 1 题、编程枚举 1 题、开放出题 1 题，★ 至 ★★★ 分层选做，两级提示，A4 打印样式，勾选保存在本机 `mp_sheet01_v1`）与[参考解答](../../archive/2026/math-principles/content/teacher-tools/学习单01_抽屉原理_参考解答_2026-12-02.html)（答案速查、每题评分要点与常见错误、两道拓展题完整证明与 Ramsey 枚举程序、10 分钟讲评顺序）。已接入总入口、学生练习目录和教师目录；`roadmap.html` 由生成器产出，未改动。

- 2026-12-02 06:24 数学四阶周课新增 11 套带对白的四格漫画，覆盖编程数学第 13–15 周及奥数第 1–5、13、15–16 周。「周二 · 学原理」可离线展开，独立 PNG 位于 `04_math-principles/assets/`。二进制、折返灯和格点最短路另有位权图、逐拍图和路径计数图。

- 2026-12-01 21:59 重构并拓展 `04_math-principles/` 四阶循序渐进体系（方案 A）：在单源生成器 `04_math-principles/teacher-tools/生成数学原理网页.py` 中确立 `第 1 阶小学启蒙 (index.html) -> 第 2 阶编程数学起步 (general.html，初中零基础推荐起点) -> 第 3 阶逻辑与奥数拔高 (olympiad.html) -> 第 4 阶竞赛算法进阶 (archive.html)` 四阶卡片导航条与各阶实时进度显示，打通第 1–3 阶第 16 周到下一阶主页的顺畅衔接；新增[四阶总路线图](../../archive/2026/math-principles/content/roadmap.html)（含四阶 368 题总进度、离线 30 秒 4 题起点自测、五大数学思想四阶螺旋上升纵览表及四大备赛赛项反向选学导航）；修平奥数线 W3/W8/W15 三处语法台阶（补全列表下标与四步读码说明，将 W15 及教师参考解的滚动数组改为直观逐行构造 `next_row`）；新增 3 处离线互动实验台（第 2 阶 W13 四位二进制开关、第 3 阶 W3 折返灯周期步进器、第 3 阶 W15 可施工格点标数板，与既有 W5–W7 真值实验共 6 处）；同步更新 `index.html`、`practice.html`、`teacher-practice.html` 与 `AGENTS.md`，全部既有学生路径与 `localStorage` 键名保持兼容。

- 2026-12-01 17:20 大数分解新增[初中组三天冲刺教案](../../archive/2026/factorization/content/teacher-tools/materials/factorization-three-day-sprint-2026-12-01.html)与[120 分钟学生模拟卷](../../archive/2026/factorization/content/exercises-and-mocks/factorization-sprint-mock-2026-12-01.html)。以分解与统计、双算法实测、报告与提交为主线，提供每天只有 45 分钟的压缩安排。参赛环境按规则采用 Python 3.10 或以上版本和标准内置库。教师、学生入口分别接入对应目录。

- 2026-12-01 16:14 为图像识别点阵设置 Git 检出换行规则。支持在各系统检出 CRLF 数据，并将 Mimosa 会话状态和视频工具锁文件纳入本地忽略规则。

- 2026-12-01 12:33 新增图像识别[B 方案完整代码教学与背诵页](../../archive/2026/image-recognition/content/00-full-programs/program-numpy-library.html)：紧扣 2026 新规「表示 -- 推理 -- 搜索」，收纳 NumPy 特征编码 + 字典图库检索匹配双版本完整代码（完整运行版与约 52 行考场精简背诵版），提供一键复制、8 处关键语句挖空默写、四段逐行解析、SVG 行宽比例图解、3 份 `data_mock2` 实测距离交互比对与无 NumPy 替换提示；已接入 `03_image-recognition/index.html`、`00-full-programs/README.md` 与 `teacher-practice.html`。

- 2026-12-01 12:25 重构[图像识别总导航页](../../archive/2026/image-recognition/content/index.html)：按 2026 官方新规则「表示 -- 推理 -- 搜索」完整收编本目录全部 50 份 HTML（补齐此前遗漏的 13 份新建页面，含 D01–D08 每日训练、130 道客观题、3 份 NumPy 课堂练习与教师工具），增设离线分类筛选标签与关键词搜索，严格师生分区并保留 `<!-- daily distribution links -->` 锚点及全部既有路径。

- 2026-12-01 12:20 编程闯关的[与、或、非投影讲义](../../archive/2026/coding-challenge/content/teacher-and-lessons/lesson-02-operators-and-conditions/logic-operators-lesson-2026-12-01.html)和[学生练习](../../archive/2026/coding-challenge/content/exercises-and-mocks/logic-operators-practice-2026-12-01.html)已在文件名中加入日期，两个资料目录使用新路径，旧地址可跳转。讲义含 7 幕。练习含 6 道选择题、代码草稿和 6 组输出核对，必做求最大值，选做升序排列。

- 2026-12-01 11:26 按 C 方案整理 `03_image-recognition/` 目录结构：在顶层建立[00 完整程序](../../archive/2026/image-recognition/content/00-full-programs/README.md)统一入口，落地 3 套开箱即跑的独立完整程序（`program_numpy_corners.py` NumPy 轮廓数转角版、`program_numpy_library.py` 对标 2026 新规的 NumPy 字典图库检索匹配版、`program_stdlib_backup.py` 纯标准库 27 行兜底版）及 `data/`、`data_mock2/` 逐字节点阵副本；清理 `exercises-and-mocks/sprint-exercises/.tmp/code2video-imgrec/` 临时渲染残留；同步更新 `03_image-recognition/index.html`、`practice.html` 与 `teacher-practice.html` 导航入口，保留全部既有学生路径不断链。

- 2026-12-01 08:54 新增[小学奥数思维与逻辑闯关](../../archive/2026/math-principles/content/olympiad.html)提高课，共 16 周。第 5 至 8 周设[逻辑专题](../../archive/2026/math-principles/content/olympiad/week-05.html)，用双开关、规则反例和真假谜题学习布尔运算。总入口、编程闯关地图和培训计划均提供入口，[教师页](../../archive/2026/math-principles/content/teacher-tools/olympiad-answers.html)收录 64 题参考解。

- 2026-12-03 10:02 大数分解[三天冲刺学生学习单](../../archive/2026/factorization/content/exercises-and-mocks/factorization-sprint-worksheet-2026-12-02.html)的试除与费马动画新增全程步骤列表，可点任一步回看。试除显示每次取余、重复整除、候选推进、停止、对应代码与分解式。费马三例从指数拆分讲到余数与判断。完整过程可打印，支持离线播放、暂停与逐步查看。

- 2026-12-03 11:47 两份午间学习单新增离线动画实验台（纯 CSS/JS，无外部库，ES2017；打印稿自动隐藏，无脚本时页面照常可读，卡片进入视口淡入）：01 抽屉原理加「13 个球放进 12 个抽屉」落球演示（可改成 12 个球对比「不保证」）与第 11 题「6 人关系图染色」（点边切换朋友 / 不是朋友，同色三角形自动涂出并计数，可切到 5 人找反例）；02 奇偶不变量加「七个杯子」（点杯子选中、翻 4 个或 3 个，奇偶徽标与变化序列实时显示）、第 8 题「加减号」实验台、第 11 题「棋盘盖多米诺」（点两格放一块、点块拿走、盖满触发庆祝，可切换剪对角 / 邻角）、第 12/13 题「一排硬币」（点相邻两枚翻转，「让程序走一遍」按广度优先逐个弹出可达状态）。两份学生版改为 A4 打印版式（约 10 / 11 页，含课后编程题 4 页），教师版「发放」说明同步更新并写明中午只需发前 6 / 7 页。
