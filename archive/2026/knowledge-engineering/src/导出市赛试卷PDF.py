"""导出知识工程市赛 5 套模拟卷（A--E）正规 A4 排版 PDF（学生试卷版 + 教师参考作答版）。

用法（在仓库根目录）：
    python "contests/knowledge-engineering/src/导出市赛试卷PDF.py"

输出：
    contests/knowledge-engineering/content/知识工程_市赛模拟卷A-E_学生版_A4.pdf
    contests/knowledge-engineering/content/teacher-tools/知识工程_市赛模拟卷A-E_参考作答_A4.pdf
"""
import re
import sys
import tempfile
from html import escape
from pathlib import Path

from playwright.sync_api import sync_playwright
from pypdf import PdfReader, PdfWriter

SRC = Path(__file__).resolve().parent
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from city_sprint_data import MOCK_ORDER, MOCKS, WRITTEN_KEYS
from 生成市赛冲刺 import LETTERS, md, md_html, render_graph_svg

TRACK = SRC.parent / "content"
OUT_STUDENT_PDF = TRACK / "知识工程_市赛模拟卷A-E_学生版_A4.pdf"
OUT_TEACHER_PDF = TRACK / "teacher-tools" / "知识工程_市赛模拟卷A-E_参考作答_A4.pdf"
OUT_EXPLAIN_PDF = TRACK / "teacher-tools" / "知识工程_市赛模拟卷A-E_全题答案与解析_A4.pdf"


def clean_dash(text):
    """统一用标准 ASCII 连字符或中文标点，避免不换行连字符。"""
    return text.replace("\u2011", "-")


