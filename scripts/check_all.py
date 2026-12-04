"""运行课程自检、参考解验证和全仓网页链接检查。"""

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CHECKS = (
    ("source/01_编程闯关/生成关卡.py", "--selftest"),
    ("source/01_编程闯关/生成关卡.py", "--verify-only"),
    ("source/02_大数分解/生成练习页.py", "--selftest"),
    ("source/02_大数分解/生成练习页.py", "--verify"),
    ("source/04_数学原理/生成数学原理网页.py", "--selftest"),
    ("source/04_数学原理/生成数学原理网页.py", "--verify"),
    ("scripts/check_links.py", "--orphans"),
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
