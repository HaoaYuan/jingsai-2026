"""生成知识工程市赛冲刺页（学生，含复习提纲 + 5 套模拟卷 + 24 道变式题）与教师参考作答页。Python 3.9+。

用法：python "contests/knowledge-engineering/src/生成市赛冲刺.py" [--selftest]
"""
import argparse
import heapq
import json
import math
import re
import sys
import unicodedata
from html import escape
from pathlib import Path

SRC = Path(__file__).resolve().parent                 # contests/knowledge-engineering/src/：数据与生成器
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from city_sprint_data import GRAPHS, MOCK_ORDER, MOCKS, OUTLINE_HTML, PLAN, VARIANTS, WRITTEN_KEYS

TRACK = SRC.parent / "content"                 # 成品所在赛道目录
OUT_STUDENT = TRACK / "市赛冲刺.html"
OUT_TEACHER = TRACK / "teacher-tools" / "市赛冲刺_参考作答.html"
STORAGE_KEY = "ke_city_sprint_v1"
LETTERS = "ABCD"


def md(text):
    """转义 HTML，并把反引号包成 <code>。"""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", escape(text))


def md_html(html_text):
    """保留已有 HTML 标签，只把反引号包成 <code>。"""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", html_text)


# ---------------------------------------------------------------------------
# 一、内联 SVG 有向图渲染（无外链、黑白打印清晰）
# ---------------------------------------------------------------------------
def render_graph_svg(graph_id):
    g = GRAPHS[graph_id]
    w, h_svg = g["w"], g["h_svg"]
    nodes = g["nodes"]
    curves = g.get("curves", {})
    h_map = g.get("h")
    start = g.get("start")
    goal = g.get("goal")
    r = 16
    marker_id = "arr-" + re.sub(r"[^a-zA-Z0-9_-]", "_", graph_id)

    edges_svg = []
    labels_svg = []
    for u, nbrs in g["adj"].items():
        x1, y1 = nodes[u]
        for v, weight in nbrs:
            x2, y2 = nodes[v]
            dx, dy = x2 - x1, y2 - y1
            dist = math.hypot(dx, dy) or 1.0
            ux, uy = dx / dist, dy / dist
            nx, ny = -uy, ux  # 法向量
            curve = curves.get((u, v), 0)
            if curve:
                mx = (x1 + x2) / 2.0 + nx * curve
                my = (y1 + y2) / 2.0 + ny * curve
                # 起点指向控制点方向截断，终点从控制点方向截断
                d1 = math.hypot(mx - x1, my - y1) or 1.0
                d2 = math.hypot(x2 - mx, y2 - my) or 1.0
                sx = x1 + (mx - x1) / d1 * (r + 1)
                sy = y1 + (my - y1) / d1 * (r + 1)
                ex = x2 - (x2 - mx) / d2 * (r + 5)
                ey = y2 - (y2 - my) / d2 * (r + 5)
                edges_svg.append(
                    '<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" fill="none" stroke="#2c4a46" stroke-width="1.8" marker-end="url(#%s)"/>'
                    % (sx, sy, mx, my, ex, ey, marker_id)
                )
                # 二次贝塞尔 t=0.5 处的真实中点
                lx = 0.25 * sx + 0.5 * mx + 0.25 * ex
                ly = 0.25 * sy + 0.5 * my + 0.25 * ey
            else:
                sx, sy = x1 + ux * (r + 1), y1 + uy * (r + 1)
                ex, ey = x2 - ux * (r + 5), y2 - uy * (r + 5)
                edges_svg.append(
                    '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#2c4a46" stroke-width="1.8" marker-end="url(#%s)"/>'
                    % (sx, sy, ex, ey, marker_id)
                )
                lx = (sx + ex) / 2.0 + nx * 2
                ly = (sy + ey) / 2.0 + ny * 2
            if weight is not None:
                labels_svg.append(
                    '<rect x="%.1f" y="%.1f" width="18" height="16" rx="4" fill="#fffefa" stroke="#9ab5ad" stroke-width="1"/>'
                    '<text x="%.1f" y="%.1f" text-anchor="middle" dominant-baseline="central" font-size="11.5" font-weight="700" fill="#103830">%s</text>'
                    % (lx - 9, ly - 8, lx, ly, weight)
                )

    nodes_svg = []
    for name, (x, y) in nodes.items():
        fill = "#dceee4" if name == start else ("#f6e7b4" if name == goal else "#fffefa")
        stroke_w = "2.5" if name in (start, goal) else "1.8"
        nodes_svg.append(
            '<circle cx="%.1f" cy="%.1f" r="%d" fill="%s" stroke="#154d42" stroke-width="%s"/>'
            '<text x="%.1f" y="%.1f" text-anchor="middle" dominant-baseline="central" font-size="13.5" font-weight="700" fill="#102c33">%s</text>'
            % (x, y, r, fill, stroke_w, x, y, escape(name))
        )
        if h_map and name in h_map:
            hy = y - r - 8 if y < h_svg * 0.5 else y + r + 11
            nodes_svg.append(
                '<text x="%.1f" y="%.1f" text-anchor="middle" font-size="11" font-weight="700" fill="#8a380e">h=%s</text>'
                % (x, hy, h_map[name])
            )

    caption_parts = []
    if start:
        caption_parts.append("起点 %s" % start)
    if goal:
        caption_parts.append("目标 %s" % goal)
    if h_map:
        h_text = "、".join("h(%s)=%s" % (k, h_map[k]) for k in nodes)
        caption_parts.append("估价：%s" % h_text)
    caption = '<div class="graph-cap">%s</div>' % escape(" · ".join(caption_parts)) if caption_parts else ""

    return (
        '<figure class="graph-box" aria-label="图 %s">'
        '<svg viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-label="搜索有向图 %s">'
        '<defs><marker id="%s" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">'
        '<path d="M0,1.5 L9,5 L0,8.5 z" fill="#2c4a46"/></marker></defs>'
        '%s%s%s</svg>%s</figure>'
        % (escape(graph_id), w, h_svg, w, h_svg, escape(graph_id), marker_id, "".join(edges_svg), "".join(labels_svg), "".join(nodes_svg), caption)
    )