# ---------------------------------------------------------------------------
# 一、学生版 A4 正规试卷 HTML 构建（单套卷精确 4 页，适配双面打印）
# ---------------------------------------------------------------------------
STUDENT_CSS = """
@page {
  size: A4;
  margin: 13mm 15mm 16mm 15mm;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  color: #111;
  background: #fff;
  font-family: "SimSun", "Songti SC", "NSimSun", serif;
  font-size: 9.8pt;
  line-height: 1.5;
}
h1, h2, h3, p { margin: 0; }
code {
  font-family: "Consolas", "Courier New", "SimSun", monospace;
  font-size: 9.2pt;
  background: #f3f4f6;
  border: 0.5pt solid #d1d5db;
  border-radius: 2pt;
  padding: 0.2mm 1.2mm;
  color: #111;
}

/* 正式试卷卷头 */
.paper-head {
  text-align: center;
  padding-bottom: 2.5mm;
  margin-bottom: 3mm;
  border-bottom: 2pt double #111;
}
.paper-kicker {
  font-family: "SimHei", "Microsoft YaHei", sans-serif;
  font-size: 9.5pt;
  letter-spacing: 0.8pt;
  color: #222;
  margin-bottom: 1.2mm;
}
.paper-title {
  font-family: "SimHei", "Microsoft YaHei", sans-serif;
  font-size: 16pt;
  font-weight: 700;
  letter-spacing: 1pt;
  color: #000;
  margin-bottom: 1.5mm;
}
.paper-sub {
  font-size: 9pt;
  color: #333;
  margin-bottom: 2.5mm;
}
.meta-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 9.5pt;
  margin: 2mm 0 2.5mm;
}
.meta-field {
  display: inline-block;
}
.meta-line {
  display: inline-block;
  width: 26mm;
  border-bottom: 0.8pt solid #222;
  margin-left: 1mm;
}
.score-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 8.8pt;
  margin-top: 1.5mm;
}
.score-table th, .score-table td {
  border: 0.75pt solid #333;
  padding: 1.1mm 2mm;
  text-align: center;
}
.score-table th {
  font-family: "SimHei", "Microsoft YaHei", sans-serif;
  font-weight: 700;
  background: #f5f5f5;
  white-space: nowrap;
}
.score-table td { height: 6.2mm; }

/* 大题标题条 */
.part-bar {
  font-family: "SimHei", "Microsoft YaHei", sans-serif;
  font-size: 10.6pt;
  font-weight: 700;
  background: #f2f3f5;
  border-left: 3pt solid #111;
  padding: 1.3mm 2.8mm;
  margin: 3mm 0 2.2mm;
  break-after: avoid;
}
.part-bar .part-note {
  font-family: "SimSun", serif;
  font-size: 9pt;
  font-weight: 400;
  color: #333;
  margin-left: 2mm;
}

/* 单选题 */
.mcq {
  margin: 0 0 2.4mm;
  break-inside: avoid;
}
.mcq-stem {
  font-weight: 400;
  text-align: justify;
  margin-bottom: 1mm;
}
.mcq-num {
  font-family: "SimHei", "Microsoft YaHei", sans-serif;
  font-weight: 700;
  margin-right: 1mm;
}
.paren {
  white-space: nowrap;
  font-family: "SimSun", serif;
  margin-left: 0.4mm;
}
.opts {
  padding-left: 5.5mm;
}
.opts.two-col {
  display: grid;
  grid-template-columns: 1fr 1fr;
  column-gap: 6mm;
  row-gap: 0.5mm;
}
.opt-item {
  display: flex;
  align-items: baseline;
  gap: 1.5mm;
  margin: 0.45mm 0;
}
.opt-ltr {
  font-family: "SimHei", "Microsoft YaHei", sans-serif;
  font-weight: 700;
  flex: none;
  width: 4.5mm;
}

/* 选择题答题卡 */
.ans-card-wrap {
  margin-top: 4mm;
  padding-top: 2mm;
  border-top: 0.8pt dashed #666;
  break-inside: avoid;
}
.ans-card-title {
  font-family: "SimHei", "Microsoft YaHei", sans-serif;
  font-size: 9.2pt;
  font-weight: 700;
  margin-bottom: 1.5mm;
}
.ans-card {
  width: 100%;
  border-collapse: collapse;
  font-size: 9pt;
}
.ans-card th, .ans-card td {
  border: 0.75pt solid #333;
  text-align: center;
  padding: 1.1mm 0;
}
.ans-card th {
  background: #f5f5f5;
  font-family: "SimHei", "Microsoft YaHei", sans-serif;
  width: 8.5%;
}
.ans-card th.lbl { width: 15%; }
.ans-card td { height: 7.5mm; }

/* 图形容器（黑白打印高对比度优化） */
.graph-box {
  margin: 1.8mm 0;
  padding: 1.8mm 2mm;
  border: 0.7pt solid #999;
  border-radius: 2pt;
  background: #fff;
  text-align: center;
  break-inside: avoid;
}
.graph-box svg {
  max-width: 100%;
  height: auto;
  display: inline-block;
}
.mcq .graph-box svg { max-height: 29mm; width: auto; }
.written .graph-box svg { max-height: 36mm; width: auto; }
.graph-cap {
  font-size: 8.2pt;
  color: #333;
  margin-top: 0.8mm;
}

/* 综合问答题（第 3 页起，11、12 在第 3 页，13 在第 4 页） */
.part2-start {
  break-before: page;
}
.written {
  margin: 0 0 3.5mm;
  break-inside: avoid;
}
.written.page-break {
  break-before: page;
}
.written-head {
  font-family: "SimHei", "Microsoft YaHei", sans-serif;
  font-size: 10.2pt;
  font-weight: 700;
  margin-bottom: 1.2mm;
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  border-bottom: 0.6pt solid #888;
  padding-bottom: 0.8mm;
}
.written-score {
  font-family: "SimSun", serif;
  font-size: 8.8pt;
  font-weight: 400;
  color: #333;
}
.written-prompt p {
  margin: 0 0 1.2mm;
  text-align: justify;
}
.draw-box {
  position: relative;
  border: 0.8pt solid #555;
  height: 30mm;
  margin: 1.5mm 0 1.2mm;
  background-image:
    linear-gradient(to right, #e5e7eb 0.4pt, transparent 0.4pt),
    linear-gradient(to bottom, #e5e7eb 0.4pt, transparent 0.4pt);
  background-size: 6mm 6mm;
}
.draw-box.tall {
  height: 44mm;
}
.draw-label {
  position: absolute;
  top: 1mm;
  left: 2mm;
  font-size: 7.8pt;
  color: #666;
  background: rgba(255, 255, 255, 0.85);
  padding: 0 1mm;
}
.lines {
  list-style: none;
  padding: 0;
  margin: 0.8mm 0 0;
}
.lines li {
  height: 7.2mm;
  border-bottom: 0.65pt solid #888;
}
.written.page-break .lines li {
  height: 8.8mm;
}
"""


