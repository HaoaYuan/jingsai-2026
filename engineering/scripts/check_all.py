"""全仓网页链接检查与专题页专项体检（归档区的生成器已冻结，不再纳入日常自检）。"""

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CHECKS = (
    ("engineering/scripts/check_links.py", ("--orphans",)),
    ("engineering/scripts/check_topic.py", ()),
)


def main():
    failed = []
    for script, options in CHECKS:
        label = " ".join((script,) + options)
        print(f"\n{label}", flush=True)
        result = subprocess.run([sys.executable, "-X", "utf8", script, *options], cwd=ROOT)
        if result.returncode:
            failed.append(label)
    if failed:
        print("\n未通过的检查", *failed, sep="\n", file=sys.stderr)
    return int(bool(failed))


if __name__ == "__main__":
    sys.exit(main())
