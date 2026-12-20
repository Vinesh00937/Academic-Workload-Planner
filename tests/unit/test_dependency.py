"""Unit tests - FR-06 dependency validation."""
import pytest

from app.services import dependency_service as ds


def test_ut_dep_01_incomplete_prerequisite_blocks_completion():
    with pytest.raises(ds.DependencyError):
        ds.validate_completion([{"title": "Proposal", "status": "In Progress"}])


def test_ut_dep_02_completed_prerequisites_permit_completion():
    ds.validate_completion([{"title": "A", "status": "Done"}, {"title": "B", "status": "Done"}])
    ds.validate_completion([])


def test_ut_dep_03_self_dependency_rejected():
    with pytest.raises(ds.DependencyError):
        ds.validate_new_dependency(1, 1, [])


def test_ut_dep_04_direct_cycle_rejected():
    with pytest.raises(ds.DependencyError):
        ds.validate_new_dependency(1, 2, [(2, 1)])             # 2 depends on 1; now 1 depends on 2


def test_ut_dep_05_transitive_cycle_rejected():
    edges = [(2, 1), (3, 2), (4, 3)]
    with pytest.raises(ds.DependencyError):
        ds.validate_new_dependency(1, 4, edges)
    ds.validate_new_dependency(4, 1, edges)                     # same direction as chain is fine


def test_ut_dep_06_duplicate_rejected_and_diamond_allowed():
    with pytest.raises(ds.DependencyError):
        ds.validate_new_dependency(2, 1, [(2, 1)])
    ds.validate_new_dependency(4, 3, [(2, 1), (3, 1), (4, 2)])  # diamond, no cycle


def test_ut_dep_07_reopen_blocked_when_dependent_done():
    with pytest.raises(ds.DependencyError):
        ds.validate_reopen([{"title": "Final", "status": "Done"}])
    ds.validate_reopen([{"title": "Final", "status": "Todo"}])