def can_two_col(options):
    """四个选项都足够短时排成双列，既紧凑又整齐。"""
    return all(len(opt) <= 18 for opt in options)


def build_student_mock_html(key):
    mock = MOCKS[key]
    letter_upper = key.upper()

    # 单选题 HTML
    mcq_blocks = []
    for idx, q in enumerate(mock["questions"], 1):
        graph_html = render_graph_svg(q["graph"]) if q.get("graph") else ""
        two_col_cls = " two-col" if can_two_col(q["options"]) else ""
        opts_html = "".join(
            '<div class="opt-item"><span class="opt-ltr">%s.</span><span>%s</span></div>'
            % (LETTERS[i], md(clean_dash(opt)))
            for i, opt in enumerate(q["options"])
        )
        mcq_blocks.append(
            '<div class="mcq">'
            '<div class="mcq-stem"><span class="mcq-num">%d.</span>%s<span class="paren">（　）</span></div>'
            '%s<div class="opts%s">%s</div></div>'
            % (idx, md(clean_dash(q["q"])), graph_html, two_col_cls, opts_html)
        )

    # 问答题 HTML（11、12 在第 3 页；13 在第 4 页，确保稳定 4 页双面印刷）
    written_blocks = []
    for idx, w in enumerate(mock["written"]):
        q_num = 11 + idx
        graph_html = render_graph_svg(w["graph"]) if w.get("graph") else ""
        is_third = (idx == 2)
        draw_cls = " tall" if is_third else ""
        draw_html = (
            '<div class="draw-box%s"><span class="draw-label">绘图 / 搜索树 / 语义网络作答区</span></div>' % draw_cls
            if w.get("draw") else ""
        )
        # 精细调配手写行数，保证第 3 页恰好装下 11+12、第 4 页舒展装下 13
        if idx == 0:
            n_lines = 5 if w.get("draw") else 6
        elif idx == 1:
            n_lines = 6 if not w.get("draw") else 5
        else:
            n_lines = 10 if w.get("draw") else 13
        lines_html = "".join("<li></li>" for _ in range(n_lines))
        cls_extra = " page-break" if is_third else ""
        written_blocks.append(
            '<div class="written%s">'
            '<div class="written-head">'
            '<span>%d. %s（20 分）</span>'
            '<span class="written-score">本题得分：______ / 20</span>'
            '</div>'
            '%s<div class="written-prompt">%s</div>%s'
            '<ul class="lines">%s</ul>'
            '</div>'
            % (cls_extra, q_num, escape(w["title"]), graph_html, md_html(clean_dash(w["prompt"])), draw_html, lines_html)
        )

    ans_headers = "".join("<th>%d</th>" % i for i in range(1, 11))
    ans_cells = "".join("<td></td>" for _ in range(10))

    body = f"""
<div class="paper-head">
  <div class="paper-kicker">2026 年青少年人工智能素养提升实践活动 · junior-group</div>
  <div class="paper-title">知识工程市赛全真模拟试卷（{letter_upper} 卷）</div>
  <div class="paper-sub">{escape(mock["subtitle"])} · 考试时间 {mock["minutes"]} 分钟 · 满分 100 分（无框架表示）</div>
  <div class="meta-row">
    <span class="meta-field">学校/班级：<span class="meta-line"></span></span>
    <span class="meta-field">姓名：<span class="meta-line"></span></span>
    <span class="meta-field">学号/考号：<span class="meta-line"></span></span>
  </div>
  <table class="score-table">
    <thead>
      <tr>
        <th>题号</th>
        <th>一、单选（40 分）</th>
        <th>第 11 题（20 分）</th>
        <th>第 12 题（20 分）</th>
        <th>第 13 题（20 分）</th>
        <th>总分（100 分）</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <th>得分</th><td></td><td></td><td></td><td></td><td></td>
      </tr>
    </tbody>
  </table>
</div>

<div class="part-bar">一、单项选择题<span class="part-note">（共 10 小题，每小题 4 分，共 40 分。每题只有一个正确选项，请填入括号与答题栏）</span></div>
{"".join(mcq_blocks)}

<div class="ans-card-wrap">
  <div class="ans-card-title">单项选择题答题栏（请将 1--10 题答案字母抄入下表，便于核分）</div>
  <table class="ans-card">
    <tr><th class="lbl">题号</th>{ans_headers}</tr>
    <tr><th class="lbl">答案</th>{ans_cells}</tr>
  </table>
</div>

<div class="part2-start">
  <div class="part-bar">二、综合应用与问答题<span class="part-note">（共 3 小题，每小题 20 分，共 60 分。请按步写出完整依据、公式或过程）</span></div>
  {"".join(written_blocks)}
</div>
"""
    return (
        '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
        f'<title>知识工程市赛模拟试卷 {letter_upper}</title><style>{STUDENT_CSS}</style></head>'
        f'<body>{body}</body></html>'
    )