# ---------------------------------------------------------------------------
# 二、学生页 CSS / JS / HTML
# ---------------------------------------------------------------------------
CSS = """
:root{color-scheme:light;--ink:#172a31;--muted:#45606a;--deep:#102c33;--paper:#f4f4ea;--card:#fffefa;--accent:#156454;--mint:#dceee4;--yellow:#f1dd98;--line:#cbd7d2;--warn:#8a380e}
*{box-sizing:border-box}
body{margin:0;color:var(--ink);background:var(--paper);font:1rem/1.65 "Instrument Sans","Microsoft YaHei UI","Microsoft YaHei",sans-serif}
h1,h2,h3,p{margin:0 0 .65rem}
h1{font-size:clamp(1.85rem,4.5vw,2.85rem);line-height:1.18}
h2{font-size:clamp(1.35rem,3vw,1.85rem);line-height:1.3}
h3{font-size:1.08rem;line-height:1.45}
.wrap{width:min(980px,calc(100% - 2rem));margin-inline:auto}
header{color:#fff;background:var(--deep);padding:1.8rem 0 1.4rem;border-bottom:5px solid var(--yellow)}
header p{color:#d2e8e2;margin-bottom:.4rem}
header p:last-child{margin-bottom:0}
.topbar{position:sticky;top:0;z-index:5;background:rgba(16,44,51,.97);color:#fff}
.topbar .wrap{display:flex;flex-wrap:wrap;gap:.3rem .65rem;align-items:center;padding:.45rem 0}
.topbar a{color:#fff;text-decoration:none;padding:.26rem .5rem;border-radius:6px;font-size:.9rem}
.topbar a:hover,.topbar a:focus-visible{background:#1f4349}
.topbar .nav-actions{margin-left:auto;display:flex;flex-wrap:wrap;gap:.4rem}
.topbar button{min-height:2.1rem;padding:.24rem .65rem;font-size:.88rem}
main{padding:1.1rem 0 2rem}
.card{padding:1rem 1.2rem;margin:.8rem 0;background:var(--card);border:1px solid var(--line);border-radius:12px}
.intro{background:var(--mint);border-color:#bdd8cb}
.intro ul{padding-inline-start:1.3rem;margin:0}
.intro li{margin:.3rem 0}
.sheet{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:1.1rem 1.3rem;margin:1.2rem 0}
.sheet-title{display:flex;flex-wrap:wrap;gap:.4rem .9rem;justify-content:space-between;align-items:center;border-bottom:2px solid #2e6b5f;margin-bottom:.75rem;padding-bottom:.45rem}
.sheet-title h2{margin:0}
.sheet-title .sub{color:#385751;font-size:.9rem;margin-right:auto}
.tools{display:flex;flex-wrap:wrap;gap:.55rem;align-items:center;margin:.6rem 0 1rem;padding:.7rem .9rem;background:#edf2ed;border-radius:9px}
.timer{font:700 1.3rem/1 Consolas,"Microsoft YaHei UI",monospace;color:#124f43;min-width:5.2ch}
.tools .hint{font-size:.86rem;color:var(--muted);flex-basis:100%}
button{font:inherit;color:#fff;background:var(--accent);border:1px solid var(--accent);padding:.36rem .8rem;border-radius:7px;cursor:pointer;min-height:2.4rem}
button.secondary{background:#fff;color:var(--ink);border-color:#829c95}
button.small{min-height:2rem;padding:.2rem .65rem;font-size:.88rem}
button:disabled{opacity:.5;cursor:default}
a:focus-visible,button:focus-visible,textarea:focus-visible,input:focus-visible{outline:3px solid #b96b29;outline-offset:2px}
.score{padding:.65rem .9rem;border-radius:8px;background:var(--mint);font-weight:700;margin:.6rem 0}
.score.warn{background:#fbe9dc;color:var(--warn)}
.score[hidden]{display:none}
fieldset{min-width:0;border:1px solid var(--line);border-radius:10px;margin:.85rem 0;padding:.75rem 1rem .85rem;background:#fff}
fieldset.right{border-color:#2e6b5f;background:#f3faf5}
fieldset.wrong{border-color:#c9825a;background:#fdf5ef}
legend{font-weight:700;padding:0 .35rem;width:100%}
.tag{display:inline-block;font-size:.76rem;font-weight:400;color:#124f40;background:var(--mint);border-radius:999px;padding:.05rem .52rem;margin-left:.4rem;vertical-align:middle}
.opt{display:flex;align-items:baseline;gap:.55rem;padding:.38rem .65rem;border-radius:7px;margin:.24rem 0;cursor:pointer;background:#f3f6f2}
.opt:hover{background:#e8f0e9}
.opt input{accent-color:var(--accent);flex:none;margin-top:.3rem}
.opt .letter{flex:none;font-weight:700;color:#17594c;width:1.2em}
.opt.correct{background:#dceee4;box-shadow:inset 3px 0 0 #156454}
.opt.chosen-wrong{background:#fbe3d6;box-shadow:inset 3px 0 0 #b4552a}
.explain{font-size:.93rem;color:#105344;background:#edf5ef;border-left:3px solid #2e6b5f;padding:.5rem .8rem;border-radius:0 7px 7px 0;margin-top:.5rem}
.explain[hidden]{display:none}
.graph-box{margin:.55rem 0;padding:.45rem .6rem;border:1px solid #d5e0db;border-radius:8px;background:#fcfcf8;text-align:center}
.graph-box svg{max-width:100%;height:auto;display:inline-block}
.graph-cap{font-size:.86rem;color:#385751;margin-top:.2rem}
.written{border-top:1px dashed var(--line);padding-top:.8rem;margin-top:1rem}
.written h3{margin-bottom:.4rem}
.written .prompt p{margin-bottom:.42rem}
textarea{display:block;width:100%;min-height:6rem;resize:vertical;margin-top:.5rem;padding:.55rem .65rem;border:1px solid #819c93;border-radius:8px;font:inherit;background:#fff;color:var(--ink)}
.lines{display:none;list-style:none;padding:0;margin:.35rem 0 0}
.lines li{height:8.8mm;border-bottom:1px solid #9fb2ab}
.draw{display:none;border:1px solid #9fb2ab;height:48mm;margin:.45rem 0;background:repeating-linear-gradient(0deg,#fff 0,#fff 7.9mm,#e4ece8 7.9mm,#e4ece8 8mm)}
.module{border:1px solid var(--line);border-radius:10px;padding:.85rem 1.05rem;margin:.85rem 0;background:#fff}
.module h3{margin-bottom:.35rem}
.tip{background:var(--yellow);border-radius:7px;padding:.5rem .8rem;margin:.35rem 0 .75rem;font-size:.94rem}
.vq{margin:.85rem 0;padding-top:.65rem;border-top:1px dashed var(--line)}
.vq p{margin-bottom:.3rem}
.outline-banner{background:#fdf2d0;border-left:4px solid #b96b29;padding:.55rem .85rem;border-radius:0 8px 8px 0;margin:.5rem 0 .85rem}
.outline h3{margin-top:.95rem;border-left:4px solid var(--accent);padding-left:.55rem}
.outline ul,.outline ol{padding-inline-start:1.35rem;margin:.3rem 0 .6rem}
.outline li{margin:.24rem 0}
.outline table{width:100%;border-collapse:collapse;margin:.45rem 0 .7rem;font-size:.93rem}
.outline th,.outline td{border:1px solid var(--line);padding:.36rem .55rem;text-align:left;vertical-align:top}
.outline th{background:#e2eee6}
code{font:.95em/1.45 Consolas,"Microsoft YaHei UI",monospace;color:#114b40;background:#e5f0e9;padding:.04em .24em;border-radius:3px}
footer{padding:0 0 1.5rem;font-size:.86rem;color:var(--muted)}
.print-only{display:none}
@media(max-width:640px){.wrap{width:calc(100% - 1rem)}.sheet{padding:.85rem}.card{padding:.85rem}.topbar .nav-actions{margin-left:0}.topbar{position:static}}
@page{size:A4;margin:11mm 13mm}
@media print{
 body{background:#fff;color:#111;font-size:9.4pt;line-height:1.42}
 header,.topbar,.tools,button,textarea,footer,.explain,.score,.screen-only{display:none!important}
 .print-only{display:block}
 .wrap{width:auto;max-width:none}
 main{padding:0}
 .sheet{border:0;border-radius:0;padding:0;margin:0;break-before:page}
 .sheet:first-of-type{break-before:auto}
 body[data-print-only] .sheet{display:none!important}
 body[data-print-only="outline"] #outline{display:block!important;break-before:auto}
 body[data-print-only="variants"] #variants{display:block!important;break-before:auto}
 body[data-print-only="mock-a"] #mock-a{display:block!important;break-before:auto}
 body[data-print-only="mock-b"] #mock-b{display:block!important;break-before:auto}
 body[data-print-only="mock-c"] #mock-c{display:block!important;break-before:auto}
 body[data-print-only="mock-d"] #mock-d{display:block!important;break-before:auto}
 body[data-print-only="mock-e"] #mock-e{display:block!important;break-before:auto}
 body[data-print-only="all-mocks"] .sheet.mock-sheet{display:block!important}
 body[data-print-only="all-mocks"] #mock-a{break-before:auto}
 .sheet-title{border-color:#333;padding-bottom:1.5mm;margin-bottom:1.8mm}
 .sheet-title h2{font-size:13.5pt}
 .sheet-title .sub{color:#333;font-size:8.8pt}
 .print-meta{font-size:9pt;margin:0 0 2.5mm}
 fieldset{border:0;padding:0;margin:2.2mm 0;break-inside:avoid;background:none}
 fieldset.right,fieldset.wrong{background:none;border-color:transparent}
 legend{padding:0;margin-bottom:.6mm}
 legend .blank{display:inline-block;width:9mm;border-bottom:1px solid #333;margin-left:2mm}
 .opt{padding:.45mm 0 .45mm 5.8mm;margin:.12mm 0;background:none!important;box-shadow:none!important;position:relative}
 .opt.correct,.opt.chosen-wrong{background:none!important;box-shadow:none!important}
 .opt input{display:none}
 .opt::before{content:attr(data-letter);position:absolute;left:0;font-weight:700}
 .opt .letter,.tag{display:none}
 .graph-box{border-color:#bbb;background:#fff;padding:1.5mm;margin:1.5mm 0;break-inside:avoid}
 fieldset .graph-box svg{max-height:28mm;width:auto}
 .written .graph-box svg{max-height:33mm;width:auto}
 .graph-cap{font-size:8pt}
 .written{border-top:1px dashed #aaa;padding-top:2.5mm;margin-top:3mm;break-inside:avoid}
 .written.first{break-before:page;border-top:0;padding-top:0;margin-top:0}
 .written h3{font-size:10.5pt;margin-bottom:1mm;break-after:avoid}
 .written .prompt{break-after:avoid}
 .written .prompt p{margin-bottom:1.2mm}
 .lines{display:block;margin-top:1.5mm}
 .lines li{height:6.6mm;border-color:#999}
 .draw{display:block;height:31mm;margin:1.8mm 0}
 .module{border:0;padding:0;margin:0 0 3.5mm}
 .vq{break-inside:avoid;margin:2.5mm 0;padding-top:2mm}
 .tip,.outline-banner{background:none;border:1px solid #666;padding:1.6mm 2.5mm;margin:1.5mm 0 2mm;font-size:8.6pt}
 .outline{font-size:8.6pt;line-height:1.35}
 .outline h3{font-size:9.6pt;margin:2.2mm 0 1mm;break-after:avoid}
 .outline ul,.outline ol{margin:.8mm 0 1.5mm}
 .outline li{margin:.45mm 0}
 .outline ol{columns:2;column-gap:7mm}
 .outline table{font-size:8.3pt;margin:1.2mm 0 2mm;break-inside:avoid}
 .outline th,.outline td{padding:.8mm 1.5mm}
}
"""

