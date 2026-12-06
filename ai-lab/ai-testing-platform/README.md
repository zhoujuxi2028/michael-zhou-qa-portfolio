# AI Testing Platform (智能测试平台)

[![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://www.python.org/)
[![Pytest](https://img.shields.io/badge/Pytest-7.4+-green.svg)](https://pytest.org/)
[![Coverage](https://img.shields.io/badge/Coverage-91%25-brightgreen.svg)]()

---

## 目录

- [项目简介](#项目简介)
- [核心功能](#核心功能)
- [快速开始](#快速开始)
- [项目结构](#项目结构)
- [技术栈](#技术栈)
- [文档](#文档)

---

## 项目简介

**AI-Powered Testing Platform** 探索 AI 技术在自动化测试三个核心环节的应用，无需外部 AI API 即可完整运行。

| 指标 | 数值 |
|------|------|
| 测试用例 | 248 |
| 核心模块 | 7（TestCaseGenerator / DefectPredictor / ScriptGenerator / CodeScanner / LLMEvaluator / RAGTester / VisionKGTester）|
| 测试覆盖率 | 94.4%（CI 门禁：总体 ≥ 85%，RAG / Vision-KG ≥ 80%）|
| 外部依赖 | radon（圈复杂度分析）、deepeval（LLM 评测，可选）|
| 全部通过 | 223 PASSED + 25 DESELECTED（`-m "not llm"`）；真实 API 见 [llm-metrics](docs/qa/llm-metrics.md) |

---

## 核心功能

### 1. 智能测试用例生成 (TestCaseGenerator)

从**需求文本**或 **git diff** 自动生成结构化测试用例。

```python
from src.case_generator import TestCaseGenerator

gen = TestCaseGenerator()

# 从需求文本生成
cases = gen.generate_from_requirement(
    "Users must login with valid credentials. Invalid credentials must be rejected. "
    "API input validation required to prevent injection. "
    "Support unicode and 中文 character input.",
    module="auth"
)
# → 生成登录、安全测试用例（P0）+ DBCS 字符集边界用例（unicode/dbcs tags）

# 从代码变更生成
diff = "+    def validate_email(self, email):\n+        return '@' in email"
cases = gen.generate_from_diff(diff, module="user")
# → 生成 validate_email 正向 + 负向回归测试用例

# 分析覆盖率
coverage = gen.analyze_coverage(cases)
# → {"total": 8, "by_type": {...}, "coverage_score": 62.5}
```

### 2. 缺陷风险预测 (DefectPredictor)

基于**代码度量指标**预测高风险模块，生成测试优先级建议。

```python
from src.defect_predictor import DefectPredictor, ModuleMetrics

predictor = DefectPredictor()

metrics = ModuleMetrics(
    name="payment_service",
    cyclomatic_complexity=25,
    lines_of_code=800,
    code_churn=28,
    test_coverage=35.0,
    bug_history=7,
)

report = predictor.analyze_module(metrics)
# → risk_level=HIGH, risk_score=75.2
# → recommendations=["Refactor: CC 25 exceeds 10...", "Increase Coverage: 35% → 80%..."]

# 项目组合分析
result = predictor.analyze_portfolio([metrics, ...])
# → {"high_risk_modules": ["payment_service"], "total_predicted_defects": 9}
```

### 3. 自动化脚本生成 (ScriptGenerator)

从**测试规范**自动生成符合 AAA 模式的 Pytest 测试脚本。

```python
from src.script_generator import ScriptGenerator, TestSpec

gen = ScriptGenerator()

spec = TestSpec(
    tc_id="TC-AUTH-001",
    title="Valid login returns token",
    module="auth_service",
    test_type="positive",
    inputs={"username": "alice", "password": "secret"},
    expected_output={"success": True, "token": "jwt_token"},
    priority="P0",
)

script = gen.generate_script(spec)
# → 生成完整 Pytest 测试类，包含 AAA 注释、pytest.mark 标记、docstring

validation = gen.validate_generated_script(script)
# → {"valid": True, "quality_score": 95, "test_count": 1}
```

### 4. RAG 全链路测试 (RAGTester)

以纯 mock 覆盖 RAG 全链路 7 个阶段，每阶段可独立测试，支持端到端 Pipeline 验证与单阶段失败定位。

```python
from src.rag_tester import RAGPipeline

pipeline = RAGPipeline.build_default()

result = pipeline.run("sample.pdf", "retrieval testing")
# → success=True
# → stage_outputs 含 document_parser/chunker/indexer/retriever/reranker/context_builder/answer_generator 7 个阶段
# → failed_stage 可定位失败阶段（如 document_parser）
```

### 5. 图像识别与知识图谱测试 (VisionKGTester)

以纯 mock 验证图像识别的准确性（precision/recall/F1）、置信度阈值、鲁棒性，以及知识图谱的准确性、完整性、一致性、时效性。

```python
from src.vision_kg_tester import ImageClassifier, KnowledgeGraph, Triple

# 图像识别评估
clf = ImageClassifier()
report = clf.evaluate(["cat.jpg", "dog.jpg", "car.jpg"], ["cat", "dog", "car"])
# → precision=1.0, recall=1.0, f1_score=1.0

# 知识图谱四维验证
kg = KnowledgeGraph()
kg.add_triple(Triple("Alice", "age", "30"))
report = kg.full_validation([Triple("Alice", "age", "30")], {"Alice"})
# → accuracy/completeness/consistency/timeliness 四维得分
```

---

## 快速开始

```bash
# 克隆并进入项目
cd ai-testing-platform

# 创建虚拟环境
python3 -m venv venv && source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 运行所有测试
pytest tests/ -v

# 按模块运行
pytest tests/test_case_generator/ -v    # 测试用例生成 (23)
pytest tests/test_defect_predictor/ -v  # 缺陷预测 (15)
pytest tests/test_script_generator/ -v  # 脚本生成 (16)
pytest tests/test_code_scanner/ -v      # 代码扫描 (18)
pytest tests/test_rag_tester/ -v        # RAG 全链路 (47)
pytest tests/test_vision_kg_tester/ -v  # 图像识别 + 知识图谱 (39)

# 覆盖率报告
pytest tests/ --cov=src --cov-report=html
```

### 从需求文档生成测试用例

```bash
# 使用内置登录页需求文档生成测试用例
python scripts/generate_test_cases.py
# → 控制台输出测试用例列表
# → 结果写入 docs/qa/generated-login-test-cases.json
```

**自定义需求文档：**

1. 在 `docs/project-management/requirements/` 下新建 Markdown 需求文件
2. 修改 `scripts/generate_test_cases.py` 中的 `req_file` 和 `module` 变量
3. 重新运行脚本

---

## 项目结构

```
ai-testing-platform/
├── src/
│   ├── case_generator/
│   │   └── generator.py           # TestCaseGenerator — 需求文本 → 测试用例
│   ├── defect_predictor/
│   │   └── predictor.py           # DefectPredictor — 代码度量 → 风险报告
│   ├── script_generator/
│   │   └── generator.py           # ScriptGenerator — 测试规范 → Pytest 脚本
│   ├── code_scanner/
│   │   └── scanner.py             # CodeScanner — 扫描 .py 文件 → ModuleMetrics
│   ├── rag_tester/                # RAGTester — RAG 全链路测试（7 阶段 mock）
│   └── vision_kg_tester/          # VisionKGTester — 图像识别 + 知识图谱测试
├── tests/
│   ├── conftest.py                 # 根级 fixtures
│   ├── test_case_generator/        # 23 个测试
│   │   └── test_case_generator.py
│   ├── test_defect_predictor/      # 15 个测试
│   │   └── test_defect_predictor.py
│   ├── test_script_generator/      # 16 个测试
│   │   └── test_script_generator.py
│   ├── test_code_scanner/          # 18 个测试
│   │   └── test_scanner.py
│   ├── test_rag_tester/            # 52 个测试
│   └── test_vision_kg_tester/      # 39 个测试
├── docs/
│   ├── architecture/ARCHITECTURE.md        # 架构设计
│   ├── project-management/
│   │   ├── requirements-overview.md        # 功能需求
│   │   ├── FEASIBILITY.md                  # 可行性分析
│   │   └── requirements/LOGIN-REQUIREMENTS.md  # 登录页面需求文档（示例）
│   ├── qa/
│   │   ├── TEST-CASES.md                   # 测试用例目录
│   │   └── generated-login-test-cases.json # 自动生成的测试用例（示例输出）
│   └── guides/                             # 学习指南、TDD 记录
├── scripts/
│   ├── integration-test.sh         # LLM 集成测试入口
│   ├── generate_test_cases.py      # 需求文档 → 测试用例生成脚本
│   └── scan_and_predict.py         # 扫描真实代码 → 缺陷风险排行
├── pytest.ini
├── pyproject.toml
├── requirements.txt
└── README.md
```

---

## 技术栈

| 类别 | 技术 |
|------|------|
| 语言 | Python 3.9+ |
| 测试框架 | Pytest, pytest-cov, pytest-html |
| AI 方法 | 规则引擎、关键词提取、加权评分模型 |
| 代码分析 | radon（圈复杂度）、ast（依赖分析）、git subprocess |
| 代码质量 | black, flake8, isort, ruff |
| CI/CD | GitHub Actions |

---

## 文档

- [需求文档](docs/project-management/requirements-overview.md) — 功能需求与测试覆盖矩阵
- [可行性分析](docs/project-management/FEASIBILITY.md) — 技术方案对比与风险评估
- [架构设计](docs/architecture/ARCHITECTURE.md) — 引擎设计、数据模型、测试架构
- [测试用例目录](docs/qa/TEST-CASES.md) — 94 个测试用例详细定义
- [登录页面需求文档](docs/project-management/requirements/LOGIN-REQUIREMENTS.md) — 登录/忘记密码功能需求（生成示例）

---

## Author

**Michael Zhou** | [GitHub](https://github.com/zhoujuxi2028) | zhou_juxi@hotmail.com

---

*阶段: 完成（REQ-AI-001~005 全部 Done）| License: MIT*
