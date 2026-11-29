import os

# deepeval 导入时会从 CWD 读取 .env；禁止隐式加载，真实 API 需显式设置 key（DEF-AI-004）
os.environ.setdefault("DEEPEVAL_DISABLE_DOTENV", "1")

from .bias import BiasEvaluator  # noqa: E402
from .evaluator import LLMIO, BaseLLMEvaluator, EvaluationReport, LLMEvaluatorError, MetricResult  # noqa: E402
from .hallucination import HallucinationEvaluator  # noqa: E402
from .quality import QualityEvaluator  # noqa: E402
from .security import SecurityEvaluator  # noqa: E402

__all__ = [
    "LLMIO",
    "BaseLLMEvaluator",
    "BiasEvaluator",
    "EvaluationReport",
    "HallucinationEvaluator",
    "LLMEvaluatorError",
    "MetricResult",
    "QualityEvaluator",
    "SecurityEvaluator",
]