JS = """
(function () {
  'use strict';
  var KEY = '__KEY__';
  var keys = ['a', 'b', 'c', 'd', 'e'];
  function fresh() { return { answers: {}, written: {}, submitted: false, elapsed: 0, running: false, since: 0 }; }
  function emptyState() {
    var m = {};
    keys.forEach(function (k) { m[k] = fresh(); });
    return { mocks: m, variants: { answers: {} } };
  }
  var state = emptyState();
  try {
    var saved = JSON.parse(localStorage.getItem(KEY) || 'null');
    if (saved && saved.mocks) {
      keys.forEach(function (k) {
        if (saved.mocks[k]) state.mocks[k] = Object.assign(fresh(), saved.mocks[k]);
      });
      state.variants.answers = (saved.variants && saved.variants.answers) || {};
    }
  } catch (error) { /* 本机存储不可用时仍可正常作答 */ }
  function save() { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (error) { /* 忽略 */ } }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function fmt(sec) { sec = Math.floor(sec); return pad(Math.floor(sec / 60)) + ':' + pad(sec % 60); }
  function refreshTimers() {
    keys.forEach(function (k) {
      var m = state.mocks[k];
      var el = document.getElementById('timer-' + k);
      if (!el) return;
      el.textContent = fmt(m.elapsed + (m.running ? (Date.now() - m.since) / 1000 : 0));
      var toggle = document.getElementById('toggle-' + k);
      toggle.textContent = m.running ? '暂停' : (m.elapsed > 0 ? '继续计时' : '开始计时');
      document.getElementById('reset-' + k).disabled = !m.running && m.elapsed === 0;
    });
  }
  setInterval(refreshTimers, 500);
  keys.forEach(function (k) {
    var m = state.mocks[k];
    document.getElementById('toggle-' + k).addEventListener('click', function () {
      if (m.running) { m.elapsed += (Date.now() - m.since) / 1000; m.running = false; m.since = 0; }
      else { m.running = true; m.since = Date.now(); }
      save(); refreshTimers();
    });
    document.getElementById('reset-' + k).addEventListener('click', function () {
      m.running = false; m.since = 0; m.elapsed = 0; save(); refreshTimers();
    });
  });
  function applySubmitted(k) {
    var m = state.mocks[k];
    var right = 0;
    document.querySelectorAll('fieldset[data-mock="' + k + '"]').forEach(function (fs) {
      var id = fs.getAttribute('data-id');
      var answer = parseInt(fs.getAttribute('data-answer'), 10);
      var chosen = m.answers[id];
      fs.classList.remove('right', 'wrong');
      var explain = fs.querySelector('.explain');
      if (explain) explain.hidden = true;
      fs.querySelectorAll('.opt').forEach(function (label) { label.classList.remove('correct', 'chosen-wrong'); });
      if (typeof chosen === 'number') {
        var input = fs.querySelector('input[value="' + chosen + '"]');
        if (input) input.checked = true;
      }
      if (m.submitted) {
        if (explain) explain.hidden = false;
        var correct = fs.querySelector('.opt[data-index="' + answer + '"]');
        if (correct) correct.classList.add('correct');
        if (chosen === answer) { fs.classList.add('right'); right += 1; }
        else {
          fs.classList.add('wrong');
          var wrong = fs.querySelector('.opt[data-index="' + chosen + '"]');
          if (wrong) wrong.classList.add('chosen-wrong');
        }
      }
    });
    var score = document.getElementById('score-' + k);
    if (m.submitted) {
      score.hidden = false;
      score.textContent = '单选：' + right + ' / 10，' + (right * 4) + ' / 40 分。答错的题已标出并展开解析；问答请按分值自查或交教师批改。';
      score.classList.toggle('warn', right < 8);
    } else { score.hidden = true; }
  }
  document.querySelectorAll('fieldset[data-mock]').forEach(function (fs) {
    var k = fs.getAttribute('data-mock');
    var id = fs.getAttribute('data-id');
    fs.querySelectorAll('input[type=radio]').forEach(function (radio) {
      radio.addEventListener('change', function () {
        state.mocks[k].answers[id] = parseInt(radio.value, 10);
        save();
      });
    });
  });
  keys.forEach(function (k) {
    document.getElementById('submit-' + k).addEventListener('click', function () {
      var missing = [];
      document.querySelectorAll('fieldset[data-mock="' + k + '"]').forEach(function (fs) {
        var id = fs.getAttribute('data-id');
        if (typeof state.mocks[k].answers[id] !== 'number') missing.push(fs);
      });
      if (missing.length) {
        alert('还有 ' + missing.length + ' 道单选题未作答，已定位到第一道。');
        missing[0].scrollIntoView({ block: 'center' });
        var first = missing[0].querySelector('input');
        if (first) first.focus();
        return;
      }
      state.mocks[k].submitted = true;
      save();
      applySubmitted(k);
      document.getElementById('score-' + k).scrollIntoView({ block: 'center' });
    });
    document.getElementById('redo-' + k).addEventListener('click', function () {
      if (!confirm('重新作答会清空这套卷的单选答案、问答草稿和计时，确定吗？')) return;
      state.mocks[k] = fresh();
      save();
      document.querySelectorAll('fieldset[data-mock="' + k + '"] input').forEach(function (radio) { radio.checked = false; });
      document.querySelectorAll('textarea[data-mock="' + k + '"]').forEach(function (area) { area.value = ''; });
      applySubmitted(k);
      refreshTimers();
    });
  });
  document.querySelectorAll('textarea[data-mock]').forEach(function (area) {
    var k = area.getAttribute('data-mock');
    var id = area.getAttribute('data-id');
    area.value = state.mocks[k].written[id] || '';
    area.addEventListener('input', function () {
      state.mocks[k].written[id] = area.value.slice(0, 4000);
      save();
    });
  });
  document.querySelectorAll('textarea[data-variant]').forEach(function (area) {
    var id = area.getAttribute('data-variant');
    area.value = state.variants.answers[id] || '';
    area.addEventListener('input', function () {
      state.variants.answers[id] = area.value.slice(0, 4000);
      save();
    });
  });
  function printOnly(target) {
    document.body.setAttribute('data-print-only', target);
    var cleaned = false;
    function cleanup() {
      if (cleaned) return;
      cleaned = true;
      document.body.removeAttribute('data-print-only');
    }
    window.addEventListener('afterprint', cleanup, { once: true });
    window.print();
    setTimeout(cleanup, 1500);
  }
  document.querySelectorAll('[data-print-target]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      printOnly(btn.getAttribute('data-print-target'));
    });
  });
  document.getElementById('clear-all').addEventListener('click', function () {
    if (!confirm('确定清空本机保存的全部作答与计时？')) return;
    state = emptyState();
    save();
    location.reload();
  });
  keys.forEach(applySubmitted);
  refreshTimers();
})();
"""


