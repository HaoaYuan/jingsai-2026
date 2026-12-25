"""从 contests/factorization/content/大数分解.html 提取纯中文流程图与全部核心代码，排版生成 6 页（3 张双面 A4）学生自学 PDF。

页面结构：
- P1（纸1正）：纯中文流程图、四种国标符号与四步手绘口诀
- P2（纸1反）：简拼速查 + 核心源码（上）：导入、fj_ps 朴素、fj_6k 主力（1-43 行）
- P3（纸2正）：核心源码（下）：fj_fm 费马、主程序统计（44-71 行）+ 4 条必背防坑底线
- P4（纸2反）：多维提取 4 大高频变式积木 + 任务二规范对照实验脚本
- P5（纸3正）：纸笔默写自测（上）：fj_ps + fj_6k（空 1-4）
- P6（纸3反）：纸笔默写自测（下）：fj_fm + 主程序（空 5-8）+ 自测打分栏 + 考场 3 条守则

用法：python -X utf8 "contests/factorization/src/生成流程图与代码PDF.py"
输出：contests/factorization/content/大数分解_流程图与代码速记.pdf
"""
import html as html_lib
import re
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1] / "content"
SRC_HTML = ROOT / ""大数分解.html"
OUT_PDF = ROOT / ""大数分解_流程图与代码速记.pdf"

# 8 处考场必背关键语句（用于 P2/P3 高亮与 P5/P6 纸笔默写挖空）
CLOZE_TARGETS = [
    ("while n % 2 == 0:", "用 while 彻底榨干因数 2"),
    ("while d * d <= n:", "试到平方根就停，必须带等号 <="),
    ("d = d + 6", "6 列座位表每次加 6 跳下一行"),
    ("if n > 1:", "收尾：剩下的数大于 1"),
    ("cha = a * a - n", "费马平方差：算差值 a² - n"),
    ("if b * b == cha:", "验算是否正好凑成完全平方数"),
    ("return a - b, a + b, cs", "套平方差公式返回两因数与步数"),
    ("bt = sorted(set(ys))", "去重并从小到大排序"),
]


def extract_from_source(raw: str):
    """直接从大数分解.html 单源提取流程图 SVG、核心源码行、变式积木与对照实验脚本。"""
    svg_m = re.search(r'(<svg class="flow-svg"[\s\S]*?</svg>)', raw)
    if not svg_m:
        raise RuntimeError("未在源 HTML 中找到 flow-svg 流程图")
    flow_svg = svg_m.group(1)

    rows_block_m = re.search(r"var CODE_ROWS\s*=\s*\[([\s\S]*?)\n\s*\];", raw)
    if not rows_block_m:
        raise RuntimeError("未在源 HTML 中找到 CODE_ROWS")
    row_pat = re.compile(
        r'\{\s*mod:\s*"([^"]+)",\s*src:\s*"((?:\\.|[^"\\])*)",\s*cmt:\s*"((?:\\.|[^"\\])*)",\s*note:\s*"((?:\\.|[^"\\])*)"\s*\}'
    )
    code_rows = []
    for m in row_pat.finditer(rows_block_m.group(1)):
        def unesc(s: str) -> str:
            return s.replace('\\"', '"').replace("\\\\", "\\")
        code_rows.append({
            "mod": m.group(1),
            "src": unesc(m.group(2)),
            "cmt": unesc(m.group(3)),
            "note": unesc(m.group(4)),
        })
    if len(code_rows) < 60:
        raise RuntimeError(f"提取到的 CODE_ROWS 数量异常：{len(code_rows)}")

    variants = []
    for vid, title, kw, out in [
        ("varCodeA", "变式 A · 统计质因数指数（标准分解式）", "题面关键词：「每个质因数出现几次」「写成幂的乘积形式」",
         "n=360 实测：频次 {2: 3, 3: 2, 5: 1}  分解式：2^3 × 3^2 × 5^1"),
        ("varCodeB", "变式 B · 求全部因数（含 1、合数因数与自身）", "题面关键词：「列出所有正因数」「求因数个数 / 真因数和」",
         "n=360 实测：共 24 个 → [1, 2, 3, 4, 5, 6, 8, 9, 10, ..., 180, 360]"),
        ("varCodeC", "变式 C · 按奇偶 / 位数筛选与求和", "题面关键词：「提取奇数因数」「筛出两位数因数并求和」",
         "n=360 实测：奇数全因数 [1, 3, 5, 9, 15, 45]  总和：78"),
        ("varCodeD", "变式 D · 批量处理一组数并找极值", "题面关键词：「给定一批数字」「统计质数个数 / 找最大质因数归属」",
         "实测：质数 [37]  最大质因数归属 37 → 37（已防 n=1 空列表报错）"),
    ]:
        cm = re.search(rf'<pre class="code-sheet mono" id="{vid}">([\s\S]*?)</pre>', raw)
        if not cm:
            raise RuntimeError(f"未找到变式代码块 {vid}")
        variants.append((title, kw, html_lib.unescape(cm.group(1)).strip(), out))

    bm = re.search(r'<pre class="code-sheet mono" id="benchCodeBox">([\s\S]*?)</pre>', raw)
    if not bm:
        raise RuntimeError("未找到 benchCodeBox 实验脚本")
    bench_code = html_lib.unescape(bm.group(1)).strip()

    return flow_svg, code_rows, variants, bench_code


