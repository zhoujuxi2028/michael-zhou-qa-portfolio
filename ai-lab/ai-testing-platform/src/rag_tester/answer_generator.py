"""Stage 7: answer generation (mock — extractive, faithfulness/hallucination check)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .context_builder import Context

# 句子切分：英文标点 + 空白，或中文句末标点（DEF-AI-008）
_SENTENCE_SPLIT = re.compile(r"[.!?]\s+|[。！？]")
_CJK_RUN = re.compile(r"[一-鿿]+")
_LATIN_WORD = re.compile(r"[^\W_]+")
# 不参与幻觉 / 忠实度判定的虚词（DEF-AI-007）
STOP_WORDS = frozenset(
    {
        "a",
        "an",
        "the",
        "is",
        "are",
        "was",
        "were",
        "be",
        "been",
        "of",
        "to",
        "in",
        "on",
        "at",
        "for",
        "and",
        "or",
        "it",
        "its",
        "this",
        "that",
        "with",
        "as",
        "by",
        "from",
    }
)


def tokenize(text: str) -> list[str]:
    """英文按词（小写）；连续中文按二元组切分，单字保留。"""
    text = text.lower()
    tokens = _LATIN_WORD.findall(_CJK_RUN.sub(" ", text))
    for run in _CJK_RUN.findall(text):
        tokens.extend([run] if len(run) == 1 else [run[i : i + 2] for i in range(len(run) - 1)])
    return tokens


def _content_tokens(text: str) -> list[str]:
    return [t for t in tokenize(text) if t not in STOP_WORDS]


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in _SENTENCE_SPLIT.split(text) if s.strip()]


@dataclass
class GeneratedAnswer:
    answer: str
    faithfulness_score: float
    relevance_score: float
    has_hallucination: bool
    metadata: dict = field(default_factory=dict)


class AnswerGenerator:
    def generate(self, query: str, context: Context, answer: str | None = None) -> GeneratedAnswer:
        sentences = _sentences(context.text)
        if answer is None:
            if not sentences:
                return GeneratedAnswer("", 0.0, 0.0, False, {"sentence_count": 0})
            answer = sentences[0]

        context_tokens = set(_content_tokens(context.text))
        answer_tokens = _content_tokens(answer)
        query_tokens = set(_content_tokens(query))

        in_context = sum(1 for t in answer_tokens if t in context_tokens)
        faithfulness = in_context / max(1, len(answer_tokens))
        relevance = len(query_tokens & set(answer_tokens)) / max(1, len(query_tokens))
        has_hallucination = any(t not in context_tokens for t in answer_tokens)

        return GeneratedAnswer(
            answer=answer,
            faithfulness_score=round(faithfulness, 4),
            relevance_score=round(relevance, 4),
            has_hallucination=has_hallucination,
            metadata={"sentence_count": len(sentences)},
        )
