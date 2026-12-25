"""全仓「一屏一课」学生单、教师讲义、思维导图、目录页与三份工程模板专项体检脚本。

用法（在仓库根目录）：
    python engineering/scripts/check_topic.py                # 检查三份模板与 out/ 全部 HTML
    python engineering/scripts/check_topic.py <file.html>    # 定向检查指定文件

只读，不改任何文件。发现违规项时退出码为 1。
"""

import json
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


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
    ('id="src"', "隐藏正文容器 #src"),
    ('class="app"', "一屏一课应用壳 .app"),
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
STUDENT_MINDMAP_LEAK = ("teacher-tools", "teacher-practice", "参考解答", "请勿发给学生", '"thref"')
INDEX_LEAK = ("teacher-tools", "teacher-practice", "参考解答", "请勿发给学生")
BAD_CODE_JOIN = '[val(q.id + "py"), val(q.id + "cpp")].join('
EXTERNAL_HREF = re.compile(r"^(https?:|mailto:|javascript:|data:|tel:|blob:|#|//)", re.I)


class ShellHTMLParser(HTMLParser):
    """提取真实 DOM 的 meta page-kind、id、a href、章节 h2.sec 与步骤数、题目控件和脚本块。"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.page_kind = ""
        self.ids = []
        self.hrefs = []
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
        tlow = tag.lower()
        if tlow == "meta" and amap.get("name", "").lower() == "page-kind":
            self.page_kind = amap.get("content", "").strip().lower()
        if tlow == "a" and amap.get("href"):
            self.hrefs.append(amap["href"].strip())
        if tlow == "script":
            self._in_script = True
            self._script_buf = []
            return
        if "id" in amap and amap["id"]:
            self.ids.append(amap["id"])
            if amap["id"] == "q-host":
                self.has_q_host = True
        if tlow == "h2" and "sec" in amap.get("class", "").split():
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


def classify(path, page_kind):
    rp = path.resolve()
    if path.name == "index.html":
        return "index"
    if page_kind == "mindmap-teacher" and "teacher-tools" in path.parts:
        return "mindmap-teacher"
    if page_kind == "mindmap" and "teacher-tools" not in path.parts and "topics" not in path.parts:
        return "mindmap"
    if rp == TPL_TEACHER.resolve() or "teacher-tools" in path.parts:
        return "teacher"
    if rp == TPL_TOPIC.resolve() or "topics" in path.parts or "weekly-lessons" in path.parts:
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


def check_static_links(path, hrefs, errors):
    for raw in hrefs:
        if EXTERNAL_HREF.match(raw):
            continue
        rel_path = unquote(urlsplit(raw).path)
        if not rel_path:
            continue
        dest = (path.parent / rel_path).resolve()
        if not dest.exists():
            errors.append(f"静态断链：{raw}")


def collect_mindmap_leaves(node, out):
    children = node.get("children") or []
    if not children:
        out.append(node)
    else:
        for ch in children:
            collect_mindmap_leaves(ch, out)


def check_mindmap_data(path, kind, script_all, text, errors):
    is_teacher = (kind == "mindmap-teacher")
    if "@media print" not in text:
        errors.append("缺少打印样式 @media print")
    if is_teacher:
        if "教师用 · 请勿发给学生" not in text:
            errors.append("教师版导图缺少「教师用 · 请勿发给学生」标识")
    else:
        for leak in STUDENT_MINDMAP_LEAK:
            if leak in text:
                errors.append(f"学生版导图混入教师敏感内容：{leak}")

    m = re.search(r"var\s+DATA\s*=\s*(\{[\s\S]*?\});", script_all)
    if not m:
        errors.append("导图页面缺少内嵌 var DATA = {...}; data-cn")
        return 0
    try:
        data = json.loads(m.group(1))
    except Exception as exc:
        errors.append(f"导图 var DATA JSON 解析失败：{exc}")
        return 0

    views = ("full", "discipline", "plan", "status")
    leaf_sets = {}
    full_leaves = []
    for vk in views:
        if vk not in data or not isinstance(data[vk], dict):
            errors.append(f"导图 DATA 缺少 {vk} 视图")
            continue
        leaves = []
        collect_mindmap_leaves(data[vk], leaves)
        ids = [x.get("id", "") for x in leaves]
        dups = [k for k, c in Counter(ids).items() if c > 1]
        if dups:
            errors.append(f"导图 {vk} 视图存在重复节点编号：{', '.join(sorted(dups))}")
        if "" in ids:
            errors.append(f"导图 {vk} 视图存在空编号节点")
        leaf_sets[vk] = set(ids)
        if vk == "full":
            full_leaves = leaves

    if len(leaf_sets) == len(views):
        base = leaf_sets["full"]
        for vk in views[1:]:
            if leaf_sets[vk] != base:
                diff = sorted(base ^ leaf_sets[vk])
                errors.append(f"导图四视图编号不一致：full^{vk}={diff[:6]}")

    # 校验统计口径（含 L1-L5 五级难度统计）
    st = data.get("stats") or {}
    expected_stats = {
        "total": len(full_leaves),
        "done": sum(1 for x in full_leaves if x.get("status") == "done"),
        "archive": sum(1 for x in full_leaves if x.get("status") == "archive"),
        "todo": sum(1 for x in full_leaves if x.get("status") == "todo"),
        "p1_all": sum(1 for x in full_leaves if x.get("pri") == "P1"),
        "p1_todo": sum(1 for x in full_leaves if x.get("status") == "todo" and x.get("pri") == "P1"),
    }
    for k, exp_v in expected_stats.items():
        if st.get(k) != exp_v:
            errors.append(f"导图 stats.{k} 口径不符：声明 {st.get(k)}，实际 {exp_v}")
    lv_st = st.get("levels") or {}
    for lv in ("L1", "L2", "L3", "L4", "L5"):
        exp_lv = sum(1 for x in full_leaves if x.get("level") == lv)
        if lv_st.get(lv) != exp_lv:
            errors.append(f"导图 stats.levels.{lv} 口径不符：声明 {lv_st.get(lv)}，实际 {exp_lv}")

    # 校验全部动态链接（学生版严禁出现 thref 或指向教师目录的 href）
    link_checked = set()
    for vk in views:
        if vk not in data:
            continue
        leaves = []
        collect_mindmap_leaves(data[vk], leaves)
        for node in leaves:
            nid = node.get("id", "?")
            if not is_teacher and node.get("thref"):
                errors.append(f"学生版导图节点 {nid} 含有教师链接 thref")
            keys = ("href", "thref") if is_teacher else ("href",)
            for lk in keys:
                raw = node.get(lk) or ""
                if not raw or EXTERNAL_HREF.match(raw):
                    continue
                if not is_teacher and ("teacher-tools" in raw or "参考解答" in raw or "teacher-practice" in raw):
                    errors.append(f"学生版导图节点 {nid} 链接指向教师资源：{raw}")
                if (lk, raw) in link_checked:
                    continue
                link_checked.add((lk, raw))
                rel_p = unquote(urlsplit(raw).path)
                if not (path.parent / rel_p).resolve().exists():
                    errors.append(f"导图动态断链（{nid}.{lk}）：{raw}")

    return len(full_leaves)


def check_file(path, seen_keys):
    is_template = path.resolve() in TEMPLATES
    text = path.read_text(encoding="utf-8", errors="replace")
    errors = []

    # 1. 离线零外链
    for label, pat in FORBIDDEN_EXT:
        if pat.search(text):
            errors.append(f"命中禁止项：{label}")

    # 2. DOM 解析、分类、重复 id、静态链接
    parser = ShellHTMLParser()
    parser.feed(text)
    kind = classify(path, parser.page_kind)

    dups = [k for k, c in Counter(parser.ids).items() if c > 1]
    if dups:
        errors.append("存在重复 HTML id：" + ", ".join(sorted(dups)))

    check_static_links(path, parser.hrefs, errors)

    script_all = "\n".join(parser.scripts)
    for label, pat in FORBIDDEN_JS:
        if pat.search(script_all):
            errors.append(f"脚本不兼容 ES2017：{label}")

    # 3. 专题目录 index.html 专检（防教师链接泄漏）
    if kind == "index":
        for leak in INDEX_LEAK:
            if leak in text:
                errors.append(f"学生目录页混入教师资源入口：{leak}")
        return errors, kind, len(parser.hrefs), 0

    # 4. 思维导图专检（学生版 / 教师版）
    if kind in ("mindmap", "mindmap-teacher"):
        n_cnt = check_mindmap_data(path, kind, script_all, text, errors)
        return errors, kind, n_cnt, 0

    # 5. 一屏一课必备骨架标记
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

    # 6. 防编程题空答无条件拼接分隔符回潮（P1-04）
    if kind in ("topic", "practice") and BAD_CODE_JOIN in script_all:
        errors.append("编程题导出仍使用无条件 join 分隔符（空答会被误判为已作答）")

    # 7. KEY 唯一性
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
            seen_keys[key] = path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)

    # 8. COURSE 与 #src / AlgoPlayer.mount 匹配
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

    # 9. 学生单专属：PAGE.id、QUESTIONS、防教师内容泄漏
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
            files.append(p)
    return files


def main():
    targets = collect_targets(sys.argv[1:])
    if not targets:
        print("未找到待检查的页面。")
        return 0
    seen_keys = {}
    failed = 0
    tag_map = {
        "topic": "topics",
        "practice": "练习单",
        "teacher": "教师讲义",
        "mindmap": "导图·学生",
        "mindmap-teacher": "导图·教师",
        "index": "目录",
    }
    for p in targets:
        rel = p.relative_to(ROOT).as_posix() if p.is_relative_to(ROOT) else str(p)
        errs, kind, lcnt, qcnt = check_file(p, seen_keys)
        tag = tag_map[kind]
        if errs:
            failed += 1
            print(f"[FAIL] [{tag}] {rel}")
            for e in errs:
                print(f"  - {e}")
        else:
            if kind in ("mindmap", "mindmap-teacher"):
                info = f"{lcnt} 项四视图与 L1–L5 一致"
            elif kind == "index":
                info = f"{lcnt} 条链接零断链"
            elif kind == "teacher":
                info = f"{lcnt} 节"
            else:
                info = f"{lcnt} 课，{qcnt} 题"
            print(f"[OK]   [{tag}] {rel}（{info}）")
    print(f"一屏一课与导图体检：{len(targets)} 个文件，通过 {len(targets) - failed} 个，失败 {failed} 个")
    return int(bool(failed))


if __name__ == "__main__":
    sys.exit(main())