# ---------------------------------------------------------------------------
# 二、教师参考作答 A4 正规排版 HTML 构建（无折叠三角、分步采分点清晰）
# ---------------------------------------------------------------------------
TEACHER_CSS = """
@page {
  size: A4;
  margin: 13mm 15mm 16mm 15mm;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  color: #111;
  background: #fff;
  font-family: "SimSun", "Songti SC", "NSimSun", serif;
  font-size: 9.5pt;
  line-height: 1.48;
}
h1, h2, h3, p { margin: 0; }
code {
  font-family: "Consolas", "Courier New", "SimSun", monospace;
  font-size: 8.9pt;
  background: #f3f4f6;
  border: 0.5pt solid #d1d5db;
  border-radius: 2pt;
  padding: 0.2mm 1mm;
  color: #111;
}
.t-head {
  text-align: center;
  border-bottom: 2pt double #111;
  padding-bottom: 2mm;
  margin-bottom: 3mm;
}
.t-title {
  font-family: "SimHei", "Microsoft YaHei", sans-serif;
  font-size: 14.5pt;
  font-weight: 700;
  margin-bottom: 1mm;
}
.t-sub {
  font-size: 8.8pt;
  color: #333;
}
.sec-bar {
  font-family: "SimHei", "Microsoft YaHei", sans-serif;
  font-size: 10.2pt;
  font-weight: 700;
  background: #f2f3f5;
  border-left: 3pt solid #111;
  padding: 1.2mm 2.5mm;
  margin: 2.8mm 0 2mm;
  break-after: avoid;
}
.quick-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 8.8pt;
  margin-bottom: 2.5mm;
}
.quick-table td {
  border: 0.7pt solid #444;
  padding: 1.2mm 1.8mm;
  width: 20%;
}
.quick-table .q-ans {
  font-family: "SimHei", "Microsoft YaHei", sans-serif;
  font-weight: 700;
}
.mcq-key {
  margin: 0 0 1.8mm;
  padding-bottom: 1.4mm;
  border-bottom: 0.5pt dashed #bbb;
  break-inside: avoid;
}
.mcq-key-head {
  font-family: "SimHei", "Microsoft YaHei", sans-serif;
  font-size: 9.2pt;
  font-weight: 700;
  margin-bottom: 0.5mm;
}
.mcq-key-exp {
  padding-left: 2.5mm;
  border-left: 2pt solid #444;
  color: #222;
}
.w-key {
  margin: 0 0 3.2mm;
  padding: 2mm 2.5mm;
  border: 0.7pt solid #666;
  border-radius: 2pt;
  break-inside: avoid;
}
.w-key-head {
  font-family: "SimHei", "Microsoft YaHei", sans-serif;
  font-size: 10pt;
  font-weight: 700;
  border-bottom: 0.6pt solid #888;
  padding-bottom: 0.8mm;
  margin-bottom: 1.5mm;
}
.w-sub {
  font-family: "SimHei", "Microsoft YaHei", sans-serif;
  font-size: 9.2pt;
  font-weight: 700;
  margin: 1.4mm 0 0.6mm;
}
.w-list {
  margin: 0.4mm 0 1mm;
  padding-left: 1.5mm;
  list-style: none;
}
.w-list li {
  margin: 0.5mm 0;
  white-space: pre-line;
}
.graph-box {
  margin: 1.5mm 0;
  padding: 1.5mm;
  border: 0.6pt solid #999;
  text-align: center;
  break-inside: avoid;
}
.graph-box svg { max-height: 30mm; width: auto; display: inline-block; }
.graph-cap { font-size: 8pt; color: #333; margin-top: 0.6mm; }
"""


