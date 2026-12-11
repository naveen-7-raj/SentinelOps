"""Unit tests for multi-service topology and dependency graph."""

from __future__ import annotations

import pytest

from src.simulation.service_topology import DEFAULT_SERVICES, ServiceTopology


def test_default_topology_valid_and_has_six_services() -> None:
    topo = ServiceTopology()
    assert len(topo.services) == 6
    assert set(DEFAULT_SERVICES) == set(topo.services)
    assert topo.get_downstream("api_gateway") == ("auth_service", "payment_service")
    assert set(topo.get_upstream("database_service")) == {"user_service", "payment_service"}


def test_cycle_detection_raises() -> None:
    with pytest.raises(ValueError, match="Cycle detected"):
        ServiceTopology(
            services=("a", "b"),
            dependencies={"a": ("b",), "b": ("a",)},
        )


def test_unknown_service_raises() -> None:
    with pytest.raises(ValueError, match="Unknown target service"):
        ServiceTopology(
            services=("a",),
            dependencies={"a": ("missing",)},
        )
