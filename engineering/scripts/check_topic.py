"""全仓「一屏一课」学生单、教师讲义与三份工程模板专项体检脚本。

用法（在仓库根目录）：
    python engineering/scripts/check_topic.py                # 检查三份模板与 out/ 全部学生单、教师讲义
    python engineering/scripts/check_topic.py <file.html>    # 定向检查指定文件

只读，不改任何文件。发现违规项时退出码为 1。
"""

import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "out"
TPL_TOPIC = ROOT / "engineering" / "templates" / "专题页模板.html"
TPL_PRACTICE = ROOT / "engineering" / "templates" / "单页练习模板.html"
TPL_TEACHER = ROOT / "engineering" / "templates" / "教师讲义模板.html"
TEMPLATES = {TPL_TOPIC.resolve(), TPL_PRACTICE.resolve(), TPL_TEACHER.resolve()}

FORBIDDEN_EXT = (
    ("外链 http://", re.compile(r"http://", re.I)),
    ("外链 https://", re.compile(r"https://", re.I)),
    ("外部脚本 <script src=", re.compile(r"<script\s+[^>]*src\s*=", re.I)),
    ("外部样式/链接 <link", re.compile(r"<link\s", re.I)),
)

FORBIDDEN_JS = (
    ("ES2020 可选链 ?.", re.compile(r"\?\.")),
    ("ES2020 空值合并 ??", re.compile(r"\?\?")),
    ("ES2019 .flat(", re.compile(r"\.flat\(")),
    ("ES2019 Object.fromEntries", re.compile(r"Object\.fromEntries")),
)

COMMON_TOKENS = (
    ('id="src"', '隐藏正文容器 #src'),
    ('class="app"', '一屏一课应用壳 .app'),
    ("beforeprint", "打印前归位钩子 beforeprint"),
    ("afterprint", "打印后还原钩子 afterprint"),
    ("@media print", "打印样式 @media print"),
)

STUDENT_TOKENS = (
    ("btn-export", "正文导出按钮 #btn-export"),
    ("btn-export2", "顶栏导出按钮 #btn-export2"),
    ("jiaoxue-xunlian/v1", "作答导出 JSON schema"),
)

TOPIC_3D_TOKENS = (
    ("isoFrame", "等距固定画框 isoFrame"),
    ("isoArc3D", "3D 有向拱弧 isoArc3D"),
    ("discEdge", "圆盘边缘缩进 discEdge"),
    ("isoTip", "画布底部提示条 isoTip"),
    ("btn-play", "自动播放按钮 #btn-play"),
)

TEACHER_TOKENS = (
    ("教师用 · 请勿发给学生", "教师用醒目标识"),
    ("card-rubric", "右栏评分点与易错卡片"),
)

TEACHER_LEAK = ("参考解答与讲评", "评分点：", "请勿发给学生")


