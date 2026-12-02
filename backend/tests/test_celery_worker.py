"""Run a real Celery worker (memory broker) and execute tasks through it.

Runs in a clean subprocess so results do not depend on test ordering or on state left
by earlier tests. Proves task registration, serialisation and worker execution.
Redis-specific behaviour is covered by CI, which runs against a real Redis service.
"""

import os
import subprocess
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent

SCRIPT = """
import django
django.setup()
from celery.contrib.testing.worker import start_worker
from config.celery import app
app.conf.update(broker_url="memory://", result_backend="cache+memory://", task_always_eager=False)
from apps.core.tasks import ping
assert "apps.core.tasks.flush_expired_tokens" in app.tasks
with start_worker(app, perform_ping_check=False, pool="solo", loglevel="WARNING"):
    print("RESULT=" + ping.delay().get(timeout=30))
"""


def test_worker_executes_ping_task_end_to_end():
    env = dict(os.environ)
    env["DJANGO_SETTINGS_MODULE"] = "config.settings.testing"
    proc = subprocess.run(  # noqa: S603
        [sys.executable, "-c", SCRIPT],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
        timeout=90,
    )
    assert proc.returncode == 0, proc.stderr[-2000:]
    assert "RESULT=pong" in proc.stdout
