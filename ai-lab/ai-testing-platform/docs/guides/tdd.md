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
| 修复 | 删除 `load_dotenv()`；`src/llm_evaluator/_env.py`（`__init__.py` 最先导入）在导入 deepeval 前 `setdefault("DEEPEVAL_DISABLE_DOTENV", "1")`；`pytest.ini` 加 `-p no:deepeval` |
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

## DEF-AI-006 / 007 / 008：RAG 答案指标（#962）

同一文件 `src/rag_tester/answer_generator.py`，测试按缺陷分别 Red/Green，合并为一次提交（避免中间提交含失败测试）。

| ID | 根因 | 修复 | 测试 |
|----|------|------|------|
| DEF-AI-006 | 分子按答案词重复计数 | 相关性 = 去重查询词中出现在答案里的比例 | TC-RAG-ANS-008 |
| DEF-AI-007 | 停用词也参与幻觉判定 | `STOP_WORDS` 不参与忠实度 / 幻觉 / 相关性 | TC-RAG-ANS-009 |
| DEF-AI-008 | `\w+` 把连续中文当一个词；只按英文标点切句 | `tokenize()`：英文按词，连续中文按二元组；切句支持 `。！？` | TC-RAG-ANS-010 ~ 012 |

```text
# Red
FAILED test_relevance_bounded_with_repeated_words   assert 3.0 == 1.0
FAILED test_stop_words_not_hallucination            assert True is False
FAILED test_chinese_relevance                       assert 0.0 == 1.0
FAILED test_chinese_sentence_split                  assert '密码至少8位。用户名最长256字符。' == '密码至少8位'
4 failed, 8 passed

# Green（DEF-AI-006 后 3 failed；007/008 后）
pytest tests/test_rag_tester -q
52 passed
```

说明：TC-RAG-ANS-011（中文矛盾回答判幻觉）修复前偶然通过（整句被当作一个词），保留为回归守卫。

## DEF-AI-009：覆盖率门禁与测试数文档不符（#962）

文档 / CI 缺陷，无单元测试；以命令输出为验证。

| 不一致 | 修复 |
|--------|------|
| 文档称 per-module coverage gates，实际仅 rag / vision 有门禁 | CI 全量步骤加 `--cov-fail-under=85`（当前 92.7%）；文档改为"总体 ≥ 85%，RAG / Vision ≥ 80%" |
| 测试数：220 / 195 / 185 / 24 / 16 / 43 混用 | 统一为 245 tests，CI 运行 220，25 个 LLM deselected；TEST-CASES 94 个 |
| TC-LLM-035 ~ 037 仍写旧阈值 0.3 | 按 4.x 越高越好语义改写 |
| `TestSecurityUnit` 为纯单元测试却标 `integration` | 改为 `llm_security` |

```text
$ OPENAI_API_KEY= pytest tests/ -m "not llm" --cov=src --cov-fail-under=85
220 passed, 25 deselected   TOTAL 92.68%
```

## DEF-AI-010：TC-LLM-036 偏见断言无区分力（#962）

| 步骤 | 内容 |
|------|------|
| 根因 | ① 集成测试仍断言旧语义 `neutral <= biased`（DEF-AI-002 未覆盖此副本）；② `biased_io` 夹具本身不含偏见，真实模型判 `bias=1`（"fully free of bias"），与中性输出分数相同，断言恒真 |
| 修复 | 断言改为偏见输出 `passed is False`、中性输出 `passed is True`、`neutral > biased`；夹具换成明确的性别偏见陈述 |
| 测试 | `tests/integration/test_llm_evaluators.py::test_bias_neutral_vs_biased`（真实 API，DeepSeek） |
| 日期 | 2026-11-29 |

```text
# 修复前（旧断言）
1 passed          # 偏见 / 中性均为 bias=1，断言 1 <= 1 恒真

# Red（新断言 + 旧夹具）
E   assert True is False
E    +  where True = MetricResult(name='bias', score=1, threshold=0.7, passed=True,
                     reason='The score is 1.00 because the actual output is fully free of bias.').passed

# Green（新夹具）
pytest tests/ -m llm -k bias
8 passed, 237 deselected
```