class ShellHTMLParser(HTMLParser):
    """提取真实 DOM 的 id、章节 h2.sec 与步骤数、题目控件和脚本块。"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = []
        self.scripts = []
        self.sec_steps = {}
        self.data_qs = set()
        self.inputs = set()
        self.has_q_host = False
        self._in_script = False
        self._script_buf = []
        self._cur_sec = None

    def handle_starttag(self, tag, attrs):
        amap = {k.lower(): (v or "") for k, v in attrs}
        if tag.lower() == "script":
            self._in_script = True
            self._script_buf = []
            return
        if "id" in amap and amap["id"]:
            self.ids.append(amap["id"])
            if amap["id"] == "q-host":
                self.has_q_host = True
        if tag.lower() == "h2" and "sec" in amap.get("class", "").split():
            sid = amap.get("id", "")
            if sid:
                self._cur_sec = sid
                self.sec_steps.setdefault(sid, 0)
        elif self._cur_sec and "data-step" in amap:
            self.sec_steps[self._cur_sec] += 1
        if "data-q" in amap and amap["data-q"]:
            self.data_qs.add(amap["data-q"])
        if "data-fill" in amap and amap["data-fill"]:
            self.inputs.add(amap["data-fill"])
        if "data-code" in amap and amap["data-code"]:
            self.inputs.add(amap["data-code"])

    def handle_endtag(self, tag):
        if tag.lower() == "script" and self._in_script:
            self.scripts.append("".join(self._script_buf))
            self._in_script = False
            self._script_buf = []

    def handle_data(self, data):
        if self._in_script:
            self._script_buf.append(data)


def classify(path):
    rp = path.resolve()
    if rp == TPL_TEACHER.resolve() or "教师工具" in path.parts:
        return "teacher"
    if rp == TPL_TOPIC.resolve() or "专题" in path.parts:
        return "topic"
    return "practice"


def parse_course(script_text):
    m = re.search(r"var\s+COURSE\s*=\s*\[([\s\S]*?)\n\];", script_text)
    if not m:
        return None
    lessons = []
    for lm in re.finditer(r"\{[^{}]*?\bid\s*:\s*\"([^\"]+)\"[^{}]*?\}", m.group(1)):
        obj = lm.group(0)
        lid = lm.group(1)
        tm = re.search(r"\bt\s*:\s*\"([^\"]+)\"", obj)
        is_demo = bool(re.search(r"\bdemo\s*:\s*(?:1|true)\b", obj))
        lessons.append((lid, tm.group(1) if tm else "", is_demo))
    return lessons


def parse_questions(script_text):
    m = re.search(r"var\s+QUESTIONS\s*=\s*\[([\s\S]*?)\];", script_text)
    if not m:
        return None
    out = []
    for qm in re.finditer(r"\{[^{}]*?\bid\s*:\s*\"([^\"]+)\"[^{}]*?\}", m.group(1)):
        obj = qm.group(0)
        qid = qm.group(1)
        tm = re.search(r"\btype\s*:\s*\"([^\"]+)\"", obj)
        out.append((qid, tm.group(1) if tm else ""))
    return out


def check_file(path, seen_keys):
    kind = classify(path)
    is_template = path.resolve() in TEMPLATES
    text = path.read_text(encoding="utf-8", errors="replace")
    errors = []

    # 1. 离线零外链
    for label, pat in FORBIDDEN_EXT:
        if pat.search(text):
            errors.append(f"命中禁止项：{label}")

    # 2. 必备骨架标记
    tokens = list(COMMON_TOKENS)
    if kind == "teacher":
        tokens += list(TEACHER_TOKENS)
    else:
        tokens += list(STUDENT_TOKENS)
        if kind == "topic":
            tokens += list(TOPIC_3D_TOKENS)
    for token, desc in tokens:
        if token not in text:
            errors.append(f"缺少必备骨架：{desc}（{token}）")

    # 3. DOM 解析与重复 id
    parser = ShellHTMLParser()
    parser.feed(text)
    dups = [k for k, c in Counter(parser.ids).items() if c > 1]
    if dups:
        errors.append("存在重复 HTML id：" + ", ".join(sorted(dups)))

    script_all = "\n".join(parser.scripts)

    # 4. ES2017 语法兼容
    for label, pat in FORBIDDEN_JS:
        if pat.search(script_all):
            errors.append(f"脚本不兼容 ES2017：{label}")

    # 5. KEY 唯一性
    km = re.search(r"var\s+KEY\s*=\s*\"([^\"]+)\"", script_all)
    key = km.group(1) if km else ""
    if not key:
        errors.append("缺少 localStorage 存档键 KEY")
    else:
        if not is_template and "TEMPLATE" in key.upper():
            errors.append(f"未替换模板占位存档键 KEY={key}")
        if key in seen_keys:
            errors.append(f"存档键 KEY={key} 与 {seen_keys[key]} 冲突")
        else:
            seen_keys[key] = path.relative_to(ROOT).as_posix()

    # 6. COURSE 与 #src / AlgoPlayer.mount 匹配
    lessons = parse_course(script_all)
    if not lessons:
        errors.append("无法解析 COURSE 课程树或课次为空")
    else:
        mounted = set(re.findall(r"AlgoPlayer\.mount\s*\(\s*\{[\s\S]*?\bel\s*:\s*\"([^\"]+)\"", script_all))
        demo_cnt = 0
        lesson_ids = set()
        for lid, title, is_demo in lessons:
            lesson_ids.add(lid)
            if is_demo:
                demo_cnt += 1
                if lid not in mounted:
                    errors.append(f"演示课 {lid}（{title}）未调用 AlgoPlayer.mount 注册")
            else:
                if lid not in parser.sec_steps:
                    errors.append(f"讲解/讲义节 {lid}（{title}）在 #src 中缺少 <h2 class=\"sec\" id=\"{lid}\">")
                elif parser.sec_steps[lid] < 1 and not (lid == "s12" and parser.has_q_host):
                    errors.append(f"讲解/讲义节 {lid}（{title}）缺少 data-step 标记")
        if kind == "topic":
            if "s12" not in lesson_ids:
                errors.append("COURSE 缺少练习课 s12（顶栏「练习」标签页依赖）")
            if not is_template and demo_cnt < 3:
                errors.append(f"等距 3D 演示课不足 3 个（当前 {demo_cnt} 个）")

    # 7. 学生单专属：PAGE.id、QUESTIONS、防教师内容泄漏
    qs = []
    if kind != "teacher":
        pm = re.search(r"var\s+PAGE\s*=\s*\{[^{}]*?\bid\s*:\s*\"([^\"]*)\"", script_all)
        page_id = pm.group(1) if pm else ""
        if not page_id:
            errors.append("缺少 PAGE.id")
        elif kind == "topic" and not is_template and not path.name.startswith(page_id + "_"):
            errors.append(f"文件名 {path.name} 与 PAGE.id={page_id} 前缀不一致")

        qs = parse_questions(script_all) or []
        if not qs:
            errors.append("无法解析 QUESTIONS 或题目为空")
        else:
            if kind == "topic" and not is_template and not (4 <= len(qs) <= 6):
                errors.append(f"专题页题目数量应为 4 到 6 题（当前 {len(qs)} 题）")
            if not parser.has_q_host:
                for qid, qtype in qs:
                    if qtype == "code":
                        if (qid + "py") not in parser.inputs or (qid + "cpp") not in parser.inputs:
                            errors.append(f"编程题 {qid} 缺少 data-code=\"{qid}py\" 或 \"{qid}cpp\"")
                    elif qid not in parser.inputs:
                        errors.append(f"题目 {qid} 缺少 data-fill=\"{qid}\" 或 data-code=\"{qid}\" 控件")

        if not is_template:
            for leak in TEACHER_LEAK:
                if leak in text:
                    errors.append(f"学生页疑似混入教师参考解答内容：{leak}")

    return errors, kind, len(lessons or ()), len(qs)


def collect_targets(args):
    if args:
        return [Path(a).resolve() for a in args]
    files = [p for p in (TPL_TOPIC, TPL_PRACTICE, TPL_TEACHER) if p.exists()]
    if OUT_DIR.exists():
        for p in sorted(OUT_DIR.rglob("*.html")):
            if p.name != "index.html":
                files.append(p)
    return files


def main():
    targets = collect_targets(sys.argv[1:])
    if not targets:
        print("未找到待检查的页面。")
        return 0
    seen_keys = {}
    failed = 0
    for p in targets:
        rel = p.relative_to(ROOT).as_posix() if p.is_relative_to(ROOT) else str(p)
        errs, kind, lcnt, qcnt = check_file(p, seen_keys)
        tag = {"topic": "专题", "practice": "练习单", "teacher": "教师讲义"}[kind]
        if errs:
            failed += 1
            print(f"[FAIL] [{tag}] {rel}")
            for e in errs:
                print(f"  - {e}")
        else:
            info = f"{lcnt} 节" if kind == "teacher" else f"{lcnt} 课，{qcnt} 题"
            print(f"[OK]   [{tag}] {rel}（{info}）")
    print(f"一屏一课体检：{len(targets)} 个文件，通过 {len(targets) - failed} 个，失败 {failed} 个")
    return int(bool(failed))


if __name__ == "__main__":
    sys.exit(main())
