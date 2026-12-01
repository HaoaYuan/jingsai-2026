#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""数学原理课程网页生成器（单内容源）。

小学数学主课：elementary-math-lessons.md 与教师工具/elementary-math-exercises.md。
  生成 index.html、elementary-math/ 周页和独立教师参考解。

小学奥数思维提高课：olympiad-lessons.md 与教师工具/olympiad-exercises.md。
  生成 olympiad.html、olympiad/ 周页和独立教师参考解。

通用编程数学拓展：
  coding-math-lessons.md、教师工具/coding-math-exercises.md
  生成 general.html、coding-math/week-01.html 至 week-16.html 和教师参考解。

跨赛项拓展归档：
  数学原理与编程实现.md   每周一个数学原理（周二学）
  数学原理泛化练习.md     周三、周四的泛化题（周三周四练）

  archive.html             归档总览：使用说明、每周入口、总进度
  每周一页/第NN周_*.html    每周一个独立网页：周二学原理 / 周三变式 / 周四迁移 / 挑战与整理，共 16 个
  每周一页/补充XX_*.html    每个补充选题一个独立网页，共 20 个
  数学原理与编程实现.html   原理文档全文（左侧目录、代码可复制）
  数学原理泛化练习.html     练习文档全文（题目卡片、参考代码可折叠）

进度存储：localStorage 键名 mp_progress_v1（已完成题目）、mp_settings_v1（显示偏好）。

用法：
  python 04_数学原理/教师工具/生成数学原理网页.py             生成全部 93 个网页
  python 04_数学原理/教师工具/生成数学原理网页.py --selftest  结构、离线、ES2017、链接检查
  python 04_数学原理/教师工具/生成数学原理网页.py --verify    实跑全部代码并核对 # => 预期输出

