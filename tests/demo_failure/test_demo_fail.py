"""Deliberately failing test used ONLY to capture CI evidence of a red build.

It is excluded from normal runs (pytest.ini testpaths). Run manually:
    pytest tests/demo_failure            -> FAILS on purpose
In GitHub: Actions -> 'CI' -> Run workflow -> tick 'run_demo_failure'.
"""


def test_deliberate_failure_for_ci_evidence():
    assert 2 + 2 == 5, "Deliberate failure: demonstrates that CI turns red when a test fails."
