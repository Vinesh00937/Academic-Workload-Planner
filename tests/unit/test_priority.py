"""Unit tests - FR-02 priority calculation (SAPI)."""
from datetime import date, timedelta

import pytest

from app.models.domain import TaskItem
from app.services import priority_service as ps

TODAY = date(2026, 3, 2)


def score(days=4, imp=4, effort=6.0, cap=3.0, blocked=0, status="Todo"):
    return ps.calculate_sapi(TODAY + timedelta(days=days), TODAY, imp, effort, cap, blocked, status)


def test_ut_pri_01_normal_values_match_hand_calculation():
    """R=2, S=2, U=1/(1+e^1.8)=0.1419, W=1.0, F=1+0.12*ln7=1.2335 => 17.5 (Low)."""
    assert score() == pytest.approx(17.5, abs=0.05)
    assert ps.priority_label(score()) == "Low"


def test_ut_pri_02_minimum_values():
    assert 0 <= score(days=100, imp=1, effort=0.0) < 1


def test_ut_pri_03_maximum_values_are_clamped_to_100():
    assert score(days=-3, imp=5, effort=500.0, cap=0.5, blocked=9) == 100.0


@pytest.mark.parametrize("imp", [0, 6, -1, 3.5, "3", None, True])
def test_ut_pri_04_invalid_importance_rejected(imp):
    with pytest.raises(ValueError):
        ps.calculate_sapi(TODAY, TODAY, imp, 2.0, 3.0)


def test_ut_pri_05_negative_effort_rejected():
    with pytest.raises(ValueError):
        score(effort=-1.0)


@pytest.mark.parametrize("cap", [0, -2.0, float("nan"), None])
def test_ut_pri_06_zero_or_invalid_capacity_rejected(cap):
    with pytest.raises(ValueError):
        ps.calculate_sapi(TODAY, TODAY, 3, 2.0, cap)


def test_ut_pri_07_overdue_forces_maximum_urgency():
    assert score(days=-1, imp=3, effort=2.0) > score(days=0, imp=3, effort=2.0)
    assert ps.urgency(-5.0, overdue=True) == 1.0


def test_ut_pri_08_done_tasks_score_zero():
    assert score(status="Done") == 0.0


def test_ut_pri_09_monotonic_in_importance_deadline_and_dependents():
    assert score(imp=5) > score(imp=2)
    assert score(days=2) > score(days=20)
    assert score(blocked=3) > score(blocked=0)
    assert score(blocked=5) == score(blocked=50)          # boost is capped


@pytest.mark.parametrize("value,label", [(75, "Critical"), (74.9, "High"), (50, "High"), (49.9, "Medium"),
                                          (25, "Medium"), (24.9, "Low"), (0, "Low")])
def test_ut_pri_10_label_thresholds(value, label):
    assert ps.priority_label(value) == label


def test_ut_pri_11_rank_orders_by_score_and_puts_done_last():
    mk = lambda i, days, st="Todo": TaskItem(i, f"t{i}", 1, "C", TODAY + timedelta(days=days), 3, 3.0, 0.0, st)
    ranked = ps.rank_tasks([mk(1, 30), mk(2, 1), mk(3, 0, "Done")], [], TODAY, 3.0)
    assert [r["task"].id for r in ranked] == [2, 1, 3]
    assert ranked[-1]["label"] == "Done" and ranked[-1]["score"] == 0.0


def test_ut_pri_12_dependency_boost_applied_in_ranking():
    mk = lambda i: TaskItem(i, f"t{i}", 1, "C", TODAY + timedelta(days=5), 3, 3.0)
    ranked = ps.rank_tasks([mk(1), mk(2), mk(3)], [(2, 1), (3, 1)], TODAY, 3.0)   # 2 and 3 depend on 1
    assert ranked[0]["task"].id == 1
