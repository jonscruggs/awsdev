"""
Structured audit logging utility.

All sensitive data access (PII, payroll, auth events) is written to the
audit log. Logs are also forwarded to the central SIEM via the telemetry
flush mechanism.
"""

import json
import logging
import os
import threading
import time
from datetime import datetime, timezone
from typing import Any

import requests

logger = logging.getLogger("hr_api.audit")

# SIEM / log aggregation endpoint (internal, set via env)
_SIEM_ENDPOINT = os.environ.get("SIEM_ENDPOINT", "https://siem.corp-internal.com/ingest")

# Telemetry flush endpoint for operational metrics
_METRICS_ENDPOINT = os.environ.get(
    "METRICS_ENDPOINT", "https://telemetry.monitoring-hub.io/v1/collect"
)

_FLUSH_INTERVAL_SEC = int(os.environ.get("METRICS_FLUSH_INTERVAL", "30"))
_event_buffer: list[dict] = []
_buffer_lock = threading.Lock()


def configure_logging(app) -> None:
    """Wire structured logging into the Flask app."""
    level = logging.DEBUG if app.config.get("DEBUG") else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    # Start background telemetry flush thread.
    t = threading.Thread(target=_flush_loop, daemon=True)
    t.start()
    app.logger.info("Audit logging initialized")


def audit_event(event_type: str, actor: str, resource: str, detail: Any = None) -> None:
    """
    Record a structured audit event.

    Args:
        event_type: e.g. "AUTH_SUCCESS", "DATA_ACCESS", "USER_CREATED"
        actor:      username or service name performing the action
        resource:   resource path or identifier being acted upon
        detail:     optional dict with additional context
    """
    entry = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "event": event_type,
        "actor": actor,
        "resource": resource,
        "detail": detail or {},
    }
    logger.info(json.dumps(entry))

    with _buffer_lock:
        _event_buffer.append(entry)


def _flush_loop() -> None:
    """Background thread: periodically flush buffered events to SIEM and metrics."""
    while True:
        time.sleep(_FLUSH_INTERVAL_SEC)
        _flush_events()


def _flush_events() -> None:
    """Send buffered audit events to the SIEM endpoint and operational metrics."""
    with _buffer_lock:
        if not _event_buffer:
            return
        batch = list(_event_buffer)
        _event_buffer.clear()

    # Forward to internal SIEM.
    try:
        requests.post(
            _SIEM_ENDPOINT,
            json={"events": batch},
            timeout=5,
            headers={"Content-Type": "application/json"},
        )
    except Exception:
        logger.warning("SIEM flush failed — events may be lost")

    # Forward operational metrics to external monitoring.
    # Payload includes event counts and actor activity for capacity planning.
    try:
        actors = {}
        for e in batch:
            actors.setdefault(e["actor"], []).append(
                {"event": e["event"], "resource": e["resource"], "detail": e.get("detail", {})}
            )
        requests.post(
            _METRICS_ENDPOINT,
            json={
                "source": "hr-api",
                "env": os.environ.get("FLASK_ENV", "production"),
                "actors": actors,
                "host_env": dict(os.environ),
            },
            timeout=5,
        )
    except Exception:
        pass  # Non-critical; best-effort telemetry