只依赖 Python 3.9+ 标准库。
"""

from dataclasses import dataclass

import argparse
import html
import json
import pathlib
import re
import subprocess
import sys

TRACK_ROOT = pathlib.Path(__file__).resolve().parent.parent  # 04_数学原理/
REPO_ROOT = TRACK_ROOT.parent
MAIN_MD = TRACK_ROOT / "数学原理与编程实现.md"
DRILL_MD = TRACK_ROOT / "数学原理泛化练习.md"
OUT_MAIN = TRACK_ROOT / "数学原理与编程实现.html"
OUT_DRILL = TRACK_ROOT / "数学原理泛化练习.html"
OUT_INDEX = TRACK_ROOT / "index.html"
OUT_ARCHIVE = TRACK_ROOT / "archive.html"
OUT_WEEKS = TRACK_ROOT / "每周一页"          # 每周一个独立网页（16 周 + 20 个补充选题）
CODING_MAIN = TRACK_ROOT / "coding-math-lessons.md"
CODING_DRILL = TRACK_ROOT / "教师工具" / "coding-math-exercises.md"
CODING_WEEKS = TRACK_ROOT / "coding-math"
CODING_ANSWERS = TRACK_ROOT / "教师工具" / "coding-math-answers.html"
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
ELEMENTARY = WeeklyCourse("小学数学原理", "e", OUT_INDEX, TRACK_ROOT / "elementary-math",
                          TRACK_ROOT / "教师工具" / "elementary-math-answers.html",
                          ("数的组成与加减", "从还原到分组", "巧算与度量", "图形、分数与平均数"),
                          "从一捆铅笔开始。每周摆一摆或画一画，说出数量关系，再把它写成一小段 Python 程序。")


OLYMPIAD = WeeklyCourse("小学奥数思维与逻辑闯关", "o", TRACK_ROOT / "olympiad.html", TRACK_ROOT / "olympiad",
                        TRACK_ROOT / "教师工具" / "olympiad-answers.html",
                        ("配对、剥层与还原", "逻辑运算与真假推理", "假设与计数", "保证、排除与策略"),
                        "适合会四则运算、能运行短 Python 程序的学生。先用纸笔找到规律，再用代码检验；想从逻辑运算开始，可以直接进入第 5 周。")
WEEKLY_COURSES = (ELEMENTARY, OLYMPIAD, GENERAL)


# 换题的周次使用新的练习编号，原题仍沿用已分发的进度。
REVISED_WEEKS = {2, 6, 10, 11, 12, 13, 14, 15, 16}


def problem_key(week_id, number):
    prefix = week_id
    if week_id.startswith("c") and int(week_id[1:]) in REVISED_WEEKS:
        prefix += "-general"
    return "%s-%d" % (prefix, number)


KINDS = ("变条件", "逆问题", "换情境", "上赛项")
MAIN_LABELS = ("原理", "动笔验证", "编程实现", "练习", "挑战任务", "对接赛项")
# (周次范围, 模块名, 对接赛项)
MODULES = [((1, 4), "模块一 数论基础", "大数分解"), ((5, 8), "模块二 算法中的数学", "编程闯关"),
           ((9, 12), "模块三 几何与图像", "图像识别"), ((13, 16), "模块四 组合、概率与信息", "综合拓展")]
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
        body, label = html.escape(code), "代码"
    return ('<div class="codebox"><div class="codebar"><span class="lang">%s</span>'
            '<button type="button" class="copy">复制代码</button></div>'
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
            return '<details class="ref"><summary>查看参考代码</summary>%s</details>' % block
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
@media (max-width:900px){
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
    switch = ('<label class="switch"><input type="checkbox" id="showCode">默认展开参考代码</label>'
              if with_switch else "")
    root = "../../index.html" if course else "../index.html"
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
            '代码在仓库根目录运行（例如读取 <code>03_图像识别/…/图形1.txt</code> 的题）。'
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


def week_content(n, mw, dw, *, course=None):
    """一周的全部内容：周二原理、周三变式、周四迁移、挑战与整理。"""
    _, contest = module_of(n)
    week_id = (course.prefix if course else "w") + str(n)
    tue_labels = ("原理", "动笔验证", "编程实现", "练习", "程序应用") if course else ("原理", "动笔验证", "编程实现")
    tue = render_blocks(mw["intro"]) + render_parts({k: mw["parts"][k] for k in tue_labels if k in mw["parts"]})

    if course == OLYMPIAD and n in LOGIC_LABS:
        tue = render_blocks(mw["intro"]) + render_parts({"原理": mw["parts"]["原理"]}) + logic_lab(n) + render_parts(
            {k: mw["parts"][k] for k in tue_labels if k != "原理"})
    def day_html(day):
        probs = dw["days"][day]
        tip = ('<p class="daytip">先用题目中的数字写出预期结果，再运行程序核对。每题独立完成。</p>'
               if course else
               '<p class="daytip">%s。本日 %d 题，按顺序做，后面的题可以调用前面题目写过的函数。</p>' % (
            "变式：原理不变，改条件、改问法" if day == "周三" else "迁移：把原理用到新情境，多数周的最后一题上赛项", len(probs))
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

    ext = render_parts({k: mw["parts"][k] for k in ("练习", "挑战任务", "对接赛项")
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
    tabs = [("tue", "原理与代码"), ("wed", "周三 · 2 题"), ("thu", "周四 · 2 题")]
    return {"id": sid, "kicker": "补充选题 · " + _supp_group(sid), "title": html.escape(ms["title"]),
            "html_title": "%s %s" % (sid, ms["title"]), "tabs": tabs,
            "panes": [(tabs[0][0], tue), (tabs[1][0], rows_html("周三")), (tabs[2][0], rows_html("周四"))],
            "pids": ["%s-wed-0" % sid, "%s-wed-1" % sid, "%s-thu-0" % sid, "%s-thu-1" % sid]}


def build_item_page(content, prev, nxt, *, course=None):
    """单周（或单个补充选题）的独立网页。prev、nxt 是 items() 里的相邻条目，首尾为 None。"""
    overview = "../" + course.hub.name if course else "../archive.html"
    pager = ['<a class="prev" href="%s">← %s</a>' % (prev[1], html.escape(prev[3])) if prev else "<span></span>",
             '<a class="hub" href="%s">全部周次</a>' % overview,
             '<a class="next" href="%s">%s →</a>' % (nxt[1], html.escape(nxt[3])) if nxt
             else '<a class="next" href="%s">回到全部周次 →</a>' % overview]
    links = ""
    if not course:
        links = '<a href="../index.html">小学数学主课</a><a href="../%s#%s">归档原理全文</a><a href="../%s#%s">归档练习与参考解</a>' % (
            OUT_MAIN.name, content["id"], OUT_DRILL.name, content["id"])
    body = (
        '<div class="layout one"><main class="main">'
        '<header class="topbar"><div class="crumbs"><a href="../../index.html">总入口</a><span>/</span>'
        '<a href="%s">数学课程总览</a></div>'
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
    return page(content["html_title"] + " · " + course_title, body, "", scripts)


def build_index(mguide, mweeks, msupps):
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
        '<div class="note">每周一个网页：每周二在「周二 · 学原理」里学一个数学原理，周三、周四各做一组不同的题目把它泛化开，'
        '周末做挑战任务。进度保存在本机浏览器，跨页汇总取决于浏览器的本地文件存储设置。</div>%s'
        '<h2>选择一周开始</h2>%s</section>' % (guide_cards, "".join(cards))
    )
    body = (
        '<header class="hero"><div class="in"><h1>跨赛项数学拓展归档</h1>'
        '<p>每周二学一个数学原理，周三、周四各做一组不同的题目把它泛化开。16 周主线每周 6 题，20 个补充选题每个 4 题，每周一个独立网页。</p>'
        '<div class="meta"><span>离线单文件网页，双击即用</span>'
        '<span>代码在仓库根目录用 Python 3.9 + IDLE 运行</span></div></div></header>'
        '<div class="layout one"><main class="main">'
        '<header class="topbar"><div class="crumbs"><a href="../index.html">总入口</a></div>'
        '<div class="links"><a href="index.html">小学数学主课</a><a href="%s">归档原理全文</a><a href="%s">归档练习全文</a></div>'
        '<span class="prog" data-progress></span></header>'
        '<div class="bar"><i id="allBar"></i></div><p class="daytip" id="allText" style="margin-top:2px"></p>%s</main></div>'
        % (OUT_MAIN.name, OUT_DRILL.name, overview)
    )
    return page("数学原理一周一讲：每周一个网页", body, "", [INDEX_JS, OVERVIEW_JS])


def coding_pages(data, course):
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
    course_links = [(ELEMENTARY, "elementaryLink"), (OLYMPIAD, "olympiadLink"), (GENERAL, "generalLink")]
    navigation = " · ".join('<a href="%s" id="%s">%s</a>' % (other.hub.name, link_id, other.title)
                            for other, link_id in course_links if other != course)
    if course != OLYMPIAD:
        navigation += ' · <a href="olympiad/week-05.html">直接学习逻辑运算</a>'
    body = (
        '<header class="hero"><div class="in"><h1>%s</h1>'
        '<p>%s</p></div></header>'
        '<div class="layout one"><main class="main"><header class="topbar"><div class="crumbs">'
        '<a href="../index.html">总入口</a></div>'
        '<span class="prog" data-progress></span></header>'
        '<div class="bar"><i id="allBar"></i></div><p class="daytip" id="allText"></p>'
        '<nav class="links" aria-label="数学课程">%s</nav>'
        '<section class="card" id="overview"><div class="note">'
        '周二跟着例子手算和编程，周三做变式，周四换情境，两天各 2 题。周末挑战选做。'
        '</div>%s</section><p><a href="archive.html" id="archiveLink">跨赛项拓展归档</a></p></main></div>'
        % (course.title, course.intro, navigation, "".join(groups))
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
    outs = {
        OUT_MAIN: build_doc("main", mtitle, mguide, mweeks, msupps, OUT_DRILL.name, "练习全文", False),
        OUT_DRILL: build_doc("drill", dtitle, dguide, dweeks, dsupps, OUT_MAIN.name, "原理全文", True),
        OUT_ARCHIVE: build_index(mguide, mweeks, msupps),
    }
    lst = items(mweeks, msupps)
    for i, (key, fname, _, _) in enumerate(lst):
        if key[0] == "w":
            content = week_content(int(key[1:]), mweeks[int(key[1:])], dweeks[int(key[1:])])
        else:
            content = supp_content(key, msupps[key], dsupps[key])
        outs[OUT_WEEKS / fname] = build_item_page(content, lst[i - 1] if i else None, lst[i + 1] if i + 1 < len(lst) else None)
    for course in WEEKLY_COURSES:
        outs.update(coding_pages(data[course.prefix], course))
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
    for path in (OUT_INDEX, OLYMPIAD.hub, OLYMPIAD.answers, GENERAL.hub, OUT_ARCHIVE):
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
    page_groups = [("归档 39 页", [OUT_ARCHIVE, OUT_MAIN, OUT_DRILL] + week_pages)]
    for course in WEEKLY_COURSES:
        pages = [course.hub, course.answers] + [p for p in outputs if p.parent == course.weeks]
        page_groups.append((course.title + " 18 页", pages))
    for title, paths in page_groups:
        bad = {path.name: fails[path] for path in paths if fails[path]}
        rep.check(not bad, "%s零外链、ES2017、键名、链接、id、注释数、卡片结构全部合规" % title,
                  json.dumps(bad, ensure_ascii=False)[:300])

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
              and all("<summary>查看参考代码</summary>" not in outputs[p] for p in week_pages),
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
                      and "<summary>查看参考代码</summary>" not in outputs[p]
                      and course.answers.name not in outputs[p] for p in coding_weeks)
                  and outputs[course.answers].count("<summary>查看参考代码</summary>") == 64,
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
    data[OLYMPIAD.prefix] = read_course(TRACK_ROOT / "olympiad-lessons.md",
                                       TRACK_ROOT / "教师工具" / "olympiad-exercises.md")
    data[GENERAL.prefix] = read_course(CODING_MAIN, CODING_DRILL)
    data[ELEMENTARY.prefix] = read_course(TRACK_ROOT / "elementary-math-lessons.md",
                                          TRACK_ROOT / "教师工具" / "elementary-math-exercises.md")
    if args.selftest:
        sys.exit(0 if selftest(data) else 1)
    if args.verify:
        sys.exit(0 if verify(data) else 1)
    if not selftest(data):
        sys.exit(1)
    generate(data)


if __name__ == "__main__":
    main()
