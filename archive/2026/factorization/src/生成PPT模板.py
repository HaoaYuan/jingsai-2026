"""生成 2026 大数分解初中组 6 页 PPT 报告填空模板（可直接编辑、含原版高清流程图、原生图表与演讲者口述备注）。

用法：python -X utf8 "contests/factorization/src/生成PPT模板.py"
输出：contests/factorization/content/大数分解_6页PPT报告模板.pptx
"""
import re
from pathlib import Path
from playwright.sync_api import sync_playwright
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1] / "content"
SRC_HTML = ROOT / ""大数分解.html"
OUT_PPTX = ROOT / ""大数分解_6页PPT报告模板.pptx"

# 配色体系：深海蓝主色 + 科教青辅色 + 暖珊瑚高亮 + 纯白/浅灰蓝卡片
C_NAVY = RGBColor(0x1B, 0x36, 0x5D)      # 主色：封面与结论深底、标题、表头
C_NAVY_DARK = RGBColor(0x12, 0x26, 0x42) # 深底卡片底色
C_TEAL = RGBColor(0x0E, 0x74, 0x90)      # 辅色：数据主色、序号圆徽章
C_TEAL_SOFT = RGBColor(0xE0, 0xF2, 0xFE) # 浅青底
C_CORAL = RGBColor(0xC2, 0x41, 0x0C)     # 锐利点缀：警示、加速倍率高亮
C_CORAL_SOFT = RGBColor(0xFF, 0xF1, 0xEC)
C_GREEN = RGBColor(0x15, 0x80, 0x3D)     # 通过 / 验算绿
C_GREEN_SOFT = RGBColor(0xEC, 0xFD, 0xF5)
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_CARD = RGBColor(0xF3, 0xF6, 0xFA)      # 极简浅灰蓝卡片底
C_BORDER = RGBColor(0xD5, 0xDE, 0xE8)
C_INK = RGBColor(0x1E, 0x29, 0x3B)       # 正文深灰蓝
C_MUTED = RGBColor(0x64, 0x74, 0x8B)     # 辅助说明灰
C_ICE = RGBColor(0xCB, 0xD5, 0xE1)       # 深底上的浅色辅助文字

FONT_CN = "Microsoft YaHei"
FONT_MONO = "Consolas"


def render_flowchart_png(out_png: Path):
    """从大数分解.html 单源提取纯中文流程图 SVG 并渲染为高清晰 PNG。"""
    raw = SRC_HTML.read_text(encoding="utf-8")
    m = re.search(r'(<svg class="flow-svg"[\s\S]*?</svg>)', raw)
    if not m:
        raise RuntimeError("未在源 HTML 中找到 flow-svg 流程图")
    svg_html = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8">