def quiz_fieldset(mock_key, index, question):
    legend = (
        ("%d. %s" % (index, md(question["q"])))
        + '<span class="tag">%s</span><span class="blank print-only"></span>' % escape(question["topic"])
    )
    graph_html = render_graph_svg(question["graph"]) if question.get("graph") else ""
    options = []
    for i, text in enumerate(question["options"]):
        options.append(
            '<label class="opt" data-index="%d" data-letter="%s"><input type="radio" name="%s" value="%d">'
            '<span class="letter">%s</span><span>%s</span></label>'
            % (i, LETTERS[i], question["id"], i, LETTERS[i], md(text))
        )
    return (
        '<fieldset class="q" data-mock="%s" data-id="%s" data-answer="%d"><legend>%s</legend>%s%s'
        '<p class="explain" hidden>答案 %s。%s</p></fieldset>'
        % (mock_key, question["id"], question["answer"], legend, graph_html, "".join(options), LETTERS[question["answer"]], md(question["explain"]))
    )


def written_block(mock_key, item, first=False):
    lines = "".join("<li></li>" for _ in range(item["lines"]))
    draw = '<div class="draw" aria-hidden="true"></div>' if item.get("draw") else ""
    graph_html = render_graph_svg(item["graph"]) if item.get("graph") else ""
    return (
        '<div class="written%s"><h3>%s · 20 分<span class="tag">%s</span></h3>%s<div class="prompt">%s</div>'
        '<textarea data-mock="%s" data-id="%s" aria-label="%s 作答区" placeholder="在这里按步写推理依据、规则编号、搜索过程或伦理三步……"></textarea>'
        '%s<ul class="lines" aria-hidden="true">%s</ul></div>'
        % (" first" if first else "", escape(item["title"]), escape(item["topic"]), graph_html, md_html(item["prompt"]),
           mock_key, item["id"], escape(item["title"]), draw, lines)
    )


def mock_section(key):
    mock = MOCKS[key]
    quizzes = "".join(quiz_fieldset(key, i + 1, q) for i, q in enumerate(mock["questions"]))
    written = "".join(written_block(key, w, first=(i == 0)) for i, w in enumerate(mock["written"]))
    return """
<section class="sheet mock-sheet" id="mock-{k}">
<div class="sheet-title">
  <h2>{title}</h2>
  <span class="sub">{subtitle} · 10 单选 × 4 分 + 3 问答 × 20 分 · {minutes} 分钟</span>
  <button type="button" class="secondary small" data-print-target="mock-{k}">打印本卷（A4）</button>
</div>
<p class="print-only print-meta">2026 知识工程市赛模拟 · {title}（初中组 · 无框架）　班级 ____________　姓名 ____________　得分 ______</p>
<div class="tools" role="group" aria-label="{title} 计时与提交">
  <span class="timer" id="timer-{k}" aria-live="off">00:00</span>
  <button type="button" id="toggle-{k}">开始计时</button>
  <button type="button" class="secondary" id="reset-{k}">计时归零</button>
  <button type="button" id="submit-{k}">提交单选并看解析</button>
  <button type="button" class="secondary" id="redo-{k}">重新作答</button>
  <span class="hint">单选提交后判分并展开解析；问答分步给分，参考作答与采分点在教师页。本机自动保存草稿与计时。</span>
</div>
<p class="score" id="score-{k}" role="status" hidden></p>
{quizzes}
{written}
</section>""".format(k=key, title=escape(mock["title"]), subtitle=escape(mock["subtitle"]),
                     minutes=mock["minutes"], quizzes=quizzes, written=written)


def variants_section():
    parts = []
    for module in VARIANTS:
        items = []
        for number, entry in enumerate(module["questions"], 1):
            qid, text = entry[0], entry[1]
            graph_html = render_graph_svg(entry[2]) if len(entry) > 2 else ""
            items.append(
                '<div class="vq" id="%s"><p><b>%d.</b> %s</p>%s'
                '<textarea data-variant="%s" aria-label="%s 第 %d 题作答区" placeholder="写出完整步骤与依据……"></textarea>'
                '<ul class="lines" aria-hidden="true">%s</ul></div>'
                % (qid, number, md(text), graph_html, qid, escape(module["title"]), number, "".join("<li></li>" for _ in range(4)))
            )
        parts.append(
            '<div class="module"><h3>%s</h3><p class="tip"><b>锦囊</b>　%s</p>%s</div>'
            % (escape(module["title"]), md(module["tip"]), "".join(items))
        )
    return """
<section class="sheet" id="variants">
<div class="sheet-title">
  <h2>分模块变式训练</h2>
  <span class="sub">6 个模块 × 4 题 = 24 题 · 哪块失分多就补哪块</span>
  <button type="button" class="secondary small" data-print-target="variants">打印变式（A4）</button>
</div>
<p class="print-only print-meta">2026 知识工程市赛冲刺 · 分模块变式训练　班级 ____________　姓名 ____________</p>
<p class="screen-only">做完模拟卷后按失分模块选练，每题写清步骤依据。参考作答在教师页。</p>
%s
</section>""" % "".join(parts)