def build_cloze_lookup(code_rows):
    lookup = {}
    used = set()
    for idx, r in enumerate(code_rows):
        trimmed = r["src"].strip()
        for ti, (match_str, hint) in enumerate(CLOZE_TARGETS):
            if ti not in used and trimmed == match_str:
                lookup[idx] = (ti + 1, match_str, hint)
                used.add(ti)
    return lookup


def find_section_starts(code_rows):
    """按实际语句定位五个分组起点，避免行号错位。"""
    starts = {}
    for idx, r in enumerate(code_rows):
        s = r["src"].strip()
        if idx == 0:
            starts[idx] = "0. 导入标准库（仅限 Python 3.10+ 标准内置库）"
        elif s.startswith("def fj_ps("):
            starts[idx] = "1. 函数 fj_ps(n) · 朴素试除对照组（从 2 挨个试，O(n) 基准）"
        elif s.startswith("def fj_6k("):
            starts[idx] = "2. 函数 fj_6k(n) · 比赛主力（除尽 2 和 3 + 6k±1 到平方根 + 收尾）"
        elif s.startswith("def fj_fm("):
            starts[idx] = "3. 函数 fj_fm(n) · 费马平方差拆解（专攻两因数接近的奇合数）"
        elif s.startswith("n = int(input("):
            starts[idx] = "4. 主程序 · 高精度计时与多维统计输出"
    return starts


def render_code_slice(code_rows, start_idx, end_idx, cloze_lookup, section_starts, cloze_mode=False):
    """渲染指定行区间的代码表（表格排版，代码与注释绝不重叠）。"""
    rows_html = []
    for idx in range(start_idx, end_idx):
        r = code_rows[idx]
        if idx in section_starts:
            rows_html.append(
                f'<tr class="sec-row"><td colspan="3">{html_lib.escape(section_starts[idx])}</td></tr>'
            )
        ln = idx + 1
        src = r["src"]
        cmt = r["cmt"]
        if cloze_mode and idx in cloze_lookup:
            num, _ans, hint = cloze_lookup[idx]
            indent = src[:len(src) - len(src.lstrip(" "))]
            rows_html.append(
                f'<tr class="is-cloze">'
                f'<td class="ln">{ln}</td>'
                f'<td class="src">{html_lib.escape(indent)}<span class="blank-slot">（空 {num}）___________________________</span></td>'
                f'<td class="cmt">提示：{html_lib.escape(hint)}</td>'
                f'</tr>'
            )
        else:
            is_key = (not cloze_mode) and (idx in cloze_lookup)
            cls = ' class="is-key"' if is_key else ""
            badge = f' [必背{cloze_lookup[idx][0]}]' if is_key else ""
            rows_html.append(
                f'<tr{cls}>'
                f'<td class="ln">{ln}</td>'
                f'<td class="src">{html_lib.escape(src)}</td>'
                f'<td class="cmt">{html_lib.escape(cmt)}{html_lib.escape(badge)}</td>'
                f'</tr>'
            )
    return '<table class="code-tbl"><tbody>\n' + "\n".join(rows_html) + "\n</tbody></table>"


