"""Inbound port for service health checks."""

from typing import Any, Protocol


class HealthCheckPort(Protocol):
    """Returns health diagnostics for the service, database, and harness."""

    def check(self) -> dict[str, Any]: ...