def student_page():
    mocks_html = "".join(mock_section(k) for k in MOCK_ORDER)
    body = """
<header>
  <div class="wrap">
    <p>2026 人工智能素养提升实践活动 · 初中组 · 市赛冲刺（无框架表示）</p>
    <h1>知识工程 · 市赛复习提纲与 5 套模拟卷</h1>
    <p>12 月 12 日市赛 · 每套卷 10 单选（40 分）+ 3 问答（60 分）· 覆盖语义网络、谓词逻辑、产生式、正反向推理、盲目与启发式搜索、伦理</p>
  </div>
</header>
<div class="topbar"><div class="wrap">
  <a href="#outline">复习提纲</a>
  <a href="#mock-a">模拟卷 A</a><a href="#mock-b">模拟卷 B</a><a href="#mock-c">模拟卷 C</a><a href="#mock-d">模拟卷 D</a><a href="#mock-e">模拟卷 E</a>
  <a href="#variants">变式 24 题</a>
  <div class="nav-actions">
    <button type="button" class="secondary" data-print-target="outline">打印复习提纲</button>
    <button type="button" data-print-target="all-mocks">打印全部 5 卷</button>
  </div>
</div></div>
<main class="wrap">
<section class="card intro screen-only" id="guide">
  <h2>使用说明与按需打印</h2>
  <ul>
    <li><b>先看提纲再刷卷</b>：先通读下方「市赛复习提纲」，重点吃透新增的<b>反向推理</b>和<b>带权启发式搜索（h 与 f = g + h）</b>。</li>
    <li><b>单卷独立打印</b>：点每套模拟卷右上角的「打印本卷（A4）」可单独印出该卷（自动带姓名栏、横线与画图框，不浪费纸）；也可在顶部一键「打印复习提纲」或「打印全部 5 卷」。</li>
    <li><b>本机自动保存</b>：线上作答和计时保存在本机浏览器，点此 <button type="button" class="secondary small" id="clear-all">清空本机记录</button></li>
  </ul>
</section>
<section class="sheet outline" id="outline">
  <div class="sheet-title">
    <h2>市赛复习提纲与考前速查</h2>
    <span class="sub">六大模块核心知识 · 明确不考框架表示</span>
    <button type="button" class="secondary small" data-print-target="outline">打印提纲（A4）</button>
  </div>
  <p class="print-only print-meta">2026 知识工程市赛（初中组）复习提纲与考前速查　班级 ____________　姓名 ____________</p>
  %s
</section>
%s
%s
</main>
<footer class="wrap">2026 知识工程初中组市赛冲刺材料 · 5 套模拟卷（A--E）+ 24 道分模块变式题 + 复习提纲 · 教师参考作答与分步采分点见 <code>contests/knowledge-engineering/content/teacher-tools/市赛冲刺_参考作答.html</code>。</footer>
""" % (OUTLINE_HTML, mocks_html, variants_section())
    return (
        "<!doctype html>\n<html lang=\"zh-CN\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        "<title>知识工程 · 市赛复习提纲与 5 套模拟卷</title>\n<style>%s</style>\n</head>\n<body>%s\n<script>%s</script>\n</body>\n</html>\n"
        % (CSS, body, JS.replace("__KEY__", STORAGE_KEY))
    )


# ---------------------------------------------------------------------------
# 三、教师页（5 套卷完整答案、分步采分点、变式答案、按卷打印）
# ---------------------------------------------------------------------------
TEACHER_CSS = """
:root{--ink:#162e33;--green:#145e4f;--line:#ccd8d2;--paper:#f4f4ea;--yellow:#f1dd98}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:1rem/1.62 "Instrument Sans","Microsoft YaHei UI","Microsoft YaHei",sans-serif}
main,header>div{max-width:1020px;width:calc(100% - 2rem);margin:auto}
header{padding:1.75rem 0;background:#102c33;color:#fff;border-bottom:5px solid var(--yellow)}
h1,h2,h3,p{margin:0 0 .65rem}
h1{font-size:clamp(1.85rem,4.5vw,2.75rem);line-height:1.2}
h2{line-height:1.3;margin:0}
header p{color:#d2e8e2}
header a{color:var(--yellow)}
.topbar{position:sticky;top:0;z-index:5;background:rgba(16,44,51,.97);color:#fff}
.topbar .inner{max-width:1020px;width:calc(100% - 2rem);margin:auto;display:flex;flex-wrap:wrap;gap:.3rem .65rem;align-items:center;padding:.45rem 0}
.topbar a{color:#fff;text-decoration:none;padding:.24rem .5rem;border-radius:6px;font-size:.9rem}
.topbar a:hover,.topbar a:focus-visible{background:#1f4349}
.topbar .actions{margin-left:auto;display:flex;flex-wrap:wrap;gap:.4rem}
button{font:inherit;color:#fff;background:var(--green);border:1px solid var(--green);padding:.26rem .68rem;border-radius:7px;cursor:pointer;font-size:.88rem;min-height:2.05rem}
button.secondary{background:#fff;color:var(--ink);border-color:#829c95}
a:focus-visible,button:focus-visible,summary:focus-visible{outline:3px solid #a95723;outline-offset:2px}
section{border:1px solid var(--line);border-radius:12px;background:#fffefa;margin:1rem 0;padding:clamp(.9rem,3vw,1.4rem);overflow-wrap:anywhere}
.sec-head{display:flex;flex-wrap:wrap;gap:.5rem 1rem;justify-content:space-between;align-items:center;border-bottom:2px solid #2e6b5f;padding-bottom:.45rem;margin-bottom:.8rem}
.sec-head span{color:#385751;font-size:.9rem;margin-right:auto}
details{border-top:1px solid var(--line);padding:.55rem 0}
summary{font-weight:700;cursor:pointer}
details[open] summary{margin-bottom:.45rem}
table{width:100%;border-collapse:collapse;margin:.55rem 0 .9rem;font-size:.94rem}
th,td{border:1px solid var(--line);padding:.38rem .55rem;vertical-align:top;text-align:left}
th{background:#e2eee6}
ol,ul{padding-inline-start:1.4rem;margin:.3rem 0 .6rem}
li{margin:.25rem 0}
code{background:#e5f0e9;color:#114b40;font:.95em Consolas,"Microsoft YaHei UI",monospace;padding:.04em .22em;border-radius:3px}
.answer{background:#f3f8f4;border-left:3px solid var(--green);padding:.5rem .8rem;border-radius:0 7px 7px 0;margin:.35rem 0}
.key{white-space:pre-line;list-style:none;padding-inline-start:.85rem}
.subhead{margin:.7rem 0 .25rem;break-after:avoid}
.graph-box{margin:.45rem 0;padding:.35rem .5rem;border:1px solid #d5e0db;border-radius:8px;background:#fcfcf8;text-align:center}
.graph-box svg{max-width:100%;height:auto;display:inline-block}
.graph-cap{font-size:.84rem;color:#385751;margin-top:.15rem}
.compact-grid{display:grid;grid-template-columns:repeat(5,1fr);gap:.4rem;margin:.5rem 0 .8rem}
.compact-cell{border:1px solid var(--line);border-radius:6px;padding:.32rem .45rem;background:#f7fbf8;font-size:.9rem}
@media(max-width:640px){main,header>div,.topbar .inner{width:calc(100% - 1rem)}.topbar{position:static}.topbar .actions{margin-left:0}.compact-grid{grid-template-columns:repeat(2,1fr)}}
@page{size:A4;margin:12mm 14mm}
@media print{
 body{background:#fff;color:#111;font-size:9.6pt;line-height:1.45}
 header,.topbar,button,.screen-only{display:none!important}
 main{width:auto;max-width:none}
 section{border:0;border-radius:0;padding:0;margin:0;break-before:page}
 section:first-of-type{break-before:auto}
 body[data-print-only] section{display:none!important}
 body[data-print-only="all-keys"] section.key-section{display:block!important}
 body[data-print-only="all-keys"] #mock-a{break-before:auto}
 body[data-print-only="mock-a"] #mock-a{display:block!important;break-before:auto}
 body[data-print-only="mock-b"] #mock-b{display:block!important;break-before:auto}
 body[data-print-only="mock-c"] #mock-c{display:block!important;break-before:auto}
 body[data-print-only="mock-d"] #mock-d{display:block!important;break-before:auto}
 body[data-print-only="mock-e"] #mock-e{display:block!important;break-before:auto}
 body[data-print-only="variants"] #variants{display:block!important;break-before:auto}
 .sec-head{border-color:#333}
 details{break-inside:avoid;padding:.35rem 0}
 .graph-box{border-color:#bbb;background:#fff;padding:1.5mm;break-inside:avoid}
 .graph-box svg{max-height:38mm;width:auto}
 .answer{background:#f7f7f7;border-left-color:#333}
}
"""