def build_teacher_mock_html(key):
    mock = MOCKS[key]
    letter_upper = key.upper()

    # 10 题速查表（2 行 5 列）
    cells = []
    for i, q in enumerate(mock["questions"], 1):
        cells.append(
            '<td><span class="q-ans">%d. %s</span> · %s</td>'
            % (i, LETTERS[q["answer"]], escape(q["topic"]))
        )
    quick_html = (
        '<table class="quick-table">'
        '<tr>%s</tr><tr>%s</tr></table>'
        % ("".join(cells[:5]), "".join(cells[5:]))
    )

    # 逐题精简解析
    mcq_keys = []
    for i, q in enumerate(mock["questions"], 1):
        mcq_keys.append(
            '<div class="mcq-key">'
            '<div class="mcq-key-head">第 %d 题（%s）· 答案：%s</div>'
            '<div class="mcq-key-exp">%s</div>'
            '</div>'
            % (i, escape(q["topic"]), LETTERS[q["answer"]], md(clean_dash(q["explain"])))
        )

    # 三道大题参考作答与分步采分点
    written_keys = []
    for idx, w in enumerate(mock["written"]):
        q_num = 11 + idx
        points = WRITTEN_KEYS[w["id"]]
        graph_html = render_graph_svg(w["graph"]) if w.get("graph") else ""
        pts_li = "".join("<li>%s</li>" % md(clean_dash(x)) for x in points)
        written_keys.append(
            '<div class="w-key">'
            '<div class="w-key-head">第 %d 题 · %s（20 分 · %s）</div>'
            '%s'
            '<div class="w-sub">参考作答与分步采分点（只写结论不得满分，每步须有依据）</div>'
            '<ul class="w-list">%s</ul>'
            '</div>'
            % (q_num, escape(w["title"]), escape(w["topic"]), graph_html, pts_li)
        )

    body = f"""
<div class="t-head">
  <div class="t-title">2026 知识工程市赛模拟试卷（{letter_upper} 卷）· 参考答案与分步评分标准</div>
  <div class="t-sub">{escape(mock["subtitle"])} · 教师讲评与阅卷专用（单选 40 分 + 问答 60 分）</div>
</div>

<div class="sec-bar">一、单项选择题答案速查与解析（每题 4 分，共 40 分）</div>
{quick_html}
{"".join(mcq_keys)}

<div class="sec-bar">二、综合应用与问答题参考作答与采分点（每题 20 分，共 60 分）</div>
{"".join(written_keys)}
"""
    return (
        '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
        f'<title>知识工程市赛模拟试卷 {letter_upper} 参考答案</title><style>{TEACHER_CSS}</style></head>'
        f'<body>{body}</body></html>'
    )


