"""全仓网页链接检查（归档区的生成器已冻结，不再纳入日常自检）。"""

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CHECKS = (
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