TEACHER_JS = """
(function () {
  'use strict';
  function printKey(target) {
    var scope = target === 'all-keys'
      ? document.querySelectorAll('section.key-section details')
      : document.querySelectorAll('#' + target + ' details');
    var prev = [];
    scope.forEach(function (d) { prev.push(d.open); d.open = true; });
    document.body.setAttribute('data-print-only', target);
    var cleaned = false;
    function cleanup() {
      if (cleaned) return;
      cleaned = true;
      document.body.removeAttribute('data-print-only');
      scope.forEach(function (d, i) { d.open = prev[i]; });
    }
    window.addEventListener('afterprint', cleanup, { once: true });
    window.print();
    setTimeout(cleanup, 1500);
  }
  document.querySelectorAll('[data-print-target]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      printKey(btn.getAttribute('data-print-target'));
    });
  });
  var expandBtn = document.getElementById('toggle-all-details');
  if (expandBtn) {
    var expanded = false;
    expandBtn.addEventListener('click', function () {
      expanded = !expanded;
      document.querySelectorAll('details').forEach(function (d) { d.open = expanded; });
      expandBtn.textContent = expanded ? '全部收起' : '全部展开';
    });
  }
})();
"""


def teacher_page():
    plan = "".join("<li><b>%s</b>　%s</li>" % (escape(t), md(d)) for t, d in PLAN)

    def mock_block(key):
        mock = MOCKS[key]
        cells = "".join(
            '<div class="compact-cell"><b>%d. %s</b> · %s</div>' % (i + 1, LETTERS[q["answer"]], escape(q["topic"]))
            for i, q in enumerate(mock["questions"])
        )
        details = "".join(
            "<details><summary>第 %d 题 · %s · 答案 %s</summary><p>%s</p>%s<div class=\"answer\">%s</div></details>"
            % (i + 1, escape(q["topic"]), LETTERS[q["answer"]], md(q["q"]),
               render_graph_svg(q["graph"]) if q.get("graph") else "", md(q["explain"]))
            for i, q in enumerate(mock["questions"])
        )
        written = ""
        for w in mock["written"]:
            points = "".join("<li>%s</li>" % md(k) for k in WRITTEN_KEYS[w["id"]])
            graph_html = render_graph_svg(w["graph"]) if w.get("graph") else ""
            written += (
                "<details open><summary>%s · %s · 20 分 · 分步采分点</summary>%s<div class=\"prompt\">%s</div><ol class=\"answer key\">%s</ol></details>"
                % (escape(w["title"]), escape(w["topic"]), graph_html, md_html(w["prompt"]), points)
            )
        return (
            "<section class=\"key-section\" id=\"mock-%s\">"
            "<div class=\"sec-head\"><h2>%s · 参考作答与分步评分</h2><span>%s · 单选 40 分 + 问答 60 分</span>"
            "<button type=\"button\" class=\"secondary\" data-print-target=\"mock-%s\">打印本卷答案</button></div>"
            "<p class=\"subhead\"><b>单选答案速查（每题 4 分）</b></p><div class=\"compact-grid\">%s</div>"
            "<p class=\"subhead\"><b>单选逐题解析</b></p>%s"
            "<p class=\"subhead\"><b>问答分步采分点（学生只写结论不得满分，每步依据都要有）</b></p>%s</section>"
            % (key, escape(mock["title"]), escape(mock["subtitle"]), key, cells, details, written)
        )

    def variants_block():
        out = ""
        for module in VARIANTS:
            items = ""
            for i, entry in enumerate(module["questions"]):
                text = entry[1]
                graph_html = render_graph_svg(entry[2]) if len(entry) > 2 else ""
                items += (
                    "<details open><summary>第 %d 题</summary><p>%s</p>%s<div class=\"answer\">%s</div></details>"
                    % (i + 1, md(text), graph_html, md(module["answers"][i]))
                )
            out += "<details open><summary>%s</summary><p><b>讲评锦囊</b>：%s</p>%s</details>" % (
                escape(module["title"]), md(module["tip"]), items
            )
        return out

    stats_rows = "".join(
        "<tr><td>%s</td>%s</tr>" % (name, "".join("<td></td>" for _ in range(5)))
        for name in [
            "语义网络与三要素",
            "谓词逻辑与量词",
            "产生式与数值边界",
            "正/反向推理与冲突",
            "盲目与启发式搜索",
            "人工智能伦理",
        ]
    )
    mocks_sections = "".join(mock_block(k) for k in MOCK_ORDER)
    body = """
<header><div>
  <p>2026 人工智能素养提升实践活动 · 初中组 · 市赛 · 教师用（可按卷打印）</p>
  <h1>知识工程 · 市赛 5 套卷参考作答与分步评分</h1>
  <p>配套学生页 <a href="../市赛冲刺.html">市赛冲刺.html</a> · 比赛日期 2026-12-12 · 明确不考框架表示</p>
</div></header>
<div class="topbar"><div class="inner">
  <a href="#plan">冲刺安排</a>
  <a href="#mock-a">卷 A 答案</a><a href="#mock-b">卷 B 答案</a><a href="#mock-c">卷 C 答案</a><a href="#mock-d">卷 D 答案</a><a href="#mock-e">卷 E 答案</a>
  <a href="#variants">变式 24 题答案</a><a href="#stats">失分统计表</a>
  <div class="actions">
    <button type="button" class="secondary" id="toggle-all-details">全部展开</button>
    <button type="button" class="secondary" data-print-target="variants">打印变式答案</button>
    <button type="button" data-print-target="all-keys">打印全部 5 卷答案</button>
  </div>
</div></div>
<main>
<section id="plan" class="screen-only">
  <div class="sec-head"><h2>冲刺推进建议与批改口径</h2><span>5 套模拟卷（A--E）+ 24 题变式</span></div>
  <ol>%s</ol>
  <p><b>批改口径</b>　单选每题 4 分；问答按分步采分点给分，结论对但缺少规则编号 / 搜索过程 / 理由说明的最多得该步一半。两套及以上在同一模块失分的，优先用变式训练定向补练。</p>
  <p><b>打印提示</b>　点顶栏「打印全部 5 卷答案」或每套卷右上角「打印本卷答案」，打印时自动展开全部单选解析与问答采分点，并按卷独立分页。</p>
</section>
%s
<section id="variants">
  <div class="sec-head"><h2>分模块变式训练 · 参考作答（24 题）</h2><span>6 个模块 × 4 题 · 逻辑等价表述同样给分</span>
  <button type="button" class="secondary" data-print-target="variants">打印变式答案</button></div>
  %s
</section>
<section id="stats" class="screen-only">
  <div class="sec-head"><h2>5 卷匿名失分统计表</h2><span>仅登记学号/代号，汇总进 project.md，不放真实姓名</span></div>
  <table><tr><th>模块</th><th>卷 A 失分</th><th>卷 B 失分</th><th>卷 C 失分</th><th>卷 D 失分</th><th>卷 E 失分</th></tr>%s</table>
</section>
</main>
""" % (plan, mocks_sections, variants_block(), stats_rows)
    return (
        "<!doctype html>\n<html lang=\"zh-CN\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        "<title>知识工程 · 市赛 5 套卷参考作答</title>\n<style>%s</style>\n</head>\n<body>%s\n<script>%s</script>\n</body>\n</html>\n"
        % (TEACHER_CSS, body, TEACHER_JS)
    )


