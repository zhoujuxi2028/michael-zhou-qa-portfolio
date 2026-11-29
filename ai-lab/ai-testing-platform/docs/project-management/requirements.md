# AI Testing Platform — 需求文档

## REQ-AI-001：TestCaseGenerator 支持 DBCS 字符集边界测试用例生成

| 属性 | 内容 |
|------|------|
| **ID** | REQ-AI-001 |
| **优先级** | Medium |
| **状态** | Done |
| **提出日期** | 2026-07-19 |
| **关联 Issue** | #509 |
| **影响模块** | `src/case_generator/generator.py` |

### 背景

当前 `TestCaseGenerator` 的关键词映射和边界条件提取完全基于 ASCII/英文场景，未考虑双字节字符集（DBCS）。对于支持多语言的系统（如含中文、日文、韩文用户名/密码），DBCS 是重要测试维度。

### 用户故事

- **作为** QA 工程师测试多语言登录表单，**我希望** 生成器能产生 DBCS 相关测试用例，**以便** 验证系统对非 ASCII 输入的处理正确性。
- **作为** QA 工程师，**我希望** 能测试字节长度 vs 字符长度的边界差异，**以便** 确认系统按正确单位做限制。

### 详细需求

| 需求 ID | 描述 | 验收标准 |
|---------|------|---------|
| DBCS-01 | 需求文档含 DBCS 关键词时生成 DBCS 输入测试用例 | 含 "unicode/DBCS/多语言/中文" 时，自动生成 ≥ 1 个 DBCS 用例，`tags` 含 `"dbcs"` 或 `"unicode"` |
| DBCS-02 | 生成字节 vs 字符长度边界差异用例 | 识别 "byte/字节 vs character/字符" 场景，生成对应边界用例 |
| DBCS-03 | 生成 ASCII + DBCS 混合字符集测试用例 | 识别 "混合/mixed" 关键词，生成混合输入场景用例 |
| DBCS-04 | 生成特殊 Unicode 测试用例（Emoji、全角、零宽字符） | 识别 "emoji/全角/zero-width" 关键词，生成特殊字符测试用例 |

### Scope

- ✅ `src/case_generator/generator.py` — 扩展 keyword mapping 和 `_generate_boundary_cases()`
- ❌ `DefectPredictor`、`LLMEvaluator` — 不在本次 scope 内

### 依赖

- 无新外部依赖（Python `re` 原生支持 Unicode）
- 现有 `pytest` + `venv` 环境即可

---

## REQ-AI-002：DefectPredictor 激活 dependency_count 和 last_modified_days 因子

| 属性 | 内容 |
|------|------|
| **ID** | REQ-AI-002 |
| **优先级** | Medium |
| **状态** | Done |
| **提出日期** | 2026-07-22 |
| **影响模块** | `src/defect_predictor/predictor.py` |

### 背景

`ModuleMetrics` 已有 `dependency_count` 和 `last_modified_days` 字段，但评分模型从未使用它们，导致依赖耦合度和代码陈旧度两个风险信号被忽略。

### 详细需求

| 需求 ID | 描述 | 验收标准 |
|---------|------|---------|
| PRD-014 | dependency 因子激活 | `dependency_count=20` vs `0` 评分差距 ≥ 5 分 |
| PRD-015 | staleness 因子激活 | `last_modified_days=365` vs `0` 评分差距 ≥ 4 分 |
| PRD-016 | 权重总和为 1.0 | 7 个因子权重相加 = 1.0 |
| PRD-017 | 模型版本标识 | `model_version == "rule-based-v1.1"` |

### 权重调整

| 因子 | 旧权重 | 新权重 |
|------|--------|--------|
| complexity | 25% | 22% |
| churn | 25% | 22% |
| coverage_gap | 20% | 18% |
| bug_history | 20% | 18% |
| size | 10% | 8% |
| dependency | — | 7% |
| staleness | — | 5% |

### Scope

- ✅ `predictor.py` — `_calculate_factors()` 新增两个因子，更新 RISK_WEIGHTS、recommendations、model_version
- ❌ 不新增 `ModuleMetrics` 字段
- ❌ 不修改风险等级阈值

### 依赖

- 无新外部依赖

---

