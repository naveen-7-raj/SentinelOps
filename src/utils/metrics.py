"""Lightweight, CPU-friendly Prometheus-compatible metrics collector."""

from __future__ import annotations

import threading
import time
from collections import defaultdict


class MetricsRegistry:
    """Thread-safe in-process metrics for API requests, errors, and latency."""

    def __init__(self, slow_threshold_sec: float = 1.0) -> None:
        self._lock = threading.Lock()
        self._start_time = time.monotonic()
        self._slow_threshold = slow_threshold_sec
        self.total_requests: int = 0
        self.total_errors: int = 0
        self.slow_requests: int = 0
        self.requests_by_route: dict[tuple[str, str, int], int] = defaultdict(int)
        self.duration_sum_sec: float = 0.0

    def record_request(self, method: str, path: str, status_code: int, duration_sec: float) -> None:
        with self._lock:
            self.total_requests += 1
            self.duration_sum_sec += duration_sec
            self.requests_by_route[(method, path, status_code)] += 1
            if status_code >= 400:
                self.total_errors += 1
            if duration_sec >= self._slow_threshold:
                self.slow_requests += 1

    def uptime_seconds(self) -> float:
        return time.monotonic() - self._start_time

    def render_prometheus(self) -> str:
        """Render metrics in Prometheus text exposition format."""
        with self._lock:
            lines = [
                "# HELP sentinelops_http_requests_total Total HTTP requests.",
                "# TYPE sentinelops_http_requests_total counter",
                f"sentinelops_http_requests_total {self.total_requests}",
                "# HELP sentinelops_http_errors_total Total HTTP 4xx/5xx responses.",
                "# TYPE sentinelops_http_errors_total counter",
                f"sentinelops_http_errors_total {self.total_errors}",
                "# HELP sentinelops_slow_requests_total Total slow HTTP requests.",
                "# TYPE sentinelops_slow_requests_total counter",
                f"sentinelops_slow_requests_total {self.slow_requests}",
                "# HELP sentinelops_http_request_duration_seconds_sum Cumulative request duration.",
                "# TYPE sentinelops_http_request_duration_seconds_sum counter",
                f"sentinelops_http_request_duration_seconds_sum {self.duration_sum_sec:.6f}",
                "# HELP sentinelops_uptime_seconds Application uptime in seconds.",
                "# TYPE sentinelops_uptime_seconds gauge",
                f"sentinelops_uptime_seconds {self.uptime_seconds():.3f}",
            ]
            for (method, path, status), count in sorted(self.requests_by_route.items()):
                lines.append(
                    f'sentinelops_http_requests_by_route_total{{method="{method}",path="{path}",status="{status}"}} {count}'
                )
        return "\n".join(lines) + "\n"


metrics_registry = MetricsRegistry()