# ---------------------------------------------------------------------------
# 四、算法重算与全面自检
# ---------------------------------------------------------------------------
def normalize(text):
    return "".join(ch for ch in unicodedata.normalize("NFKC", text).casefold() if ch.isalnum())


def graph_unweighted(graph_id):
    return {u: [v for v, _ in nbrs] for u, nbrs in GRAPHS[graph_id]["adj"].items()}


def dfs(adj, start, stop=None):
    order, seen, parents = [], set(), {start: None}
    stack = [(start, None)]
    while stack:
        node, parent = stack.pop()
        if node in seen:
            continue
        seen.add(node)
        parents[node] = parent
        order.append(node)
        if node == stop:
            break
        for child in reversed(adj[node]):
            if child not in seen:
                stack.append((child, node))
    return order, parents


def bfs(adj, start, stop=None):
    order, seen, parents, queue = [], {start}, {start: None}, [start]
    head = 0
    while head < len(queue):
        node = queue[head]
        head += 1
        order.append(node)
        if node == stop:
            break
        for child in adj[node]:
            if child not in seen:
                seen.add(child)
                parents[child] = node
                queue.append(child)
    return order, parents


def route(parents, target):
    path, node = [], target
    while node is not None:
        path.append(node)
        node = parents[node]
    return list(reversed(path))


def route_cost(graph_id, path):
    adj = GRAPHS[graph_id]["adj"]
    total = 0
    for u, v in zip(path, path[1:]):
        w = next(weight for nbr, weight in adj[u] if nbr == v)
        total += w
    return total


def greedy_best_first(graph_id):
    g = GRAPHS[graph_id]
    start, goal, h_map = g["start"], g["goal"], g["h"]
    pq = [(h_map[start], 0, start, None)]
    seq = 1
    closed = set()
    order, parents = [], {}
    while pq:
        _, _, u, parent = heapq.heappop(pq)
        if u in closed:
            continue
        closed.add(u)
        parents[u] = parent
        order.append(u)
        if u == goal:
            break
        for v, _ in g["adj"][u]:
            if v not in closed:
                heapq.heappush(pq, (h_map[v], seq, v, u))
                seq += 1
    p = route(parents, goal)
    return order, p, route_cost(graph_id, p)


def astar(graph_id):
    g = GRAPHS[graph_id]
    start, goal, h_map = g["start"], g["goal"], g["h"]
    best_g = {start: 0}
    parents = {start: None}
    pq = [(h_map[start], 0, start)]
    seq = 1
    closed = set()
    order = []
    while pq:
        f_val, _, u = heapq.heappop(pq)
        if u in closed:
            continue
        if f_val > best_g[u] + h_map[u]:
            continue
        closed.add(u)
        order.append(u)
        if u == goal:
            break
        for v, w in g["adj"][u]:
            if v in closed:
                continue
            ng = best_g[u] + w
            if ng < best_g.get(v, 10**9):
                best_g[v] = ng
                parents[v] = u
                heapq.heappush(pq, (ng + h_map[v], seq, v))
                seq += 1
    p = route(parents, goal)
    return order, p, best_g[goal]


