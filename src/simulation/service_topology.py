"""Configurable multi-service topology and dependency graph for SentinelOps v0.3.0."""

from __future__ import annotations

from dataclasses import dataclass

DEFAULT_SERVICES: tuple[str, ...] = (
    "api_gateway",
    "auth_service",
    "user_service",
    "payment_service",
    "database_service",
    "notification_service",
)

# Directed edges: service -> tuple of downstream dependencies
DEFAULT_DEPENDENCIES: dict[str, tuple[str, ...]] = {
    "api_gateway": ("auth_service", "payment_service"),
    "auth_service": ("user_service",),
    "user_service": ("database_service", "notification_service"),
    "payment_service": ("database_service",),
    "database_service": (),
    "notification_service": (),
}


@dataclass(frozen=True)
class ServiceTopology:
    """Represents a directed acyclic graph (DAG) of microservice dependencies."""

    services: tuple[str, ...] = DEFAULT_SERVICES
    dependencies: dict[str, tuple[str, ...]] | None = None

    def __post_init__(self) -> None:
        if self.dependencies is None:
            object.__setattr__(self, "dependencies", dict(DEFAULT_DEPENDENCIES))
        self.validate()

    def validate(self) -> None:
        """Ensure all referenced services exist and the dependency graph is acyclic."""
        assert self.dependencies is not None
        known = set(self.services)
        for src, targets in self.dependencies.items():
            if src not in known:
                raise ValueError(f"Unknown source service: '{src}'")
            for tgt in targets:
                if tgt not in known:
                    raise ValueError(f"Unknown target service: '{tgt}'")

        # Cycle detection via DFS
        visiting: set[str] = set()
        visited: set[str] = set()

        def _dfs(node: str) -> None:
            if node in visited:
                return
            if node in visiting:
                raise ValueError(f"Cycle detected involving service '{node}'.")
            visiting.add(node)
            for nxt in self.dependencies.get(node, ()):
                _dfs(nxt)
            visiting.remove(node)
            visited.add(node)

        for svc in self.services:
            _dfs(svc)

    def get_downstream(self, service: str) -> tuple[str, ...]:
        """Return direct downstream dependencies of a service."""
        assert self.dependencies is not None
        if service not in self.services:
            raise ValueError(f"Unknown service: '{service}'")
        return self.dependencies.get(service, ())

    def get_upstream(self, service: str) -> tuple[str, ...]:
        """Return services that directly depend on the given service."""
        assert self.dependencies is not None
        if service not in self.services:
            raise ValueError(f"Unknown service: '{service}'")
        return tuple(
            src for src, targets in self.dependencies.items() if service in targets
        )
