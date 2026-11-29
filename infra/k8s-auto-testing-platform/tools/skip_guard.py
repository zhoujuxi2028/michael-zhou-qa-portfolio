"""Skip guard (OPT-048): stop integration runs from passing green while mostly skipped.

Env vars (set in the CI integration job, unset for unit runs):
- K8S_REQUIRE_CLUSTER=1  → missing cluster fails instead of skipping
- K8S_MAX_SKIPS=N        → session fails when more than N tests are skipped
"""

import os

import pytest

FALSY = {"", "0", "false", "no"}


def cluster_required(value: str | None) -> bool:
    return (value or "").strip().lower() not in FALSY


def skip_budget_error(skipped: list[str], max_skips: str | None) -> str | None:
    """Return a failure message when the skip budget is exceeded, else None."""
    if max_skips is None or max_skips.strip() == "":
        return None
    try:
        limit = int(max_skips)
    except ValueError as exc:
        raise ValueError(f"K8S_MAX_SKIPS must be a non-negative int, got {max_skips!r}") from exc
    if limit < 0:
        raise ValueError(f"K8S_MAX_SKIPS must be a non-negative int, got {max_skips!r}")
    if len(skipped) <= limit:
        return None
    lines = [f"Skip budget exceeded: {len(skipped)} skipped > K8S_MAX_SKIPS={limit}"]
    lines += [f"  - {nodeid}" for nodeid in skipped]
    return "\n".join(lines)


def pytest_sessionfinish(session, exitstatus):
    reporter = session.config.pluginmanager.get_plugin("terminalreporter")
    skipped = [r.nodeid for r in reporter.stats.get("skipped", [])] if reporter else []
    msg = skip_budget_error(skipped, os.environ.get("K8S_MAX_SKIPS"))
    if msg is None:
        return
    if reporter:
        reporter.write_line(msg, red=True)
    if session.exitstatus == pytest.ExitCode.OK:
        session.exitstatus = pytest.ExitCode.TESTS_FAILED
