"""版本化回归基线的单元测试（QUAL-REQ-021）。

运行：python3 -m unittest discover -s tests -p 'test_*.py'
只用标准库，CI 无需额外依赖。
"""

import copy
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))

import regress  # noqa: E402


def snapshot(**overrides):
    base = {
        "configItem": "CI-01",
        "version": "v1.0",
        "analyzers": ["clang", "cppcheck"],
        "findings": [
            "src/gateway_log.c :: -Wsign-compare :: comparison",
            "src/gateway_log.c :: unreadVariable :: Variable 'legacy_mode'",
        ],
        "coverage": {"line": 100.0, "branch": 100.0, "mcdc": 100.0},
        "tests": {
            "TC-001": {"name": "severity CRI", "result": "PASS"},
            "TC-002": {"name": "severity WRN", "result": "PASS"},
        },
        "defects": {"DEF-001": "Accepted", "DEF-005": "Fixed"},
    }
    snap = copy.deepcopy(base)
    snap.update(overrides)
    return snap


class CompareTest(unittest.TestCase):
    def test_identical_has_no_regression(self):
        result = regress.compare(snapshot(), snapshot())
        self.assertEqual(result["regressions"], [])

    def test_test_pass_to_fail_is_regression(self):
        cur = snapshot()
        cur["tests"]["TC-002"]["result"] = "FAIL"
        result = regress.compare(snapshot(), cur)
        self.assertTrue(any("TC-002" in r for r in result["regressions"]))

    def test_missing_test_is_regression(self):
        cur = snapshot()
        del cur["tests"]["TC-002"]
        result = regress.compare(snapshot(), cur)
        self.assertTrue(any("TC-002" in r for r in result["regressions"]))

    def test_new_test_is_improvement(self):
        cur = snapshot()
        cur["tests"]["TC-019"] = {"name": "severity null line", "result": "PASS"}
        result = regress.compare(snapshot(), cur)
        self.assertEqual(result["regressions"], [])
        self.assertTrue(any("TC-019" in i for i in result["improvements"]))

    def test_coverage_drop_is_regression(self):
        cur = snapshot(coverage={"line": 100.0, "branch": 100.0, "mcdc": 66.67})
        result = regress.compare(snapshot(), cur)
        self.assertTrue(any("MC/DC" in r for r in result["regressions"]))

    def test_new_finding_is_regression(self):
        cur = snapshot()
        cur["findings"].append("src/gateway_log.c :: -Wconstant-conversion :: x")
        result = regress.compare(snapshot(), cur)
        self.assertTrue(
            any("-Wconstant-conversion" in r for r in result["regressions"])
        )

    def test_removed_finding_is_improvement(self):
        cur = snapshot()
        cur["findings"] = cur["findings"][1:]
        result = regress.compare(snapshot(), cur)
        self.assertEqual(result["regressions"], [])
        self.assertTrue(any("-Wsign-compare" in i for i in result["improvements"]))

    def test_analyzer_mismatch_only_compares_common_rules(self):
        cur = snapshot(analyzers=["clang"])
        cur["findings"] = [f for f in cur["findings"] if " :: -W" in f]
        result = regress.compare(snapshot(), cur)
        self.assertEqual(result["regressions"], [])
        self.assertFalse(any("unreadVariable" in i for i in result["improvements"]))
        self.assertTrue(any("cppcheck" in n for n in result["notes"]))

    def test_fixed_defect_reopened_is_regression(self):
        cur = snapshot(defects={"DEF-001": "Accepted", "DEF-005": "Open"})
        result = regress.compare(snapshot(), cur)
        self.assertTrue(any("DEF-005" in r for r in result["regressions"]))

    def test_defect_fixed_is_improvement(self):
        base = snapshot(defects={"DEF-001": "Accepted", "DEF-005": "Open"})
        result = regress.compare(base, snapshot())
        self.assertEqual(result["regressions"], [])
        self.assertTrue(any("DEF-005" in i for i in result["improvements"]))

    def test_different_config_item_is_rejected(self):
        with self.assertRaises(ValueError):
            regress.compare(snapshot(), snapshot(configItem="CI-02"))


class ParseTest(unittest.TestCase):
    def test_parse_test_results_maps_names_to_tc_ids(self):
        driver = (
            '/* TC-001 */ expect_int("severity CRI", f(), 5);\n'
            '/* TC-002 */ expect_int("severity WRN", f(), 3);\n'
        )
        output = (
            "PASS severity CRI                 5\nFAIL severity WRN    got=1 want=3\n"
        )
        tests = regress.parse_test_results(driver, output)
        self.assertEqual(tests["TC-001"]["result"], "PASS")
        self.assertEqual(tests["TC-002"]["result"], "FAIL")

    def test_parse_test_results_marks_unexecuted_as_missing(self):
        driver = '/* TC-001 */ expect_int("severity CRI", f(), 5);\n'
        tests = regress.parse_test_results(driver, "")
        self.assertEqual(tests["TC-001"]["result"], "NOT RUN")


if __name__ == "__main__":
    unittest.main()
