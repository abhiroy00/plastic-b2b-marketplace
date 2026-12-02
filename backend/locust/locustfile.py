"""Baseline load test for Phase 1 endpoints.

Run (see docs/testing/testing-strategy.md for the documented baseline workload):

    locust -f locust/locustfile.py --headless -u 20 -r 5 -t 60s --host http://localhost:8000 \
        --csv perf-results --only-summary

Targets (engineering goals, not guarantees): read p95 < 300 ms, write p95 < 500 ms.
Set LOAD_TEST_EMAIL / LOAD_TEST_PASSWORD to a synthetic dev account (never a real one).
"""

import os

from locust import HttpUser, between, task


class ApiUser(HttpUser):
    wait_time = between(0.5, 1.5)

    def on_start(self):
        self.client.get("/api/v1/auth/csrf/")
        token = self.client.cookies.get("pcm_csrf", "")
        email = os.environ.get("LOAD_TEST_EMAIL", "customer@example.test")
        password = os.environ["LOAD_TEST_PASSWORD"]
        self.client.headers["X-CSRFToken"] = token
        self.client.post(
            "/api/v1/auth/login/", json={"email": email, "password": password}, name="login"
        )

    @task(5)
    def me(self):
        self.client.get("/api/v1/auth/me/", name="me")

    @task(3)
    def organizations(self):
        self.client.get("/api/v1/organizations/", name="organizations")

    @task(2)
    def health(self):
        self.client.get("/api/v1/health/", name="health")

    @task(1)
    def ready(self):
        self.client.get("/api/v1/ready/", name="ready")
