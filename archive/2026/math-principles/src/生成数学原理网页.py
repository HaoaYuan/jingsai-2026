#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""数学原理课程网页生成器（单内容源）。

小学数学主课：elementary-math-lessons.md 与 elementary-math-exercises.md。
  生成 index.html、elementary-math/ 周页和独立教师参考解。

小学奥数思维提高课：olympiad-lessons.md 与 olympiad-exercises.md。
  生成 olympiad.html、olympiad/ 周页和独立教师参考解。

通用编程数学拓展：
  coding-math-lessons.md、coding-math-exercises.md
  生成 general.html、coding-math/week-01.html 至 week-16.html 和教师参考解。

跨赛项拓展归档：
  数学原理与编程实现.md   每周一个数学原理（周二学）
  数学原理泛化练习.md     周三、周四的泛化题（周三周四练）

  archive.html             归档总览：使用说明、每周入口、总进度
  weekly-page/第NN周_*.html    每周一个独立网页：周二学原理 / 周三变式 / 周四迁移 / 挑战与整理，共 16 个
  weekly-page/补充XX_*.html    每个补充选题一个独立网页，共 20 个
  数学原理与编程实现.html   原理文档全文（左侧目录、代码可复制）
  数学原理泛化练习.html     练习文档全文（题目卡片、参考代码可折叠）

进度存储：localStorage 键名 mp_progress_v1（已完成题目）、mp_settings_v1（显示偏好）。

用法：
  python "foundation/math-principles/src/生成数学原理网页.py"             生成全部 94 个网页（含四阶总路线图 roadmap.html）
  python "foundation/math-principles/src/生成数学原理网页.py" --selftest  结构、离线、ES2017、链接检查
  python "foundation/math-principles/src/生成数学原理网页.py" --verify    实跑全部代码并核对 # => 预期输出