def selftest():
    assert tuple(MOCKS.keys()) == MOCK_ORDER and len(MOCK_ORDER) == 5, "must have 5 mocks a..e"
    ids = []
    prompts = []
    # 超纲词守卫（框架表示已明确剔除）
    banned_terms = ("框架", "槽值", "子框架", "侧面")

    for key in MOCK_ORDER:
        mock = MOCKS[key]
        assert len(mock["questions"]) == 10, key
        assert len(mock["written"]) == 3, key
        letters = []
        for q in mock["questions"]:
            assert len(q["options"]) == 4 and 0 <= q["answer"] <= 3, q["id"]
            assert q["explain"], q["id"]
            for term in banned_terms:
                assert term not in q["q"] and all(term not in o for o in q["options"]), (q["id"], term)
            letters.append(LETTERS[q["answer"]])
            ids.append(q["id"])
            prompts.append(q["q"])
        for w in mock["written"]:
            sub_questions = sum(w["prompt"].count(mark) for mark in "①②③④")
            assert w["id"] in WRITTEN_KEYS and len(WRITTEN_KEYS[w["id"]]) == sub_questions, w["id"]
            for term in banned_terms:
                assert term not in w["prompt"], (w["id"], term)
            ids.append(w["id"])
            prompts.append(w["prompt"])
        counts = {L: letters.count(L) for L in LETTERS}
        assert all(2 <= n <= 3 for n in counts.values()), (key, counts)
        assert all(a != b for a, b in zip(letters, letters[1:])), (key, letters)

    assert len(VARIANTS) == 6
    for module in VARIANTS:
        assert len(module["questions"]) == 4 and len(module["answers"]) == 4, module["id"]
        for entry in module["questions"]:
            qid, text = entry[0], entry[1]
            for term in banned_terms:
                assert term not in text, (qid, term)
            ids.append(qid)
            prompts.append(text)

    assert len(ids) == len(set(ids)), "duplicate ids"
    normalized = {normalize(p) for p in prompts}
    assert len(normalized) == len(prompts), "duplicate prompts inside sprint"

    # 与已有课程与题库零重合
    course = json.loads((SRC / "lesson-course.json").read_text(encoding="utf-8"))
    bank = json.loads((SRC / "practice-bank.json").read_text(encoding="utf-8"))
    existing = [q["question"] for q in course["exam"]["questions"]] + [w["prompt"] for w in course["exam"]["written"]]
    for module in course["modules"]:
        for component in module["components"]:
            if component["type"] == "mcq-quiz":
                existing.append(component["question"])
            elif component["type"] == "worksheet":
                existing.extend(field["prompt"] for field in component["fields"])
    for group in bank:
        for q in group["questions"]:
            existing.append(q.get("question") or q.get("prompt"))
    overlap = normalized & {normalize(p) for p in existing}
    assert not overlap, "prompts overlap with existing course: %s" % overlap

    # 全部搜索题算法重算校验（盲目 DFS/BFS + 贪心 + A*）
    order, parents = bfs(graph_unweighted("a9"), "A")
    assert order == ["A", "B", "C", "D", "E", "F"] and parents["D"] == "B" and parents["E"] == "C"

    assert astar("b9") == (["S", "B", "G"], ["S", "B", "G"], 7)

    assert dfs(graph_unweighted("c9"), "A")[0] == ["A", "B", "D", "E", "C"]

    order, parents = bfs(graph_unweighted("e9"), "A", "F")
    assert order == ["A", "C", "B", "D", "E", "F"] and parents["E"] == "C" and parents["F"] == "D"

    # aw3：有环图 DFS & BFS
    order, parents = dfs(graph_unweighted("aw3"), "A", "F")
    assert order == ["A", "B", "D", "E", "F"] and route(parents, "F") == ["A", "B", "E", "F"]
    order, parents = bfs(graph_unweighted("aw3"), "A", "F")
    assert order == ["A", "B", "C", "D", "E", "F"] and parents["F"] == "C" and route(parents, "F") == ["A", "C", "F"]
    tree_edges = {(p, c) for c, p in parents.items() if p is not None}
    all_edges = {(u, v) for u, vs in graph_unweighted("aw3").items() for v in vs}
    assert all_edges - tree_edges == {("C", "E"), ("D", "A"), ("E", "F")}

    # bw3：贪心 vs A*
    assert greedy_best_first("bw3") == (["A", "B", "D", "G"], ["A", "B", "D", "G"], 12)
    assert astar("bw3") == (["A", "C", "E", "G"], ["A", "C", "E", "G"], 8)

    # cw3：BFS、改序、删边
    adj_cw3 = graph_unweighted("cw3")
    order, parents = bfs(adj_cw3, "A", "G")
    assert order == ["A", "B", "C", "D", "E", "F", "G"] and parents["G"] == "D" and route(parents, "G") == ["A", "B", "D", "G"]
    tree_edges = {(p, c) for c, p in parents.items() if p is not None}
    all_edges = {(u, v) for u, vs in adj_cw3.items() for v in vs}
    assert all_edges - tree_edges == {("C", "E"), ("E", "G"), ("F", "G")}
    reordered = dict(adj_cw3, A=["C", "B"])
    order, parents = bfs(reordered, "A", "G")
    assert parents["G"] == "E" and route(parents, "G") == ["A", "C", "E", "G"]
    trimmed = dict(adj_cw3, B=["E"])
    order, parents = bfs(trimmed, "A", "G")
    assert order == ["A", "B", "C", "E", "F", "G"] and route(parents, "G") == ["A", "B", "E", "G"]

    # dw3：无权 BFS vs 带权 A*
    order, parents = bfs(graph_unweighted("dw3"), "S", "G")
    assert order == ["S", "A", "B", "G"] and route(parents, "G") == ["S", "A", "G"] and route_cost("dw3", ["S", "A", "G"]) == 13
    assert astar("dw3") == (["S", "B", "C", "D", "G"], ["S", "B", "C", "D", "G"], 8)

    # ew3：有环 DFS + 带权 A*
    order, parents = dfs(graph_unweighted("ew3"), "S", "G")
    assert order == ["S", "B", "D", "G"] and route(parents, "G") == ["S", "B", "D", "G"]
    assert astar("ew3") == (["S", "B", "D", "G"], ["S", "B", "D", "G"], 8)

    # 变式图重算
    assert dfs(graph_unweighted("v4-1"), "A")[0] == ["A", "B", "C", "D"]
    assert bfs(graph_unweighted("v4-1"), "A")[0] == ["A", "B", "C", "D"]
    order, parents = bfs(graph_unweighted("v4-2"), "A")
    assert order == ["A", "B", "C", "D", "E"] and parents["E"] == "B" and dfs(graph_unweighted("v4-2"), "A")[0] == ["A", "B", "E", "C", "D"]
    assert dfs(graph_unweighted("v4-3"), "A")[0] == ["A", "B", "C", "D"]
    assert route(bfs(graph_unweighted("v4-4"), "A", "F")[1], "F") == ["A", "B", "F"]
    assert route(dfs(graph_unweighted("v4-4"), "A", "F")[1], "F") == ["A", "C", "D", "F"]
    assert astar("v5-2") == (["S", "B", "D", "G"], ["S", "B", "D", "G"], 7)
    assert greedy_best_first("v5-3") == (["S", "A", "C", "G"], ["S", "A", "C", "G"], 11)
    assert astar("v5-3") == (["S", "B", "D", "G"], ["S", "B", "D", "G"], 7)
    assert greedy_best_first("v5-4") == (["S", "A", "G"], ["S", "A", "G"], 10)
    assert astar("v5-4") == (["S", "B", "C", "G"], ["S", "B", "C", "G"], 7)

    # 生成并校验离线 / ES2017 / 零答案泄露
    student = student_page()
    teacher = teacher_page()
    for page_name, html in (("student", student), ("teacher", teacher)):
        for forbidden in ("http://", "https://", "<script src", "<link "):
            assert forbidden not in html, (page_name, forbidden)
    for js_code in (JS, TEACHER_JS):
        for es_bad in ("?.", "??", ".flat(", "Object.fromEntries"):
            assert es_bad not in js_code, es_bad
    student_text = normalize(student)
    for key in WRITTEN_KEYS.values():
        for step in key:
            assert normalize(step)[:18] not in student_text, "written key leaked into student page: %s" % step[:24]
    for module in VARIANTS:
        for answer in module["answers"]:
            assert normalize(answer)[:18] not in student_text, "variant answer leaked into student page: %s" % answer[:24]
    assert student.count("<fieldset") == 50
    assert student.count('class="sheet mock-sheet"') == 5
    assert teacher.count('class="key-section"') == 5
    return student, teacher


def main():
    parser = argparse.ArgumentParser(description="生成知识工程市赛冲刺页（提纲 + 5 套卷 + 24 道变式）与教师答案页。")
    parser.add_argument("--selftest", action="store_true", help="只做结构、查重、算法重算与安全自检，不写文件")
    args = parser.parse_args()
    student, teacher = selftest()
    print("selftest ok: 5 mocks x (10 mcq + 3 written), %d variant questions, %d SVG graphs verified."
          % (sum(len(m["questions"]) for m in VARIANTS), len(GRAPHS)))
    if not args.selftest:
        OUT_TEACHER.parent.mkdir(parents=True, exist_ok=True)
        OUT_STUDENT.write_text(student, encoding="utf-8")
        OUT_TEACHER.write_text(teacher, encoding="utf-8")
        print("written:", OUT_STUDENT)
        print("written:", OUT_TEACHER)


if __name__ == "__main__":
    main()