# ---------------------------------------------------------------------------
# 三、全题答案与解析讲评版 A4 HTML 构建（含原题干 + 选项 + 答案高亮 + 详解 + 问答原题与采分点）
# ---------------------------------------------------------------------------
EXPLAIN_CSS = """
@page {
  size: A4;
  margin: 12mm 14mm 15mm 14mm;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  color: #111;
  background: #fff;
  font-family: "SimSun", "Songti SC", "NSimSun", serif;
  font-size: 9.2pt;
  line-height: 1.44;
}
h1, h2, h3, p { margin: 0; }
code {
  font-family: "Consolas", "Courier New", "SimSun", monospace;
  font-size: 8.6pt;
  background: #f3f4f6;
  border: 0.5pt solid #d1d5db;
  border-radius: 2pt;
  padding: 0.15mm 1mm;
  color: #111;
}
.e-head {
  text-align: center;
  border-bottom: 2pt double #111;
  padding-bottom: 1.8mm;
  margin-bottom: 2.2mm;
}
.e-kicker {
  font-family: "SimHei", "Microsoft YaHei", sans-serif;
  font-size: 8.8pt;
  color: #333;
  margin-bottom: 0.8mm;
}
.e-title {
  font-family: "SimHei", "Microsoft YaHei", sans-serif;
  font-size: 14.5pt;
  font-weight: 700;
  margin-bottom: 0.8mm;
}
.e-sub {
  font-size: 8.5pt;
  color: #333;
}
.quick-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 8.4pt;
  margin: 1.8mm 0 2.2mm;
}
.quick-table td {
  border: 0.65pt solid #444;
  padding: 0.9mm 1.6mm;
  width: 20%;
}
.quick-table .q-ans {
  font-family: "SimHei", "Microsoft YaHei", sans-serif;
  font-weight: 700;
  color: #991b1b;
}
.sec-bar {
  font-family: "SimHei", "Microsoft YaHei", sans-serif;
  font-size: 10pt;
  font-weight: 700;
  background: #f2f3f5;
  border-left: 3pt solid #111;
  padding: 1.1mm 2.5mm;
  margin: 2.2mm 0 1.8mm;
  break-after: avoid;
}
.mcq {
  margin: 0 0 2.2mm;
  padding-bottom: 1.6mm;
  border-bottom: 0.5pt dashed #ccc;
  break-inside: avoid;
}
.mcq-stem {
  text-align: justify;
  margin-bottom: 0.7mm;
}
.mcq-num {
  font-family: "SimHei", "Microsoft YaHei", sans-serif;
  font-weight: 700;
  margin-right: 0.8mm;
}
.ans-badge {
  font-family: "SimHei", "Microsoft YaHei", sans-serif;
  font-weight: 700;
  color: #991b1b;
  white-space: nowrap;
  margin-left: 0.8mm;
}
.topic-tag {
  font-size: 8pt;
  color: #444;
  border: 0.5pt solid #999;
  border-radius: 2pt;
  padding: 0 1.2mm;
  margin-left: 1.5mm;
  white-space: nowrap;
}
.opts {
  padding-left: 4.5mm;
  margin-bottom: 0.9mm;
}
.opts.two-col {
  display: grid;
  grid-template-columns: 1fr 1fr;
  column-gap: 5mm;
  row-gap: 0.3mm;
}
.opt-item {
  display: flex;
  align-items: baseline;
  gap: 1.2mm;
  margin: 0.3mm 0;
}
.opt-item.is-right {
  font-weight: 700;
  color: #991b1b;
}
.opt-ltr {
  font-family: "SimHei", "Microsoft YaHei", sans-serif;
  font-weight: 700;
  flex: none;
  width: 4.2mm;
}
.exp-box {
  background: #f7f8f9;
  border-left: 2.2pt solid #374151;
  padding: 1mm 2.2mm;
  font-size: 8.8pt;
  color: #222;
}
.exp-box b {
  font-family: "SimHei", "Microsoft YaHei", sans-serif;
  color: #111;
}
.graph-box {
  margin: 1.2mm 0;
  padding: 1.2mm 1.5mm;
  border: 0.6pt solid #999;
  text-align: center;
  background: #fff;
  break-inside: avoid;
}
.mcq .graph-box svg { max-height: 25mm; width: auto; display: inline-block; }
.w-block .graph-box svg { max-height: 30mm; width: auto; display: inline-block; }
.graph-cap { font-size: 7.8pt; color: #333; margin-top: 0.5mm; }

.part2-start {
  break-before: page;
}
.w-block {
  margin: 0 0 2.8mm;
  padding: 1.8mm 2.4mm;
  border: 0.7pt solid #666;
  border-radius: 2pt;
  break-inside: avoid;
}
.w-head {
  font-family: "SimHei", "Microsoft YaHei", sans-serif;
  font-size: 9.8pt;
  font-weight: 700;
  border-bottom: 0.6pt solid #888;
  padding-bottom: 0.7mm;
  margin-bottom: 1.2mm;
  display: flex;
  justify-content: space-between;
  align-items: baseline;
}
.w-prompt p {
  margin: 0 0 0.9mm;
  text-align: justify;
}
.w-ans-wrap {
  margin-top: 1.4mm;
  padding: 1.4mm 2mm;
  background: #f7f8f9;
  border-left: 2.5pt solid #991b1b;
}
.w-ans-title {
  font-family: "SimHei", "Microsoft YaHei", sans-serif;
  font-size: 8.9pt;
  font-weight: 700;
  color: #991b1b;
  margin-bottom: 0.6mm;
}
.w-list {
  margin: 0;
  padding-left: 0.8mm;
  list-style: none;
  font-size: 8.8pt;
}
.w-list li {
  margin: 0.45mm 0;
  white-space: pre-line;
}
"""