只依赖 Python 3.9+ 标准库。
"""

from dataclasses import dataclass

import argparse
import base64
import html
import json
import pathlib
import re
import subprocess
import sys

TRACK_ROOT = pathlib.Path(__file__).resolve().parents[1] / "content"  # foundation/math-principles/content/
SRC = pathlib.Path(__file__).resolve().parent              # foundation/math-principles/src/：课程文稿与 assets
REPO_ROOT = TRACK_ROOT.parents[3]
MAIN_MD = SRC / "数学原理与编程实现.md"
DRILL_MD = SRC / "数学原理泛化练习.md"
OUT_MAIN = TRACK_ROOT / "数学原理与编程实现.html"
OUT_DRILL = TRACK_ROOT / "数学原理泛化练习.html"
OUT_INDEX = TRACK_ROOT / "index.html"
OUT_ARCHIVE = TRACK_ROOT / "archive.html"
OUT_ROADMAP = TRACK_ROOT / "roadmap.html"
OUT_WEEKS = TRACK_ROOT / "weekly-page"          # 每周一个独立网页（16 周 + 20 个补充选题）
CODING_MAIN = SRC / "coding-math-lessons.md"
CODING_DRILL = SRC / "coding-math-exercises.md"
CODING_WEEKS = TRACK_ROOT / "coding-math"
CODING_ANSWERS = TRACK_ROOT / "teacher-tools" / "coding-math-answers.html"
CODING_MODULES = ("数量、比例与单位", "条件、集合与周期", "积累、统计与空间", "表示、关系与算法")
@dataclass(frozen=True)
class WeeklyCourse:
    title: str
    prefix: str
    hub: pathlib.Path
    weeks: pathlib.Path
    answers: pathlib.Path
    modules: tuple
    intro: str


GENERAL = WeeklyCourse("通用编程数学拓展", "c", TRACK_ROOT / "general.html", CODING_WEEKS,
                       CODING_ANSWERS, CODING_MODULES, "用数学描述程序中的数量、规则、空间和连接。")
ELEMENTARY = WeeklyCourse("小学math-principles", "e", OUT_INDEX, TRACK_ROOT / "elementary-math",
                          TRACK_ROOT / "teacher-tools" / "elementary-math-answers.html",
                          ("数的组成与加减", "从还原到分组", "巧算与度量", "图形、分数与平均数"),
                          "从一捆铅笔开始。每周摆一摆或画一画，说出数量关系，再把它写成一小段 Python 程序。")


OLYMPIAD = WeeklyCourse("小学奥数思维与逻辑闯关", "o", TRACK_ROOT / "olympiad.html", TRACK_ROOT / "olympiad",
                        TRACK_ROOT / "teacher-tools" / "olympiad-answers.html",
                        ("配对、剥层与还原", "逻辑运算与真假推理", "假设与计数", "保证、排除与策略"),
                        "适合会四则运算、能运行短 Python 程序的学生。先用纸笔找到规律，再用代码检验；想从逻辑运算开始，可以直接进入第 5 周。")
WEEKLY_COURSES = (ELEMENTARY, GENERAL, OLYMPIAD)

# 四阶循序渐进路线：(阶键, 阶标签, 标题, 页面文件名, 链接 id, 适用人群, 核心内容与衔接)
STAGE_SPECS = (
    ("e", "第 1 阶 · 零基础启蒙", "小学math-principles", "index.html", "elementaryLink",
     "小学低中年级（初中生可跳过）", "摆画与纯算式，零分支零循环"),
    ("c", "第 2 阶 · 编程数学起步", "通用编程数学拓展", "general.html", "generalLink",
     "小学高年级 / 初中零基础推荐起点", "算式 -> 分支 -> 循环 -> 列表 -> 简单算法，衔接coding-challenge"),
    ("o", "第 3 阶 · 逻辑与思维拔高", "小学奥数思维与逻辑闯关", "olympiad.html", "olympiadLink",
     "已会循环与条件 · 思维与逻辑进阶", "配对/布尔逻辑/真假排除/抽屉/格点/博弈，衔接knowledge-engineering"),
    ("w", "第 4 阶 · 竞赛算法进阶", "跨赛项拓展archive", "archive.html", "archiveLink",
     "初高中备赛 · 数论/算法/几何/AI", "16 周主线 + 20 补充专题，衔接大数分解与image-recognition"),
)

# 每阶第 16 周完成后的下一阶引导
NEXT_STAGE_MAP = {
    "e": ("../general.html", "进入第 2 阶：通用编程数学拓展"),
    "c": ("../olympiad.html", "进入第 3 阶：小学奥数思维与逻辑闯关"),
    "o": ("../archive.html", "进入第 4 阶：跨赛项拓展archive"),
}


# 换题的周次使用新的练习编号，原题仍沿用已分发的进度。
REVISED_WEEKS = {2, 6, 10, 11, 12, 13, 14, 15, 16}


def problem_key(week_id, number):
    prefix = week_id
    if week_id.startswith("c") and int(week_id[1:]) in REVISED_WEEKS:
        prefix += "-general"
    return "%s-%d" % (prefix, number)


KINDS = ("变条件", "逆问题", "换情境", "上contests")
MAIN_LABELS = ("原理", "动笔验证", "编程实现", "练习", "挑战任务", "对接contests")
# (周次范围, 模块名, 对接赛项)
MODULES = [((1, 4), "模块一 数论基础", "factorization"), ((5, 8), "模块二 算法中的数学", "coding-challenge"),
           ((9, 12), "模块三 几何与图像", "image-recognition"), ((13, 16), "模块四 组合、概率与信息", "综合拓展")]
PROGRESS_KEY = "mp_progress_v1"
SETTINGS_KEY = "mp_settings_v1"
MAIN_PAGE_TITLE = "数学原理与编程实现：一周一讲"
DRILL_PAGE_TITLE = "数学原理泛化练习：周二学、周三周四练"


# ---------------------------------------------------------------------------
# Markdown 解析（只覆盖两份内容源用到的语法）
# ---------------------------------------------------------------------------

def _starts_block(stripped):
    return (stripped.startswith("```") or re.match(r"^#{1,6}\s", stripped)
            or stripped.startswith(">") or re.match(r"^(- |\d+\. )", stripped)
            or stripped.startswith("|") or stripped == "---")


def _split_row(row):
    return [c.strip() for c in row.strip().strip("|").split("|")]


def parse_blocks(text):
    """把 Markdown 文本解析成块列表。块是元组：
    ("h", 级别, 文本) ("p", 文本) ("quote", 文本) ("ul"|"ol", [条目])
    ("table", 表头, [行]) ("code", 语言, 代码) ("hr",)"""
    lines = text.splitlines()
    blocks = []
    i, n = 0, len(lines)
    while i < n:
        stripped = lines[i].strip()
        if not stripped:
            i += 1
            continue
        if stripped.startswith("```"):
            lang = stripped[3:].strip()
            buf = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            blocks.append(("code", lang, "\n".join(buf)))
            i += 1
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if m:
            blocks.append(("h", len(m.group(1)), m.group(2).strip()))
            i += 1
            continue
        if stripped.startswith(">"):
            buf = []
            while i < n and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip()[1:].strip())
                i += 1
            blocks.append(("quote", " ".join(buf)))
            continue
        if re.match(r"^(- |\d+\. )", stripped):
            ordered = bool(re.match(r"^\d+\. ", stripped))
            items = []
            while i < n:
                cur = lines[i].strip()
                mm = re.match(r"^(- |\d+\. )(.*)$", cur)
                if not mm or bool(re.match(r"^\d+\. ", cur)) != ordered:
                    break
                items.append(mm.group(2).strip())
                i += 1
            blocks.append(("ol" if ordered else "ul", items))
            continue
        if (stripped.startswith("|") and i + 1 < n
                and re.match(r"^\|[\s:\-|]+\|$", lines[i + 1].strip())):
            header = _split_row(stripped)
            rows = []
            i += 2
            while i < n and lines[i].strip().startswith("|"):
                rows.append(_split_row(lines[i]))
                i += 1
            blocks.append(("table", header, rows))
            continue
        if stripped == "---":
            blocks.append(("hr",))
            i += 1
            continue
        buf = []
        while i < n and lines[i].strip() and not _starts_block(lines[i].strip()):
            buf.append(lines[i].strip())
            i += 1
        blocks.append(("p", " ".join(buf)))
    return blocks


_INLINE = re.compile(r"(`[^`]+`|\*\*[^*]+?\*\*)")


def inline(text):
    """行内格式：行内代码、加粗，其余按纯文本转义。"""
    out, pos = [], 0
    for m in _INLINE.finditer(text):
        out.append(html.escape(text[pos:m.start()]))
        tok = m.group(0)
        if tok.startswith("`"):
            out.append("<code>" + html.escape(tok[1:-1]) + "</code>")
        else:
            out.append("<strong>" + inline(tok[2:-2]) + "</strong>")
        pos = m.end()
    out.append(html.escape(text[pos:]))
    return "".join(out)


_BOLD_LABEL = re.compile(r"^\*\*(.+?)\*\*$")
_PROBLEM_TITLE = re.compile(r"^题 (\d+) (.+)（(变条件|逆问题|换情境|上赛项)\s?(★+)）$")
_WEEK_HEADING = re.compile(r"^第 (\d+) 周\s+(.*)$")
_SUPP_HEADING = re.compile(r"^([AB])(\d+)\s+(.*)$")


def _label_of(block):
    if block[0] != "p":
        return None
    m = _BOLD_LABEL.match(block[1])
    return m.group(1) if m else None


def module_of(n):
    for (lo, hi), name, contest in MODULES:
        if lo <= n <= hi:
            return name, contest
    return "", ""


def split_main(blocks):
    """原理文档。返回 (guide, weeks, supps, title, intro)。

    guide  周次和补充选题之外的全部内容，按出现顺序：[("h", 级别, 文本) | ("b", 块)]
    weeks  {n: {"title", "intro": [块], "parts": {标签: [块]}}}
    supps  {id: {"title", "intro": [块], "parts": {标签: [块]}}}
    """
    guide, weeks, supps = [], {}, {}
    title, intro = "", []
    mode = None          # None | "week" | "supp"
    week_no = supp_id = None
    marks = set()        # 已写入 guide 的位置标记
    for b in blocks:
        if b[0] == "h":
            level, text = b[1], b[2]
            mw = _WEEK_HEADING.match(text) if level == 4 else None
            ms = _SUPP_HEADING.match(text) if level == 4 else None
            if mw:
                mode, week_no = "week", int(mw.group(1))
                if "weeks" not in marks:
                    marks.add("weeks")
                    guide.append(("weeks",))
                weeks[week_no] = {"title": mw.group(2), "intro": [], "parts": {}}
                continue
            if ms:
                mode, supp_id = "supp", ms.group(1) + ms.group(2)
                if ("supp", ms.group(1)) not in marks:
                    marks.add(("supp", ms.group(1)))
                    guide.append(("supps", ms.group(1)))
                supps[supp_id] = {"title": ms.group(3), "intro": [], "parts": {}}
                continue
            mode = None
            if level == 1:
                title = text
                continue
            guide.append(("h", level, text))
            continue
        if mode == "week":
            target = weeks[week_no]
        elif mode == "supp":
            target = supps[supp_id]
        else:
            if not any(g[0] == "h" for g in guide):
                intro.append(b)
            guide.append(("b", b))
            continue
        label = _label_of(b)
        if label in MAIN_LABELS or label == "程序应用":
            target["parts"][label] = []
        elif target["parts"]:
            target["parts"][list(target["parts"])[-1]].append(b)
        else:
            target["intro"].append(b)
    return guide, weeks, supps, title, intro


def split_drill(blocks):
    """练习文档。返回 (guide, weeks, supps, title)。

    guide   「16 周泛化题」「补充选题」两节之外的全部内容
    weeks   {n: {"title", "intro": [块], "toolbox": 代码或 None, "tail": [块],
                 "days": {"周三": [题], "周四": [题]}}}
    题      {"num", "title", "kind", "stars", "blocks": [块]}
    supps   {id: {"title", "周三": [(类型, 题目, 答案)], "周四": [...]}}
    """
    guide, weeks, supps = [], {}, {}
    title = ""
    mode = None          # None | "week" | "supp"
    day = None
    current = None
    expect_toolbox = False
    week = supp = None
    marks = set()        # 已写入 guide 的位置标记
    for b in blocks:
        if b[0] == "h":
            level, text = b[1], b[2]
            mw = _WEEK_HEADING.match(text) if level == 3 else None
            ms = _SUPP_HEADING.match(text) if level == 4 else None
            if mw:
                mode, day, current, expect_toolbox = "week", None, None, False
                if "weeks" not in marks:
                    marks.add("weeks")
                    guide.append(("weeks",))
                week = weeks[int(mw.group(1))] = {
                    "title": mw.group(2), "intro": [], "toolbox": None, "tail": [],
                    "days": {"周三": [], "周四": []}}
                continue
            if ms:
                mode, supp = "supp", ms.group(1) + ms.group(2)
                if ("supps", ms.group(1)) not in marks:
                    marks.add(("supps", ms.group(1)))
                    guide.append(("supps", ms.group(1)))
                supps[supp] = {"title": ms.group(3), "周三": [], "周四": []}
                continue
            if mode == "week" and level == 4 and text[:2] in ("周三", "周四"):
                day, current = text[:2], None
                continue
            if level <= 3:
                mode = None
            if level == 1:
                title = text
            else:
                guide.append(("h", level, text))
            continue
        if mode == "week":
            if day is None:
                if _label_of(b) == "本周工具箱":
                    expect_toolbox = True
                elif expect_toolbox and b[0] == "code":
                    week["toolbox"], expect_toolbox = b[2], False
                else:
                    week["intro"].append(b)
                continue
            if b[0] == "p":
                lab = _BOLD_LABEL.match(b[1])
                mp = _PROBLEM_TITLE.match(lab.group(1)) if lab else None
                if mp:
                    current = {"num": int(mp.group(1)), "title": mp.group(2), "kind": mp.group(3),
                               "stars": mp.group(4), "blocks": []}
                    week["days"][day].append(current)
                    continue
                if b[1].startswith("**本周末的整理**"):
                    week["tail"].append(b)
                    continue
            if current is not None:
                current["blocks"].append(b)
            else:
                week["intro"].append(b)
        elif mode == "supp":
            if b[0] == "table":
                for row in b[2]:
                    which = "周三" if row[0].startswith("周三") else "周四" if row[0].startswith("周四") else None
                    if which:
                        supps[supp][which].append(tuple(row[1:4]))
        else:
            guide.append(("b", b))
    return guide, weeks, supps, title


# ---------------------------------------------------------------------------
# HTML 片段
# ---------------------------------------------------------------------------

_PY_TOKEN = re.compile(
    r'(#[^\n]*'
    r'|"""[\s\S]*?"""'
    r"|'''[\s\S]*?'''"
    r'|(?<![\w])[fFrR]{1,2}"(?:\\.|[^"\\\n])*"'
    r'|"(?:\\.|[^"\\\n])*"'
    r"|(?<![\w])[fFrR]{1,2}'(?:\\.|[^'\\\n])*'"
    r"|'(?:\\.|[^'\\\n])*'"
    r"|\b(?:def|class|return|if|elif|else|for|while|in|not|and|or|import|from|as|None|True|False"
    r"|break|continue|assert|lambda|with|is|global|try|except|pass|raise)\b"
    r"|\b\d[\d_]*(?:\.\d+)?\b)"
)


def highlight(code):
    out, pos = [], 0
    for m in _PY_TOKEN.finditer(code):
        out.append(html.escape(code[pos:m.start()]))
        tok = m.group(0)
        if tok.startswith("#"):
            cls = "cm"
        elif tok[0] in "\"'fFrR":
            cls = "st"
        elif tok[0].isdigit():
            cls = "nm"
        else:
            cls = "kw"
        out.append('<i class=%s>%s</i>' % (cls, html.escape(tok)))
        pos = m.end()
    out.append(html.escape(code[pos:]))
    return "".join(out)


def code_block(code, lang):
    if lang == "python":
        body, label = highlight(code), "Python"
    elif lang == "text":
        body, label = html.escape(code), "文本"
    else:
        body, label = html.escape(code), "code"
    return ('<div class="codebox"><div class="codebar"><span class="lang">%s</span>'
            '<button type="button" class="copy">复制code</button></div>'
            '<pre><code>%s</code></pre></div>' % (label, body))


def render_block(b, collapsible=False):
    kind = b[0]
    if kind == "p":
        text = b[1]
        m = _BOLD_LABEL.match(text)
        if m:
            return "<h4 class=\"lbl\">%s</h4>" % inline(m.group(1))
        cls = " class=\"q\"" if text.startswith("题目：") else " class=\"hint\"" if text.startswith("思路：") else ""
        return "<p%s>%s</p>" % (cls, inline(text))
    if kind == "quote":
        return "<blockquote>%s</blockquote>" % inline(b[1])
    if kind in ("ul", "ol"):
        tag = "ul" if kind == "ul" else "ol"
        items = []
        for it in b[1]:
            if tag == "ul" and it.startswith("[ ] "):
                items.append("<li class=\"todo\">☐ %s</li>" % inline(it[4:]))
            else:
                items.append("<li>%s</li>" % inline(it))
        return "<%s>%s</%s>" % (tag, "".join(items), tag)
    if kind == "table":
        head = "".join("<th>%s</th>" % inline(c) for c in b[1])
        rows = "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c) for c in r) for r in b[2])
        return ('<div class="tw"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>'
                % (head, rows))
    if kind == "code":
        block = code_block(b[2], b[1])
        if collapsible and b[1] != "text":
            return '<details class="ref"><summary>查看参考code</summary>%s</details>' % block
        return block
    if kind == "hr":
        return "<hr>"
    return ""


def render_blocks(blocks, collapsible=False):
    return "".join(render_block(b, collapsible) for b in blocks)


def render_parts(parts, order=MAIN_LABELS, collapsible=False):
    out = []
    for label in list(order) + [k for k in parts if k not in order]:
        if label in parts:
            out.append("<h4 class=\"lbl\">%s</h4>" % label)
            out.append(render_blocks(parts[label], collapsible))
    return "".join(out)


def problem_card(pid, num, title, kind, stars, inner):
    return (
        '<article class="prob" id="p-%s">' % pid
        + '<div class="prob-head"><label class="done"><input type="checkbox" data-pid="%s">完成</label>' % pid
        + "<h5>%s <span class=\"tag k-%s\">%s</span>%s</h5></div>"
        % (("题 %d %s" % (num, inline(title))).strip(), kind, kind,
           '<span class="stars" title="难度">%s</span>' % stars if stars else "")
        + inner + "</article>"
    )


# ---------------------------------------------------------------------------
# 样式与脚本
# ---------------------------------------------------------------------------

CSS = r"""
:root{--blue:#0b5fff;--navy:#1e3a5f;--purple:#6d28d9;--teal:#0f766e;--amber:#b45309;--ink:#1c2b3a;--mut:#64748b;
--line:#e2e8f0;--bg:#f1f5f9;--soft:#f8fafc;--green:#15803d;}
*{box-sizing:border-box;}
body{margin:0;font-family:"Microsoft YaHei","PingFang SC",system-ui,sans-serif;background:var(--bg);color:var(--ink);line-height:1.75;font-size:16px;}
a{color:var(--blue);}
button{font-family:inherit;}
.layout{display:flex;align-items:flex-start;max-width:1400px;margin:0 auto;padding:0 16px 56px;}
.side{position:sticky;top:0;flex:0 0 252px;height:100vh;overflow-y:auto;background:#fff;border-right:1px solid var(--line);padding:14px 10px 30px;}
.side-head{font-weight:800;color:var(--navy);padding:4px 10px 10px;font-size:15px;line-height:1.45;}
.side-head small{display:block;font-weight:400;color:var(--mut);font-size:12.5px;}
.side .grp{margin:12px 0 2px;padding:0 10px;font-size:12px;color:var(--mut);font-weight:700;letter-spacing:1px;}
.side a{display:flex;justify-content:space-between;align-items:baseline;gap:8px;padding:5px 10px;border-radius:8px;color:#334155;text-decoration:none;font-size:14px;line-height:1.5;}
.side a:hover{background:#eef5ff;}
.side a.on{background:var(--blue);color:#fff;}
.side a small{color:var(--mut);white-space:nowrap;font-size:12px;}
.side a.on small{color:#dbeafe;}
.side a.lvl2{font-weight:700;color:#0f2b5c;margin-top:8px;}
.side a.lvl3{padding-left:20px;}
.side a.lvl4{padding-left:34px;font-size:13.5px;}
.main{flex:1 1 auto;min-width:0;max-width:960px;margin:0 auto;padding:22px 22px 60px;}
.hero{background:linear-gradient(135deg,#0b5fff 0%,#2fa4ff 100%);color:#fff;padding:34px 0 30px;}
.hero .in{max-width:1400px;margin:0 auto;padding:0 16px;}
.hero h1{margin:0 0 6px;font-size:28px;}
.hero p{margin:0;opacity:.93;max-width:860px;font-size:15px;}
.hero .meta{display:flex;flex-wrap:wrap;gap:6px 22px;margin-top:12px;font-size:13.5px;}
.topbar{display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin-bottom:16px;font-size:14px;background:#fff;border:1px solid var(--line);border-radius:12px;padding:10px 14px;}
.topbar .crumbs{display:flex;gap:8px;align-items:center;color:var(--mut);}
.topbar .links{margin-left:auto;display:flex;gap:10px;flex-wrap:wrap;}
.topbar .links a{padding:3px 11px;border:1px solid var(--blue);border-radius:8px;text-decoration:none;font-size:13.5px;}
.topbar .links a.solid{background:var(--blue);color:#fff;}
.topbar .prog{color:var(--mut);font-size:13.5px;}
.menu{display:none;border:1px solid var(--line);background:#fff;border-radius:8px;padding:6px 12px;font-size:14px;cursor:pointer;}
.jump{display:none;margin:0 0 14px;width:100%;padding:8px;font-size:15px;border:1px solid var(--line);border-radius:8px;background:#fff;}
.switch{display:inline-flex;align-items:center;gap:6px;color:#334155;font-size:14px;cursor:pointer;user-select:none;}
.switch input{width:16px;height:16px;}
article h2{font-size:23px;margin:34px 0 12px;padding-bottom:6px;border-bottom:2px solid var(--line);color:#0f2b5c;}
article h3{font-size:19.5px;margin:28px 0 10px;color:#0f2b5c;}
article h4{font-size:17px;margin:22px 0 8px;color:#1e3a5f;}
h4.lbl{display:inline-block;margin:18px 0 6px;padding:1px 10px;border-radius:6px;background:#e0ecff;color:#0b4fcf;font-size:15px;font-weight:700;}
blockquote{margin:0 0 14px;padding:10px 16px;border-left:4px solid var(--blue);background:#eef5ff;border-radius:0 8px 8px 0;color:#1e293b;}
p{margin:0 0 10px;}
p.q{background:#fff7e6;border:1px solid #fde3b5;border-radius:8px;padding:8px 12px;margin:8px 0;}
p.hint{color:#334155;}
p.ans{background:var(--soft);border-radius:8px;padding:8px 12px;margin:8px 0 0;}
ul,ol{margin:0 0 12px;padding-left:1.6em;}
li{margin:2px 0;}
li.todo{list-style:none;margin-left:-1.3em;}
code{font-family:Consolas,"Courier New",monospace;font-size:.92em;background:#eef2f7;padding:1px 5px;border-radius:4px;color:#9d174d;word-break:break-all;}
pre code{background:none;padding:0;color:inherit;word-break:normal;}
.tw{overflow-x:auto;margin:10px 0 16px;border:1px solid var(--line);border-radius:10px;background:#fff;}
table{border-collapse:collapse;width:100%;font-size:14.5px;}
th,td{border-bottom:1px solid var(--line);padding:7px 11px;text-align:left;vertical-align:top;}
th{background:var(--soft);color:#0f2b5c;white-space:nowrap;}
tr:last-child td{border-bottom:none;}
tr.done td{background:#f0fdf4;}
.codebox{margin:12px 0 18px;border:1px solid #cbd5e1;border-radius:10px;overflow:hidden;background:#0f1b2d;}
.codebar{display:flex;justify-content:space-between;align-items:center;padding:4px 10px;background:#182a44;color:#cbd5e1;font-size:12.5px;}
.copy{border:1px solid #3b5578;background:#22385a;color:#e2e8f0;border-radius:6px;padding:2px 10px;font-size:12.5px;cursor:pointer;}
.copy:hover{background:#2c4a75;}
pre{margin:0;padding:12px 14px;overflow-x:auto;font-size:14px;line-height:1.6;color:#e6edf3;font-family:Consolas,"Courier New",monospace;tab-size:4;}
pre i{font-style:normal;}
.cm{color:#8b949e;font-style:italic;}
.st{color:#a5d6ff;}
.kw{color:#ff7b72;}
.nm{color:#79c0ff;}
details.ref{margin:10px 0 16px;border:1px dashed #94a3b8;border-radius:10px;background:#fff;padding:0 12px;}
details.ref>summary{cursor:pointer;padding:8px 0;color:var(--blue);font-weight:700;font-size:14.5px;list-style:none;}
details.ref>summary::-webkit-details-marker{display:none;}
details.ref>summary:before{content:"\25B8 ";color:var(--mut);}
details.ref[open]>summary:before{content:"\25BE ";}
details.ref[open]>summary{border-bottom:1px solid var(--line);margin-bottom:8px;}
.tw details.ref{margin:0;border:0;padding:0;}
.tw details.ref>summary{padding:0;}
.prob{background:#fff;border:1px solid var(--line);border-radius:12px;padding:14px 18px 10px;margin:16px 0;box-shadow:0 4px 14px rgba(15,35,70,.04);}
.prob.done{border-color:#86efac;background:#f0fdf4;}
.prob-head{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:4px;}
.prob-head h5{margin:0;font-size:16.5px;color:#0f2b5c;flex:1 1 240px;font-weight:700;}
label.done{display:inline-flex;align-items:center;gap:5px;font-size:13px;color:var(--mut);cursor:pointer;white-space:nowrap;}
label.done input{width:16px;height:16px;margin:0;accent-color:var(--green);cursor:pointer;}
.tag{display:inline-block;padding:0 8px;border-radius:999px;font-size:12.5px;font-weight:600;vertical-align:2px;color:#fff;background:var(--blue);}
.k-变条件{background:var(--blue);}
.k-逆问题{background:var(--purple);}
.k-换情境{background:var(--teal);}
.k-上赛项{background:var(--amber);}
.stars{color:#d97706;font-size:13px;letter-spacing:1px;}
.panel{display:none;}
.panel.on{display:block;}
.wk-head{background:#fff;border:1px solid var(--line);border-radius:14px;padding:16px 20px;margin-bottom:14px;}
.wk-head .kicker{margin:0 0 4px;font-size:13px;color:var(--mut);font-weight:700;letter-spacing:1px;}
.wk-head h2{margin:0;border:0;padding:0;font-size:24px;}
.tabs{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 14px;}
.tab{border:1px solid var(--line);background:#fff;color:#334155;border-radius:999px;padding:6px 16px;font-size:14.5px;cursor:pointer;}
.tab:hover{border-color:var(--blue);color:var(--blue);}
.tab.on{background:var(--blue);border-color:var(--blue);color:#fff;}
.tab small{opacity:.9;margin-left:4px;}
.card{background:#fff;border:1px solid var(--line);border-radius:14px;padding:8px 20px 14px;margin:0 0 16px;}
.card>h3{margin-top:12px;}
.pane{background:#fff;border:1px solid var(--line);border-radius:14px;padding:6px 22px 16px;}
.pane>h4.lbl:first-child{margin-top:14px;}
.daytip{font-size:14px;color:var(--mut);margin:14px 0 0;}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(215px,1fr));gap:10px;margin:12px 0 6px;}
.chip{display:flex;justify-content:space-between;align-items:baseline;gap:8px;background:#fff;border:1px solid var(--line);border-radius:10px;padding:9px 12px;text-decoration:none;color:#1e293b;font-size:14px;line-height:1.45;}
.chip:hover{border-color:var(--blue);}
.chip b{color:#0f2b5c;}
.chip small{color:var(--mut);white-space:nowrap;}
.sub{font-size:14px;color:var(--mut);margin:14px 0 6px;font-weight:700;}
.bar{height:10px;background:#e2e8f0;border-radius:999px;overflow:hidden;margin:6px 0 2px;}
.bar i{display:block;height:100%;background:linear-gradient(90deg,#0b5fff,#2fa4ff);width:0;transition:width .3s;}
.toast{position:fixed;left:50%;bottom:28px;transform:translateX(-50%);background:#0f1b2d;color:#fff;padding:8px 16px;border-radius:8px;font-size:14px;opacity:0;pointer-events:none;transition:opacity .2s;}
.toast.on{opacity:1;}
.chip.fulldone{border-color:#86efac;background:#f0fdf4;}
.layout.one{display:block;}
.layout.one .main{padding-top:18px;}
.pager{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin:18px 0 0;}
.pager a{display:inline-block;padding:8px 14px;border:1px solid var(--line);border-radius:10px;background:#fff;color:#1e293b;text-decoration:none;font-size:14.5px;}
.pager a:hover{border-color:var(--blue);color:var(--blue);}
.pager a.hub{color:var(--blue);border-color:var(--blue);}
.ladder{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:14px 0 16px;}
.stage{display:flex;flex-direction:column;gap:4px;background:#fff;border:1px solid var(--line);border-radius:12px;padding:11px 13px;text-decoration:none;color:var(--ink);transition:border-color .15s;}
.stage:hover{border-color:var(--blue);}
.stage.on{border:2px solid var(--blue);background:#f4f8ff;}
.stage.fulldone{border-color:#86efac;background:#f0fdf4;}
.stage-top{display:flex;justify-content:space-between;align-items:center;gap:6px;}
.stage-tag{display:inline-block;padding:1px 8px;border-radius:999px;font-size:12px;font-weight:700;background:#e0ecff;color:#0b4fcf;}
.stage.on .stage-tag{background:var(--blue);color:#fff;}
.stage-prog{font-size:12px;color:var(--mut);white-space:nowrap;}
.stage b{font-size:15px;color:#0f2b5c;line-height:1.35;}
.stage span.stage-who{font-size:12.5px;color:var(--teal);font-weight:600;}
.stage span.stage-desc{font-size:12.5px;color:var(--mut);line-height:1.45;}
.ladder-bar{display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin:6px 0 2px;font-size:13.5px;color:var(--mut);}
.ladder-bar a{text-decoration:none;font-weight:700;}
.lab-box{margin:12px 0 16px;padding:12px 16px;border:1px solid #bfdbfe;border-radius:12px;background:#f8fbff;}
.lab-box legend{font-weight:700;color:#0f2b5c;padding:0 6px;font-size:15px;}
.lab-row{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:8px 0;}
.bit-btn,.lab-btn{border:1px solid #94a3b8;background:#fff;color:#0f2b5c;border-radius:8px;padding:6px 12px;font-size:14px;font-weight:700;cursor:pointer;}
.bit-btn:hover,.lab-btn:hover{border-color:var(--blue);color:var(--blue);}
.bit-btn.on{background:var(--blue);border-color:var(--blue);color:#fff;}
.bit-btn small{display:block;font-weight:400;font-size:11.5px;opacity:.85;}
.lamp{display:inline-flex;align-items:center;justify-content:center;width:44px;height:44px;border-radius:50%;border:2px solid #cbd5e1;background:#fff;font-weight:800;color:#475569;}
.lamp.on{border-color:#f59e0b;background:#fef3c7;color:#b45309;box-shadow:0 0 0 3px rgba(245,158,11,.2);}
.grid-lab{border-collapse:separate;border-spacing:6px;width:auto;margin:8px 0;}
.grid-lab td{border:0;padding:0;}
.gcell{min-width:68px;padding:8px 10px;border-radius:10px;border:1px solid #cbd5e1;background:#fff;text-align:center;font-weight:700;color:#0f2b5c;cursor:pointer;}
.gcell.edge{background:#f1f5f9;cursor:default;}
.gcell.blocked{background:#fee2e2;border-color:#ef4444;color:#b91c1c;}
.gcell.goal{background:#dcfce7;border-color:#16a34a;color:#15803d;}
.gcell small{display:block;font-weight:400;font-size:11.5px;color:var(--mut);}
.diag-q{background:#f8fafc;border:1px solid var(--line);border-radius:10px;padding:10px 14px;margin:10px 0;}
.diag-q p{margin:0 0 6px;font-weight:700;color:#0f2b5c;}
.diag-q label{display:block;margin:4px 0;cursor:pointer;font-size:14.5px;}
.diag-res{margin-top:12px;padding:12px 14px;border-radius:10px;background:#eef5ff;border:1px solid #bfdbfe;display:none;}
.diag-res.show{display:block;}
.track-grid{display:grid;grid-template-columns:repeat(2,1fr);gap:12px;margin:10px 0 6px;}
.track-box{background:#f8fafc;border:1px solid var(--line);border-radius:12px;padding:12px 14px;}
.track-box h4{margin:0 0 6px;color:#0f2b5c;font-size:16px;}
.track-box ul{margin:0;padding-left:1.3em;font-size:14px;}
@media (max-width:900px){
 .ladder{grid-template-columns:repeat(2,1fr);}
 .track-grid{grid-template-columns:1fr;}
 .side{display:none;}
 .menu{display:inline-block;}
 .side.open{display:block;position:fixed;z-index:50;top:0;left:0;box-shadow:0 0 30px rgba(0,0,0,.2);}
 .jump{display:block;}
 .main{padding:16px 12px 50px;max-width:none;}
 .hero h1{font-size:22px;}
 article h2{font-size:20px;}
}
@media print{
 .side,.topbar,.menu,.jump,.tabs,.copy{display:none!important;}
 .layout{display:block;padding:0;}
 .main{max-width:none;padding:0;}
 body{background:#fff;}
 details.ref:not([open])>*:not(summary){display:block!important;}
 .panel{display:block!important;}
}
"""

BASE_JS = r"""
function copyText(text, btn){
  function ok(){ var old=btn.getAttribute('data-label')||btn.textContent; btn.textContent='已复制'; setTimeout(function(){ btn.textContent=old; },1500); }
  function fallback(){
    var ta=document.createElement('textarea'); ta.value=text; ta.setAttribute('readonly','');
    ta.style.position='fixed'; ta.style.left='-9999px'; document.body.appendChild(ta); ta.select();
    var okDone=false; try{ okDone=document.execCommand('copy'); }catch(e){ okDone=false; }
    document.body.removeChild(ta);
    if(okDone){ ok(); } else { btn.textContent='复制失败，请手动选择'; }
  }
  if(navigator.clipboard && navigator.clipboard.writeText){
    navigator.clipboard.writeText(text).then(ok, fallback);
  } else { fallback(); }
}
function bindCopy(root){
  var boxes=root.querySelectorAll('.codebox');
  for(var i=0;i<boxes.length;i++){
    (function(box){
      var btn=box.querySelector('.copy'), code=box.querySelector('pre code');
      if(!btn||!code||btn.getAttribute('data-bound')){ return; }
      btn.setAttribute('data-bound','1');
      btn.setAttribute('data-label',btn.textContent);
      btn.addEventListener('click', function(){ copyText(code.textContent, btn); });
    })(boxes[i]);
  }
}
function readStore(key){
  try{ var raw=localStorage.getItem(key); var v=raw?JSON.parse(raw):null; return (v && typeof v==='object' && !Array.isArray(v))?v:{}; }
  catch(e){ return {}; }
}
function writeStore(key, value){
  try{ localStorage.setItem(key, JSON.stringify(value)); }catch(e){}
}
function cardOf(node){
  var n=node;
  while(n && n!==document){
    if(n.tagName==='ARTICLE'){ return (' '+n.className+' ').indexOf(' prob ')>=0 ? n : null; }
    n=n.parentNode;
  }
  return null;
}
function applyDone(){
  var done=readStore(PROGRESS_KEY);
  var boxes=document.querySelectorAll('input[data-pid]');
  for(var i=0;i<boxes.length;i++){
    var cb=boxes[i], on=!!done[cb.getAttribute('data-pid')];
    cb.checked=on;
    var art=cardOf(cb);
    if(art){ art.className = on ? 'prob done' : 'prob'; }
    else if(cb.parentNode && cb.parentNode.parentNode && cb.parentNode.parentNode.tagName==='TD'){ cb.parentNode.parentNode.parentNode.className = on ? 'done' : ''; }
  }
  return done;
}
document.addEventListener('DOMContentLoaded', function(){
  bindCopy(document);
  var set=readStore(SETTINGS_KEY);
  var sw=document.getElementById('showCode');
  if(sw){
    sw.checked=!!set.showCode;
    sw.addEventListener('change', function(){
      set.showCode=sw.checked; writeStore(SETTINGS_KEY,set);
      var ds=document.querySelectorAll('details.ref'); for(var i=0;i<ds.length;i++){ ds[i].open=sw.checked; }
    });
  }
  if(set.showCode){
    var ds=document.querySelectorAll('details.ref'); for(var j=0;j<ds.length;j++){ ds[j].open=true; }
  }
  var btn=document.getElementById('menuBtn');
  if(btn){
    btn.addEventListener('click', function(){
      var side=document.getElementById('side');
      if(side){ side.className = side.className.indexOf('open')>=0 ? 'side' : 'side open'; }
    });
  }
});
"""

TOC_JS = r"""
document.addEventListener('DOMContentLoaded', function(){
  applyDone();
  updateBadge();
  document.addEventListener('change', function(e){
    var t=e.target;
    if(t && t.getAttribute && t.getAttribute('data-pid')){
      var done=readStore(PROGRESS_KEY); done[t.getAttribute('data-pid')]=t.checked; writeStore(PROGRESS_KEY,done);
      applyDone(); updateBadge();
    }
  });
  function updateBadge(){
    var all=document.querySelectorAll('input[data-pid]'), fin=0;
    for(var i=0;i<all.length;i++){ if(all[i].checked){ fin++; } }
    var badge=document.querySelector('[data-progress]');
    if(badge){ badge.textContent = all.length ? ('已完成 '+fin+' / '+all.length+' 题') : ''; }
  }
  var links=document.querySelectorAll('.toc a'), heads=[];
  for(var i=0;i<links.length;i++){
    var id=links[i].getAttribute('href').slice(1), el=document.getElementById(id);
    if(el){ heads.push({el:el, link:links[i]}); }
  }
  var ticking=false;
  function spy(){
    ticking=false;
    var y=window.pageYOffset+100, cur=heads[0];
    for(var i=0;i<heads.length;i++){ if(heads[i].el.offsetTop<=y){ cur=heads[i]; } }
    for(var j=0;j<heads.length;j++){ heads[j].link.className = heads[j]===cur ? heads[j].link.className.replace(' on','')+' on' : heads[j].link.className.replace(' on',''); }
  }
  window.addEventListener('scroll', function(){ if(!ticking){ ticking=true; requestAnimationFrame(spy); } });
  spy();
});
"""

INDEX_JS = r"""
document.addEventListener('DOMContentLoaded', function(){
  var done=applyDone(), set=readStore(SETTINGS_KEY);
  var last=(set.last && typeof set.last==='object') ? set.last : {};
  function pidsIn(el){
    var out=[], boxes=el.querySelectorAll('input[data-pid]');
    for(var i=0;i<boxes.length;i++){ out.push(boxes[i].getAttribute('data-pid')); }
    return out;
  }
  function count(ids){ var c=0; for(var i=0;i<ids.length;i++){ if(done[ids[i]]){ c++; } } return c; }
  function refresh(){
    var total=0, fin=0, holders=document.querySelectorAll('[data-pids]');
    for(var i=0;i<holders.length;i++){
      var raw=holders[i].getAttribute('data-pids')||'';
      var ids=raw===''?[]:raw.split(' ');
      var n=count(ids), small=holders[i].querySelector('small');
      total+=ids.length; fin+=n;
      if(small && ids.length){ small.textContent=n+'/'+ids.length; }
      if(holders[i].tagName==='A'){
        var c=holders[i].className.replace(' fulldone','');
        holders[i].className = (ids.length && n===ids.length) ? c+' fulldone' : c;
      }
    }
    var tabs=document.querySelectorAll('.tab[data-tab]');
    for(var t=0;t<tabs.length;t++){
      var box=tabs[t].parentNode;
      while(box && box!==document && !(box.getAttribute && box.getAttribute('data-item'))){ box=box.parentNode; }
      var pane=(box && box!==document) ? box.querySelector('.pane[data-pane="'+tabs[t].getAttribute('data-tab')+'"]') : null;
      var small=tabs[t].querySelector('small');
      if(pane && small){
        var pids=pidsIn(pane);
        small.textContent = pids.length ? (count(pids)+'/'+pids.length) : '';
      }
    }
    var bar=document.getElementById('allBar'), txt=document.getElementById('allText');
    if(bar && txt){
      var pct=total ? Math.round(fin/total*100) : 0;
      bar.style.width=pct+'%'; txt.textContent='全部题目已完成 '+fin+' / '+total+' 题（'+pct+'%）';
    }
    var badge=document.querySelector('[data-progress]');
    if(badge){ badge.textContent='已完成 '+fin+' / '+total+' 题'; }
    var stages=document.querySelectorAll('[data-stage-pids]');
    var stTotal=0, stFin=0;
    for(var s=0;s<stages.length;s++){
      var sRaw=stages[s].getAttribute('data-stage-pids')||'';
      var sIds=sRaw===''?[]:sRaw.split(' ');
      var sN=count(sIds), sp=stages[s].querySelector('.stage-prog');
      stTotal+=sIds.length; stFin+=sN;
      if(sp && sIds.length){ sp.textContent=sN+'/'+sIds.length+' 题'; }
      var sc=stages[s].className.replace(' fulldone','');
      stages[s].className = (sIds.length && sN===sIds.length) ? sc+' fulldone' : sc;
    }
    var allBar=document.getElementById('allStagesBar'), allTxt=document.getElementById('allStagesText');
    if(allBar && allTxt){
      var spct=stTotal ? Math.round(stFin/stTotal*100) : 0;
      allBar.style.width=spct+'%';
      allTxt.textContent='四阶累计已完成 '+stFin+' / '+stTotal+' 题（'+spct+'%）';
      if(badge && !total){ badge.textContent='四阶累计 '+stFin+' / '+stTotal+' 题'; }
    }
  }
  function activate(){
    var parts=(location.hash||'').replace('#','').split('-');
    var item=parts[0], tab=parts[1]||'';
    var panels=document.querySelectorAll('.panel');
    for(var i=0;i<panels.length;i++){ panels[i].className='panel'; }
    var panel=null;
    if(item){
      var el=document.getElementById(item);
      if(el && (' '+el.className+' ').indexOf(' panel ')>=0){ panel=el; }
    }
    if(!panel){
      var singles=document.querySelectorAll('.panel[data-item]');
      if(singles.length===1){ panel=singles[0]; }
    }
    if(!panel){
      item=(last.item && document.getElementById(last.item)) ? last.item : 'overview';
      panel=document.getElementById(item);
    }
    if(!panel){ return; }
    item=panel.id;
    panel.className='panel on';
    if(panel.getAttribute('data-item')){
      var tabs=panel.querySelectorAll('.tab[data-tab]');
      if(tabs.length){
        var use=tab||last[item]||tabs[0].getAttribute('data-tab'), ok=false;
        for(var t=0;t<tabs.length;t++){ if(tabs[t].getAttribute('data-tab')===use){ ok=true; } }
        if(!ok){ use=tabs[0].getAttribute('data-tab'); }
        for(var t2=0;t2<tabs.length;t2++){
          var name=tabs[t2].getAttribute('data-tab'), on=name===use;
          tabs[t2].className='tab'+(on?' on':'');
          var pane=panel.querySelector('.pane[data-pane="'+name+'"]');
          if(pane){ pane.style.display=on?'block':'none'; }
        }
        last[item]=use; set.last=last; writeStore(SETTINGS_KEY,set);
      }
    }
    var navs=document.querySelectorAll('.side a');
    for(var n=0;n<navs.length;n++){ navs[n].className = navs[n].getAttribute('href')==='#'+item ? 'on' : ''; }
    var jump=document.getElementById('jump');
    if(jump){ jump.value=item; }
    window.scrollTo(0,0);
  }
  document.addEventListener('click', function(e){
    var t=e.target;
    while(t && t!==document && !(t.getAttribute && t.getAttribute('data-tab'))){ t=t.parentNode; }
    if(t && t!==document && t.getAttribute && t.getAttribute('data-tab')){
      var box=t.parentNode;
      while(box && box!==document && !(box.getAttribute && box.getAttribute('data-item'))){ box=box.parentNode; }
      if(box && box!==document){
        var want='#'+box.getAttribute('data-item')+'-'+t.getAttribute('data-tab');
        if(location.hash===want){ activate(); } else { location.hash=want; activate(); }
      }
    }
  });
  document.addEventListener('change', function(e){
    var t=e.target;
    if(t && t.getAttribute && t.getAttribute('data-pid')){
      done=readStore(PROGRESS_KEY);
      done[t.getAttribute('data-pid')]=t.checked;
      writeStore(PROGRESS_KEY,done);
      var art=cardOf(t);
      if(art){ art.className = t.checked ? 'prob done' : 'prob'; }
      refresh();
    } else if(t && t.id==='jump'){
      location.hash='#'+t.value;
    }
  });
  window.addEventListener('hashchange', activate);
  window.addEventListener('pageshow', function(e){
    if(e.persisted){ done=applyDone(); refresh(); }
  });
  refresh();
  activate();
});
"""

OVERVIEW_JS = r"""
function openWeekLink(){
  var match=/^#([oecwAB][0-9]+)(?:-(tue|wed|thu|ext))?$/.exec(location.hash);
  if(!match){ return; }
  var link=document.querySelector('[data-item-link="'+match[1]+'"]');
  if(link){ location.replace(link.href+(match[2] ? location.hash : '')); }
  else if(document.getElementById('olympiadLink') && match[1].charAt(0)==='o'){
    location.replace(document.getElementById('olympiadLink').href+location.hash);
  }
  else if(document.getElementById('generalLink') && match[1].charAt(0)==='c'){
    location.replace(document.getElementById('generalLink').href+location.hash);
  }
  else if(document.getElementById('archiveLink') && /^[wAB]/.test(match[1])){
    location.replace(document.getElementById('archiveLink').href+location.hash);
  }
}
window.addEventListener('DOMContentLoaded', openWeekLink);
window.addEventListener('hashchange', openWeekLink);
"""


def page(title, body, extra_css="", scripts=()):
    js = ("var PROGRESS_KEY=%s, SETTINGS_KEY=%s;\n" % (json.dumps(PROGRESS_KEY), json.dumps(SETTINGS_KEY))) + BASE_JS
    for s in scripts:
        js += "\n" + s
    return (
        "<!DOCTYPE html>\n<html lang=\"zh-CN\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        "<title>%s</title>\n<style>%s%s</style>\n</head>\n<body>\n%s\n<script>\n%s\n</script>\n"
        "</body>\n</html>\n" % (html.escape(title), CSS, extra_css, body, js)
    )


# ---------------------------------------------------------------------------
# 文档页：原理全文、练习全文
# ---------------------------------------------------------------------------

def build_doc(kind, title, guide, weeks, supps, other_href, other_text, with_switch, *, course=None):
    """文档全文页。kind 为 "main"（原理）或 "drill"（练习）。
    guide 里的 ("weeks",)、("supps", 字母) 是位置标记，表示周次、补充选题渲染在这里。"""
    parts, toc, counter = [], [], [0]

    def h(level, text, anchor=None):
        counter[0] += 1
        aid = anchor or ("s%d" % counter[0])
        toc.append((level, text, aid))
        return "<h%d id=\"%s\">%s</h%d>" % (level, aid, inline(text), level)

    def render_week(n):
        w = weeks[n]
        week_id = (course.prefix if course else "w") + str(n)
        out = [h(3, "第 %d 周 %s" % (n, w["title"]), week_id), render_blocks(w["intro"])]
        if kind == "main":
            out.append(render_parts(w["parts"]))
            return out
        if w["toolbox"] is not None:
            out.append("<h4 class=\"lbl\">本周工具箱</h4>")
            out.append(code_block(w["toolbox"], "python"))
        for day in ("周三", "周四"):
            if not w["days"][day]:
                continue
            out.append(h(4, "%s（%s）" % (day, "变式" if day == "周三" else "迁移"),
                         "%s-%s" % (week_id, "wed" if day == "周三" else "thu")))
            for p in w["days"][day]:
                out.append(problem_card(problem_key(week_id, p["num"]), p["num"], p["title"], p["kind"], p["stars"],
                                        render_blocks(p["blocks"], collapsible=True)))
        out.append(render_blocks(w["tail"]))
        return out

    def render_supp(sid):
        s = supps[sid]
        out = [h(3, "%s %s" % (sid, s["title"]), sid)]
        if kind == "main":
            out.append(render_blocks(s["intro"]))
            out.append(render_parts(s["parts"]))
            return out
        rows = ""
        for day in ("周三", "周四"):
            for i, (knd, q, a) in enumerate(s[day]):
                pid = "%s-%s-%d" % (sid, "wed" if day == "周三" else "thu", i)
                rows += ('<tr id="p-%s"><td>%s</td><td><span class="tag k-%s">%s</span></td><td>%s</td>'
                         '<td><label class="done"><input type="checkbox" data-pid="%s">完成</label>'
                         '<details class="ref"><summary>查看答案</summary><p class="ans">%s</p></details></td></tr>'
                         % (pid, day, knd, knd, inline(q), pid, inline(a)))
        out.append('<div class="tw"><table><thead><tr><th>星期</th><th>类型</th><th>题目</th><th>答案</th></tr></thead>'
                   '<tbody>%s</tbody></table></div>' % rows)
        return out

    for el in guide:
        if el[0] == "h":
            parts.append(h(el[1], el[2]))
        elif el[0] == "weeks":
            for n in sorted(weeks):
                parts.extend(render_week(n))
        elif el[0] == "supps":
            for sid in sorted((s for s in supps if s[0] == el[1]), key=lambda s: int(s[1:])):
                parts.extend(render_supp(sid))
        else:
            parts.append(render_block(el[1]))
    switch = ('<label class="switch"><input type="checkbox" id="showCode">默认展开参考code</label>'
              if with_switch else "")
    root = "../../../../index.html" if course else "../../../index.html"
    overview = "../" + course.hub.name if course else "archive.html"
    other = ('<a href="%s">%s</a>' % (other_href, html.escape(other_text))) if other_href else ""
    if not course:
        other += '<a href="index.html">小学数学主课</a>'
    topbar = (
        '<header class="topbar"><button type="button" class="menu" id="menuBtn">目录</button>'
        '<div class="crumbs"><a href="%s">总入口</a><span>/</span>'
        '<a href="%s">数学课程总览</a></div>'
        '<div class="links">%s</div><span class="prog" data-progress></span>%s</header>'
        % (root, overview, other, switch)
    )
    note = ('<div class="note" style="margin:0 0 16px;background:#fffbeb;border:1px solid #fde3b5;border-radius:10px;padding:10px 14px;font-size:14px">'
            '代码在仓库根目录运行（例如读取 <code>contests/image-recognition/content/…/图形1.txt</code> 的题）。'
            '周三、周四的题按顺序做：后面的题可以调用前面题目写过的函数。</div>') if with_switch and not course else ""
    toc_html = "".join("<a href=\"#%s\" class=\"lvl%d\">%s</a>" % (aid, lvl, html.escape(text))
                       for lvl, text, aid in toc)
    body = (
        '<div class="layout"><aside class="side" id="side"><div class="side-head">%s<br><small>%s</small></div>'
        '<nav class="toc">%s</nav></aside>'
        '<main class="main">%s<article>%s%s</article></main></div>'
        % (html.escape(title.split("：")[0]), "全文 · 周二学原理" if kind == "main" else "全文 · 周三周四练",
           toc_html, topbar, note, "".join(parts))
    )
    return page(title, body, "", [TOC_JS])


# ---------------------------------------------------------------------------
# 周工作台
# ---------------------------------------------------------------------------

def _supp_group(sid):
    return "入门篇" if sid[0] == "A" else "进阶篇"


def _safe(text):
    return re.sub(r"[^\w\u4e00-\u9fff，、。（）；·]+", "", text)


def week_file(n, title):
    return "第%02d周_%s.html" % (n, _safe(title))


def supp_file(sid, title):
    return "补充%s_%s.html" % (sid, _safe(title.split("：")[0]))


def items(mweeks, msupps):
    """全部条目，按学习顺序：(编号, 文件名, 卡片显示名, 上一页下一页里用的名字)"""
    out = []
    for n in range(1, 17):
        out.append(("w%d" % n, week_file(n, mweeks[n]["title"]),
                    "第 %d 周 %s" % (n, mweeks[n]["title"]), "第 %d 周 %s" % (n, mweeks[n]["title"])))
    for sid in sorted(msupps, key=lambda s: (s[0], int(s[1:]))):
        out.append((sid, supp_file(sid, msupps[sid]["title"]), "%s %s" % (sid, msupps[sid]["title"]),
                    "补充 %s %s" % (sid, msupps[sid]["title"])))
    return out


def _tabs_html(tabs):
    return '<div class="tabs">%s</div>' % "".join(
        '<button type="button" class="tab%s" data-tab="%s">%s<small></small></button>' % (" on" if i == 0 else "", key, label)
        for i, (key, label) in enumerate(tabs))


def _panes_html(pairs):
    return "".join('<div class="pane" data-pane="%s"%s>%s</div>' % (key, "" if i == 0 else ' style="display:none"', body)
                   for i, (key, body) in enumerate(pairs))


# 两个输入只取布尔值。表项为表达式和按（假假、假真、真假、真真）排列的真值。
LOGIC_LABS = {
    5: ("有钥匙", "有通行证", (("A and B", "0001"), ("A or B", "0111"), ("not A", "1100"))),
    6: ("踩左踏板", "踩右踏板", (("A or B", "0111"), ("A != B", "0110"), ("A == B", "1001"))),
    7: ("已过关", "有徽章", (("出现反例：A and (not B)", "0010"), ("符合规则：(not A) or B", "1101"))),
}


def logic_lab(n):
    a, b, operations = LOGIC_LABS[n]
    rows = "".join('<li><code>%s</code>　<strong data-truth="%s"></strong></li>' % (html.escape(expr), values)
                   for expr, values in operations)
    return ('<fieldset id="logicLab" class="note"><legend>试一试真值</legend>'
            '<p>勾选表示真，取消表示假。先预测，再切换一个条件。</p>'
            '<label><input type="checkbox" id="logicA" checked> A 为真（%s）</label>　'
            '<label><input type="checkbox" id="logicB"> B 为真（%s）</label>'
            '<ul aria-live="polite">%s</ul></fieldset>') % (a, b, rows)


LOGIC_JS = """
document.addEventListener('DOMContentLoaded', function(){
  var lab=document.getElementById('logicLab');
  function update(){
    var row=(document.getElementById('logicA').checked ? 2 : 0)+(document.getElementById('logicB').checked ? 1 : 0);
    var outputs=lab.querySelectorAll('[data-truth]');
    for(var i=0;i<outputs.length;i++){
      var truth=outputs[i].getAttribute('data-truth').charAt(row)==='1';
      outputs[i].textContent=truth ? '真（True）' : '假（False）';
    }
  }
  lab.addEventListener('change', update);
  update();
});
"""


FIGURE_CSS = """
.lesson-figure{margin:16px 0;padding:12px 14px;border:1px solid #bfdbfe;border-radius:12px;background:#f8fbff;break-inside:avoid;}
.lesson-figure figcaption{margin-bottom:9px;color:#0f2b5c;font-weight:700;}
.lesson-figure p{margin:8px 0 0;font-size:14px;}
.figure-equation{display:inline-block;white-space:nowrap;}
.figure-table{max-width:28rem;table-layout:fixed;font-variant-numeric:tabular-nums;}
.figure-table th,.figure-table td{padding:3px 1px;text-align:center;}
.figure-table th:first-child{width:4.3em;}
.figure-table th{background:#eaf2ff;color:#0f2b5c;}
.figure-table .figure-accent{background:#dbeafe;color:#1747a6;font-weight:800;}
.cycle-scene{display:block;width:100%;max-width:28rem;aspect-ratio:3/1;object-fit:cover;border-radius:8px;margin-bottom:8px;}
.cycle-dot{color:#9a4a08;font-weight:800;}
.path-figure{display:grid;grid-template-columns:repeat(3,minmax(0,1fr) minmax(0,.65fr)) minmax(0,1fr);max-width:22rem;text-align:center;align-items:center;line-height:1.35;}
.path-node{display:grid;place-items:center;padding:4px 0;min-height:30px;border:1px solid #bfdbfe;border-radius:8px;background:#fff;font-weight:700;}
.path-node small{font-size:11px;}
.path-node.figure-accent{border-color:#1d4ed8;background:#dbeafe;color:#1747a6;}
.path-arrow{color:#64748b;}
.path-arrow.figure-accent{color:#1747a6;font-weight:900;}
@media (max-width:480px){
 .lesson-figure{padding:9px;}
 .figure-table{font-size:13px;}
 #binaryLab .lab-row{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:5px;}
 #binaryLab .bit-btn{padding-inline:1px;}
 #gridLab{min-inline-size:0;padding-inline:8px;}
 #gridLab .grid-lab{width:100%;table-layout:fixed;border-spacing:3px;}
 #gridLab .gcell{min-width:0;width:100%;padding-inline:1px;}
}
"""


COMIC_CSS = """
.cycle-comic{margin:12px 0 16px;padding:8px 12px;border:1px solid #dfc4a0;border-radius:12px;background:#fffaf2;}
.cycle-comic summary{cursor:pointer;color:#603512;font-weight:700;}
.cycle-comic summary:focus-visible{outline:2px solid var(--blue);outline-offset:3px;}
.comic-panels{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;max-width:42rem;margin:12px 0 4px;padding:0;list-style:none;}
.comic-panel{overflow:hidden;border:1px solid #dfc4a0;border-radius:10px;background:#fff;break-inside:avoid;}
.comic-scene{position:relative;}
.comic-art{aspect-ratio:1;background-color:#f7ead4;background-image:var(--comic-sheet);background-size:200% 200%;}
.comic-panel:nth-child(2) .comic-art{background-position:100% 0;}
.comic-panel:nth-child(3) .comic-art{background-position:0 100%;}
.comic-panel:nth-child(4) .comic-art{background-position:100% 100%;}
.comic-dialogue{position:absolute;inset:7px 7px auto;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:5px;align-items:start;}
.comic-bubble{position:relative;margin:0;padding:5px 7px;border:1px solid #735e47;border-radius:10px;background:#fffefb;color:#302417;font-size:clamp(12px,2.8vw,15px);line-height:1.25;text-align:center;}
.comic-bubble::after{content:"";position:absolute;bottom:-5px;left:30%;width:8px;height:8px;background:#fffefb;border-right:1px solid #735e47;border-bottom:1px solid #735e47;transform:rotate(45deg);}
.comic-bubble.girl{grid-column:1;}
.comic-bubble.boy{grid-column:2;}
.comic-bubble.boy::after{left:62%;}
.comic-copy{padding:9px 12px 12px;}
.comic-beat{display:block;color:#603512;}
.comic-state{display:flex;flex-wrap:wrap;gap:5px 10px;align-items:center;margin:5px 0;font-size:13px;}
.comic-lights{display:inline-flex;gap:4px;}
.comic-light{display:grid;place-items:center;width:23px;height:23px;border:1px solid #a8b1bc;border-radius:50%;color:#425167;background:#f1f5f9;font-weight:700;}
.comic-light.on{border:2px solid #92400e;color:#78350f;background:#fde68a;}
@media (max-width:540px){
 .comic-panels{grid-template-columns:1fr;}
}
@media print{
 .cycle-comic,.cycle-comic *{-webkit-print-color-adjust:exact;print-color-adjust:exact;}
}
"""


MATH_COMIC_CSS = """
#binary-comic .comic-art,#grid-comic .comic-art{aspect-ratio:4/3;background-size:200% 400%;}
#binary-comic .comic-panel:nth-child(3) .comic-art{background-position:0 33.3333%;}
#binary-comic .comic-panel:nth-child(4) .comic-art{background-position:100% 33.3333%;}
#grid-comic .comic-panel:nth-child(1) .comic-art{background-position:0 66.6667%;}
#grid-comic .comic-panel:nth-child(2) .comic-art{background-position:100% 66.6667%;}
.comic-value{padding:3px 7px;border-radius:6px;background:#eaf2ff;color:#1747a6;font-weight:700;white-space:nowrap;}
.comic-steps{line-height:1.35;}
"""


ACTION_COMIC_CSS = """
#reachability-comic .comic-art,#stones-comic .comic-art{aspect-ratio:3/2;background-size:200% 400%;}
#reachability-comic .comic-panel:nth-child(3) .comic-art{background-position:0 33.3333%;}
#reachability-comic .comic-panel:nth-child(4) .comic-art{background-position:100% 33.3333%;}
#stones-comic .comic-panel:nth-child(1) .comic-art{background-position:0 66.6667%;}
#stones-comic .comic-panel:nth-child(2) .comic-art{background-position:100% 66.6667%;}
#reachability-comic .comic-panel:nth-child(even) .comic-bubble.boy{grid-column:1;}
#reachability-comic .comic-panel:nth-child(even) .comic-bubble.boy::after{left:45%;}
/* Crop loose pebbles in the divider illustration so the pairs below supply the counts. */
#stones-comic .comic-panel:nth-child(3) .comic-scene{overflow:hidden;}
#stones-comic .comic-panel:nth-child(3) .comic-art{margin-bottom:-14%;}
"""


FOUR_ROW_COMIC_CSS = """
.comic-panels[data-sheet-half] .comic-art{aspect-ratio:3/2;background-size:200% 400%;}
.comic-panels[data-sheet-half="top"] .comic-panel:nth-child(3) .comic-art{background-position:0 33.3333%;}
.comic-panels[data-sheet-half="top"] .comic-panel:nth-child(4) .comic-art{background-position:100% 33.3333%;}
.comic-panels[data-sheet-half="bottom"] .comic-panel:nth-child(1) .comic-art{background-position:0 66.6667%;}
.comic-panels[data-sheet-half="bottom"] .comic-panel:nth-child(2) .comic-art{background-position:100% 66.6667%;}
.comic-bubble.align-left{grid-column:1;}
.comic-bubble.align-left::after{left:43%;}
"""


LAYER_COMIC_CSS = """
.comic-square{display:inline-grid;grid-template-columns:repeat(5,9px);gap:2px;flex:none;}
.comic-square span{height:9px;border:1px solid #bdc9d8;border-radius:2px;background:#f1f5f9;}
.comic-square .marked{border-color:#1747a6;background:#3670db;}
"""


PIGEON_COMIC_CSS = """
.pigeon-tray{display:inline-flex;flex-wrap:wrap;gap:4px;}
.pigeon-tray span{padding:2px 6px;border:1px solid;border-radius:5px;font-weight:700;white-space:nowrap;}
.pigeon-tray .red{border-color:#fca5a5;background:#fee2e2;color:#991b1b;}
.pigeon-tray .blue{border-color:#93c5fd;background:#dbeafe;color:#1e40af;}
.pigeon-tray .yellow{border-color:#fcd34d;background:#fef3c7;color:#78350f;}
"""


def binary_comic():
    panels = (
        ("看开关", '<span>开关从左到右</span><strong class="comic-value">1　0　1　1</strong>',
         (("girl", "这组开关表示几？"),)),
        ("认位权", '<span>每一位的位权</span><strong class="comic-value">8　4　2　1</strong>',
         (("boy", "先看每个开关值多少。"),)),
        ("关着计 0", '<strong class="comic-value">0 × 4 = 0</strong><span>从左数第 2 位</span>',
         (("girl", "那 4 要加吗？"), ("boy", "开关是 0，计 0！"))),
        ("加起贡献", '<strong class="comic-value">8 + 0 + 2 + 1 = 11</strong>',
         (("girl", "把四位的贡献加起来！"),)),
    )
    return render_comic("binary-comic", "看四格漫画 · 位权是 4，关着还要加吗？", "math-comic-sheet.jpg", panels)


def reachability_comic():
    panels = (
        ("摆好三个站点", '<strong class="comic-value">A → B → C</strong><span>箭头表示单向通行</span>',
         (("girl", "从 A 出发，能到哪儿？"),)),
        ("沿箭头推棋子", '<strong class="comic-value">A → B</strong><span>第一步新增 B</span>',
         (("boy", "顺着箭头，先到 B！"),)),
        ("给新站盖章", '<strong class="comic-value">B → C</strong><span>已到过 A、B、C</span>',
         (("girl", "再从 B 到 C，记上！"),)),
        ("试着往回走", '<strong class="comic-value">从 C 出发走不到 A</strong>',
         (("boy", "等等，C 没有出站箭头！"),)),
    )
    return render_comic("reachability-comic", "看四格漫画 · 从 A 到了 C，还能原路回来吗？",
                        "math-action-comic-sheet.jpg", panels)


def stones_comic():
    panels = (
        ("倒出十颗石子", '<span class="comic-steps">轮流取 1 至 3 颗，取到最后一颗的人赢。</span>',
         (("girl", "十颗石子，怎么赢？"),)),
        ("先取两颗", '<strong class="comic-value">10 − 2 = 8 颗</strong><span>把 8 颗留给对手</span>',
         (("boy", "我先取两颗。"),)),
        ("把两人的取法配成一对", '<span>每轮合取 4 颗</span><strong class="comic-value">1 + 3　2 + 2　3 + 1</strong>',
         (("girl", "我取 1 颗呢？"), ("boy", "那我就取 3 颗！"))),
        ("展示空盘", '<strong class="comic-value">剩余石子 8 → 4 → 0</strong>',
         (("girl", "盘子空啦！"), ("boy", "最后一颗是我取的！"))),
    )
    return render_comic("stones-comic", "看四格漫画 · 十颗石子，先拿几颗？",
                        "math-action-comic-sheet.jpg", panels)


def search_comic():
    panels = (
        ("来到排好序的书架", '<span>编号从小到大</span><strong class="comic-value">4、8、12、18、24、30、36</strong>',
         (("girl", "我要找 12 号书。"),)),
        ("抽出中间那本", '<strong class="comic-value">12 &lt; 18</strong><span>只留左边的 4、8、12</span>',
         (("boy", "中间是 18，往左找。", "left"),)),
        ("拉帘挡住排除项", '<strong class="comic-value">12 &gt; 8</strong><span>在剩下三本里，只留 8 右边的 12</span>',
         (("girl", "这回中间是 8，往右找！"),)),
        ("扫描最后一本", '<strong class="comic-value">12 = 12</strong><span>找到目标，结束查找</span>',
         (("boy", "对上了，就是 12！", "left"),)),
    )
    return render_comic("search-comic", "看四格漫画 · 找 12 号书，为什么先看 18？",
                        "math-search-pair-comic-sheet.jpg", panels, sheet_half="top")


def pairing_comic():
    panels = (
        ("展开数字纸条", '<strong class="comic-value">1、2、3、4、5、6、7、8</strong>',
         (("boy", "要从 1 一直加到 8 吗？", "left"),)),
        ("对折首尾", '<span>最外面两个先配对</span><strong class="comic-value">1 + 8 = 9</strong>',
         (("girl", "把两头对起来！"),)),
        ("用夹子扣住配对", '<strong class="comic-value">1 + 8　2 + 7　3 + 6　4 + 5</strong>',
         (("boy", "每一对都得 9！", "left"),)),
        ("拨算盘合计", '<strong class="comic-value">4 × 9 = 36</strong><span>8 个数，每个只参与一对</span>',
         (("girl", "四个 9，一共 36！"),)),
    )
    return render_comic("pairing-comic", "看四格漫画 · 把 1 到 8 加起来，怎样省步骤？",
                        "math-search-pair-comic-sheet.jpg", panels, sheet_half="bottom")


def comic_square(region):
    labels = {"whole": "整个方阵，共 25 格", "center": "标出中间 9 格", "border": "标出最外圈 16 格"}
    cells = []
    for row in range(5):
        for col in range(5):
            edge = row in (0, 4) or col in (0, 4)
            marked = region == "whole" or (edge if region == "border" else not edge)
            cells.append('<span class="marked"></span>' if marked else '<span></span>')
    return f'<span class="comic-square" role="img" aria-label="{labels[region]}">{"".join(cells)}</span>'


def layer_comic():
    panels = (
        ("把方阵摆正", f'{comic_square("whole")}<strong class="comic-value">整块 5 × 5 = 25</strong>',
         (("girl", "只拿最外圈，有几枚？"),)),
        ("压住中间", f'{comic_square("center")}<strong class="comic-value">里面 3 × 3 = 9</strong>',
         (("boy", "去掉两端，里面每边剩 3 格。"),)),
        ("揭起外圈", f'{comic_square("border")}<strong class="comic-value">外圈 25 − 9 = 16</strong>',
         (("girl", "用整块减掉中间！"),)),
        ("沿边量一遍", '<strong class="comic-value">5 + 5 + 3 + 3 = 16</strong><span>上下数整行，左右去掉角</span>',
         (("boy", "上下数了四个角，左右别再算。"),)),
    )
    return render_comic("layer-comic", "看四格漫画 · 只拿 5 × 5 方阵的外圈，有几枚？",
                        "math-layer-reverse-comic-sheet.jpg", panels, sheet_half="top")


def reverse_comic():
    panels = (
        ("拿放大镜看终点", '<span>先 × 2，再 − 6</span><strong class="comic-value">最后 18 颗</strong>',
         (("boy", "最后是 18，起点呢？"),)),
        ("用小勺补回", '<strong class="comic-value">18 + 6 = 24</strong><span>撤销拿走 6 颗</span>',
         (("girl", "先补回 6 颗。"),)),
        ("打开两格平分", '<strong class="comic-value">24 ÷ 2 = 12</strong><span>撤销翻倍</span>',
         (("boy", "再把 24 平分。"),)),
        ("摇机关顺走一遍", '<strong class="comic-value">12 × 2 − 6 = 18</strong><span>原来有 12 颗</span>',
         (("girl", "验算一下，刚好是 18！"),)),
    )
    return render_comic("reverse-comic", "看四格漫画 · 最后剩 18 颗，怎么倒推出起点？",
                        "math-layer-reverse-comic-sheet.jpg", panels, sheet_half="bottom")


def logic_comic():
    panels = (
        ("解下钥匙扣", '<strong class="comic-value">A 有钥匙 · 真</strong><strong class="comic-value">B 有通行证 · 假</strong>',
         (("girl", "我只有钥匙，能开门吗？"),)),
        ("拉动门把手", '<strong class="comic-value">A and B → 假</strong><span>两样都要有，门关着</span>',
         (("boy", "缺了通行证，门不开。"),)),
        ("转动亮灯的灯罩", '<strong class="comic-value">A or B → 真</strong><span>至少有一样，灯亮。两样都有也亮</span>',
         (("girl", "有一样就够，灯亮了！"),)),
        ("翻转双面牌", '<strong class="comic-value">not A → 假</strong><span>「没有钥匙」为假，真假对调</span>',
         (("boy", "有钥匙是真的，取反就变假。"),)),
    )
    return render_comic("logic-comic", "看四格漫画 · 为什么门关着，灯却亮了？",
                        "math-logic-pigeon-comic-sheet.jpg", panels, sheet_half="top")


def pigeon_tray(red_count):
    return (f'<span class="pigeon-tray"><span class="red">红 {red_count}</span>'
            '<span class="blue">蓝 1</span><span class="yellow">黄 1</span></span>')


def pigeon_comic():
    panels = (
        ("转过头摸棋子", '<span>袋里只有红、蓝、黄三色，每色至少两枚</span>',
         (("girl", "摸几枚，一定有同色？"),)),
        ("用镊子把前三枚放进三格", f'{pigeon_tray(1)}<span>三枚可能没有同色</span>',
         (("boy", "前三枚可以各不相同。"),)),
        ("接住第四枚", '<strong class="comic-value">第 4 枚只有三种去处</strong><span>红格、蓝格、黄格都已有棋子</span>',
         (("girl", "第 4 枚能去哪儿？"),)),
        ("用取景框找出一对", f'{pigeon_tray(2)}<span>若第四枚是红色，红格成对。是蓝色或黄色也一样</span>',
         (("boy", "四枚一定有一对！"),)),
    )
    return render_comic("pigeon-comic", "看四格漫画 · 摸几枚才能保证同色？",
                        "math-logic-pigeon-comic-sheet.jpg", panels, sheet_half="bottom")


def binary_lab():
    return (
        '<figure class="lesson-figure"><figcaption>位权图 · 1011 怎样变成 11</figcaption>'
        '<table class="figure-table"><thead><tr><th scope="row">位权</th>'
        '<th scope="col">8</th><th scope="col">4</th><th scope="col">2</th><th scope="col">1</th></tr></thead><tbody>'
        '<tr><th scope="row">开关</th><td class="figure-accent">1</td><td>0</td>'
        '<td class="figure-accent">1</td><td class="figure-accent">1</td></tr>'
        '<tr><th scope="row">计入</th><td class="figure-accent">8</td><td>0</td>'
        '<td class="figure-accent">2</td><td class="figure-accent">1</td></tr></tbody></table>'
        '<p>开关为 1，计入这一列的位权。开关为 0，计入 0。'
        '<span class="figure-equation">合计 8 + 0 + 2 + 1 = <strong>11</strong>。</span></p></figure>'
        f'{binary_comic()}'
        '<fieldset id="binaryLab" class="lab-box"><legend>互动实验：拨动 4 位二进制开关</legend>'
        '<p>点击按钮切换 0 / 1，观察每一位的位权（8、4、2、1）如何累加出十进制数。</p>'
        '<div class="lab-row">'
        '<button type="button" class="bit-btn" data-bit="3" data-weight="8">0<small>位权 8</small></button>'
        '<button type="button" class="bit-btn on" data-bit="2" data-weight="4">1<small>位权 4</small></button>'
        '<button type="button" class="bit-btn" data-bit="1" data-weight="2">0<small>位权 2</small></button>'
        '<button type="button" class="bit-btn on" data-bit="0" data-weight="1">1<small>位权 1</small></button>'
        '</div>'
        '<p id="binaryOut" aria-live="polite"></p></fieldset>'
    )


BINARY_JS = """
document.addEventListener('DOMContentLoaded', function(){
  var lab=document.getElementById('binaryLab');
  if(!lab){ return; }
  var btns=lab.querySelectorAll('.bit-btn');
  var out=document.getElementById('binaryOut');
  function render(){
    var bits='', parts=[], sum=0;
    for(var i=0;i<btns.length;i++){
      var on=btns[i].className.indexOf(' on')>=0;
      var w=parseInt(btns[i].getAttribute('data-weight'),10);
      bits += on ? '1' : '0';
      parts.push((on ? '1' : '0')+' × '+w);
      if(on){ sum += w; }
      btns[i].innerHTML=(on ? '1' : '0')+'<small>位权 '+w+'</small>';
    }
    out.textContent='二进制 '+bits+' = '+parts.join(' + ')+' = '+sum;
  }
  for(var j=0;j<btns.length;j++){
    btns[j].addEventListener('click', function(){
      this.className = this.className.indexOf(' on')>=0 ? 'bit-btn' : 'bit-btn on';
      render();
    });
  }
  render();
});
"""


def render_comic(comic_id, summary, image_name, panels, *, sheet_half=None):
    sheet = base64.b64encode((SRC / "assets" / image_name).read_bytes()).decode("ascii")
    sheet_layout = f' data-sheet-half="{sheet_half}"' if sheet_half else ""
    items = []
    for title, state, lines in panels:
        dialogue = "".join(
            '<p class="comic-bubble %s" aria-label="%s说：%s">%s</p>'
            % (speaker + (f" align-{alignment[0]}" if alignment else ""),
               "女生" if speaker == "girl" else "男生", html.escape(line), html.escape(line))
            for speaker, line, *alignment in lines
        )
        items.append(
            '<li class="comic-panel"><div class="comic-scene"><div class="comic-art" aria-hidden="true"></div>'
            f'<div class="comic-dialogue">{dialogue}</div></div>'
            f'<div class="comic-copy"><strong class="comic-beat">{html.escape(title)}</strong>'
            f'<div class="comic-state">{state}</div></div></li>'
        )
    return (
        f'<details class="cycle-comic" id="{comic_id}"><summary>{html.escape(summary)}</summary>'
        f'<ol class="comic-panels" role="list"{sheet_layout} style="--comic-sheet:url(data:image/jpeg;base64,{sheet})">'
        f'{"".join(items)}</ol></details>'
    )


def cycle_comic():
    beats = (
        (1, 1, "→ 向右", "出发", (("girl", "从 1 号灯出发！"),)),
        (4, 4, "← 向左", "折返", (("boy", "到头啦，往回走！"),)),
        (5, 3, "← 向左", "同一盏灯", (("girl", "又亮了，算一轮？"), ("boy", "第 3 拍向右，这次向左！"))),
        (7, 1, "→ 向右", "新一轮", (("girl", "和第 1 拍一样！"),)),
    )
    panels = []
    for beat, lit, direction, title, lines in beats:
        lights = "".join(
            '<span class="comic-light%s">%d</span>' % (" on" if lamp == lit else "", lamp)
            for lamp in range(1, 5)
        )
        state = (f'<span class="comic-lights" aria-hidden="true">{lights}</span>'
                 f'<span>{lit} 号灯亮，下一步 {direction}</span>')
        panels.append((f"第 {beat} 拍 · {title}", state, lines))
    return render_comic("cycle-comic", "看四格漫画 · 亮到同一盏灯，就算一轮？", "cycle-comic.jpg", panels)


def cycle_lab():
    scene = base64.b64encode((SRC / "assets" / "cycle-lamps.jpg").read_bytes()).decode("ascii")
    beats = (1, 2, 3, 4, 3, 2, 1)
    headers = "".join(
        '<th scope="col"%s>%d</th>' % (' class="figure-accent"' if beat == 7 else "", beat)
        for beat in range(1, 8)
    )
    rows = []
    for lamp in range(4, 0, -1):
        cells = "".join(
            '<td class="cycle-dot" aria-label="亮">●</td>' if lamp == lit else '<td></td>'
            for lit in beats
        )
        rows.append('<tr><th scope="row">%d 号灯</th>%s</tr>' % (lamp, cells))
    return (
        '<figure class="lesson-figure"><figcaption>逐拍轨迹 · 第 7 拍重新开始</figcaption>'
        f'<img class="cycle-scene" src="data:image/jpeg;base64,{scene}" alt="四盏灯排成一行，最左边的 1 号灯亮着">'
        '<table class="figure-table"><thead><tr><th scope="row">第几拍</th>'
        f'{headers}</tr></thead><tbody>{"".join(rows)}</tbody></table>'
        '<p>圆点表示亮灯。第 4 拍在 4 号灯处转向，第 7 拍回到 1 号灯，下一步又向右走。</p></figure>'
        f'{cycle_comic()}'
        '<fieldset id="cycleLab" class="lab-box"><legend>互动实验：折返灯步进器（周期 = 6）</legend>'
        '<p>一轮顺序为 1 → 2 → 3 → 4 → 3 → 2。修改拍数或点按步进，观察余数下标如何定位当前亮灯。</p>'
        '<div class="lab-row">'
        '<span class="lamp" data-lamp="1">1</span>'
        '<span class="lamp" data-lamp="2">2</span>'
        '<span class="lamp" data-lamp="3">3</span>'
        '<span class="lamp" data-lamp="4">4</span>'
        '</div>'
        '<div class="lab-row">'
        '<button type="button" class="lab-btn" id="cyclePrev">-1 拍</button>'
        '<label>第 <input type="number" id="cycleBeat" value="17" min="1" max="999" style="width:72px;padding:4px 6px;font-size:15px;"> 拍</label>'
        '<button type="button" class="lab-btn" id="cycleNext">+1 拍</button>'
        '<button type="button" class="lab-btn" id="cycleReset">回到第 1 拍</button>'
        '</div>'
        '<p id="cycleOut" aria-live="polite"></p></fieldset>'
    )


CYCLE_JS = """
document.addEventListener('DOMContentLoaded', function(){
  var lab=document.getElementById('cycleLab');
  if(!lab){ return; }
  var pattern=[1,2,3,4,3,2];
  var inp=document.getElementById('cycleBeat');
  var out=document.getElementById('cycleOut');
  var lamps=lab.querySelectorAll('.lamp');
  function render(){
    var beat=parseInt(inp.value,10);
    if(isNaN(beat) || beat<1){ beat=1; inp.value='1'; }
    var idx=(beat-1)%6;
    var rounds=Math.floor((beat-1)/6);
    var lit=pattern[idx];
    for(var i=0;i<lamps.length;i++){
      var num=parseInt(lamps[i].getAttribute('data-lamp'),10);
      lamps[i].className = num===lit ? 'lamp on' : 'lamp';
    }
    var dir=(idx<3) ? '向右去程' : (idx===3 ? '右端点折返' : '向左回程');
    out.textContent='第 '+beat+' 拍：已走完 '+rounds+' 轮，(beat - 1) % 6 = '+idx+'，亮 '+lit+' 号灯（'+dir+'）。';
  }
  document.getElementById('cyclePrev').addEventListener('click', function(){ inp.value=Math.max(1,(parseInt(inp.value,10)||1)-1); render(); });
  document.getElementById('cycleNext').addEventListener('click', function(){ inp.value=(parseInt(inp.value,10)||1)+1; render(); });
  document.getElementById('cycleReset').addEventListener('click', function(){ inp.value='1'; render(); });
  inp.addEventListener('input', render);
  render();
});
"""


def grid_comic():
    panels = (
        ("看最后一步", '<span class="comic-steps">从左下角到右上角，向右 3 步、向上 2 步。</span>',
         (("girl", "最后一步，从哪儿来？"),)),
        ("从左边来", '<strong class="comic-value">左边 6 条 → 终点</strong>',
         (("boy", "最后一步向右，有 6 条。"),)),
        ("从下边来", '<strong class="comic-value">下边 4 条</strong><span>↑ 到终点</span>',
         (("girl", "最后一步向上，有 4 条。"),)),
        ("两类相加", '<strong class="comic-value">6 + 4 = 10 条</strong>',
         (("girl", "会数到同一条吗？"), ("boy", "最后一步只有一个方向。"))),
    )
    return render_comic("grid-comic", "看四格漫画 · 左边和下边的走法会算重吗？", "math-comic-sheet.jpg", panels)


def grid_lab():
    nodes = []
    for y, values in enumerate(((1, 3, 6, 10), (1, 2, 3, 4), (1, 1, 1, 1))):
        for x, value in enumerate(values):
            tag = '<small>终点</small>' if (x, y) == (3, 0) else '<small>起点</small>' if (x, y) == (0, 2) else ""
            accent = ' figure-accent' if (x, y) in ((2, 0), (3, 0), (3, 1)) else ""
            nodes.append(f'<span class="path-node{accent}">{value}{tag}</span>')
            if x < 3:
                accent = ' figure-accent' if (x, y) == (2, 0) else ""
                nodes.append(f'<span class="path-arrow{accent}">→</span>')
        if y < 2:
            nodes.append('<span class="path-arrow">↑</span><span></span>' * 3)
            accent = ' figure-accent' if y == 0 else ""
            nodes.append(f'<span class="path-arrow{accent}">↑</span>')
    return (
        '<figure class="lesson-figure"><figcaption>格点图 · 终点的 10 条路线从哪来</figcaption>'
        '<div class="path-figure" role="img" aria-label="格点只可向右或向上。底行从起点起为 1、1、1、1 条。'
        '中行为 1、2、3、4 条。顶行为 1、3、6、10 条，10 条汇入终点。">'
        f'{"".join(nodes)}</div>'
        '<p>最后一步从左边来有 6 条，从下边来有 4 条。两类合计 <strong>6 + 4 = 10 条</strong>。</p></figure>'
        f'{grid_comic()}'
        '<fieldset id="gridLab" class="lab-box"><legend>互动实验：格点最短路标数板（向右 3 步、向上 2 步）</legend>'
        '<p>点击任意非起点/终点路口可设为“施工封闭（0 条路）”，观察每个路口如何由「左 + 下」实时重算。</p>'
        '<table class="grid-lab" id="gridTable"><tbody></tbody></table>'
        '<div class="lab-row">'
        '<button type="button" class="lab-btn" id="gridClear">全部畅通</button>'
        '<button type="button" class="lab-btn" id="gridCenter">封闭中点 (1, 1)</button>'
        '</div>'
        '<p id="gridOut" aria-live="polite"></p></fieldset>'
    )


GRID_JS = """
document.addEventListener('DOMContentLoaded', function(){
  var lab=document.getElementById('gridLab');
  if(!lab){ return; }
  var blocked={};
  var tbody=document.getElementById('gridTable').querySelector('tbody');
  var out=document.getElementById('gridOut');
  function key(x,y){ return x+','+y; }
  function render(){
    var dp=[];
    for(var y=0;y<=2;y++){
      dp[y]=[];
      for(var x=0;x<=3;x++){
        if(blocked[key(x,y)]){ dp[y][x]=0; }
        else if(x===0 && y===0){ dp[y][x]=1; }
        else{
          var left=(x>0) ? dp[y][x-1] : 0;
          var down=(y>0) ? dp[y-1][x] : 0;
          dp[y][x]=left+down;
        }
      }
    }
    var html='';
    for(var ry=2;ry>=0;ry--){
      html+='<tr>';
      for(var rx=0;rx<=3;rx++){
        var k=key(rx,ry), isStart=(rx===0&&ry===0), isGoal=(rx===3&&ry===2);
        var cls='gcell'+(blocked[k]?' blocked':isGoal?' goal':isStart?' edge':'');
        var tag=isStart?'起点':(isGoal?'终点':(blocked[k]?'施工':'('+rx+','+ry+')'));
        var dis=(isStart||isGoal)?' disabled':'';
        html+='<td><button type="button" class="'+cls+'" data-xy="'+k+'"'+dis+'>'+dp[ry][rx]+'<small>'+tag+'</small></button></td>';
      }
      html+='</tr>';
    }
    tbody.innerHTML=html;
    var btns=tbody.querySelectorAll('button[data-xy]');
    for(var i=0;i<btns.length;i++){
      btns[i].addEventListener('click', function(){
        var k=this.getAttribute('data-xy');
        if(blocked[k]){ delete blocked[k]; } else { blocked[k]=true; }
        render();
      });
    }
    out.textContent='当前从起点 (0, 0) 到终点 (3, 2) 共有 '+dp[2][3]+' 条最短路线。';
  }
  document.getElementById('gridClear').addEventListener('click', function(){ blocked={}; render(); });
  document.getElementById('gridCenter').addEventListener('click', function(){ blocked={'1,1':true}; render(); });
  render();
});
"""


def week_content(n, mw, dw, *, course=None):
    """一周的全部内容：周二原理、周三变式、周四迁移、挑战与整理。"""
    _, contest = module_of(n)
    week_id = (course.prefix if course else "w") + str(n)
    tue_labels = ("原理", "动笔验证", "编程实现", "练习", "程序应用") if course else ("原理", "动笔验证", "编程实现")
    lab_html = ""
    if course == OLYMPIAD and n in LOGIC_LABS:
        lab_html = logic_lab(n)
        if n == 5:
            lab_html = logic_comic() + lab_html
    elif course == GENERAL and n == 13:
        lab_html = binary_lab()
    elif course == GENERAL and n == 14:
        lab_html = reachability_comic()
    elif course == GENERAL and n == 15:
        lab_html = search_comic()
    elif course == OLYMPIAD and n == 1:
        lab_html = pairing_comic()
    elif course == OLYMPIAD and n == 2:
        lab_html = layer_comic()
    elif course == OLYMPIAD and n == 3:
        lab_html = cycle_lab()
    elif course == OLYMPIAD and n == 4:
        lab_html = reverse_comic()
    elif course == OLYMPIAD and n == 13:
        lab_html = pigeon_comic()
    elif course == OLYMPIAD and n == 15:
        lab_html = grid_lab()
    elif course == OLYMPIAD and n == 16:
        lab_html = stones_comic()
    if lab_html:
        tue = render_blocks(mw["intro"]) + render_parts({"原理": mw["parts"]["原理"]}) + lab_html + render_parts(
            {k: mw["parts"][k] for k in tue_labels if k != "原理"})
    else:
        tue = render_blocks(mw["intro"]) + render_parts({k: mw["parts"][k] for k in tue_labels if k in mw["parts"]})
    def day_html(day):
        probs = dw["days"][day]
        tip = ('<p class="daytip">先用题目中的数字写出预期结果，再运行程序核对。每题独立完成。</p>'
               if course else
               '<p class="daytip">%s。本日 %d 题，按顺序做，后面的题可以调用前面题目写过的函数。</p>' % (
            "变式：原理不变，改条件、改问法" if day == "周三" else "迁移：把原理用到新情境，多数周的最后一题上contests", len(probs))
               )
        box = ""
        if dw["toolbox"] is not None:
            box = ('<details class="ref"><summary>本周工具箱（后面各题的代码都接着它写）</summary>%s</details>'
                   % code_block(dw["toolbox"], "python"))
        out = [tip, box]
        for p in probs:
            blocks = [b for b in p["blocks"] if b[0] != "code" or b[1] != "python"]
            expected = [value for b in p["blocks"] if b[0] == "code" and b[1] == "python"
                        for value in re.findall(r"# => (.*)$", b[2], re.M)]
            sample = ('<details><summary>核对预期输出</summary><pre>%s</pre></details>'
                      % html.escape("\n".join(expected))) if expected else ""
            out.append(problem_card(problem_key(week_id, p["num"]), p["num"], p["title"], p["kind"], p["stars"],
                                    render_blocks(blocks) + sample))
        return "".join(out)

    ext = render_parts({k: mw["parts"][k] for k in ("练习", "挑战任务", "对接contests")
                        if k in mw["parts"] and k not in tue_labels}) + render_blocks(dw["tail"])
    tabs = [("tue", "周二 · 学原理"), ("wed", "周三 · 变式"), ("thu", "周四 · 迁移"),
            ("ext", "周末 · 选做" if course else "挑战与整理")]
    return {"id": week_id, "kicker": "第 %d 周 · %s" % (n, course.modules[(n - 1) // 4] if course else "对接" + contest),
            "title": html.escape(mw["title"]),
            "html_title": "第 %d 周 %s" % (n, mw["title"]), "tabs": tabs,
            "panes": [(tabs[0][0], tue), (tabs[1][0], day_html("周三")), (tabs[2][0], day_html("周四")), (tabs[3][0], ext)],
            "pids": [problem_key(week_id, p["num"]) for day in ("周三", "周四") for p in dw["days"][day]]}


def supp_content(sid, ms, ds):
    """一个补充选题的全部内容：原理与代码、周三 2 题、周四 2 题。"""
    tue = render_blocks(ms["intro"]) + render_parts(ms["parts"])

    def rows_html(day):
        out = []
        for i, (knd, q, _) in enumerate(ds[day]):
            inner = '<p class="q">%s</p>' % inline(q)
            out.append(problem_card("%s-%s-%d" % (sid, "wed" if day == "周三" else "thu", i), i + 1, "", knd, "", inner))
        return "".join(out)
    tabs = [("tue", "原理与code"), ("wed", "周三 · 2 题"), ("thu", "周四 · 2 题")]
    return {"id": sid, "kicker": "补充选题 · " + _supp_group(sid), "title": html.escape(ms["title"]),
            "html_title": "%s %s" % (sid, ms["title"]), "tabs": tabs,
            "panes": [(tabs[0][0], tue), (tabs[1][0], rows_html("周三")), (tabs[2][0], rows_html("周四"))],
            "pids": ["%s-wed-0" % sid, "%s-wed-1" % sid, "%s-thu-0" % sid, "%s-thu-1" % sid]}


def stage_pids_map(data):
    """计算四阶各自的题目编号列表，用于跨阶进度卡片展示。"""
    _, mweeks, msupps, _ = data["main"]
    out = {}
    for course in WEEKLY_COURSES:
        out[course.prefix] = [problem_key(course.prefix + str(n), p) for n in range(1, 17) for p in range(1, 5)]
    w_pids = ["w%d-%d" % (n, k) for n in range(1, 17) for k in range(1, 7)]
    for sid in sorted(msupps, key=lambda s: (s[0], int(s[1:]))):
        w_pids.extend(["%s-wed-0" % sid, "%s-wed-1" % sid, "%s-thu-0" % sid, "%s-thu-1" % sid])
    out["w"] = w_pids
    return out


def render_ladder(active_key, stage_pids, *, show_roadmap_link=True):
    """渲染四阶循序渐进导航卡片条（不干扰单阶 data-pids 统计）。"""
    cards = []
    for key, tag, title, href, link_id, who, desc in STAGE_SPECS:
        cls = "stage on" if key == active_key else "stage"
        pids = " ".join(stage_pids[key])
        cards.append(
            '<a class="%s" href="%s" id="%s" data-stage-pids="%s">'
            '<div class="stage-top"><span class="stage-tag">%s</span><span class="stage-prog"></span></div>'
            '<b>%s</b><span class="stage-who">%s</span><span class="stage-desc">%s</span></a>'
            % (cls, href, link_id, pids, tag, title, who, desc)
        )
    right = ('<a href="roadmap.html">四阶总路线图 &amp; 30 秒起点自测 →</a>'
             if show_roadmap_link else '<a href="olympiad/week-05.html">直达第 3 阶逻辑运算专题 →</a>')
    return (
        '<div class="ladder-bar"><span>循序渐进四阶路线（建议按 1 → 2 → 3 → 4 阶推进，初中零基础可直接从第 2 阶起步）</span>'
        '%s</div><nav class="ladder" aria-label="数学原理四阶路线">%s</nav>' % (right, "".join(cards))
    )


DIAG_JS = """
document.addEventListener('DOMContentLoaded', function(){
  var btn=document.getElementById('diagRun');
  if(!btn){ return; }
  function val(name){
    var el=document.querySelector('input[name="'+name+'"]:checked');
    return el ? el.value : '';
  }
  btn.addEventListener('click', function(){
    var q1=val('dq1'), q2=val('dq2'), q3=val('dq3'), q4=val('dq4');
    var box=document.getElementById('diagResult');
    if(!q1 || !q2 || !q3 || !q4){
      box.className='diag-res show';
      box.innerHTML='<strong>请先完成全部 4 道小题，再查看推荐起点。</strong>';
      return;
    }
    var title, reason, href, cta, extraHref='', extraText='';
    if(q1!=='ok'){
      title='推荐起点：第 1 阶 · 小学math-principles';
      reason='先从数的组成、四则运算与整除取余打牢基础，不用担心编程语法。';
      href='index.html'; cta='进入第 1 阶 →';
    } else if(q2!=='ok'){
      title='推荐起点：第 2 阶 · 通用编程数学拓展';
      reason='算式与余数已经过关，建议从第 2 阶系统补齐 if 分支、集合、for 循环与列表，同步衔接「编程闯关」。';
      href='general.html'; cta='进入第 2 阶 →';
    } else if(q3!=='ok'){
      title='推荐起点：第 3 阶 · 小学奥数思维与逻辑闯关';
      reason='已具备基础编程读码能力，适合进入第 3 阶训练配对、布尔逻辑、反例检验、排除法与计数策略。';
      href='olympiad.html'; cta='进入第 3 阶 →';
      extraHref='olympiad/week-05.html'; extraText='或直达第 5 周逻辑运算 →';
    } else if(q4!=='ok'){
      title='推荐起点：第 3 阶后半段 → 第 4 阶 · 跨赛项拓展archive';
      reason='算式、循环与逻辑基础都很扎实！可直接按备赛方向进入第 4 阶（数论/算法/几何/概率），遇到薄弱点再回看第 3 阶。';
      href='archive.html'; cta='进入第 4 阶 →';
      extraHref='olympiad.html'; extraText='顺路挑战第 3 阶思维题 →';
    } else {
      title='推荐起点：第 4 阶 · 跨赛项拓展归档（含 B1–B10 进阶）';
      reason='4 题全对！可以直接按所报赛项刷第 4 阶主线 16 周，并挑战进阶篇 B1–B10（牛顿迭代、Dijkstra、线性回归、kNN、梯度下降）。';
      href='archive.html'; cta='进入第 4 阶 →';
    }
    box.className='diag-res show';
    box.innerHTML='';
    var p1=document.createElement('p'); p1.style.margin='0 0 6px';
    var st=document.createElement('strong'); st.textContent=title; p1.appendChild(st);
    var p2=document.createElement('p'); p2.style.margin='0 0 8px'; p2.textContent=reason;
    var p3=document.createElement('p'); p3.style.margin='0';
    var a1=document.createElement('a'); a1.setAttribute('href', href); a1.style.fontWeight='700'; a1.textContent=cta;
    p3.appendChild(a1);
    if(extraHref){
      p3.appendChild(document.createTextNode('　'));
      var a2=document.createElement('a'); a2.setAttribute('href', extraHref); a2.textContent=extraText;
      p3.appendChild(a2);
    }
    box.appendChild(p1); box.appendChild(p2); box.appendChild(p3);
  });
});
"""


def build_roadmap(data):
    """生成四阶总路线图页：四阶进度、30 秒自测、五大螺旋专题表、四大赛项对接。"""
    _, mweeks, msupps, _ = data["main"]
    stage_pids = stage_pids_map(data)
    by_id = {key: fname for key, fname, _, _ in items(mweeks, msupps)}

    def wlink(path, label):
        return '<a href="%s">%s</a>' % (path, html.escape(label))

    def arch(key, label):
        return wlink("%s/%s" % (OUT_WEEKS.name, by_id[key]), label)

    spiral_rows = [
        ("整除、余数与数论",
         wlink("elementary-math/week-07.html", "W7 平均分") + " · " + wlink("elementary-math/week-08.html", "W8 装袋余数"),
         wlink("coding-math/week-03.html", "W3 分页余数") + " · " + wlink("coding-math/week-04.html", "W4 单位换算") + " · " + wlink("coding-math/week-08.html", "W8 周期轮换"),
         wlink("olympiad/week-03.html", "W3 折返周期") + " · " + wlink("olympiad/week-14.html", "W14 奇偶不变量") + " · " + wlink("olympiad/week-16.html", "W16 取石策略"),
         arch("w1", "W1 质数筛法") + " · " + arch("w2", "W2 欧几里得 GCD") + " · " + arch("w3", "W3 同余快速幂") + " · " + arch("w4", "W4 因数分解")),
        ("累加、递推与动态规划",
         wlink("elementary-math/week-05.html", "W5 加减倒推") + " · " + wlink("elementary-math/week-09.html", "W9 凑整巧算"),
         wlink("coding-math/week-09.html", "W9 逐项累加") + " · " + wlink("coding-math/week-11.html", "W11 递推更新"),
         wlink("olympiad/week-01.html", "W1 首尾配对") + " · " + wlink("olympiad/week-04.html", "W4 倒推还原") + " · " + wlink("olympiad/week-15.html", "W15 格点最短路"),
         arch("w7", "W7 递归递推") + " · " + arch("w8", "W8 动态规划") + " · " + arch("w13", "W13 杨辉三角")),
        ("条件、集合与逻辑推理",
         wlink("elementary-math/week-02.html", "W2 数的分合") + " · " + wlink("elementary-math/week-04.html", "W4 配对求差"),
         wlink("coding-math/week-05.html", "W5 临界比较") + " · " + wlink("coding-math/week-06.html", "W6 集合去重") + " · " + wlink("coding-math/week-07.html", "W7 区间组合"),
         wlink("olympiad/week-05.html", "W5 与或非") + " · " + wlink("olympiad/week-06.html", "W6 异或") + " · " + wlink("olympiad/week-07.html", "W7 蕴含反例") + " · " + wlink("olympiad/week-08.html", "W8 真假线索"),
         arch("A6", "A6 集合与德摩根律") + " · " + wlink("../../../contests/knowledge-engineering/content/index.html", "对接知识工程规则推理")),
        ("图形、坐标与空间几何",
         wlink("elementary-math/week-11.html", "W11 统一单位") + " · " + wlink("elementary-math/week-13.html", "W13 周长") + " · " + wlink("elementary-math/week-14.html", "W14 面积"),
         wlink("coding-math/week-02.html", "W2 比例缩放") + " · " + wlink("coding-math/week-12.html", "W12 坐标位移") + " · " + wlink("coding-math/week-14.html", "W14 图与可达性"),
         wlink("olympiad/week-02.html", "W2 方阵剥层") + " · " + wlink("olympiad/week-15.html", "W15 格点路径"),
         arch("w9", "W9 距离夹角") + " · " + arch("w10", "W10 洪水填充") + " · " + arch("w11", "W11 面积对称") + " · " + arch("w12", "W12 滑窗匹配")),
        ("统计、计数、概率与编码",
         wlink("elementary-math/week-15.html", "W15 分数整体") + " · " + wlink("elementary-math/week-16.html", "W16 平均数"),
         wlink("coding-math/week-10.html", "W10 加权汇总") + " · " + wlink("coding-math/week-13.html", "W13 二进制位权") + " · " + wlink("coding-math/week-15.html", "W15 折半查找") + " · " + wlink("coding-math/week-16.html", "W16 枚举概率"),
         wlink("olympiad/week-09.html", "W9 鸡兔假设") + " · " + wlink("olympiad/week-11.html", "W11 容斥") + " · " + wlink("olympiad/week-12.html", "W12 握手配对") + " · " + wlink("olympiad/week-13.html", "W13 抽屉原理"),
         arch("w14", "W14 概率期望") + " · " + arch("w15", "W15 蒙特卡洛") + " · " + arch("w16", "W16 编码校验") + " · " + arch("B9", "B9 kNN 分类")),
    ]
    spiral_html = "".join(
        "<tr><th>%s</th><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % row
        for row in spiral_rows
    )

    diag_html = (
        '<section class="card" id="diagBox"><h2>30 秒找到你的起点</h2>'
        '<p class="daytip" style="margin-top:0">做 4 道不计分的小题，自动判断当前最合适的起步阶梯。</p>'
        '<div class="diag-q"><p>1. 14 个球每袋装 4 个，Python 中 <code>14 // 4</code> 和 <code>14 % 4</code> 分别是多少？</p>'
        '<label><input type="radio" name="dq1" value="ok"> 3 和 2（装满 3 袋，剩 2 个）</label>'
        '<label><input type="radio" name="dq1" value="no"> 3.5 和 2</label>'
        '<label><input type="radio" name="dq1" value="no2"> 还不太确定</label></div>'
        '<div class="diag-q"><p>2. 运行 <code>s = 0</code> 后执行 <code>for i in range(1, 5):</code>，当 <code>i % 2 == 0</code> 时 <code>s += i</code>，最后 <code>s</code> 是多少？</p>'
        '<label><input type="radio" name="dq2" value="ok"> 6（只累加了 2 和 4）</label>'
        '<label><input type="radio" name="dq2" value="no"> 10（1 + 2 + 3 + 4）</label>'
        '<label><input type="radio" name="dq2" value="no2"> 还没学过 for 循环或 if 判断</label></div>'
        '<div class="diag-q"><p>3. 规则写着“如果过关，就一定得徽章”。下面哪一条记录能推翻这条规则？</p>'
        '<label><input type="radio" name="dq3" value="ok"> 过关了，但没得徽章</label>'
        '<label><input type="radio" name="dq3" value="no"> 没过关，但得了徽章</label>'
        '<label><input type="radio" name="dq3" value="no2"> 不太确定</label></div>'
        '<div class="diag-q"><p>4. 用试除法判断 97 是否为质数，试除到哪个数就可以停下来？</p>'
        '<label><input type="radio" name="dq4" value="ok"> 试到 9（不超过 √97）</label>'
        '<label><input type="radio" name="dq4" value="no"> 必须试到 48 或 96</label>'
        '<label><input type="radio" name="dq4" value="no2"> 还没接触过质数判定与算法复杂度</label></div>'
        '<button type="button" class="lab-btn" id="diagRun">查看推荐起点</button>'
        '<div class="diag-res" id="diagResult" aria-live="polite"></div></section>'
    )

    tracks_html = (
        '<section class="card" id="contestMap"><h2>按备赛赛项反向选学</h2>'
        '<div class="track-grid">'
        '<div class="track-box"><h4>01 编程闯关（语法与逻辑打底）</h4><ul>'
        '<li>先刷第 2 阶：' + wlink("coding-math/week-05.html", "W5 临界值") + '、' + wlink("coding-math/week-07.html", "W7 区间组合") + '、' + wlink("coding-math/week-09.html", "W9 累加") + '、' + wlink("coding-math/week-15.html", "W15 折半查找") + '</li>'
        '<li>再补第 4 阶：' + arch("w5", "W5 二分法") + '、' + arch("w6", "W6 排序分治") + '、' + arch("w7", "W7 递归递推") + '、' + arch("w8", "W8 动态规划") + '</li>'
        '<li><a href="../../../foundation/coding-challenge/content/index.html">前往编程闯关地图 →</a></li></ul></div>'
        '<div class="track-box"><h4>02 大数分解（数论与提速原理）</h4><ul>'
        '<li>先打底第 2 阶：' + wlink("coding-math/week-03.html", "W3 整除余数") + '、' + arch("A8", "A8 计步与复杂度") + '</li>'
        '<li>核心必学第 4 阶：' + arch("w1", "W1 质数与筛法") + '、' + arch("w2", "W2 最大公约数") + '、' + arch("w3", "W3 取模快速幂") + '、' + arch("w4", "W4 因数分解") + '</li>'
        '<li><a href="../../../contests/factorization/content/index.html">前往大数分解主页 →</a></li></ul></div>'
        '<div class="track-box"><h4>03 图像识别（坐标、点阵与几何）</h4><ul>'
        '<li>先打底第 2–3 阶：' + wlink("coding-math/week-12.html", "W12 坐标位移") + '、' + wlink("olympiad/week-02.html", "W2 方阵剥层") + '</li>'
        '<li>核心必学第 4 阶：' + arch("w9", "W9 坐标距离") + '、' + arch("w10", "W10 洪水填充") + '、' + arch("w11", "W11 面积对称") + '、' + arch("w12", "W12 滑窗匹配") + '</li>'
        '<li><a href="../../../contests/image-recognition/content/index.html">前往图像识别主页 →</a></li></ul></div>'
        '<div class="track-box"><h4>05 知识工程（逻辑、规则与搜索）</h4><ul>'
        '<li>核心必学第 3 阶：' + wlink("olympiad/week-05.html", "W5 与或非") + '、' + wlink("olympiad/week-06.html", "W6 异或") + '、' + wlink("olympiad/week-07.html", "W7 蕴含反例") + '、' + wlink("olympiad/week-08.html", "W8 真假线索") + '</li>'
        '<li>图与搜索拓展：' + wlink("coding-math/week-14.html", "W14 图与可达性") + '、' + arch("B5", "B5 最短路") + '、' + arch("B9", "B9 kNN 分类") + '</li>'
        '<li><a href="../../../contests/knowledge-engineering/content/index.html">前往知识工程课程 →</a></li></ul></div>'
        '</div></section>'
    )

    body = (
        '<header class="hero"><div class="in"><h1>数学原理 · 四阶循序渐进总路线图</h1>'
        '<p>从生活摆画与算式起步，沿着「编程数学 -> 逻辑思维 -> 竞赛算法」四阶螺旋上升；每阶均可独立使用，进度自动汇总。</p>'
        '<div class="meta"><span>4 条阶梯路线 · 64 周主线 + 20 补充topics</span>'
        '<span>共 368 道离线练习 · 6 处互动实验台 + 起点自测</span></div></div></header>'
        '<div class="layout one"><main class="main">'
        '<header class="topbar"><div class="crumbs"><a href="../../../index.html">总入口</a><span>/</span><span>数学原理四阶路线图</span></div>'
        '<span class="prog" data-progress></span></header>'
        '<div class="bar"><i id="allStagesBar"></i></div><p class="daytip" id="allStagesText" style="margin-top:2px"></p>'
        + render_ladder("", stage_pids, show_roadmap_link=False)
        + diag_html
        + '<section class="card" id="spiralMap"><h2>五大数学思想 · 四阶螺旋上升纵览</h2>'
        '<p class="daytip" style="margin-top:0">同一个数学思想在不同阶梯会反复出现、逐级加深。点击任意周次可直接进入学习。</p>'
        '<div class="tw"><table><thead><tr><th>核心思想</th><th>第 1 阶 · 启蒙</th><th>第 2 阶 · 编程起步</th>'
        '<th>第 3 阶 · 逻辑与思维</th><th>第 4 阶 · 竞赛进阶</th></tr></thead>'
        '<tbody>' + spiral_html + '</tbody></table></div></section>'
        + tracks_html
        + '</main></div>'
    )
    return page("数学原理 · 四阶循序渐进总路线图", body, "", [INDEX_JS, OVERVIEW_JS, DIAG_JS])


def build_item_page(content, prev, nxt, *, course=None):
    """单周（或单个补充选题）的独立网页。prev、nxt 是 items() 里的相邻条目，首尾为 None。"""
    overview = "../" + course.hub.name if course else "../archive.html"
    if nxt:
        next_link = '<a class="next" href="%s">%s →</a>' % (nxt[1], html.escape(nxt[3]))
    elif course and course.prefix in NEXT_STAGE_MAP:
        nhref, nlabel = NEXT_STAGE_MAP[course.prefix]
        next_link = '<a class="next" href="%s">%s →</a>' % (nhref, html.escape(nlabel))
    else:
        next_link = '<a class="next" href="%s">回到全部周次 →</a>' % overview
    pager = ['<a class="prev" href="%s">← %s</a>' % (prev[1], html.escape(prev[3])) if prev else "<span></span>",
             '<a class="hub" href="%s">全部周次</a>' % overview,
             next_link]
    links = '<a href="../roadmap.html">四阶路线图</a>'
    if not course:
        links += '<a href="../%s#%s">归档原理全文</a><a href="../%s#%s">归档练习与参考解</a>' % (
            OUT_MAIN.name, content["id"], OUT_DRILL.name, content["id"])
    body = (
        '<div class="layout one"><main class="main">'
        '<header class="topbar"><div class="crumbs"><a href="../../../../index.html">总入口</a><span>/</span>'
        '<a href="%s">本阶总览</a></div>'
        '<div class="links">%s</div>'
        '<span class="prog" data-progress></span></header>'
        '<section class="panel on" id="%s" data-item="%s" data-pids="%s">'
        '<div class="wk-head"><p class="kicker">%s</p><h2>%s</h2></div>%s%s</section>'
        '<nav class="pager">%s</nav></main></div>'
        % (overview, links, content["id"], content["id"],
           " ".join(content["pids"]), content["kicker"],
           content["title"], _tabs_html(content["tabs"]), _panes_html(content["panes"]), "".join(pager))
    )
    course_title = course.title if course else "数学原理一周一讲"
    scripts = [INDEX_JS]
    if course == OLYMPIAD and content["id"] in {"o%d" % n for n in LOGIC_LABS}:
        scripts.append(LOGIC_JS)
    elif course == GENERAL and content["id"] == "c13":
        scripts.append(BINARY_JS)
    elif course == OLYMPIAD and content["id"] == "o3":
        scripts.append(CYCLE_JS)
    elif course == OLYMPIAD and content["id"] == "o15":
        scripts.append(GRID_JS)
    figure_css = FIGURE_CSS if content["id"] in {"c13", "o3", "o15"} else ""
    if content["id"] in {"c13", "c14", "c15", "o1", "o2", "o3", "o4", "o5", "o13", "o15", "o16"}:
        figure_css += COMIC_CSS
    if content["id"] in {"c13", "c14", "c15", "o1", "o2", "o4", "o5", "o13", "o15", "o16"}:
        figure_css += MATH_COMIC_CSS
    if content["id"] in {"c14", "o16"}:
        figure_css += ACTION_COMIC_CSS
    if content["id"] in {"c15", "o1", "o2", "o4", "o5", "o13"}:
        figure_css += FOUR_ROW_COMIC_CSS
    if content["id"] == "o2":
        figure_css += LAYER_COMIC_CSS
    if content["id"] == "o13":
        figure_css += PIGEON_COMIC_CSS
    return page(content["html_title"] + " · " + course_title, body, figure_css, scripts)


def build_index(mguide, mweeks, msupps, stage_pids):
    """总览页：使用说明 + 每周的入口（每周是独立网页）。"""
    guide_parts, current = [], None
    for el in mguide:
        if el[0] == "h" and el[1] == 2:
            current = []
            guide_parts.append((el[2], current))
        elif current is not None and el[0] in ("h", "b"):
            current.append(render_block(el if el[0] == "h" else el[1]))
    guide_cards = "".join('<section class="card"><h3>%s</h3>%s</section>' % (inline(t), "".join(b)) for t, b in guide_parts)

    lst = items(mweeks, msupps)
    by_id = {key: (fname, label) for key, fname, label, _ in lst}

    def pids_of(key):
        if key[0] == "w":
            return ["%s-%d" % (key, k) for k in range(1, 7)]
        return ["%s-wed-0" % key, "%s-wed-1" % key, "%s-thu-0" % key, "%s-thu-1" % key]

    def card(key, label):
        fname = by_id[key][0]
        return ('<a class="chip" href="%s/%s" data-item-link="%s" data-pids="%s"><b>%s</b><small></small></a>'
                % (OUT_WEEKS.name, fname, key, " ".join(pids_of(key)), html.escape(label)))

    cards = []
    for (lo, hi), name, contest in MODULES:
        cards.append('<div class="sub">%s（第 %d 至 %d 周，对接%s）</div>' % (name, lo, hi, contest))
        cards.append('<div class="cards">')
        for n in range(lo, hi + 1):
            cards.append(card("w%d" % n, "第 %d 周 %s" % (n, mweeks[n]["title"])))
        cards.append('</div>')
    for letter, group in (("A", "入门篇"), ("B", "进阶篇")):
        cards.append('<div class="sub">补充选题 · %s</div>' % group)
        cards.append('<div class="cards">')
        for sid in sorted(msupps, key=lambda s: int(s[1:])):
            if sid[0] == letter:
                cards.append(card(sid, "%s %s" % (sid, msupps[sid]["title"])))
        cards.append('</div>')
    overview = (
        '<section class="card" id="overview"><h2 style="margin-top:4px">总览与使用说明</h2>'
        '<div class="note">第 4 阶面向已具备 Python 函数、循环与列表基础的备赛学生。每周二学原理，周三、周四各做 3 题泛化训练，周末完成挑战。'
        '若基础不稳，可先点击上方阶梯回到第 2 阶或第 3 阶热身。</div>%s'
        '<h2>选择一周开始</h2>%s</section>' % (guide_cards, "".join(cards))
    )
    body = (
        '<header class="hero"><div class="in"><h1>第 4 阶 · 跨赛项数学拓展archive</h1>'
        '<p>每周二学一个数学原理，周三、周四各做一组不同的题目把它泛化开。16 周主线每周 6 题，20 个补充选题每个 4 题，每周一个独立网页。</p>'
        '<div class="meta"><span>离线单文件网页，双击即用</span>'
        '<span>代码在仓库根目录用 Python 3.9 + IDLE 运行</span></div></div></header>'
        '<div class="layout one"><main class="main">'
        '<header class="topbar"><div class="crumbs"><a href="../../../index.html">总入口</a><span>/</span><a href="roadmap.html">四阶路线图</a></div>'
        '<div class="links"><a href="%s">归档原理全文</a><a href="%s">归档练习全文</a></div>'
        '<span class="prog" data-progress></span></header>'
        '<div class="bar"><i id="allBar"></i></div><p class="daytip" id="allText" style="margin-top:2px"></p>'
        '%s%s</main></div>'
        % (OUT_MAIN.name, OUT_DRILL.name, render_ladder("w", stage_pids), overview)
    )
    return page("第 4 阶 · 跨赛项数学拓展归档 · 一周一讲", body, "", [INDEX_JS, OVERVIEW_JS])


def coding_pages(data, course, stage_pids):
    """生成独立周课。解析、标签切换、进度与归档页使用同一套逻辑。"""
    _, lessons, _, _ = data["main"]
    dguide, drills, _, title = data["drill"]
    courses = []
    for n, lesson in sorted(lessons.items()):
        name = "第 %d 周 %s" % (n, lesson["title"])
        courses.append((course.prefix + str(n), "week-%02d.html" % n, name, name))
    outs = {}
    groups = []
    for i, (key, filename, name, _) in enumerate(courses):
        n = i + 1
        content = week_content(n, lessons[n], drills[n], course=course)
        prev = courses[i - 1] if i else None
        nxt = courses[i + 1] if i + 1 < len(courses) else None
        outs[course.weeks / filename] = build_item_page(content, prev, nxt, course=course)
        if i % 4 == 0:
            groups.append('<h2 class="sub">%s</h2><div class="cards">' % course.modules[i // 4])
        groups.append('<a class="chip" href="%s/%s" data-item-link="%s" data-pids="%s"><b>%s</b><small></small></a>'
                      % (course.weeks.name, filename, key, " ".join(content["pids"]), html.escape(name)))
        if i % 4 == 3:
            groups.append("</div>")
    stage_label = next(tag for k, tag, *_ in STAGE_SPECS if k == course.prefix)
    extra_tip = ""
    if course == ELEMENTARY:
        extra_tip = ' 初中或高年级同学若已掌握四则与余数，建议直接进入上方「第 2 阶 · 编程数学起步」。'
    elif course == GENERAL:
        extra_tip = ' 推荐作为小学高年级与初中零基础学生的首选起点；学完后顺畅进入第 3 阶逻辑与思维拔高。'
    elif course == OLYMPIAD:
        extra_tip = ' 想专攻布尔逻辑与真假推理（对接知识工程），可直接从第 5 周开始。'
    body = (
        '<header class="hero"><div class="in"><h1>%s · %s</h1>'
        '<p>%s</p></div></header>'
        '<div class="layout one"><main class="main"><header class="topbar"><div class="crumbs">'
        '<a href="../../../index.html">总入口</a><span>/</span><a href="roadmap.html">四阶路线图</a></div>'
        '<span class="prog" data-progress></span></header>'
        '<div class="bar"><i id="allBar"></i></div><p class="daytip" id="allText"></p>'
        '%s'
        '<section class="card" id="overview"><div class="note">'
        '周二跟着例子手算和编程，周三做变式，周四换情境，两天各 2 题。周末挑战选做。%s'
        '</div>%s</section></main></div>'
        % (stage_label, course.title, course.intro, render_ladder(course.prefix, stage_pids), extra_tip, "".join(groups))
    )
    outs[course.hub] = page(course.title + " · 一周一讲", body, "", [INDEX_JS, OVERVIEW_JS])
    outs[course.answers] = build_doc("drill", title, dguide, drills, {}, "", "", True, course=course)
    return outs


# ---------------------------------------------------------------------------
# 自检与实跑
# ---------------------------------------------------------------------------

ES2017_PATTERNS = (r"\?\.", r"\?\?", r"\.flat\(", r"Object\.fromEntries", r"catch\s*\{", r"\.replaceAll\(",
                   r"\.at\(", r"#[A-Za-z_]\w*\s*(?:=|\(|;)", r"\?\?=")
OFFLINE_PATTERNS = ("http://", "https://", "<script src=", "<link ")


class Report:
    def __init__(self):
        self.passed, self.failed = 0, 0

    def check(self, ok, name, detail=""):
        if ok:
            self.passed += 1
            print("[OK]   %s" % name)
        else:
            self.failed += 1
            print("[FAIL] %s%s" % (name, ("：" + detail) if detail else ""))

    def done(self, label):
        print("%s：%d 项通过，%d 项失败" % (label, self.passed, self.failed))
        return self.failed == 0


def read_course(main_path, drill_path):
    main_blocks = parse_blocks(main_path.read_text(encoding="utf-8"))
    drill_blocks = parse_blocks(drill_path.read_text(encoding="utf-8"))
    mguide, mweeks, msupps, mtitle, _ = split_main(main_blocks)
    dguide, dweeks, dsupps, dtitle = split_drill(drill_blocks)
    return {
        "main": (mguide, mweeks, msupps, mtitle), "drill": (dguide, dweeks, dsupps, dtitle),
        "main_code": [b for b in main_blocks if b[0] == "code" and b[1] == "python"],
        "source_blocks": main_blocks + drill_blocks,
    }


def build_all(data):
    """生成全部网页，返回 {路径: 网页文本}。"""
    mguide, mweeks, msupps, mtitle = data["main"]
    dguide, dweeks, dsupps, dtitle = data["drill"]
    stage_pids = stage_pids_map(data)
    outs = {
        OUT_MAIN: build_doc("main", mtitle, mguide, mweeks, msupps, OUT_DRILL.name, "练习全文", False),
        OUT_DRILL: build_doc("drill", dtitle, dguide, dweeks, dsupps, OUT_MAIN.name, "原理全文", True),
        OUT_ARCHIVE: build_index(mguide, mweeks, msupps, stage_pids),
        OUT_ROADMAP: build_roadmap(data),
    }
    lst = items(mweeks, msupps)
    for i, (key, fname, _, _) in enumerate(lst):
        if key[0] == "w":
            content = week_content(int(key[1:]), mweeks[int(key[1:])], dweeks[int(key[1:])])
        else:
            content = supp_content(key, msupps[key], dsupps[key])
        outs[OUT_WEEKS / fname] = build_item_page(content, lst[i - 1] if i else None, lst[i + 1] if i + 1 < len(lst) else None)
    for course in WEEKLY_COURSES:
        outs.update(coding_pages(data[course.prefix], course, stage_pids))
    return outs


def generate(data):
    outs = build_all(data)
    OUT_WEEKS.mkdir(parents=True, exist_ok=True)
    for course in WEEKLY_COURSES:
        course.weeks.mkdir(parents=True, exist_ok=True)
    for path, text in outs.items():
        with path.open("w", encoding="utf-8", newline="\n") as file:
            file.write(text)
    total = sum(p.stat().st_size for p in outs)
    print("生成 %d 个网页，共 %.0f KB" % (len(outs), total / 1024))
    for path in (OUT_ROADMAP, OUT_INDEX, GENERAL.hub, OLYMPIAD.hub, OLYMPIAD.answers, OUT_ARCHIVE):
        print("  %s（%.1f KB）" % (path.relative_to(REPO_ROOT).as_posix(), path.stat().st_size / 1024))
    sizes = [p.stat().st_size for p in outs if p.parent == OUT_WEEKS]
    print("  %s/ 下 %d 个独立网页（%.0f 至 %.0f KB）" % (OUT_WEEKS.name, len(sizes), min(sizes) / 1024, max(sizes) / 1024))


def selftest(data):
    rep = Report()
    mguide, mweeks, msupps, mtitle = data["main"]
    dguide, dweeks, dsupps, dtitle = data["drill"]
    for course in WEEKLY_COURSES:
        coding = data[course.prefix]
        lessons, drills = coding["main"][1], coding["drill"][1]
        shape_ok = (list(lessons) == list(drills) == list(range(1, 17))
                    and all(lessons[n]["title"] == drills[n]["title"] and set(lessons[n]["parts"]) == set(MAIN_LABELS[:-1]) | {"程序应用"}
                            and [p["num"] for p in drills[n]["days"]["周三"]] == [1, 2]
                            and [p["num"] for p in drills[n]["days"]["周四"]] == [3, 4]
                            for n in lessons))
        rep.check(shape_ok, course.title + " 16 周，每周有原理、示例、选做挑战，周三和周四各 2 题")
        if not shape_ok:
            return rep.done("--selftest")
    rep.check(sorted(mweeks) == list(range(1, 17)), "原理文档解析出 16 周")
    rep.check(sorted(dweeks) == list(range(1, 17)), "练习文档解析出 16 周")
    rep.check(all(mweeks[n]["title"] == dweeks[n]["title"] for n in mweeks), "两份文档的周标题一致")
    for label in MAIN_LABELS:
        rep.check(all(label in mweeks[n]["parts"] for n in mweeks), "16 周都有「%s」" % label)
    problems = [p for n in dweeks for day in ("周三", "周四") for p in dweeks[n]["days"][day]]
    rep.check(len(problems) == 96, "泛化题共 96 道", "实际 %d" % len(problems))
    rep.check(all(len(dweeks[n]["days"][d]) == 3 for n in dweeks for d in ("周三", "周四")), "每周周三、周四各 3 题")
    rep.check(all(p["kind"] in KINDS for p in problems), "泛化类型只用了四种")
    rep.check(all([p["num"] for p in dweeks[n]["days"]["周三"]] == [1, 2, 3]
                  and [p["num"] for p in dweeks[n]["days"]["周四"]] == [4, 5, 6] for n in dweeks),
              "题号连续（周三 1 至 3，周四 4 至 6）")
    rep.check(sorted(msupps, key=lambda s: int(s[1:])) == sorted(dsupps, key=lambda s: int(s[1:])) and len(msupps) == 20,
              "补充选题 20 个，两份文档一致")
    rep.check(all(len(dsupps[s]["周三"]) == 2 and len(dsupps[s]["周四"]) == 2 for s in dsupps), "补充选题每个周三、周四各 2 题")
    rep.check(all(("原理" in v["parts"] and "编程实现" in v["parts"] and "练习" in v["parts"])
                  for v in msupps.values()), "补充选题都有原理、代码、练习")
    rep.check(sum(1 for n in dweeks if dweeks[n]["toolbox"] is not None) == 15, "15 周有工具箱（第 8 周没有）")
    all_blocks = list(data["source_blocks"])
    for course in WEEKLY_COURSES:
        all_blocks.extend(data[course.prefix]["source_blocks"])
    bad_tables = [b for b in all_blocks
                  if b[0] == "table" and any(len(r) != len(b[1]) for r in b[2])]
    rep.check(not bad_tables, "表格每行的列数与表头一致")
    try:
        for b in all_blocks:
            if b[0] == "code" and b[1] == "python":
                compile(b[2], "<course>", "exec")
        rep.check(True, "全部 Python 代码块可编译")
    except SyntaxError as e:
        rep.check(False, "全部 Python 代码块可编译", str(e))

    outputs = build_all(data)
    week_pages = [p for p in outputs if p.parent == OUT_WEEKS]
    rep.check(len(week_pages) == 36, "生成 16 个周页面和 20 个补充选题页面，文件名互不重复")
    ids_by_path = {path: re.findall(r'\sid="([^"]+)"', text) for path, text in outputs.items()}

    def code_outputs(path):
        """这个网页里应当出现多少处 # => 预期输出注释。"""
        if path == OUT_MAIN:
            blocks = parse_blocks(MAIN_MD.read_text(encoding="utf-8"))
        elif path == OUT_DRILL:
            blocks = parse_blocks(DRILL_MD.read_text(encoding="utf-8"))
        else:
            for course in WEEKLY_COURSES:
                if path == course.answers:
                    drills = data[course.prefix]["drill"][1]
                    blocks = [b for w in drills.values() for day in ("周三", "周四")
                              for p in w["days"][day] for b in p["blocks"]]
                    break
                if path.parent == course.weeks:
                    n = int(path.stem.split("-")[1])
                    blocks = data[course.prefix]["main"][1][n]["parts"]["编程实现"]
                    break
            else:
                return 0
        return sum(b[2].count("# => ") for b in blocks if b[0] == "code")

    fails = {}
    for path, text in outputs.items():
        f = fails.setdefault(path, [])
        if any(p in text for p in OFFLINE_PATTERNS):
            f.append("外部请求")
        scripts = re.findall(r"<script>([\s\S]*?)</script>", text)
        hits = [pat for s in scripts for pat in ES2017_PATTERNS if re.search(pat, s)]
        if not scripts or hits:
            f.append("JS 不兼容 ES2017：" + "，".join(hits))
        if not (PROGRESS_KEY in text and SETTINGS_KEY in text):
            f.append("localStorage 键名")
        missing = []
        for href in re.findall(r'href="([^"]+)"', text):
            file, _, anchor = html.unescape(href).partition("#")
            target = (path.parent / file).resolve() if file else path
            if target in outputs:
                if anchor and anchor not in ids_by_path[target]:
                    missing.append(href)
            elif not target.is_file():
                missing.append(href)
        if missing:
            f.append("链接不可达：" + "，".join(sorted(set(missing))))
        if any(not re.match(r"^[A-Za-z0-9\-]+$", pid) for pid in re.findall(r"data-pid=\"([^\"]+)\"", text)):
            f.append("题目编号格式")
        ids = ids_by_path[path]
        if len(ids) != len(set(ids)):
            f.append("id 重复")
        if not all(re.match(r"^[A-Za-z][A-Za-z0-9\-]*$", i) for i in ids):
            f.append("id 含非法字符")
        want = code_outputs(path)
        if text.count("# =&gt; ") != want:
            f.append("# => 注释数 %d，应为 %d" % (text.count("# =&gt; "), want))
        extra = int(path in (OUT_MAIN, OUT_DRILL) or any(path == course.answers for course in WEEKLY_COURSES))
        if not (text.count('<article class="prob"') == text.count('<div class="prob-head">')
                and len(re.findall(r"<article[ >]", text)) == text.count('<article class="prob"') + extra):
            f.append("题目卡片结构")
    page_groups = [("总路线图与归档 40 页", [OUT_ROADMAP, OUT_ARCHIVE, OUT_MAIN, OUT_DRILL] + week_pages)]
    for course in WEEKLY_COURSES:
        pages = [course.hub, course.answers] + [p for p in outputs if p.parent == course.weeks]
        page_groups.append((course.title + " 18 页", pages))
    for title, paths in page_groups:
        bad = {path.name: fails[path] for path in paths if fails[path]}
        rep.check(not bad, "%s零外链、ES2017、键名、链接、id、注释数、卡片结构全部合规" % title,
                  json.dumps(bad, ensure_ascii=False)[:300])

    stage_next_ok = all(
        ('class="next" href="%s"' % NEXT_STAGE_MAP[c.prefix][0]) in outputs[c.weeks / "week-16.html"]
        for c in WEEKLY_COURSES
    )
    rep.check(stage_next_ok, "第 1–3 阶第 16 周末尾均顺畅衔接到下一阶主页")
    labs_ok = (
        'id="binaryLab"' in outputs[GENERAL.weeks / "week-13.html"]
        and 'id="cycleLab"' in outputs[OLYMPIAD.weeks / "week-03.html"]
        and 'id="gridLab"' in outputs[OLYMPIAD.weeks / "week-15.html"]
        and all('id="logicLab"' in outputs[OLYMPIAD.weeks / ("week-%02d.html" % n)] for n in LOGIC_LABS)
    )
    rep.check(labs_ok, "6 处周课互动实验台（二进制/折返周期/真值×3/格点标数）均已正确嵌入")

    hub = outputs[OUT_ARCHIVE]
    links = set(re.findall(r'data-item-link="([A-Za-z0-9]+)"', hub))
    rep.check(links == set("w%d" % n for n in range(1, 17)) | set(msupps), "总览页的卡片覆盖 16 周与 20 个补充选题",
              "缺少：" + "、".join(sorted((set("w%d" % n for n in range(1, 17)) | set(msupps)) - links)))
    hub_pids = set()
    for raw in re.findall(r'data-pids="([^"]+)"', hub):
        hub_pids.update(raw.split())
    rep.check(len(hub_pids) == 176, "总览页登记了全部 176 道题")
    ok_pids = True
    for path in week_pages:
        text = outputs[path]
        pids = set(re.findall(r"data-pid=\"([^\"]+)\"", text))
        ok_pids = (ok_pids and pids <= hub_pids and len(pids) in (4, 6)
                   and text.count('class="panel on"') == 1 and text.count('data-item=') == 1)
    rep.check(ok_pids, "每个独立页面只有一个条目，题目归入总览（周页 6 题、补充页 4 题）")
    rep.check(sum(outputs[p].count("<summary>核对预期输出</summary>") for p in week_pages) == len(problems)
              and all("<summary>查看参考code</summary>" not in outputs[p] for p in week_pages),
              "96 道主线练习均可核对预期输出，完整参考解留在练习全文")

    lst = items(mweeks, msupps)
    chain_ok = True
    for i, (key, fname, _, _) in enumerate(lst):
        text = outputs[OUT_WEEKS / fname]
        prev_href = re.search(r'<a class="prev" href="([^"]+)"', text)
        next_href = re.search(r'<a class="next" href="([^"]+)"', text)
        want_prev = lst[i - 1][1] if i else None
        want_next = lst[i + 1][1] if i + 1 < len(lst) else "../archive.html"
        chain_ok = chain_ok and (prev_href.group(1) if prev_href else None) == want_prev and next_href and next_href.group(1) == want_next
    rep.check(chain_ok, "每个页面的「上一页 / 下一页」首尾相接，最后一页回到总览")
    for course in WEEKLY_COURSES:
        coding_weeks = [course.weeks / ("week-%02d.html" % n) for n in range(1, 17)]
        registered = re.findall(r'data-pids="([^"]+)"', outputs[course.hub])
        expected_pids = [[problem_key(course.prefix + str(n), p) for p in range(1, 5)] for n in range(1, 17)]
        course_pids = [re.findall(r'data-pid="([^"]+)"', outputs[path]) for path in coding_weeks]
        teacher_pids = re.findall(r'data-pid="([^"]+)"', outputs[course.answers])
        rep.check([group.split() for group in registered] == course_pids == expected_pids
                  and teacher_pids == [pid for pids in expected_pids for pid in pids],
                  course.title + "的 64 道题在总览、周页和教师页一致，并使用独立的题目编号")
        rep.check(all(outputs[p].count("<summary>核对预期输出</summary>") == 4
                      and "<summary>查看参考code</summary>" not in outputs[p]
                      and course.answers.name not in outputs[p] for p in coding_weeks)
                  and outputs[course.answers].count("<summary>查看参考code</summary>") == 64,
                  course.title + "周页只显示题面、提示及预期输出，64 份参考代码在教师页")
    return rep.done("--selftest")


def _run(prefix, code, sample=""):
    runner = ("import contextlib, io, json, sys\npre, last, sample = json.load(sys.stdin)\n"
              "sys.stdin = io.StringIO(sample + '\\n' if sample else '')\nns = {}\n"
              "with contextlib.redirect_stdout(io.StringIO()):\n    exec(pre, ns)\nexec(last, ns)\n")
    p = subprocess.run([sys.executable, "-X", "utf8", "-c", runner], input=json.dumps([prefix, code, sample]),
                       capture_output=True, text=True, encoding="utf-8", timeout=300, cwd=str(REPO_ROOT))
    return p.returncode, p.stdout.strip().splitlines(), p.stderr


def check_output(code, prefix="", sample=""):
    expected = [m.group(1).rstrip() for m in re.finditer(r"# => (.*)$", code, re.M)]
    prints = sum(1 for line in code.splitlines() if line.lstrip().startswith("print("))
    rc, out, err = _run(prefix, code, sample)
    success = rc == 0 and out == expected and prints == len(expected) and bool(expected)
    return success, (err or "").strip().splitlines()[-1:] or (expected, out)


def verify(data):
    rep = Report()
    ok_main = 0
    for i, b in enumerate(data["main_code"], 1):
        rc, _, err = _run("", b[2])
        if rc == 0:
            ok_main += 1
        else:
            print("原理文档第 %d 段代码失败：%s" % (i, (err or "").strip().splitlines()[-1:]))
    rep.check(ok_main == len(data["main_code"]), "原理文档 %d 段代码实跑通过" % len(data["main_code"]),
              "通过 %d" % ok_main)
    _, dweeks, _, _ = data["drill"]
    ok = total = 0
    for n in sorted(dweeks):
        w = dweeks[n]
        prefix = w["toolbox"] or ""
        if prefix:
            rc, _, err = _run("", prefix)
            if rc != 0:
                print("第 %d 周工具箱失败：%s" % (n, (err or "").strip()[-200:]))
                prefix = ""
        for day in ("周三", "周四"):
            for p in w["days"][day]:
                for b in p["blocks"]:
                    if b[0] != "code" or b[1] != "python":
                        continue
                    total += 1
                    success, detail = check_output(b[2], prefix)
                    if success:
                        ok += 1
                    else:
                        print("第 %d 周 %s 题 %d 不一致：%s" % (
                            n, day, p["num"], detail))
                    prefix = prefix + "\n\n" + b[2]
    rep.check(ok == total and total == 96, "泛化练习 96 段参考代码实跑通过，输出与 # => 一致",
              "通过 %d / %d" % (ok, total))
    for course in WEEKLY_COURSES:
        coding = data[course.prefix]
        examples = coding["main_code"]
        ok = 0
        for i, b in enumerate(examples, 1):
            success, detail = check_output(b[2])
            if success:
                ok += 1
            else:
                print(course.title + "原理第 %d 段示例：%s" % (i, detail))
        rep.check(ok == len(examples) == 16, course.title + "线 16 段课内示例输出正确", "通过 %d" % ok)
        ok = total = 0
        for n, week in coding["drill"][1].items():
            for day in ("周三", "周四"):
                for problem in week["days"][day]:
                    blocks = problem["blocks"]
                    codes = [b[2] for b in blocks if b[:2] == ("code", "python")]
                    samples = [b[2] for b in blocks if b[:2] == ("code", "text")]
                    total += 1
                    if len(codes) != 1 or len(samples) > 1:
                        print(course.title + "第 %d 周题 %d 缺少唯一代码或给出了多组样例输入" % (n, problem["num"]))
                        continue
                    success, detail = check_output(codes[0], sample=samples[0] if samples else "")
                    if success:
                        ok += 1
                    else:
                        print(course.title + "第 %d 周题 %d：%s" % (n, problem["num"], detail))
        rep.check(ok == total == 64, course.title + "线 64 段参考代码均可独立运行，输出与样例一致",
                  "通过 %d / %d" % (ok, total))
    return rep.done("--verify")


def main():
    ap = argparse.ArgumentParser(description="生成数学原理课程的离线网页")
    ap.add_argument("--selftest", action="store_true", help="只做结构与合规检查，不写文件")
    ap.add_argument("--verify", action="store_true", help="实跑全部代码并核对预期输出，不写文件")
    args = ap.parse_args()
    data = read_course(MAIN_MD, DRILL_MD)
    data[OLYMPIAD.prefix] = read_course(SRC / "olympiad-lessons.md",
                                       SRC / "olympiad-exercises.md")
    data[GENERAL.prefix] = read_course(CODING_MAIN, CODING_DRILL)
    data[ELEMENTARY.prefix] = read_course(SRC / "elementary-math-lessons.md",
                                          SRC / "elementary-math-exercises.md")
    if args.selftest:
        sys.exit(0 if selftest(data) else 1)
    if args.verify:
        sys.exit(0 if verify(data) else 1)
    if not selftest(data):
        sys.exit(1)
    generate(data)


if __name__ == "__main__":
    main()
