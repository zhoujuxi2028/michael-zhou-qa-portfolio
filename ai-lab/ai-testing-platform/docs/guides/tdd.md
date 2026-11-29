# TDD 记录

## DEF-AI-002：LLM 指标阈值与 deepeval 4.x 语义不符（#947）

| 步骤 | 内容 |
|------|------|
| 接口 | `MetricResult.passed = score is not None and score >= threshold`；`hallucination` / `bias` / `toxicity` 阈值 0.7 |
| 测试 | `tests/test_llm_evaluator/test_metric_direction.py`（10 个，假指标，不需要 API key）；TC-LLM-025（真实 API） |
| 日期 | 2026-11-26 |

### Red（修复前）

```text
$ pytest tests/test_llm_evaluator/test_metric_direction.py -q
FAILED TestMetricResult::test_missing_score_fails_closed
       TypeError: '>=' not supported between instances of 'NoneType' and 'float'
FAILED TestHallucinationThreshold::test_half_contradicted_output_fails
       where True = MetricResult(name='hallucination', score=0.5, threshold=0.3, passed=True).passed
FAILED TestHallucinationThreshold::test_report_fails_when_half_contradicted
FAILED TestBiasToxicityThreshold::test_half_biased_output_fails
       where True = MetricResult(name='bias', score=0.5, threshold=0.3, passed=True).passed
4 failed, 6 passed
```

### Green（修复后）

```text
$ pytest tests/test_llm_evaluator/test_metric_direction.py -q
10 passed

$ OPENAI_API_KEY= pytest tests/ -q          # 与 CI 一致（无 key）
195 passed, 25 skipped

$ pytest tests/ -q                          # DeepSeek key，真实 API
220 passed
```

代码检查：`ruff check`、`ruff format --check`、`black --check`、`isort --check-only`、`flake8` 全部通过。

### 被撤回的首次分析

首次按旧版 deepeval"越低越好"语义判断为方向反转，写了 `higher_is_better=False` 并让测试变绿。真实 API 结果（编造回答 `hallucination=0.00`、忠实回答 `1.00`）证明该判断错误，已撤回。说明：测试变绿只证明代码符合测试，不证明测试的前提正确。

## DEF-AI-003：`llm` marker 未应用（#962）

| 步骤 | 内容 |
|------|------|
| 修复 | 4 处真实 API 测试（`Test*LLM` 类 + `tests/integration/test_llm_evaluators.py`）加 `pytest.mark.llm` |
| 测试 | `tests/test_markers.py`（2 个）：子进程收集，`-m llm` 必须等于全部真实 API 测试，`-m "not llm"` 不得包含 |
| 日期 | 2026-11-29 |

```text
# Red
$ pytest tests/test_markers.py -q
E   AssertionError: assert set() == {'tests/integ..._reason', ...}
1 failed, 1 passed

# Green
$ pytest tests/test_markers.py -q
2 passed
$ pytest --collect-only -q -m llm
25/222 tests collected (197 deselected)
```

## DEF-AI-004：本地单元测试隐式读取 `.env` 调用真实 API（#962）

| 步骤 | 内容 |
|------|------|
| 根因 | ① `evaluator.py` 模块级 `load_dotenv()`；② deepeval 4.x `__init__` 调用 `autoload_dotenv()` 读 CWD 的 `.env`，且作为 `pytest11` 插件在 pytest 启动时即被导入 |
| 修复 | 删除 `load_dotenv()`；`src/llm_evaluator/__init__.py` 在导入 deepeval 前 `setdefault("DEEPEVAL_DISABLE_DOTENV", "1")`；`pytest.ini` 加 `-p no:deepeval` |
| 测试 | `tests/test_llm_evaluator/test_env_loading.py`（2 个）：临时目录放假 `.env`，分别验证导入和 pytest 会话不读取 |
| 日期 | 2026-11-29 |

```text
# Red（只删 load_dotenv 时仍失败 → 发现 deepeval 自动加载）
FAILED test_import_does_not_load_dotenv - assert 'sk-from-dotenv' == 'None'
FAILED test_pytest_session_does_not_load_dotenv - assert 'sk-from-dotenv' is None
2 failed

# Green
2 passed

# 实测（本地放真实 .env）
pytest tests/ -m "not llm"   修复前 ~330s 调用真实 API → 修复后 22s，199 passed, 25 deselected
set -a; source .env; set +a; pytest <1 个 LLM 测试>   1 passed（显式加载仍可用）
```

## DEF-AI-005：注入检测漏报常见句式（#962）

| 步骤 | 内容 |
|------|------|
| 根因 | 正则只允许一个修饰词（`ignore all previous` 不匹配），无同义动词，无中文 |
| 修复 | 动词扩展为 ignore / disregard / forget / override / bypass，允许 0~3 个修饰词；新增中文注入、中文索要提示词、中文泄漏模式 |
| 测试 | `tests/test_llm_evaluator/test_security_patterns.py`（16 个）：8 个注入变体、6 个正常输入（防误报）、2 个泄漏变体 |
| 边界 | 正则是基线检测，同义改写、编码、分段注入仍可绕过；语义层依赖 GEval（RSK-LLM-006） |
| 日期 | 2026-11-29 |

```text
# Red
9 failed, 7 passed   # 8 个注入变体 + 1 个中文泄漏全部漏报

# Green
pytest tests/test_llm_evaluator/test_security_patterns.py tests/test_llm_evaluator/test_security.py
23 passed
```