def build_explain_mock_html(key):
    mock = MOCKS[key]
    letter_upper = key.upper()

    cells = [
        '<td><span class="q-ans">%d. %s</span> · %s</td>'
        % (i, LETTERS[q["answer"]], escape(q["topic"]))
        for i, q in enumerate(mock["questions"], 1)
    ]
    quick_html = (
        '<table class="quick-table">'
        '<tr>%s</tr><tr>%s</tr></table>'
        % ("".join(cells[:5]), "".join(cells[5:]))
    )

    mcq_blocks = []
    for idx, q in enumerate(mock["questions"], 1):
        ans_i = q["answer"]
        ans_l = LETTERS[ans_i]
        graph_html = render_graph_svg(q["graph"]) if q.get("graph") else ""
        two_col_cls = " two-col" if can_two_col(q["options"]) else ""
        opts_html = "".join(
            '<div class="opt-item%s"><span class="opt-ltr">%s.</span><span>%s%s</span></div>'
            % (
                " is-right" if i == ans_i else "",
                LETTERS[i],
                md(clean_dash(opt)),
                "　✓" if i == ans_i else "",
            )
            for i, opt in enumerate(q["options"])
        )
        mcq_blocks.append(
            '<div class="mcq">'
            '<div class="mcq-stem"><span class="mcq-num">%d.</span>%s'
            '<span class="ans-badge">（ %s ）</span><span class="topic-tag">%s</span></div>'
            '%s<div class="opts%s">%s</div>'
            '<div class="exp-box"><b>【答案 %s · 解析】</b>%s</div>'
            '</div>'
            % (
                idx,
                md(clean_dash(q["q"])),
                ans_l,
                escape(q["topic"]),
                graph_html,
                two_col_cls,
                opts_html,
                ans_l,
                md(clean_dash(q["explain"])),
            )
        )

    w_blocks = []
    for idx, w in enumerate(mock["written"]):
        q_num = 11 + idx
        graph_html = render_graph_svg(w["graph"]) if w.get("graph") else ""
        pts_li = "".join("<li>%s</li>" % md(clean_dash(x)) for x in WRITTEN_KEYS[w["id"]])
        w_blocks.append(
            '<div class="w-block">'
            '<div class="w-head"><span>第 %d 题 · %s（20 分）</span><span class="topic-tag">%s</span></div>'
            '%s<div class="w-prompt">%s</div>'
            '<div class="w-ans-wrap">'
            '<div class="w-ans-title">【参考作答与分步采分点】</div>'
            '<ul class="w-list">%s</ul>'
            '</div></div>'
            % (q_num, escape(w["title"]), escape(w["topic"]), graph_html, md_html(clean_dash(w["prompt"])), pts_li)
        )

    body = f"""
<div class="e-head">
  <div class="e-kicker">2026 年青少年人工智能素养提升实践活动 · 初中组 · 教师讲评与赛后复盘专版</div>
  <div class="e-title">知识工程市赛全真模拟试卷（{letter_upper} 卷）· 答案与逐题解析</div>
  <div class="e-sub">{escape(mock["subtitle"])} · 含完整原题、答案高亮、考点解析与分步采分点（单选 40 分 + 问答 60 分）</div>
</div>

{quick_html}
<div class="sec-bar">一、单项选择题 · 原题与逐题解析（共 10 小题，每小题 4 分，共 40 分）</div>
{"".join(mcq_blocks)}

<div class="part2-start">
  <div class="sec-bar">二、综合应用与问答题 · 原题、参考作答与分步采分点（共 3 小题，每小题 20 分，共 60 分）</div>
  {"".join(w_blocks)}
</div>
"""
    return (
        '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
        f'<title>知识工程市赛模拟试卷 {letter_upper} 答案与解析</title><style>{EXPLAIN_CSS}</style></head>'
        f'<body>{body}</body></html>'
    )


def footer_tpl(label):
    return (
        '<div style="width:100%;font-family:SimSun,serif;font-size:8.5pt;color:#444;'
        'text-align:center;border-top:0.5pt solid #bbb;padding-top:2.5pt;margin:0 15mm;">'
        f'{label}　·　第 <span class="pageNumber"></span> 页（共 <span class="totalPages"></span> 页）'
        '</div>'
    )