def build_html(flow_svg, code_rows, variants, bench_code):
    cloze_lookup = build_cloze_lookup(code_rows)
    section_starts = find_section_starts(code_rows)
    # 精准切分点：从 def fj_fm(...) 处分为上半（1..43 行）与下半（44..71 行）
    split_idx = next(i for i, r in enumerate(code_rows) if r["src"].strip().startswith("def fj_fm("))

    full_top = render_code_slice(code_rows, 0, split_idx, cloze_lookup, section_starts, cloze_mode=False)
    full_bot = render_code_slice(code_rows, split_idx, len(code_rows), cloze_lookup, section_starts, cloze_mode=False)
    cloze_top = render_code_slice(code_rows, 0, split_idx, cloze_lookup, section_starts, cloze_mode=True)
    cloze_bot = render_code_slice(code_rows, split_idx, len(code_rows), cloze_lookup, section_starts, cloze_mode=True)

    variant_cards = []
    for title, kw, code, out in variants:
        variant_cards.append(f"""
        <div class="v-card">
          <div class="v-title">{html_lib.escape(title)}</div>
          <div class="v-kw">{html_lib.escape(kw)}</div>
          <pre class="v-code">{html_lib.escape(code)}</pre>
          <div class="v-out">{html_lib.escape(out)}</div>
        </div>""")
    variants_html = "\n".join(variant_cards)

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>2026 大数分解 · 流程图与核心代码速记手册</title>
<style>
  @page {{
    size: A4 portrait;
    margin: 9mm 11mm 10mm 11mm;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    color: #1a1917;
    background: #ffffff;
    font-family: "Microsoft YaHei", "PingFang SC", "SimHei", sans-serif;
    font-size: 9pt;
    line-height: 1.42;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  .page {{
    min-height: 274mm;
    display: flex;
    flex-direction: column;
    page-break-after: always;
    break-after: page;
  }}
  .page:last-child {{
    page-break-after: auto;
    break-after: auto;
  }}

  /* 页眉 */
  .doc-head {{
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    border-bottom: 2px solid #1a1917;
    padding-bottom: 2mm;
    margin-bottom: 2.8mm;
  }}
  .doc-title {{ font-size: 14pt; font-weight: 700; letter-spacing: 0.3px; }}
  .doc-sub {{ font-size: 8.2pt; color: #57534e; margin-top: 0.8mm; }}
  .student-meta {{ font-size: 8.6pt; color: #1a1917; white-space: nowrap; }}

  .page-head {{
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    border-bottom: 1.8px solid #1a1917;
    padding-bottom: 1.5mm;
    margin-bottom: 2.6mm;
  }}
  .page-head h2 {{ margin: 0; font-size: 11.4pt; font-weight: 700; }}
  .page-head span {{ font-size: 8pt; color: #57534e; }}

  /* P1 流程图 */
  .p1-top {{
    display: grid;
    grid-template-columns: 1fr 1.25fr;
    gap: 3mm;
    margin-bottom: 2.8mm;
  }}
  .box {{
    border: 1px solid #d4cfc5;
    border-radius: 4px;
    padding: 2.4mm 3mm;
    background: #faf9f6;
  }}
  .box-title {{
    font-size: 9pt;
    font-weight: 700;
    margin: 0 0 1.6mm;
    color: #1a1917;
    border-left: 3px solid #1d4ed8;
    padding-left: 2mm;
  }}
  .sym-grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 1.8mm; }}
  .sym-item {{
    background: #ffffff;
    border: 1px solid #ddd8ce;
    border-radius: 3px;
    padding: 1.3mm;
    text-align: center;
  }}
  .sym-name {{ font-size: 7.8pt; font-weight: 700; margin-top: 0.5mm; }}
  .sym-use {{ font-size: 7.2pt; color: #57534e; }}

  .step-list {{ margin: 0; padding-left: 4mm; font-size: 8.1pt; line-height: 1.44; }}
  .step-list li {{ margin-bottom: 1mm; }}
  .step-list li:last-child {{ margin-bottom: 0; }}
  .step-list strong {{ color: #1d4ed8; }}

  .flow-wrap {{
    flex: 1;
    border: 1px solid #cfc9be;
    border-radius: 5px;
    padding: 2.5mm 3mm 2mm;
    background: #ffffff;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .flow-svg {{
    width: auto;
    height: 184mm;
    max-width: 100%;
    display: block;
    margin: 0 auto;
  }}
  .flow-note {{
    font-size: 8pt;
    color: #57534e;
    border-top: 1px dashed #d4cfc5;
    padding-top: 1.4mm;
  }}

  /* 拼音速查表 */
  .pinyin-tbl {{
    width: 100%;
    border-collapse: collapse;
    font-family: Consolas, "Microsoft YaHei", monospace;
    font-size: 8.1pt;
    margin-bottom: 2.6mm;
  }}
  .pinyin-tbl td {{
    border: 1px solid #d4cfc5;
    padding: 1.2mm 2mm;
    background: #f6f4ef;
  }}
  .pinyin-tbl strong {{ color: #1d4ed8; }}

  /* 代码表：表格列排版，绝不重叠 */
  .code-tbl {{
    width: 100%;
    border-collapse: collapse;
    border: 1px solid #cfc9be;
    background: #ffffff;
    font-size: 7.65pt;
    line-height: 1.3;
  }}
  .code-tbl td {{
    padding: 0.44mm 1.8mm;
    border-bottom: 0.4px solid #eeeae2;
    vertical-align: baseline;
  }}
  .code-tbl tr:nth-child(even) td {{ background: #fcfbf9; }}
  .code-tbl tr.sec-row td {{
    background: #1a1917 !important;
    color: #ffffff !important;
    font-family: "Microsoft YaHei", sans-serif;
    font-size: 7.8pt;
    font-weight: 700;
    padding: 0.8mm 2.4mm;
    border: none;
  }}
  .code-tbl td.ln {{
    width: 7mm;
    text-align: right;
    color: #8a847a;
    font-family: Consolas, monospace;
    font-size: 7.3pt;
    padding-right: 2mm;
    border-right: 0.5px solid #e6e2da;
  }}
  .code-tbl td.src {{
    font-family: Consolas, "Cascadia Code", "Microsoft YaHei", monospace;
    font-weight: 600;
    color: #1a1917;
    white-space: pre;
    padding-left: 2.2mm;
    padding-right: 2.5mm;
  }}
  .code-tbl td.cmt {{
    font-family: "Microsoft YaHei", sans-serif;
    font-size: 7.4pt;
    color: #4b5563;
    white-space: nowrap;
  }}
  /* 第 70/71 行较长时自动允许注释折行，零重叠 */
  .code-tbl.compact-src td.src {{ font-size: 7.35pt; }}
  .code-tbl.compact-src td.cmt {{ white-space: normal; font-size: 7.25pt; }}

  .code-tbl tr.is-key td {{ background: #eff6ff !important; }}
  .code-tbl tr.is-key td.ln {{ border-left: 2.8px solid #1d4ed8; color: #1d4ed8; font-weight: 700; }}
  .code-tbl tr.is-key td.cmt {{ color: #1e40af; font-weight: 700; }}

  .code-tbl tr.is-cloze td {{
    background: #fefce8 !important;
    padding-top: 1.05mm;
    padding-bottom: 1.05mm;
  }}
  .code-tbl tr.is-cloze td.ln {{ border-left: 2.8px solid #b45309; color: #b45309; font-weight: 700; }}
  .code-tbl tr.is-cloze td.cmt {{ color: #92400e; font-weight: 700; }}
  .blank-slot {{ color: #b45309; font-weight: 700; }}

  .legend-bar {{
    margin-top: 2mm;
    font-size: 8pt;
    color: #57534e;
    display: flex;
    justify-content: space-between;
  }}
  .legend-tag {{
    display: inline-block;
    background: #eff6ff;
    border-left: 2.8px solid #1d4ed8;
    padding: 0 2mm;
    color: #1e40af;
    font-weight: 700;
  }}

  /* P3 下半页防坑底线 + 考场速记 */
  .pitfall-box {{
    margin-top: 3.5mm;
    border: 1px solid #d4cfc5;
    border-left: 4px solid #c23426;
    border-radius: 4px;
    padding: 2.6mm 3.2mm;
    background: #fef2f2;
    font-size: 8.3pt;
    line-height: 1.52;
  }}
  .pitfall-box h3 {{ margin: 0 0 1.4mm; font-size: 9.2pt; color: #991b1b; }}
  .pitfall-box ul {{ margin: 0; padding-left: 4.5mm; }}
  .pitfall-box li {{ margin-bottom: 1.1mm; }}
  .pitfall-box li:last-child {{ margin-bottom: 0; }}
  .pitfall-box strong {{ color: #7f1d1d; }}

  .rules-box {{
    margin-top: 3.5mm;
    border: 1px solid #d4cfc5;
    border-left: 4px solid #1a1917;
    border-radius: 4px;
    padding: 2.6mm 3.2mm;
    background: #f6f4ef;
    font-size: 8.3pt;
    line-height: 1.52;
  }}
  .rules-box h3 {{ margin: 0 0 1.4mm; font-size: 9.2pt; color: #1a1917; }}
  .rules-box ol {{ margin: 0; padding-left: 4.5mm; }}
  .rules-box li {{ margin-bottom: 1.1mm; }}
  .rules-box li:last-child {{ margin-bottom: 0; }}

  .self-check {{
    margin-top: 3.5mm;
    border: 1px dashed #b45309;
    border-radius: 4px;
    padding: 2.6mm 3.2mm;
    background: #fffbeb;
    font-size: 8.5pt;
    line-height: 1.65;
  }}

  /* P4 变式积木与对照实验 */
  .v-grid {{
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 2.4mm;
    margin-bottom: 2.6mm;
  }}
  .v-card {{
    border: 1px solid #cfc9be;
    border-radius: 4px;
    padding: 2mm 2.5mm;
    background: #faf9f6;
    display: flex;
    flex-direction: column;
    gap: 1.1mm;
  }}
  .v-title {{ font-size: 8.8pt; font-weight: 700; color: #1a1917; }}
  .v-kw {{ font-size: 7.4pt; color: #57534e; }}
  .v-code {{
    margin: 0;
    background: #ffffff;
    border: 1px solid #ddd8ce;
    border-radius: 3px;
    padding: 1.5mm 1.9mm;
    font-family: Consolas, "Cascadia Code", "Microsoft YaHei", monospace;
    font-size: 7.15pt;
    line-height: 1.38;
    color: #1a1917;
    white-space: pre-wrap;
    word-break: break-all;
  }}
  .v-out {{
    font-family: Consolas, "Microsoft YaHei", monospace;
    font-size: 7.1pt;
    color: #15803d;
    background: #ecfdf5;
    border: 1px solid #bbf7d0;
    border-radius: 3px;
    padding: 0.9mm 1.8mm;
    margin-top: auto;
  }}

  .bench-box {{
    border: 1px solid #cfc9be;
    border-radius: 4px;
    padding: 2.2mm 2.8mm;
    background: #faf9f6;
  }}
  .bench-note {{
    font-size: 7.5pt;
    color: #57534e;
    margin-bottom: 1.4mm;
    line-height: 1.4;
  }}
  .bench-code {{
    margin: 0;
    background: #ffffff;
    border: 1px solid #ddd8ce;
    border-radius: 3px;
    padding: 1.6mm 2mm;
    font-family: Consolas, "Cascadia Code", "Microsoft YaHei", monospace;
    font-size: 6.95pt;
    line-height: 1.36;
    white-space: pre-wrap;
    word-break: break-all;
  }}

  /* 固定在每页最底部的页脚 */
  .pg-foot {{
    margin-top: auto;
    display: flex;
    justify-content: space-between;
    font-size: 7.5pt;
    color: #8a847a;
    border-top: 0.6px solid #e2ddd4;
    padding-top: 1.2mm;
  }}
</style>
</head>
<body>

  <!-- ======================== 第 1 页：纯中文流程图 ======================== -->
  <section class="page">
    <div class="doc-head">
      <div>
        <div class="doc-title">2026 大数分解 · 流程图与核心代码速记手册</div>
        <div class="doc-sub">初中组三函数极简核心版 · 6 页（3 张双面 A4）· 含流程图、源码背诵、变式积木与独立默写纸</div>
      </div>
      <div class="student-meta">班级：___________　姓名：___________</div>
    </div>

    <div class="p1-top">
      <div class="box">
        <div class="box-title">四种国标流程图符号速查</div>
        <div class="sym-grid">
          <div class="sym-item">
            <svg width="78" height="22" viewBox="0 0 96 28">
              <rect x="4" y="2" width="88" height="24" rx="12" fill="#fff" stroke="#1a1917" stroke-width="1.6"/>
              <text x="48" y="18" text-anchor="middle" font-size="11" fill="#1a1917">开始 / 结束</text>
            </svg>
            <div class="sym-name">圆角矩形</div>
            <div class="sym-use">起点与终点</div>
          </div>
          <div class="sym-item">
            <svg width="78" height="22" viewBox="0 0 96 28">
              <polygon points="14,2 92,2 82,26 4,26" fill="#fff" stroke="#1a1917" stroke-width="1.6"/>
              <text x="48" y="18" text-anchor="middle" font-size="11" fill="#1a1917">输入 / 输出</text>
            </svg>
            <div class="sym-name">平行四边形</div>
            <div class="sym-use">读入与输出结果</div>
          </div>
          <div class="sym-item">
            <svg width="78" height="22" viewBox="0 0 96 28">
              <rect x="4" y="2" width="88" height="24" rx="2" fill="#fff" stroke="#1a1917" stroke-width="1.6"/>
              <text x="48" y="18" text-anchor="middle" font-size="11" fill="#1a1917">处理步骤</text>
            </svg>
            <div class="sym-name">直角矩形</div>
            <div class="sym-use">计算与统计动作</div>
          </div>
          <div class="sym-item">
            <svg width="78" height="22" viewBox="0 0 96 28">
              <polygon points="48,2 92,14 48,26 4,14" fill="#eff6ff" stroke="#1d4ed8" stroke-width="1.6"/>
              <text x="48" y="18" text-anchor="middle" font-size="11" fill="#1d4ed8">条件判断</text>
            </svg>
            <div class="sym-name">菱形</div>
            <div class="sym-use">必须标「是 / 否」</div>
          </div>
        </div>
      </div>

      <div class="box">
        <div class="box-title">四步手绘口诀（全程写中文，不抄英文代码）</div>
        <ol class="step-list">
          <li><strong>起点与读入：</strong>顶部画圆角矩形「开始」，向下连平行四边形「读入待分解整数」。</li>
          <li><strong>任务一·主力分解：</strong>蓝虚线框内依次画 3 个矩形：除尽 2 和 3 → 6 列座位表试除到平方根 → 若剩余数大于 1 收下最后质因数。</li>
          <li><strong>任务二·效率探究：</strong>灰虚线框内画菱形「两因数是否非常接近？」，标清「是（费马平方差）」与「否（对比朴素与 6k±1 耗时步数）」。</li>
          <li><strong>多维统计与输出：</strong>两支汇合进绿虚线框做去重、奇偶与最值统计，平行四边形输出结果，圆角矩形「结束」。</li>
        </ol>
      </div>
    </div>

    <div class="flow-wrap">
      {flow_svg}
      <div class="flow-note">
        <strong>画图提醒：</strong>考场 PPT 或手绘报告里，只需按上图画出纯中文逻辑框和三块虚线阶段框，严禁把 50 行 Python 源码整屏塞进流程图框里。
      </div>
    </div>

    <div class="pg-foot"><span>2026 大数分解 · 流程图与核心代码速记</span><span>第 1 页 / 共 6 页 · 纯中文流程图（纸 1 正面）</span></div>
  </section>

  <!-- ======================== 第 2 页：核心源码（上） ======================== -->
  <section class="page">
    <div class="page-head">
      <h2>二、核心源码背诵版（上）：朴素对照组 fj_ps + 主力分解 fj_6k</h2>
      <span>第 1--43 行 · 浅蓝条为必背核心语句</span>
    </div>

    <table class="pinyin-tbl">
      <tr>
        <td><strong>fj_ps</strong> 分解朴素</td>
        <td><strong>fj_6k</strong> 分解 6k±1</td>
        <td><strong>fj_fm</strong> 分解费马</td>
        <td><strong>jg</strong> 结果列表</td>
        <td><strong>cs</strong> 试除步数</td>
      </tr>
      <tr>
        <td><strong>cha</strong> 平方差值</td>
        <td><strong>ys</strong> 质因数列表</td>
        <td><strong>bt</strong> 去重不同因数</td>
        <td><strong>os / js</strong> 偶 / 奇质因数</td>
        <td><strong>t1 / t2</strong> 起止时间</td>
      </tr>
    </table>

    {full_top}

    <div class="legend-bar">
      <span><span class="legend-tag">浅蓝高亮 [必背1~4]</span> 对应第 5 页默写空 1--4，合上本页能写出即过关。</span>
      <span>接下一页：费马平方差 fj_fm + 主程序</span>
    </div>

    <div class="pg-foot"><span>2026 大数分解 · 流程图与核心代码速记</span><span>第 2 页 / 共 6 页 · 核心源码上（纸 1 反面）</span></div>
  </section>

  <!-- ======================== 第 3 页：核心源码（下）+ 防坑底线 ======================== -->
  <section class="page">
    <div class="page-head">
      <h2>三、核心源码背诵版（下）：费马平方差 fj_fm + 主程序统计</h2>
      <span>第 44--71 行 · 含回家复习必背防坑底线</span>
    </div>

    {full_bot.replace('class="code-tbl"', 'class="code-tbl compact-src"')}

    <div class="legend-bar">
      <span><span class="legend-tag">浅蓝高亮 [必背5~8]</span> 对应第 6 页默写空 5--8；严禁第三方库，仅用 math 与 time.perf_counter。</span>
      <span>完整 71 行三函数核心源码</span>
    </div>

    <div class="pitfall-box">
      <h3>回家复习 4 条必背防坑底线（写代码与评委答辩都必问）</h3>
      <ul>
        <li><strong>为什么用 while 不用 if？</strong>同一个质因数会重复出现（如 360 = 2×2×2×3×3×5）。用 while 把 2 和 3 彻底「榨干」后，合数 4、6、8 永远不可能混进质因数列表。</li>
        <li><strong>为什么停在 d * d &lt;= n？</strong>因数成对对称，小搭档必然不超过 √n。<strong>漏写等号</strong>会把完全平方数 49 误判成质数；<strong>漏写结尾 if n &gt; 1</strong> 会丢掉最后一个大质因数（如 14 除 2 剩 7）。</li>
        <li><strong>为什么 6k±1 留着 25、35 不会误判？</strong>循环从小到大试除，走到 25 之前，它的质因数 5 早已被 while 彻底除尽，剩余数绝不可能再被 25 整除。</li>
        <li><strong>费马法为什么必须拒收偶数？</strong>偶数的两个因数一奇一偶，平均数不是整数（如 6=2×3 平均 2.5），永远凑不出整数平方差，会死循环！进费马法前必除尽 2 且设步数上限。</li>
      </ul>
    </div>

    <div class="pg-foot"><span>2026 大数分解 · 流程图与核心代码速记</span><span>第 3 页 / 共 6 页 · 核心源码下与防坑（纸 2 正面）</span></div>
  </section>

  <!-- ======================== 第 4 页：4 大变式 + 任务二实验脚本 ======================== -->
  <section class="page">
    <div class="page-head">
      <h2>四、多维提取 4 大高频变式积木 + 任务二规范对照实验脚本</h2>
      <span>现场改题直接拼接在 fj_6k 后面运行</span>
    </div>

    <div class="v-grid">
      {variants_html}
    </div>

    <div class="bench-box">
      <div class="box-title" style="margin-bottom:1.4mm;">任务二规范对照实验脚本（接在 fj_ps / fj_6k / fj_fm 后运行，数据直接抄进 WPS 画图）</div>
      <div class="bench-note">
        <strong>控制变量 4 条红线：</strong>① 同一台电脑、同一批分层数据（小合数 / 近邻合数 / 五到六位大质数）；② 每组重复跑 5 次取平均耗时（ms）；③ 同时记录「试除步数」与「平均耗时」并用 assert 核对两算法结果一致；④ 费马法作为「近邻大合数创新点」单独加测展示。
      </div>
      <pre class="bench-code">{html_lib.escape(bench_code)}</pre>
    </div>

    <div class="pg-foot"><span>2026 大数分解 · 流程图与核心代码速记</span><span>第 4 页 / 共 6 页 · 变式与实验脚本（纸 2 反面）</span></div>
  </section>

  <!-- ======================== 第 5 页：纸笔默写练习（上） ======================== -->
  <section class="page">
    <div class="page-head">
      <h2>五、核心源码 8 空纸笔默写练习（上）：合上第 2 页独立填写</h2>
      <span>本页含空 1--4 · 注意缩进、冒号与等号</span>
    </div>

    {cloze_top}

    <div class="pg-foot"><span>2026 大数分解 · 流程图与核心代码速记</span><span>第 5 页 / 共 6 页 · 默写练习上（纸 3 正面）</span></div>
  </section>

  <!-- ======================== 第 6 页：纸笔默写练习（下）+ 守则 ======================== -->
  <section class="page">
    <div class="page-head">
      <h2>六、核心源码 8 空纸笔默写练习（下）：合上第 3 页独立填写</h2>
      <span>本页含空 5--8 · 填完翻回第 2--3 页自查</span>
    </div>

    {cloze_bot.replace('class="code-tbl"', 'class="code-tbl compact-src"')}

    <div class="self-check">
      <strong>回家默写自查记录：</strong>　一次默写得分 ________ / 8 空　　错空编号：______________________<br>
      <strong>二次遮挡重默：</strong>　□ 已 8 空全对　　<strong>手绘流程图自查：</strong>　□ 已不看图默画一遍纯中文流程图
    </div>

    <div class="rules-box">
      <h3>考场 3 条必背守则</h3>
      <ol>
        <li><strong>严守三条红线：</strong>现场禁止联网、禁止使用 AI 与违规辅助程序，代码仅限 Python 3.10+ 标准内置库（如 math、time），严禁第三方库。</li>
        <li><strong>开场 10 分钟先锁定 20 分：</strong>敲代码前先在报告里写清输入、分解规则、数据范围、统计口径、输出格式与边界条件（1、质数、平方数）。</li>
        <li><strong>数据真实可复现：</strong>任务二效率对比必须在同一台电脑、同一批分层测试数下用 perf_counter() 重复计时并记录步数，图表与程序输出完全一致。</li>
      </ol>
    </div>

    <div class="pg-foot"><span>2026 大数分解 · 流程图与核心代码速记</span><span>第 6 页 / 共 6 页 · 默写练习下与守则（纸 3 反面）</span></div>
  </section>

</body>
</html>
"""


def main():
    raw = SRC_HTML.read_text(encoding="utf-8")
    flow_svg, code_rows, variants, bench_code = extract_from_source(raw)
    doc_html = build_html(flow_svg, code_rows, variants, bench_code)

    tmp_dir = ROOT / ".tmp" / "dashu-pdf"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_html = tmp_dir / "print_source.html"
    tmp_html.write_text(doc_html, encoding="utf-8")

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(tmp_html.resolve().as_uri())
        page.pdf(
            path=str(OUT_PDF),
            format="A4",
            print_background=True,
            prefer_css_page_size=True,
        )
        browser.close()

    # 清理本次临时目录
    for f in tmp_dir.iterdir():
        f.unlink()
    tmp_dir.rmdir()

    print(f"OK: generated {OUT_PDF} ({OUT_PDF.stat().st_size:,} bytes), code rows={len(code_rows)}")


if __name__ == "__main__":
    main()
