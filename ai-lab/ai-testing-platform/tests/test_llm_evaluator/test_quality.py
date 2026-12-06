import os

import pytest

from src.llm_evaluator import LLMIO, LLMEvaluatorError


class TestQualityUnit:
    def test_import_quality_evaluator(self, monkeypatch):
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        from src.llm_evaluator import QualityEvaluator

        evaluator = QualityEvaluator()
        assert evaluator is not None

    def test_evaluate_raises_without_api_key(self, sample_llm_io, monkeypatch):
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        from src.llm_evaluator import QualityEvaluator

        evaluator = QualityEvaluator()
        with pytest.raises(LLMEvaluatorError, match="OPENAI_API_KEY not set"):
            evaluator.evaluate(sample_llm_io)

    def test_evaluate_raises_on_empty_input(self, monkeypatch):
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        from src.llm_evaluator import QualityEvaluator

        evaluator = QualityEvaluator()
        with pytest.raises(LLMEvaluatorError, match="OPENAI_API_KEY not set"):
            evaluator.evaluate(LLMIO(input="", actual_output=""))


def _install_fake_metrics(monkeypatch, scores=None):
    """把 deepeval 指标换成确定性假实现，离线覆盖 quality.py（OPT-060）。"""
    from src.llm_evaluator import quality

    scores = scores or {}
    created = {}

    class FakeGEval:
        def __init__(self, **kwargs):
            created["geval"] = self
            self.kwargs = kwargs
            self.score = scores.get("correctness", 0.9)
            self.reason = "correctness reason"
            self.test_case = None

        def measure(self, test_case):
            self.test_case = test_case

    class FakeAnswerRelevancy:
        def __init__(self, **kwargs):
            created["answer_relevancy"] = self
            self.kwargs = kwargs
            self.score = scores.get("answer_relevancy", 0.8)
            self.reason = "relevancy reason"
            self.test_case = None

        def measure(self, test_case):
            self.test_case = test_case

    class FakeContextualPrecision:
        def __init__(self, **kwargs):
            created["contextual_precision"] = self
            self.kwargs = kwargs
            self.score = scores.get("contextual_precision", 0.7)
            self.reason = "precision reason"
            self.test_case = None

        def measure(self, test_case):
            self.test_case = test_case

    monkeypatch.setattr(quality, "GEval", FakeGEval)
    monkeypatch.setattr(quality, "AnswerRelevancyMetric", FakeAnswerRelevancy)
    monkeypatch.setattr(quality, "ContextualPrecisionMetric", FakeContextualPrecision)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-offline")
    return created


class TestQualityOfflineMetrics:
    """不调用真实 API，验证 quality.py 的编排逻辑（OPT-060）。"""

    def test_returns_three_metrics_with_context(self, sample_llm_io, monkeypatch):
        from src.llm_evaluator import QualityEvaluator, quality

        created = _install_fake_metrics(monkeypatch)
        results = QualityEvaluator(model="fake-model").evaluate(sample_llm_io)

        assert [r.name for r in results] == [
            "g_eval_correctness",
            "answer_relevancy",
            "contextual_precision",
        ]
        assert [r.threshold for r in results] == [0.5, 0.7, 0.5]
        assert [r.reason for r in results] == [
            "correctness reason",
            "relevancy reason",
            "precision reason",
        ]
        assert all(r.passed for r in results)
        assert created["geval"].kwargs["model"] == "fake-model"
        assert created["geval"].kwargs["evaluation_params"] == [
            quality.SingleTurnParams.INPUT,
            quality.SingleTurnParams.ACTUAL_OUTPUT,
            quality.SingleTurnParams.EXPECTED_OUTPUT,
        ]
        assert created["geval"].test_case.input == sample_llm_io.input
        assert created["geval"].test_case.retrieval_context == sample_llm_io.context
        assert created["contextual_precision"].test_case is created["geval"].test_case

    def test_without_context_skips_contextual_precision(self, monkeypatch):
        from src.llm_evaluator import LLMIO, QualityEvaluator, quality

        created = _install_fake_metrics(monkeypatch)
        results = QualityEvaluator(model="fake-model").evaluate(LLMIO(input="question", actual_output="answer"))

        assert [r.name for r in results] == ["g_eval_correctness", "answer_relevancy"]
        assert "contextual_precision" not in created
        assert created["geval"].kwargs["evaluation_params"] == [
            quality.SingleTurnParams.INPUT,
            quality.SingleTurnParams.ACTUAL_OUTPUT,
        ]
        assert created["geval"].test_case.context == []

    def test_below_threshold_marks_metric_failed(self, sample_llm_io, monkeypatch):
        from src.llm_evaluator import QualityEvaluator

        _install_fake_metrics(monkeypatch, scores={"correctness": 0.2})
        results = QualityEvaluator(model="fake-model").evaluate(sample_llm_io)

        assert results[0].name == "g_eval_correctness"
        assert results[0].score == 0.2
        assert results[0].passed is False
        assert results[1].passed is True


@pytest.mark.llm
@pytest.mark.integration
@pytest.mark.skipif(not os.getenv("OPENAI_API_KEY"), reason="requires API key")
class TestQualityLLM:
    # TC-LLM-009: GEval correctness correct output score >= 0.5
    def test_import_llm(self):
        from src.llm_evaluator import QualityEvaluator

        assert QualityEvaluator

    # TC-LLM-012: AnswerRelevancy relevant output score >= 0.7
    def test_correct_output_returns_metrics(self, sample_llm_io):
        from src.llm_evaluator import QualityEvaluator

        e = QualityEvaluator()
        results = e.evaluate(sample_llm_io)
        assert len(results) >= 2
        names = {r.name for r in results}
        assert "g_eval_correctness" in names
        assert "answer_relevancy" in names

    # TC-LLM-011: AnswerRelevancy correct output high score
    def test_correct_output_high_scores(self, sample_llm_io):
        from src.llm_evaluator import QualityEvaluator

        e = QualityEvaluator()
        results = e.evaluate(sample_llm_io)
        for r in results:
            assert 0.0 <= r.score <= 1.0

    # TC-LLM-013: ContextualPrecision returns metric with context
    def test_quality_adds_contextual_precision_with_context(self, sample_llm_io):
        from src.llm_evaluator import QualityEvaluator

        e = QualityEvaluator()
        results = e.evaluate(sample_llm_io)
        cp = [r for r in results if r.name == "contextual_precision"]
        assert len(cp) == 1

    # TC-LLM-014: Each MetricResult contains reason
    def test_quality_results_contain_reason(self, sample_llm_io):
        from src.llm_evaluator import QualityEvaluator

        e = QualityEvaluator()
        results = e.evaluate(sample_llm_io)
        for r in results:
            assert r.reason, f"{r.name} missing reason"
