# 作答记录 JSON 规范（v1）

> 适用于所有发给学生的单页网页。目标：学生做完导出一份 JSON，极域按「桌面 `*.json`」整班回收，分析工具直接读，老师不用打开任何一个文件就能看到「谁练到哪了」。
>
> 规范真源就是本文件。页面模板 `engineering/templates/单页练习模板.html` 已按本规范实现，新页面一律从模板复制，不要手写导出逻辑。

## 1. 一人一文件

- **文件名固定**：`作答_<网页编号>_<姓名>.json`，例：`作答_DS-D03_张三.json`。姓名去掉空格和特殊符号。
- **保存位置**：桌面（浏览器默认下载目录即可，页面上写明「保存到桌面」）。极域回收时选「桌面上的 *.json」。
- **一人一份**：同一张网页、同一个学生，只有一份文件；重复导出以最后一次为准（文件含 `session.end` 时间）。

## 2. 字段

```json
{
  "schema": "jiaoxue-xunlian/v1",
  "page": {
    "id": "DS-D03",
    "title": "大数分解 · 每日训练第 3 天",
    "project": "factorization",
    "planDate": "2026-12-17",
    "durationMin": 40,
    "kind": "练习"
  },
  "student": { "name": "张三", "class": "七年级(3)班", "id": "" },
  "session": {
    "start": "2026-12-17T12:40:05+08:00",
    "end": "2026-12-17T13:12:40+08:00",
    "totalSeconds": 1955,
    "activeSeconds": 1610
  },
  "questions": [
    {
      "id": "q1", "type": "choice", "prompt": "下面哪个是质数？",
      "options": ["87", "91", "97", "119"],
      "answer": "C", "correctAnswer": "C", "correct": true, "score": 2, "maxScore": 2,
      "firstSeconds": 6, "seconds": 14, "attempts": 1, "hintUsed": false
    },
    {
      "id": "q7", "type": "code", "prompt": "读入 n，判断是不是质数",
      "answer": "n = int(input())\n...",
      "correctAnswer": "", "correct": false, "score": 3, "maxScore": 10,
      "firstSeconds": 95, "seconds": 620, "attempts": 4, "runs": 4, "testsPassed": "2/4", "hintUsed": true
    }
  ],
  "client": { "exportedAt": "2026-12-17T13:13:02+08:00", "version": "1" }
}
```

| 字段 | 必填 | 说明 |
|---|---|---|
| `schema` | 是 | 固定 `jiaoxue-xunlian/v1`，分析工具据此识别 |
| `page.id` | 是 | 网页编号 = 培训计划里的编号（项目缩写-类型+序号，如 `DS-D03`、`SJ-M01`、`SX-W07`） |
| `page.planDate` | 是 | 培训计划里排的日期，`YYYY-MM-DD` |
| `page.kind` | 是 | `练习` / `模拟` / `午间卷` / `作品` |
| `student.name` / `class` | 是 | 页面顶部必填后才能开始；`id` 可空 |
| `session.*` | 是 | 自动计时；`activeSeconds` 扣掉切出页面的时间 |
| `questions[].type` | 是 | `judge` 判断 / `choice` 单选 / `multi` 多选 / `fill` 填空 / `code` 编程 / `written` 解答 / `work` 作品 |
| `questions[].answer` | 是 | 学生最终作答；编程题是完整代码文本 |
| `questions[].correct` | 是 | 客观题由页面判；编程题按测试组判；解答题、作品题留 `null`，由老师批改后在分析工具里录入 |
| `questions[].firstSeconds` | 是 | 从看到题到第一次落笔的秒数，乱填识别的关键 |
| `questions[].seconds` / `attempts` | 是 | 该题累计用时、修改次数 |
| `questions[].hintUsed` | 是 | 看过提示记 `true`，层级判断要用 |
| `client` | 是 | 导出时间与页面模板版本 |

## 3. 乱填识别（分析工具算，不信页面自己报）

分析工具拿到全班 JSON 后按下面规则打标，一条命中就列入「乱填名单」，并写明命中原因：

| 信号 | 规则 | 说明 |
|---|---|---|
| 秒选 | 客观题 `firstSeconds < 3` 的题 ≥ 一半 | 看都没看就点 |
| 全同 | 单选 ≥ 5 题且答案全为同一选项 | 瞎蒙的典型分布 |
| 整体过快 | 客观题总用时 < 题数 × 5 秒 | 整页扫过去 |
| 代码为空 | 编程题 `answer` 去空白后为空 | 直接跳过 |
| 代码雷同 | 与班上另一人代码完全相同（去空白后） | 复制粘贴，两人都标 |
| 时间异常 | `end` 早于 `start`、`activeSeconds` 为 0 或缺失 | 页面没正常走完 |
| 空答比例 | 未作答题 ≥ 一半 | 没做完或没做 |

## 4. 层级判定（面向比赛，四档）

分析工具按「正确率 + 是否独立 + 用时」给出每次记录的层级；学生学情卡取最近三次的趋势：

| 层级 | 判定 | 在备赛看板上的含义 |
|---|---|---|
| 达标可上场 | 正确率 ≥ 阈值，无乱填信号，提示使用 ≤ 1 题，用时在时限内 | 可以报名 / 进模拟 |
| 独立完成 | 正确率 ≥ 阈值 × 0.8，无乱填信号 | 再练一轮即可 |
| 入门 | 正确率 ≥ 阈值 × 0.5，或提示依赖明显 | 需要补同专题 |
| 未入门 | 其余 | 回周课重学 |

阈值按赛项写在各项目 `README.md`（默认：模拟卷 60 分及格线对应 0.6，练习对应 0.8），分析工具可临时改。

## 5. 隐私

- 原始 JSON 只放各项目 `learner-profiles/<年份>/` 目录，该目录已在 `.gitignore` 中，**不进仓库**。
- 进仓库的分析结果只有匿名汇总（学号或序号 + 班级），不出现姓名。
- 分析工具是离线单文件网页，不上传任何数据。