## REQ-AI-003：DefectPredictor 真实代码扫描器（自动采集 ModuleMetrics）

| 属性 | 内容 |
|------|------|
| **ID** | REQ-AI-003 |
| **优先级** | Medium |
| **状态** | Proposed |
| **提出日期** | 2026-07-23 |
| **关联 Issue** | [#513](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/513) |
| **影响模块** | `src/code_scanner/`, `scripts/scan_and_predict.py` |
| **依赖** | REQ-AI-002 |

### 背景

`DefectPredictor` 评分引擎已完整，但输入全靠手动构造。需要一个采集层自动扫描真实 Python 项目。

### 用户故事

- **作为** QA 工程师，**我希望** 能一键扫描项目目录获取风险排名，**以便** 快速定位高风险模块。
- **作为** 开发负责人，**我希望** 代码度量从真实源码自动采集，**以便** 避免手动输入偏差。

### 详细需求

| 需求 ID | 描述 | 验收标准 |
|---------|------|---------|
| SCN-01 | 扫描目录下所有 .py 文件 | `rglob("*.py")` 排除 venv/\_\_pycache\_\_ |
| SCN-02 | 采集代码行数 | `_count_lines` 统计非空行 |
| SCN-03 | 采集依赖数 | AST 解析 Import + ImportFrom 节点 |
| SCN-04 | 采集圈复杂度 | radon 计算函数平均 CC |
| SCN-05 | 采集代码陈旧度 | `git log -1 --format=%at` |
| SCN-06 | 采集变更频率 | `git log --oneline --since=30days` |
| SCN-07 | 采集 bug 历史 | git log 搜索 fix/bug 关键词 |
| SCN-08 | CLI 输出风险排名 | `scan_and_predict.py --path src/` 打印表格 |

### Scope

- ✅ `src/code_scanner/scanner.py` — CodeScanner 类
- ✅ `scripts/scan_and_predict.py` — CLI 工具
- ❌ 非 Python 语言支持
- ❌ CI 自动触发扫描
- ❌ Web UI 或 API 接口

### 依赖

- `radon==6.0.1` — 圈复杂度分析
- `git` CLI — 变更指标采集（系统安装）
- Python `ast`, `subprocess`, `pathlib` — stdlib

---

## REQ-AI-004：RAG 全链路测试模块

| 属性 | 内容 |
|------|------|
| **ID** | REQ-AI-004 |
| **优先级** | Medium |
| **状态** | Done |
| **提出日期** | 2026-11-11 |
| **关联 Issue** | [#866](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/866) |
| **影响模块** | `src/rag_tester/`, `tests/test_rag_tester/` |
| **设计 spec** | `docs/project-management/superpowers/specs/2026-11-11-rag-tester-design.md` |

### 背景

AI 应用质量保障需覆盖 RAG 全链路测试。当前平台覆盖 LLM 评测、代码扫描、测试生成，但不含 RAG 管道测试。本需求在 `src/rag_tester/` 新增一个纯 mock 的 RAG 测试模块，覆盖文档解析 → 切分 → 索引 → 检索 → 重排 → 上下文构建 → 答案生成 7 个阶段，每阶段可独立测试，并支持端到端 Pipeline 验证。

### 用户故事

- **作为** QA 工程师，**我希望** 能分阶段验证 RAG 管道的每一环（解析/切分/索引/检索/重排/上下文/生成），**以便** 单点定位故障阶段。
- **作为** QA 工程师，**我希望** 无需真实 LLM / 向量数据库即可运行 RAG 测试，**以便** 在 CI 中离线验证管道结构正确性。

### 详细需求

| 需求 ID | 描述 | 验收标准 |
|---------|------|---------|
| RAG-01 | 文档解析（DocumentParser） | 支持 pdf/docx/txt/html/md；HTML 剥标签；不支持格式抛 `ParseError` |
| RAG-02 | 分块策略（Chunker） | 按 size/overlap 切分；`overlap >= chunk_size` 抛 `ChunkError`；覆盖全部原文 |
| RAG-03 | 向量索引（VectorIndexer） | 确定性 384 维伪向量；重复 chunk_id 去重；`clear()` 后 size==0 |
| RAG-04 | 检索（Retriever） | 余弦相似度 top-k；score∈[0,1]；rank 从 1 连续；k=0/空索引返回空列表 |
| RAG-05 | 重排（Reranker） | 关键词密度加权；稳定排序；空候选/单结果正常处理 |
| RAG-06 | 上下文构建（ContextBuilder） | token 估算截断（1 词≈1.3 token）；超限置 `truncated=True` |
| RAG-07 | 答案生成（AnswerGenerator） | 忠实度/相关性评分；幻觉检测；空上下文/空 query 优雅降级 |
| RAG-08 | 端到端 Pipeline（RAGPipeline） | 串联 7 阶段；`failed_stage` 定位失败阶段；空文档优雅降级 |

### Scope

- ✅ `src/rag_tester/` — 7 阶段 mock 模块 + `RAGPipeline`
- ✅ `tests/test_rag_tester/` — 47 个单元测试
- ❌ 真实 LLM / 向量数据库集成
- ❌ 非 mock 的检索质量评测（真实向量召回准确率）
- ❌ Web UI 或 API 接口

### 依赖

- 无新增第三方依赖（纯 Python stdlib：`dataclasses`、`hashlib`、`math`、`re`）
- 现有 `pytest` + `venv` 环境即可

---

## REQ-AI-005：图像识别与知识图谱测试模块

| 属性 | 内容 |
|------|------|
| **ID** | REQ-AI-005 |
| **优先级** | Medium |
| **状态** | Done |
| **提出日期** | 2026-11-11 |
| **关联 Issue** | [#867](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/867) |
| **影响模块** | `src/vision_kg_tester/`, `tests/test_vision_kg_tester/` |
| **设计 spec** | `docs/project-management/superpowers/specs/2026-11-11-vision-kg-tester-design.md` |

### 背景

AI 应用质量保障需覆盖图像识别与知识图谱测试。当前平台不含这两类测试能力。本需求在 `src/vision_kg_tester/` 新增纯 mock 模块，验证图像识别的准确性与鲁棒性，以及知识图谱的准确性、完整性、一致性与时效性。

### 用户故事

- **作为** QA 工程师，**我希望** 用 mock 分类器验证图像识别的 precision/recall/F1 与置信度阈值、鲁棒性（模糊/旋转/低对比度），**以便** 无需真实模型即可离线评测。
- **作为** QA 工程师，**我希望** 验证知识图谱的准确性、完整性、一致性、时效性四维质量，**以便** 单点定位图谱数据问题。

### 详细需求

| 需求 ID | 描述 | 验收标准 |
|---------|------|---------|
| VIS-01 | 图像分类 mock | 预置样本库返回正确标签 + confidence；未知/空路径抛 `ClassificationError` |
| VIS-02 | 置信度阈值 | `is_reliable = confidence >= threshold`；边界值、自定义阈值生效 |
| VIS-03 | 鲁棒性 | 模糊/旋转/低对比度图标签正确，降级幅度 ≤ 20% |
| VIS-04 | 批量一致性 | 同图多次推理一致；批量与逐一结果一致；空列表不抛异常 |
| VIS-05 | 评估指标 | precision/recall/F1 计算正确（F1 = 2PR/(P+R)） |
| KG-01 | 图谱数据操作 | add/get/remove 三元组，按 subject/predicate 过滤 |
| KG-02 | 准确性 | `validate_accuracy` 返回正确三元组比例 |
| KG-03 | 完整性 | `validate_completeness` 返回实体覆盖率 |
| KG-04 | 一致性 | 单值谓词冲突、类型互斥、自反三类违规检测 |
| KG-05 | 时效性 | TTL 过期三元组检测；自定义 TTL（mock time） |
| KG-06 | 综合验证 | `full_validation` 返回四维报告，`is_valid` 正确 |

### Scope

- ✅ `src/vision_kg_tester/` — `ImageClassifier` + `KnowledgeGraph` mock 模块
- ✅ `tests/test_vision_kg_tester/` — 39 个单元测试
- ❌ 真实图像模型 / 图数据库集成
- ❌ 真实图像像素处理或 CV 库
- ❌ Web UI 或 API 接口

### 依赖

- 无新增第三方依赖（纯 Python stdlib：`dataclasses`、`time`、`math`）
- 现有 `pytest` + `venv` 环境即可
