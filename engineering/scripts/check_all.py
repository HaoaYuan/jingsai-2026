"""运行课程自检、参考解验证和全仓网页链接检查。"""

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CHECKS = (
    ("内功/编程闯关/src/生成关卡.py", "--selftest"),
    ("内功/编程闯关/src/生成关卡.py", "--verify-only"),
    ("赛项/大数分解/src/生成练习页.py", "--selftest"),
    ("赛项/大数分解/src/生成练习页.py", "--verify"),
    ("内功/数学原理/src/生成数学原理网页.py", "--selftest"),
    ("内功/数学原理/src/生成数学原理网页.py", "--verify"),
    ("engineering/scripts/check_links.py", "--orphans"),
)


def main():
    failed = []
    for script, option in CHECKS:
        print(f"\n{script} {option}", flush=True)
        result = subprocess.run([sys.executable, "-X", "utf8", script, option], cwd=ROOT)
        if result.returncode:
            failed.append(f"{script} {option}")
    if failed:
        print("\n未通过的检查", *failed, sep="\n", file=sys.stderr)
    return int(bool(failed))


if __name__ == "__main__":
    sys.exit(main())
