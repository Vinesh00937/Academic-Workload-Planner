
# 6. Continuous integration

Workflow `.github/workflows/ci.yml` runs on every **push** and **pull request** (and manually via *workflow_dispatch*). Steps: checkout, set up Python 3.12, install `requirements.txt`, run `pytest --cov=app --junitxml=junit.xml`, upload the report. The environment contains `JWT_SECRET: ci-test-secret-not-real-...` (test-only) and a temporary `PLANNER_DB` path; no real secret exists in the repository (`.env` and `.jwt_secret` are git-ignored).

**Evidence supplied**

| Evidence | Location |
|---|---|
| Local passing run (all tests, coverage) | `docs/ci_evidence/passing_run.txt` |
| Deliberately failing test output (red build) | `docs/ci_evidence/demo_failure_output.txt` (test `tests/demo_failure/test_demo_fail.py`) |
| GitHub Actions run | **Team to add:** push to GitHub, open *Actions > CI*, and paste a screenshot of the green run and of a manual run with *run_demo_failure* ticked into `docs/ci_evidence/` |

# 7. Execution results

The complete, automatically generated list of executed tests follows (also saved as `docs/test_results.md`). Parametrised tests appear once per parameter set.