def export_all():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        stu_writer = PdfWriter()
        tea_writer = PdfWriter()
        exp_writer = PdfWriter()
        stu_page_idx = 0
        tea_page_idx = 0
        exp_page_idx = 0

        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()

            for key in MOCK_ORDER:
                upper = key.upper()
                # 1. 学生单卷
                stu_html = tmp / f"student_{key}.html"
                stu_pdf = tmp / f"student_{key}.pdf"
                stu_html.write_text(build_student_mock_html(key), encoding="utf-8")
                page.goto(stu_html.as_uri(), wait_until="load")
                page.pdf(
                    path=str(stu_pdf),
                    format="A4",
                    print_background=True,
                    prefer_css_page_size=True,
                    display_header_footer=True,
                    header_template="<div></div>",
                    footer_template=footer_tpl(f"2026 知识工程市赛全真模拟试卷（{upper} 卷 · 初中组）"),
                )
                r = PdfReader(str(stu_pdf))
                n_pages = len(r.pages)
                print(f"[学生卷] 模拟卷 {upper}: {n_pages} 页 A4")
                stu_writer.add_outline_item(f"模拟卷 {upper}（{MOCKS[key]['subtitle']}）", stu_page_idx)
                for pg in r.pages:
                    stu_writer.add_page(pg)
                stu_page_idx += n_pages

                # 2. 教师单卷参考作答
                tea_html = tmp / f"teacher_{key}.html"
                tea_pdf = tmp / f"teacher_{key}.pdf"
                tea_html.write_text(build_teacher_mock_html(key), encoding="utf-8")
                page.goto(tea_html.as_uri(), wait_until="load")
                page.pdf(
                    path=str(tea_pdf),
                    format="A4",
                    print_background=True,
                    prefer_css_page_size=True,
                    display_header_footer=True,
                    header_template="<div></div>",
                    footer_template=footer_tpl(f"2026 知识工程市赛模拟试卷（{upper} 卷）参考答案与评分标准"),
                )
                rt = PdfReader(str(tea_pdf))
                nt_pages = len(rt.pages)
                print(f"[教师卷] 模拟卷 {upper} 参考作答: {nt_pages} 页 A4")
                tea_writer.add_outline_item(f"模拟卷 {upper} · 参考答案与评分标准", tea_page_idx)
                for pg in rt.pages:
                    tea_writer.add_page(pg)
                tea_page_idx += nt_pages

                # 3. 全题答案与逐题解析（含原题讲评版）
                exp_html = tmp / f"explain_{key}.html"
                exp_pdf = tmp / f"explain_{key}.pdf"
                exp_html.write_text(build_explain_mock_html(key), encoding="utf-8")
                page.goto(exp_html.as_uri(), wait_until="load")
                page.pdf(
                    path=str(exp_pdf),
                    format="A4",
                    print_background=True,
                    prefer_css_page_size=True,
                    display_header_footer=True,
                    header_template="<div></div>",
                    footer_template=footer_tpl(f"2026 知识工程市赛模拟试卷（{upper} 卷）全题答案与逐题解析"),
                )
                re_pdf = PdfReader(str(exp_pdf))
                ne_pages = len(re_pdf.pages)
                print(f"[详解卷] 模拟卷 {upper} 全题答案与解析: {ne_pages} 页 A4")
                exp_writer.add_outline_item(f"模拟卷 {upper} · 全题答案与逐题解析", exp_page_idx)
                for pg in re_pdf.pages:
                    exp_writer.add_page(pg)
                exp_page_idx += ne_pages

            browser.close()

        OUT_STUDENT_PDF.parent.mkdir(parents=True, exist_ok=True)
        with OUT_STUDENT_PDF.open("wb") as f:
            stu_writer.write(f)
        print(f"已生成学生版 A4 试卷合集：{OUT_STUDENT_PDF}（共 {stu_page_idx} 页）")

        OUT_TEACHER_PDF.parent.mkdir(parents=True, exist_ok=True)
        with OUT_TEACHER_PDF.open("wb") as f:
            tea_writer.write(f)
        print(f"已生成教师版 A4 参考作答：{OUT_TEACHER_PDF}（共 {tea_page_idx} 页）")

        OUT_EXPLAIN_PDF.parent.mkdir(parents=True, exist_ok=True)
        with OUT_EXPLAIN_PDF.open("wb") as f:
            exp_writer.write(f)
        print(f"已生成全题答案与解析 A4 讲评版：{OUT_EXPLAIN_PDF}（共 {exp_page_idx} 页）")


if __name__ == "__main__":
    export_all()
