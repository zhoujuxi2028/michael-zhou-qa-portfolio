"""skip_guard 单元测试（OPT-048：防止集成测试因大量 skip 空跑绿灯）"""

import pytest

from tools.skip_guard import cluster_required, skip_budget_error

pytest_plugins = ["pytester"]


@pytest.mark.unit
@pytest.mark.parametrize("value", [None, ""])
def test_budget_disabled_when_unset(value):
    assert skip_budget_error(["a", "b"], value) is None


@pytest.mark.unit
def test_budget_within_limit():
    assert skip_budget_error(["a", "b"], "2") is None


@pytest.mark.unit
def test_budget_exceeded_lists_skipped_tests():
    msg = skip_budget_error(["t::a", "t::b", "t::c"], "2")
    assert "3 skipped > K8S_MAX_SKIPS=2" in msg
    assert "t::a" in msg and "t::c" in msg


@pytest.mark.unit
@pytest.mark.parametrize("value", ["x", "-1"])
def test_budget_invalid_value_raises(value):
    with pytest.raises(ValueError, match="K8S_MAX_SKIPS"):
        skip_budget_error([], value)


@pytest.mark.unit
@pytest.mark.parametrize("value,expected", [(None, False), ("0", False), ("", False), ("1", True), ("true", True)])
def test_cluster_required(value, expected):
    assert cluster_required(value) is expected


@pytest.mark.unit
@pytest.mark.parametrize("max_skips,rc", [("1", 0), ("0", 1)], ids=["within_budget", "over_budget"])
def test_sessionfinish_hook_fails_over_budget(pytester, monkeypatch, max_skips, rc):
    pytester.makeconftest("from tools.skip_guard import pytest_sessionfinish  # noqa: F401")
    pytester.makepyfile("import pytest\n\ndef test_ok():\n    pass\n\ndef test_env():\n    pytest.skip('no service')\n")
    monkeypatch.setenv("K8S_MAX_SKIPS", max_skips)
    result = pytester.runpytest("-p", "no:cacheprovider")
    assert result.ret == rc
    if rc:
        result.stdout.fnmatch_lines(["*1 skipped > K8S_MAX_SKIPS=0*", "*test_env*"])