<style>
  html,body{{margin:0;padding:0;background:#ffffff;font-family:"Microsoft YaHei",sans-serif;}}
  svg{{display:block;width:600px;height:720px;}}
</style></head><body>{m.group(1)}</body></html>"""
    tmp_html = out_png.with_suffix(".html")
    tmp_html.write_text(svg_html, encoding="utf-8")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 640, "height": 760}, device_scale_factor=2.5)
        page.goto(tmp_html.resolve().as_uri())
        page.locator("svg.flow-svg").screenshot(path=str(out_png))
        browser.close()
    tmp_html.unlink(missing_ok=True)


def set_bg(slide, color: RGBColor):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_box(slide, x, y, w, h, fill_color=None, border_color=None, border_pt=1.0, rounded=True, dash=False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded:
        shp.adjustments[0] = 0.04
    if fill_color is not None:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill_color
    else:
        shp.fill.background()
    if border_color is not None:
        shp.line.color.rgb = border_color
        shp.line.width = Pt(border_pt)
        if dash:
            from pptx.enum.dml import MSO_LINE_DASH_STYLE
            shp.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    else:
        shp.line.fill.background()
    return shp


def add_circle_badge(slide, x, y, size, text, bg_color, fg_color=C_WHITE, font_pt=13):
    shp = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(size), Inches(size))
    shp.fill.solid()
    shp.fill.fore_color.rgb = bg_color
    shp.line.fill.background()
    tf = shp.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = text
    run.font.name = FONT_CN
    run.font.size = Pt(font_pt)
    run.font.bold = True
    run.font.color.rgb = fg_color
    return shp


def add_text(slide, x, y, w, h, text, size=14, bold=False, color=C_INK, font=FONT_CN,
             align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, line_spacing=1.25):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    lines = text.split("\n")
    for idx, line in enumerate(lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        run = p.add_run()
        run.text = line
        run.font.name = font
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
    return tb


def add_page_header(slide, page_num, badge_text, title, subtitle):
    """统一极简无边条页头：小圆角标签 + 大号主标题 + 简洁副题。"""
    pill = add_box(slide, 0.55, 0.36, 2.35, 0.32, fill_color=C_TEAL_SOFT, rounded=True)
    pill.adjustments[0] = 0.45
    tf = pill.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = badge_text
    r.font.name = FONT_CN
    r.font.size = Pt(11)
    r.font.bold = True
    r.font.color.rgb = C_TEAL

    add_text(slide, 0.55, 0.74, 11.2, 0.52, title, size=26, bold=True, color=C_NAVY)
    add_text(slide, 0.55, 1.26, 11.8, 0.32, subtitle, size=12.5, color=C_MUTED)
    add_text(slide, 11.9, 0.40, 0.88, 0.30, f"{page_num} / 6", size=12, bold=True,
             color=C_MUTED, align=PP_ALIGN.RIGHT, font=FONT_MONO)


def style_table_cell(cell, text, size=12, bold=False, color=C_INK, fill_color=None,
                     align=PP_ALIGN.LEFT, font=FONT_CN):
    if fill_color is not None:
        cell.fill.solid()
        cell.fill.fore_color.rgb = fill_color
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.margin_left = Inches(0.10)
    cell.margin_right = Inches(0.10)
    cell.margin_top = Inches(0.05)
    cell.margin_bottom = Inches(0.05)
    tf = cell.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = 1.18
    r = p.add_run()
    r.text = text
    r.font.name = font
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color


def set_notes(slide, text):
    notes = slide.notes_slide.notes_text_frame
    notes.text = text


def build_deck(flow_png: Path):
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # =========================================================================
    # 第 1 页：封面 + 问题抽象 6 行填空表（项目理解 10 分 + 问题描述 10 分）
    # =========================================================================
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, C_NAVY)

    # 左侧主标题与队员信息区
    pill1 = add_box(s1, 0.60, 0.65, 4.15, 0.38, fill_color=C_TEAL, rounded=True)
    pill1.adjustments[0] = 0.45
    tf = pill1.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = "2026 人工智能素养提升实践活动 · junior-group"
    r.font.name = FONT_CN
    r.font.size = Pt(11.5)
    r.font.bold = True
    r.font.color.rgb = C_WHITE

    add_text(s1, 0.60, 1.30, 5.4, 1.35, "factorization\n算法设计与效率探究", size=38, bold=True, color=C_WHITE, line_spacing=1.18)
    add_text(s1, 0.60, 2.95, 5.3, 0.55, "从朴素试除到 6k±1 与费马平方差", size=17, color=C_ICE)

    # 参赛信息填空卡（深底暗卡）
    add_box(s1, 0.60, 3.85, 5.25, 1.75, fill_color=C_NAVY_DARK, border_color=RGBColor(0x33, 0x52, 0x7A), border_pt=1.0)
    add_text(s1, 0.82, 4.02, 4.85, 1.45,
             "参赛学校：【请填写学校名称】\n参赛队员：【请填写队员姓名 / 编号】\n指导教师：【请填写教师姓名】\n汇报日期：2026 年 12 月【 】日",
             size=13.5, color=C_WHITE, line_spacing=1.55)

    # 底部 3 枚亮点胶囊
    for idx, label in enumerate(["主力：6k±1 试除", "对照：5 次实测", "创新：费马平方差"]):
        bx = 0.60 + idx * 1.80
        tag = add_box(s1, bx, 6.05, 1.66, 0.42, fill_color=C_NAVY_DARK, border_color=C_TEAL, border_pt=1.1, rounded=True)
        tag.adjustments[0] = 0.42
        tf = tag.text_frame
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = label
        r.font.name = FONT_CN
        r.font.size = Pt(11)
        r.font.bold = True
        r.font.color.rgb = C_TEAL_SOFT

    # 右侧洁白卡片：问题抽象 6 行表
    add_box(s1, 6.20, 0.55, 6.58, 6.40, fill_color=C_WHITE, rounded=True)
    add_text(s1, 6.50, 0.80, 6.0, 0.40, "第 1 页 · 问题抽象与设计思路（20 分）", size=18, bold=True, color=C_NAVY)
    add_text(s1, 6.50, 1.22, 6.0, 0.30, "用「输入 → 规则 → 输出」提炼题面，请按现场题目核改【】内文字", size=11.5, color=C_MUTED)

    t1_shp = s1.shapes.add_table(7, 2, Inches(6.50), Inches(1.65), Inches(5.98), Inches(4.55))
    t1 = t1_shp.table
    t1.columns[0].width = Inches(1.48)
    t1.columns[1].width = Inches(4.50)
    rows1 = [
        ("抽象维度", "本题模型定义（现场按题面核改）"),
        ("输入data-cn", "正整数 n（或一批整数列表【按题面改写】）"),
        ("分解规则", "将 n 拆成若干质因数的乘积，重复因子全部保留"),
        ("数据范围", "n ∈ [1, 10^9]（含小合数、近邻合数与大质数）"),
        ("统计口径", "质因数列表、去重种类数、奇偶个数、最大质因数"),
        ("输出格式", "按题面要求输出分解式、统计指标与实测步数/耗时"),
        ("边界条件", "n ≤ 1 返回空列表不报错；质数返自身；平方数含等号"),
    ]
    for ri, (k, v) in enumerate(rows1):
        is_hd = (ri == 0)
        bg = C_NAVY if is_hd else (C_CARD if ri % 2 == 1 else C_WHITE)
        style_table_cell(t1.cell(ri, 0), k, size=12, bold=True, color=(C_WHITE if is_hd else C_NAVY), fill_color=bg)
        style_table_cell(t1.cell(ri, 1), v, size=11.8, bold=is_hd, color=(C_WHITE if is_hd else C_INK), fill_color=bg)

    add_text(s1, 6.50, 6.38, 6.0, 0.36, "避坑提醒：不要整段抄写原题，评委重点看问题建模与边界意识。", size=11, color=C_CORAL, bold=True)
    set_notes(s1, "【第 1 页口述参考 · 约 25 秒】\n各位评委老师好，我们汇报的题目是大数分解算法设计与效率探究。\n拿到题目后，我们首先把题面抽象成右侧 6 要素模型：输入正整数 n，按质因数分解规则保留全部重复因子，并明确了 n≤1、质数、完全平方数三类边界防护，确保程序既准确又稳健。")

    # =========================================================================
    # 第 2 页：算法设计与纯中文流程图（左流程图 + 右三函数模块分工，20 分）
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    set_bg(s2, C_WHITE)
    add_page_header(s2, 2, "第 2 页 · 算法原理（20 分）", "纯中文国标流程图与三函数模块分工",
                    "用中文大白话讲清「任务一主力分解 → 任务二效率探究 → 多维统计」，不把大段源码贴进 PPT")

    # 左侧高清流程图容器
    add_box(s2, 0.55, 1.72, 6.75, 5.32, fill_color=C_CARD, border_color=C_BORDER, border_pt=1.0)
    # 600x720 比例 = 5:6，高 5.05" 则宽 4.21"，水平居中放进 6.75" 框
    img_h = 5.05
    img_w = img_h * (600.0 / 720.0)
    img_x = 0.55 + (6.75 - img_w) / 2.0
    s2.shapes.add_picture(str(flow_png), Inches(img_x), Inches(1.85), width=Inches(img_w), height=Inches(img_h))

    # 右侧 3 张模块卡片
    mods = [
        ("1", C_NAVY, "基准对照组 · fj_ps(n)",
         "从 2 开始逐一试除到 n，统计试除步数 cs。\n作用：作为任务二 O(n) 慢速对照基准，\n并用 assert 校验主力函数结果完全一致。"),
        ("2", C_TEAL, "比赛主力算法 · fj_6k(n)",
         "先用 while 彻底除尽 2 和 3，再按 6k±1\n成对试除到 d * d <= n，末尾 if n > 1 收尾。\n作用：砍掉 2/3 试除，时间降至 O(√n)。"),
        ("3", C_CORAL, "特殊场景创新 · fj_fm(n)",
         "针对两因数接近的奇合数，用平方差\na² - n = b² 从 √n 往外拆解，带步数上限。\n作用：近邻大合数常 1~2 步秒拆。"),
    ]
    for i, (num, col, title, desc) in enumerate(mods):
        cy = 1.72 + i * 1.56
        add_box(s2, 7.60, cy, 5.18, 1.40, fill_color=C_CARD, border_color=C_BORDER, border_pt=0.8)
        add_circle_badge(s2, 7.80, cy + 0.18, 0.42, num, col, C_WHITE, font_pt=14)
        add_text(s2, 8.36, cy + 0.16, 4.25, 0.34, title, size=15, bold=True, color=col)
        add_text(s2, 8.36, cy + 0.54, 4.25, 0.78, desc, size=12, color=C_INK, line_spacing=1.22)

    # 右下角纯标准库提醒卡
    add_box(s2, 7.60, 6.42, 5.18, 0.62, fill_color=C_TEAL_SOFT, rounded=True)
    add_text(s2, 7.80, 6.53, 4.82, 0.42,
             "实现规范：仅用 Python 3.10+ 标准内置库（math、time），模块化复用。",
             size=12, bold=True, color=C_TEAL)

    set_notes(s2, "【第 2 页口述参考 · 约 30 秒】\n这是我们的整体算法流程图，共分三大阶段：蓝色框是任务一主力分解，先用 while 除尽 2 和 3，再按 6k±1 试除到平方根并做末尾收尾；灰色框是任务二效率探究，遇到近邻合数用费马平方差一步拆解，常规大数对比朴素与 6k±1 的耗时和步数；绿色框完成多维统计与输出。右侧三个函数各司其职，全部只使用 Python 标准库。")

    # =========================================================================
    # 第 3 页：运行结果与 5 组必测边界验证（左截屏占位 + 右验证表，15 分）
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    set_bg(s3, C_WHITE)
    add_page_header(s3, 3, "第 3 页 · 运行结果（15 分）", "真实运行截图与 5 组边界验证表",
                    "请确保此处截图数字与提交的 .py 文件现场复跑结果一字不差，并展示乘积回验")

    # 左侧截图占位框
    add_box(s3, 0.55, 1.75, 5.75, 4.55, fill_color=C_CARD, border_color=C_TEAL, border_pt=1.5, dash=True)
    add_circle_badge(s3, 3.05, 2.75, 0.72, "图", C_TEAL_SOFT, C_TEAL, font_pt=20)
    add_text(s3, 0.85, 3.65, 5.15, 0.42, "【在此粘贴 IDLE 真实运行结果截图】", size=16, bold=True,
             color=C_TEAL, align=PP_ALIGN.CENTER)
    add_text(s3, 0.90, 4.18, 5.05, 1.30,
             "操作提示：\n1. 在 IDLE 中按 F5 运行主程序，测试题面样例与 5 组边界；\n2. 截取清晰的终端输出画面（放大字号更易读）；\n3. 删除本提示框文字后直接贴图覆盖。",
             size=12, color=C_MUTED, align=PP_ALIGN.CENTER, line_spacing=1.4)

    # 左下角核对清单
    add_box(s3, 0.55, 6.45, 5.75, 0.58, fill_color=C_GREEN_SOFT, rounded=True)
    add_text(s3, 0.75, 6.56, 5.38, 0.38,
             "多维提取核对：□ 全部质因数  □ 去重个数  □ 奇偶分类  □ 最大质因数",
             size=12, bold=True, color=C_GREEN)

    # 右侧 5 组必测边界验证表
    add_text(s3, 6.60, 1.75, 6.18, 0.36, "5 组必测边界与多维统计验证表", size=16, bold=True, color=C_NAVY)

    t3_shp = s3.shapes.add_table(7, 4, Inches(6.60), Inches(2.18), Inches(6.18), Inches(4.12))
    t3 = t3_shp.table
    t3.columns[0].width = Inches(1.15)
    t3.columns[1].width = Inches(1.30)
    t3.columns[2].width = Inches(2.43)
    t3.columns[3].width = Inches(1.30)
    rows3 = [
        ("测试数 n", "边界类型", "预期质因数与统计", "实测回验"),
        ("1", "小于 2 边界", "[]（提示无质因数，防越界）", "[ ] 已通过"),
        ("2", "最小质数", "[2]（偶 1 / 奇 0 / 最大 2）", "[ ] 已通过"),
        ("49", "完全平方数", "[7, 7]（验证 d*d <= n 等号）", "[ ] 已通过"),
        ("360", "混合合数", "[2,2,2,3,3,5]（不同 3 种）", "[ ] 已通过"),
        ("999983", "六位大质数", "[999983]（验证 if n > 1）", "[ ] 已通过"),
        ("【题面数】", "现场指定", "【填写实测分解与统计结果】", "[ ] 已通过"),
    ]
    for ri, row in enumerate(rows3):
        is_hd = (ri == 0)
        bg = C_NAVY if is_hd else (C_CARD if ri % 2 == 1 else C_WHITE)
        for ci, val in enumerate(row):
            fc = C_WHITE if is_hd else (C_GREEN if ci == 3 and ri < 6 else (C_CORAL if ri == 6 else C_INK))
            fn = FONT_MONO if (ci == 0 and ri > 0 and ri < 6) else FONT_CN
            style_table_cell(t3.cell(ri, ci), val, size=11.5, bold=(is_hd or ci == 0),
                             color=fc, fill_color=bg, align=(PP_ALIGN.CENTER if ci in (0, 3) else PP_ALIGN.LEFT), font=fn)

    add_box(s3, 6.60, 6.45, 6.18, 0.58, fill_color=C_CORAL_SOFT, rounded=True)
    add_text(s3, 6.80, 6.56, 5.80, 0.38,
             "防坑自查：所有样例均需完成「质因数连乘 == 原数」乘积回验！",
             size=12, bold=True, color=C_CORAL)

    set_notes(s3, "【第 3 页口述参考 · 约 30 秒】\n左侧是程序在 IDLE 中的真实运行截图，右侧是我们专门设计的 5 组边界验证加上现场题面样例。我们重点检验了 1 不会触发空列表越界、49 验证了平方根循环必须带等号、999983 验证了末尾大于 1 的收尾判断，所有样例都经过了乘积回验和 assert 核对。")

    # =========================================================================
    # 第 4 页：效率对比实验（控制变量 + 实测表 + 原生可编辑柱状图，20 分）
    # =========================================================================
    s4 = prs.slides.add_slide(blank)
    set_bg(s4, C_WHITE)
    add_page_header(s4, 4, "第 4 页 · 效率探究（20 分）", "控制变量实验与双算法效率对比",
                    "同机同批分层数据 · 每组重复 5 次取平均耗时 · 步数与耗时双指标 + assert 一致性校验")

    # 顶部控制变量 4 要素条（浅卡片，无边条）
    add_box(s4, 0.55, 1.70, 12.23, 0.54, fill_color=C_CARD, border_color=C_BORDER, border_pt=0.8)
    add_text(s4, 0.78, 1.82, 11.80, 0.32,
             "实验条件：Python 3.10+  |  同一台考场电脑  |  分层测试（小合数 / 近邻合数 / 五位到六位大质数）  |  每组 perf_counter() 重复 5 次取均值",
             size=12, bold=True, color=C_NAVY)

    # 左侧 5 组分层实测数据表（步数为精确算法值，耗时留现场实测填）
    add_text(s4, 0.55, 2.40, 6.35, 0.34, "双算法步数与平均耗时实测表（双击修改实测耗时）", size=14.5, bold=True, color=C_NAVY)
    t4_shp = s4.shapes.add_table(6, 6, Inches(0.55), Inches(2.82), Inches(6.40), Inches(3.25))
    t4 = t4_shp.table
    widths4 = [1.02, 0.95, 1.05, 1.16, 0.92, 1.30]
    for i, w in enumerate(widths4):
        t4.columns[i].width = Inches(w)

    rows4 = [
        ("测试数", "类别", "朴素步数", "朴素均时", "6k 步数", "6k 均时 / 倍率"),
        ("360", "小合数", "9", "[实测] ms", "2", "[实测] / 4.5x"),
        ("899", "近邻合数", "31", "[实测] ms", "12", "[实测] / 2.6x"),
        ("10007", "五位质数", "10,006", "[实测] ms", "34", "[实测] / 294x"),
        ("100003", "六位质数", "100,002", "[实测] ms", "106", "[实测] / 943x"),
        ("999983", "大质数", "999,982", "[实测] ms", "334", "[实测] / 2994x"),
    ]
    for ri, row in enumerate(rows4):
        is_hd = (ri == 0)
        bg = C_NAVY if is_hd else (C_CARD if ri % 2 == 1 else C_WHITE)
        for ci, val in enumerate(row):
            fc = C_WHITE if is_hd else (C_CORAL if (ri == 5 and ci in (2, 4, 5)) else (C_TEAL if ci == 4 else C_INK))
            fn = FONT_MONO if (ri > 0 and ci in (0, 2, 4)) else FONT_CN
            style_table_cell(t4.cell(ri, ci), val, size=10.8, bold=(is_hd or ri == 5 or ci == 0),
                             color=fc, fill_color=bg, align=(PP_ALIGN.CENTER if ci != 1 else PP_ALIGN.LEFT), font=fn)

    # 左下角结论发现卡
    add_box(s4, 0.55, 6.22, 6.40, 0.80, fill_color=C_TEAL_SOFT, rounded=True)
    add_text(s4, 0.75, 6.32, 6.02, 0.62,
             "核心发现：小合数（360）差距仅 4.5 倍；一旦进入六位大质数（999983），\n6k±1 试除步数比朴素试除减少 2,994 倍，且数字越大优势越显著！",
             size=12, bold=True, color=C_TEAL, line_spacing=1.32)

    # 右侧：原生可编辑 PowerPoint 柱状图（步数降低倍率）
    add_box(s4, 7.18, 2.40, 5.60, 4.62, fill_color=C_CARD, border_color=C_BORDER, border_pt=0.8)
    chart_data = CategoryChartData()
    chart_data.categories = ["360\n小合数", "899\n近邻合数", "10007\n五位质数", "100003\n六位质数", "999983\n大质数"]
    chart_data.add_series("步数减少倍率（朴素 ÷ 6k±1）", (4.5, 2.6, 294.3, 943.4, 2994.0))

    chart_shp = s4.shapes.add_chart(
        XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(7.32), Inches(2.55), Inches(5.32), Inches(4.32), chart_data
    )
    chart = chart_shp.chart
    chart.has_legend = False
    chart.has_title = True
    chart.chart_title.text_frame.text = "6k±1 相比朴素试除的步数减少倍率（倍）"
    for p in chart.chart_title.text_frame.paragraphs:
        p.font.name = FONT_CN
        p.font.size = Pt(13)
        p.font.bold = True
        p.font.color.rgb = C_NAVY

    plot = chart.plots[0]
    plot.gap_width = 70
    series = plot.series[0]
    series.format.fill.solid()
    series.format.fill.fore_color.rgb = C_TEAL
    # 突出最后一个大质数柱子用暖珊瑚
    series.points[4].format.fill.solid()
    series.points[4].format.fill.fore_color.rgb = C_CORAL

    series.has_data_labels = True
    dl = series.data_labels
    dl.show_value = True
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.number_format = '0.0"x"'
    dl.font.name = FONT_MONO
    dl.font.size = Pt(10.5)
    dl.font.bold = True
    dl.font.color.rgb = C_INK

    cat_ax = chart.category_axis
    cat_ax.tick_labels.font.name = FONT_CN
    cat_ax.tick_labels.font.size = Pt(10)
    cat_ax.tick_labels.font.color.rgb = C_INK
    cat_ax.has_major_gridlines = False

    val_ax = chart.value_axis
    val_ax.minimum_scale = 0
    val_ax.maximum_scale = 3500
    val_ax.major_unit = 500
    val_ax.tick_labels.font.name = FONT_MONO
    val_ax.tick_labels.font.size = Pt(9.5)
    val_ax.tick_labels.font.color.rgb = C_MUTED
    val_ax.major_gridlines.format.line.color.rgb = C_BORDER

    set_notes(s4, "【第 4 页口述参考 · 约 35 秒】\n为了科学验证优化效果，我们采用控制变量法：在同一台电脑上，用 5 组分层数据各重复测 5 次取平均耗时，并用 assert 确保两个函数输出完全一致。\n从左侧数据和右侧图表可以看到：小合数 360 时步数差距不大，但面对六位大质数 999983，朴素试除要试近 100 万步，而 6k±1 只需 334 步，步数减少了将近 3000 倍。")

    # =========================================================================
    # 第 5 页：数学优化原理与复杂度分析（三列原理卡 + 底部复杂度表，20 分）
    # =========================================================================
    s5 = prs.slides.add_slide(blank)
    set_bg(s5, C_WHITE)
    add_page_header(s5, 5, "第 5 页 · 优化原理（20 分）", "三大数学原理与时空复杂度分析",
                    "不止说明「变快了」，更讲透背后的数学规律：因数对称性、同余分类与榨干保质性")

    cards5 = [
        ("1", C_NAVY, "因数成对对称性", "d * d <= n",
         "若 n = a × b，较小因数必不超过 √n。\n试除上界从 n 骤降到 √n，\n999983 的检查上限从 100 万压到 1000。\n注意必须带等号 <=，避免漏掉平方数。"),
        ("2", C_TEAL, "同余分类（6 列座位表）", "砍掉 2/3 试除",
         "把自然数按 6 列排座：第 2/4/6 列是\n2 的倍数，第 3 列是 3 的倍数。\n先除尽 2 和 3 后，只剩 6k-1 与 6k+1\n两列（第 1、5 列），再提速 3 倍。"),
        ("3", C_CORAL, "while 榨干防合数混入", "绝不误判 25",
         "同一质因数可能出现多次，必须用 while\n彻底除尽。6k±1 里虽留着 25、35，\n但走到 25 前其质因数 5 已被榨干，\n剩余数绝不可能再被合数整除。"),
    ]
    for i, (num, col, title, big_stat, desc) in enumerate(cards5):
        cx = 0.55 + i * 4.18
        add_box(s5, cx, 1.72, 3.88, 2.95, fill_color=C_CARD, border_color=C_BORDER, border_pt=0.9)
        add_circle_badge(s5, cx + 0.22, 1.92, 0.38, num, col, C_WHITE, font_pt=13)
        add_text(s5, cx + 0.72, 1.94, 2.95, 0.34, title, size=15, bold=True, color=C_NAVY)
        add_text(s5, cx + 0.22, 2.42, 3.44, 0.52, big_stat, size=22, bold=True, color=col, font=FONT_CN)
        add_text(s5, cx + 0.22, 3.04, 3.44, 1.48, desc, size=12, color=C_INK, line_spacing=1.32)

    # 底部时空复杂度对比表
    add_text(s5, 0.55, 4.86, 12.2, 0.34, "三种算法时间复杂度、空间复杂度与适用场景对照", size=15, bold=True, color=C_NAVY)
    t5_shp = s5.shapes.add_table(4, 5, Inches(0.55), Inches(5.26), Inches(12.23), Inches(1.78))
    t5 = t5_shp.table
    w5 = [2.15, 2.05, 1.95, 2.45, 3.63]
    for i, w in enumerate(w5):
        t5.columns[i].width = Inches(w)
    rows5 = [
        ("算法名称", "最坏时间复杂度", "额外空间复杂度", "最擅长场景", "主要局限"),
        ("fj_ps 朴素试除", "O(n)", "O(1)（不含输出）", "小整数、教学对照基准", "大质数退化极慢，百万级需百万步"),
        ("fj_6k 根号+6k±1", "O(√n / 3)", "O(1)（结果 O(log n)）", "常规大合数、大质数主力", "对超大近邻半质数仍需 ~√n/3 步"),
        ("fj_fm 费马平方差", "依因数间距而定", "O(1)", "两因数极接近的奇合数", "偶数不可用；因数悬殊时退化变慢"),
    ]
    for ri, row in enumerate(rows5):
        is_hd = (ri == 0)
        bg = C_NAVY if is_hd else (C_TEAL_SOFT if ri == 2 else (C_CARD if ri % 2 == 1 else C_WHITE))
        for ci, val in enumerate(row):
            fc = C_WHITE if is_hd else (C_TEAL if (ri == 2 and ci in (0, 1)) else C_INK)
            fn = FONT_MONO if (ri > 0 and ci in (1, 2)) else FONT_CN
            style_table_cell(t5.cell(ri, ci), val, size=11.5, bold=(is_hd or ci == 0 or (ri == 2 and ci == 1)),
                             color=fc, fill_color=bg, align=(PP_ALIGN.CENTER if ci in (1, 2) else PP_ALIGN.LEFT), font=fn)

    set_notes(s5, "【第 5 页口述参考 · 约 35 秒】\n为什么 6k±1 能快近 3000 倍？背后是三条清晰的数学原理：\n第一，因数成对对称性，把试除上界从 n 压到 √n，复杂度从 O(n) 降到 O(√n)；\n第二，按 6 列座位表做同余分类，除尽 2 和 3 后直接砍掉 2/3 无效试除；\n第三，while 彻底榨干小质因数，保证候选里的 25、35 绝不会被误收。下方是我们对三种算法时空复杂度和适用边界的系统总结。")

    # =========================================================================
    # 第 6 页：创新点与总结反思（深海蓝收尾三明治风格，加分项 + 分享 5 分）
    # =========================================================================
    s6 = prs.slides.add_slide(blank)
    set_bg(s6, C_NAVY)

    # 页眉（深底浅字）
    pill6 = add_box(s6, 0.55, 0.36, 2.75, 0.32, fill_color=C_TEAL, rounded=True)
    pill6.adjustments[0] = 0.45
    tf = pill6.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = "第 6 页 · 创新点与总结（加分项）"
    r.font.name = FONT_CN
    r.font.size = Pt(11)
    r.font.bold = True
    r.font.color.rgb = C_WHITE

    add_text(s6, 0.55, 0.74, 11.2, 0.52, "特殊场景自适应创新：费马平方差与项目反思", size=26, bold=True, color=C_WHITE)
    add_text(s6, 0.55, 1.26, 11.8, 0.32, "针对「两因数非常接近的奇合数」做定向加速，并诚实给出适用边界与回退机制", size=12.5, color=C_ICE)
    add_text(s6, 11.9, 0.40, 0.88, 0.30, "6 / 6", size=12, bold=True, color=C_ICE, align=PP_ALIGN.RIGHT, font=FONT_MONO)

    # 左侧：近邻大合数大数字震撼对比卡
    add_box(s6, 0.55, 1.80, 6.05, 5.10, fill_color=C_WHITE, rounded=True)
    add_text(s6, 0.85, 2.02, 5.45, 0.36, "创新点实测：近邻大合数 100,160,063", size=17, bold=True, color=C_NAVY)
    add_text(s6, 0.85, 2.40, 5.45, 0.30, "100,160,063 = 10,007 × 10,009 = 10,008² - 1²", size=13, bold=True, color=C_TEAL, font=FONT_MONO)

    # 两大数字对比子卡
    add_box(s6, 0.85, 2.90, 2.58, 1.95, fill_color=C_CARD, border_color=C_BORDER, border_pt=0.9)
    add_text(s6, 0.95, 3.05, 2.38, 0.30, "6k±1 主力试除", size=13, bold=True, color=C_MUTED, align=PP_ALIGN.CENTER)
    add_text(s6, 0.95, 3.45, 2.38, 0.72, "3,338 步", size=34, bold=True, color=C_NAVY, align=PP_ALIGN.CENTER)
    add_text(s6, 0.95, 4.30, 2.38, 0.40, "从 5 一路试到 10,007", size=11.5, color=C_MUTED, align=PP_ALIGN.CENTER)

    add_box(s6, 3.72, 2.90, 2.58, 1.95, fill_color=C_CORAL_SOFT, border_color=C_CORAL, border_pt=1.2)
    add_text(s6, 3.82, 3.05, 2.38, 0.30, "费马平方差 fj_fm", size=13, bold=True, color=C_CORAL, align=PP_ALIGN.CENTER)
    add_text(s6, 3.82, 3.45, 2.38, 0.72, "仅 1 步", size=36, bold=True, color=C_CORAL, align=PP_ALIGN.CENTER)
    add_text(s6, 3.82, 4.30, 2.38, 0.40, "a = 10008, b = 1 一步拆出", size=11.5, color=C_CORAL, align=PP_ALIGN.CENTER)

    add_text(s6, 0.85, 5.12, 5.45, 1.55,
             "为什么这么快？\n平方差公式 n = a² - b² = (a - b)(a + b) 从正中间 √n 往两头找；两因数越接近，平均数 a 离 √n 越近，往往 1~2 步就能命中。\n初中数学公式直接转化为高效算法思想！",
             size=12.5, color=C_INK, line_spacing=1.38)

    # 右上卡：诚实说明边界与回退机制
    add_box(s6, 6.90, 1.80, 5.88, 2.38, fill_color=C_NAVY_DARK, border_color=C_TEAL, border_pt=1.0)
    add_text(s6, 7.18, 2.00, 5.35, 0.36, "严谨的边界保护与回退策略", size=16, bold=True, color=C_TEAL_SOFT)
    add_text(s6, 7.18, 2.46, 5.35, 1.58,
             "1. 拒收偶数防死循环：偶数两因数一奇一偶，平均数非整数，\n   进入费马法前必须先除尽因数 2。\n2. 设步数上限自动回退：遇到质数或因数悬殊数（如 3 × 1000003）\n   超过上限安全退出，回退交由 fj_6k 主力完成分解。",
             size=12.5, color=C_WHITE, line_spacing=1.38)

    # 右下卡：收获反思填空 + 致谢
    add_box(s6, 6.90, 4.42, 5.88, 2.48, fill_color=C_NAVY_DARK, border_color=RGBColor(0x33, 0x52, 0x7A), border_pt=1.0)
    add_text(s6, 7.18, 4.62, 5.35, 0.36, "项目收获与下一步改进（请填写个人体会）", size=16, bold=True, color=C_WHITE)
    add_text(s6, 7.18, 5.06, 5.35, 1.05,
             "• 本次收获：【例：体会到数学规律能把算力需求降低上千倍】\n• 未来探索：【例：结合埃氏筛预生成小质数表加速批量分解】",
             size=12.5, color=C_ICE, line_spacing=1.45)
    add_text(s6, 7.18, 6.26, 5.35, 0.42, "汇报完毕 · 谢谢各位评委老师，欢迎提问！", size=15, bold=True,
             color=C_TEAL_SOFT, align=PP_ALIGN.RIGHT)

    set_notes(s6, "【第 6 页口述参考 · 约 30 秒】\n最后是我们的创新点与反思。面对像 100160063 这样两因数非常接近的大合数，6k±1 需要 3338 步，而我们借助初中平方差公式，用费马法从平方根往外仅需 1 步就完成拆解。同时我们也诚实做好了边界防护：拒收偶数防死循环，设置步数上限在因数悬殊时自动回退主力 6k±1。\n汇报完毕，谢谢评委老师，欢迎提问！\n\n【评委高频 5 问速备】\nQ1 为什么用 while 不用 if？彻底榨干 2 和 3，防合数 4/6/8 混入。\nQ2 为什么 d*d <= n？因数对称性；漏等号误判 49。\nQ3 为什么 25 不会混入？走到 25 前 5 早已被榨干。\nQ4 如何保证对比公平？同机、分层 5 组、重复 5 次、assert 核对。\nQ5 边界输入 1/质数/偶数会报错吗？均有入口防护与步数上限。")

    prs.save(str(OUT_PPTX))


def main():
    tmp_dir = ROOT / ".tmp" / "dashu-ppt"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    flow_png = tmp_dir / "flowchart.png"
    render_flowchart_png(flow_png)
    build_deck(flow_png)
    flow_png.unlink(missing_ok=True)
    try:
        tmp_dir.rmdir()
    except OSError:
        pass
    print(f"OK: generated {OUT_PPTX} ({OUT_PPTX.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
