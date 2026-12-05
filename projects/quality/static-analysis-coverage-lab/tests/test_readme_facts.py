"""README「当前结果」AUTO 区块的单元测试（QUAL-REQ-022）。

纯函数测试，不依赖构建产物：python3 -m unittest discover -s tests -p 'test_*.py'
"""

import pathlib
import sys
import unittest

sys.path.insert(
    0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts" / "lib")
)

import readme_facts  # noqa: E402


def values(**overrides):
    base = {
        "TC_COUNT": "21",
        "NEW_COUNT": "0",
        "BASELINE_COUNT": "4",
        "WAIVER_COUNT": "2",
        "LEVEL": "B",
        "GATE_PASS": "1",
        "COVER_LINE": "100.00",
        "COVER_BRANCH": "100.00",
        "COVER_MCDC": "100.00",
        "PARTIAL_LINE": "62.71",
        "PARTIAL_BRANCH": "53.57",
        "PARTIAL_MCDC": "0.00",
        "DEFECT_COUNT": "5",
        "DEFECT_FIXED": "1",
        "DEFECT_ACCEPTED": "3",
        "DEFECT_RISK_ACCEPTED": "1",
        "RULE_MAP_COUNT": "6",
        "RELEASES": "v0.9,v1.0",
        "UNIT_TEST_COUNT": "17",
    }
    base.update(overrides)
    return base


MUTATION = {"killed": 23, "effective": 23, "valid": 29, "equivalent": 6, "score": 100.0}


def readme_with(block):
    return f"# 标题\n\n## 当前结果\n\n{block}\n## 交付物\n"


class RenderTest(unittest.TestCase):
    def test_block_has_markers_and_key_numbers(self):
        block = readme_facts.render_block(values(), MUTATION)
        self.assertTrue(block.startswith("<!-- AUTO:readme -->"))
        self.assertIn("<!-- /AUTO:readme -->", block)
        for text in ("62.71%", "53.57%", "100.00%", "23 / 23", "v0.9", "v1.0"):
            self.assertIn(text, block)

    def test_missing_mutation_is_reported_not_hidden(self):
        block = readme_facts.render_block(values(), None)
        self.assertIn("未运行", block)

    def test_gate_fail_is_rendered(self):
        block = readme_facts.render_block(values(GATE_PASS="0"), MUTATION)
        self.assertIn("FAIL", block)


class ApplyTest(unittest.TestCase):
    def test_check_passes_when_block_matches(self):
        block = readme_facts.render_block(values(), MUTATION)
        ok, _, diff = readme_facts.apply(readme_with(block), block, "check")
        self.assertTrue(ok)
        self.assertEqual(diff, "")

    def test_check_fails_on_tampered_number(self):
        block = readme_facts.render_block(values(), MUTATION)
        tampered = readme_with(block.replace("62.71%", "70.00%"))
        ok, _, diff = readme_facts.apply(tampered, block, "check")
        self.assertFalse(ok)
        self.assertIn("70.00%", diff)
        self.assertIn("62.71%", diff)

    def test_write_replaces_only_the_block(self):
        old = readme_facts.render_block(values(PARTIAL_LINE="50.00"), MUTATION)
        new = readme_facts.render_block(values(), MUTATION)
        ok, text, _ = readme_facts.apply(readme_with(old), new, "write")
        self.assertTrue(ok)
        self.assertIn("62.71%", text)
        self.assertTrue(text.startswith("# 标题"))
        self.assertTrue(text.endswith("## 交付物\n"))

    def test_check_without_mutation_keeps_existing_row(self):
        committed = readme_facts.render_block(values(), MUTATION)
        fresh = readme_facts.render_block(values(), None)
        kept, skipped = readme_facts.keep_row(
            readme_with(committed), fresh, "变异杀伤率"
        )
        self.assertTrue(skipped)
        ok, _, diff = readme_facts.apply(readme_with(committed), kept, "check")
        self.assertTrue(ok, diff)

    def test_keep_row_does_not_hide_other_drift(self):
        committed = readme_facts.render_block(values(PARTIAL_LINE="70.00"), MUTATION)
        fresh = readme_facts.render_block(values(), None)
        kept, _ = readme_facts.keep_row(readme_with(committed), fresh, "变异杀伤率")
        ok, _, diff = readme_facts.apply(readme_with(committed), kept, "check")
        self.assertFalse(ok)
        self.assertIn("62.71%", diff)

    def test_missing_markers_raise(self):
        with self.assertRaises(ValueError):
            readme_facts.apply(
                "# 无标记\n", readme_facts.render_block(values(), MUTATION), "check"
            )


if __name__ == "__main__":
    unittest.main()
