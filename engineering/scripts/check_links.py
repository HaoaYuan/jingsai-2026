"""全仓网页链接检查：断链、孤岛页、从首页可达的页面数。

用法（在仓库根目录）：
    python engineering/scripts/check_links.py            # 有断链或缺失资源时退出码为 1
    python engineering/scripts/check_links.py --orphans  # 额外列出没有入口的页面

只读，不改任何文件。除了标签上的 href / src，也识别页面脚本里
"file": "xxx.html" 这种按文件名跳转的写法（按唯一文件名解析）。
只检查目标文件是否存在，不检查 #锚点 在目标页里是否存在。
"""
import argparse
import json
import re
import sys
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
SKIP = {".git", ".tmp", "out", "node_modules", ".mimosa", ".v2c", ".video_agent", "__pycache__"}
# 被脚本读取、而不是给人打开的页面
NOT_PAGES = {"course-template.html"}
JS_FILE = re.compile(r"""["']file["']\s*:\s*["']([^"']+\.html)["']""")
EXTERNAL = re.compile(r"^(https?:|mailto:|javascript:|data:|tel:|blob:|//)", re.I)


class Links(HTMLParser):
    """只收集真实标签上的 href / src 属性。"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.targets = []

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name in ("href", "src") and value:
                self.targets.append(value.strip())


def collect_pages():
    return sorted(
        p for p in ROOT.rglob("*.html")
        if not any(part in SKIP for part in p.relative_to(ROOT).parts) and p.name not in NOT_PAGES
    )


def resolve(page, target, by_name):
    """先按相对路径解析；脚本里只写了文件名的，按全仓唯一同名文件解析。"""
    dest = (page.parent / target).resolve()
    if dest.exists():
        return dest
    matches = by_name.get(target, ())
    if "/" not in target and len(matches) == 1:
        return matches[0]
    return dest


def scan():
    pages = collect_pages()
    page_set = set(pages)
    by_name = defaultdict(list)
    for page in pages:
        by_name[page.name].append(page)

    edges, broken, missing = defaultdict(set), set(), set()
    for page in pages:
        text = page.read_text(encoding="utf-8", errors="replace")
        parser = Links()
        parser.feed(text)
        targets = [(t, {}) for t in parser.targets]
        targets.extend((t, by_name) for t in JS_FILE.findall(text))
        for url, candidates in targets:
            if EXTERNAL.match(url):
                continue
            target = unquote(urlsplit(url).path)
            if not target:
                continue
            dest = resolve(page, target, candidates)
            if not dest.exists():
                (broken if dest.suffix.lower() in (".html", ".htm") else missing).add((page, target))
            elif dest in page_set:
                edges[page].add(dest)

    incoming = defaultdict(set)
    for src, dsts in edges.items():
        for dst in dsts:
            incoming[dst].add(src)

    start = ROOT / "index.html"
    seen, stack = {start}, [start]
    while stack:
        for nxt in edges.get(stack.pop(), ()):
            if nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    orphans = [p for p in pages if p.parent != ROOT and not incoming[p]]
    return pages, seen, sorted(broken), sorted(missing), orphans


def main():
    parser = argparse.ArgumentParser(description="检查全仓网页的链接")
    parser.add_argument("--orphans", action="store_true", help="列出没有任何页面链接进来的页面")
    parser.add_argument("--json", action="store_true", help="以 JSON 输出统计数字")
    args = parser.parse_args()

    pages, seen, broken, missing, orphans = scan()
    rel = lambda p: p.relative_to(ROOT).as_posix()
    if args.json:
        print(json.dumps({"pages": len(pages), "reachable": len(seen), "broken": len(broken),
                          "missing": len(missing), "orphans": len(orphans)}, ensure_ascii=False))
    else:
        print("网页 %d 个；从 index.html 可到达 %d 个；断链 %d 处；缺失资源 %d 处；无入口页面 %d 个"
              % (len(pages), len(seen), len(broken), len(missing), len(orphans)))
        for src, target in broken:
            print("  断链: %s -> %s" % (rel(src), target))
        for src, target in missing:
            print("  缺失资源: %s -> %s" % (rel(src), target))
        if args.orphans:
            for page in orphans:
                print("  无入口: " + rel(page))
    return 1 if broken or missing else 0


if __name__ == "__main__":
    sys.exit(main())
