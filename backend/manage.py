#!/usr/bin/env python
import os
import sys
from pathlib import Path


def load_local_env(path: Path) -> None:
    """Developer convenience: read ``KEY=value`` lines from the repo's ``.env``, if present.

    Variables already set in the real environment win. Servers do not use this: they
    start through Gunicorn/Celery with their environment already provided.
    """
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        key, separator, value = line.strip().partition("=")
        if separator and not key.startswith("#"):
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def main() -> None:
    load_local_env(Path(__file__).resolve().parent.parent / ".env")
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
