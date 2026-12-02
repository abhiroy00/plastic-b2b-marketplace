"""commit-msg hook: enforce Conventional Commits (https://www.conventionalcommits.org)."""

import re
import sys
from pathlib import Path

PATTERN = re.compile(
    r"^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\([a-z0-9._-]+\))?!?: .{1,100}$"
)


def main() -> int:
    first_line = Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()[0].strip()
    if first_line.startswith(("Merge ", "Revert ")) or PATTERN.match(first_line):
        return 0
    print(
        "Commit message must follow Conventional Commits, e.g. 'feat(auth): add refresh rotation'.\n"
        f"Got: {first_line!r}"
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
