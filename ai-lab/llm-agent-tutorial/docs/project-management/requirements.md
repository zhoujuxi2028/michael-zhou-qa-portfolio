# llm-agent-tutorial — 需求：测试依赖 + CI + 真实 LLM 集成测试 + 共享 .env

> 分支：`feature/llm-agent-ci` ｜ Label：`proj:llm-agent` ｜ Issue：[#974](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/974)

## 背景

| 现状 | 问题 |
|------|------|
| 31 个离线单测 | pytest 依赖未声明；无 CI，回归无保障 |
| 真实 API 仅手工验证 | 无自动化用例证明 function-calling 链路对真实模型可用 |
| key 已迁至 `ai-lab/.env`（`ai-testing-platform/.env` 为软链接） | 文档未说明共享用法 |

## 用户故事

| ID | 角色 | 故事 |
|----|------|------|
| US-1 | 新贡献者 | 一条命令装好测试依赖并跑通离线测试 |
| US-2 | 维护者 | PR 改动本项目时 CI 自动跑离线测试，红灯阻塞合并 |
| US-3 | 维护者 | 本地有 key 时一条命令验证真实 LLM 端到端可用；无 key 时自动跳过 |
| US-4 | AI 项目使用者 | 文档说明如何从 `ai-lab/.env` 加载共享参数 |

## 需求

| ID | 需求 | 验收标准 |
|----|------|---------|
| LAT-01 | 新增 `requirements-dev.txt`（pytest + ruff，版本固定） | `pip install -r requirements-dev.txt && pytest -m "not integration"`：Task 1 阶段 31 passed，Task 2 之后 32 passed |
| LAT-02 | `mini_agent.py` 运行时仍零第三方依赖 | 不新增运行时 import；README 依赖说明不变 |
| LAT-03 | `pytest.ini` 注册 `integration` marker，开启 `--strict-markers` | 未注册 marker 报错；默认 `-m "not integration"` |
| LAT-04 | 新增真实 LLM 集成测试（计算器、read_file 两条链路） | 有 `OPENAI_API_KEY` 时 PASS；无 key 时 SKIP，不报错 |
| LAT-05 | 集成测试断言结构而非文本（工具被调用、结果含关键值） | 不对模型措辞做精确匹配 |
| LAT-06 | 离线单测不得因环境中存在 key 而联网 | 设置假 `OPENAI_API_KEY` 时 32 个离线测试仍 PASS 且不发请求 |
| LAT-07 | 新增 `.python-version`（3.11，遵循 #834）+ `llm-agent-tutorial-ci.yml`：路径过滤，`python-version-file` 读取版本，仅跑离线测试 | PR 触发绿灯；job 名 `LLM Agent Tutorial / Unit Tests` |
| LAT-08 | CI 不使用 secrets、不调用真实 API | workflow 中无 `secrets.*`；无 `continue-on-error` |
| LAT-09 | 文档：项目 CLAUDE.md/README 增加共享 `ai-lab/.env` 加载方式与 `OPENAI_MODEL=${LLM_MODEL}` 说明 | `check-markdown-links.sh` 通过 |
| LAT-10 | 文档：`ai-testing-platform` 中 `.env` 位置说明同步为共享文件（含 `integration-test.sh` 缺 key 时的提示文字） | `source .env` 软链接用法保持可用；提示指向 `ai-lab/.env` |
| LAT-11 | 根 CLAUDE.md 工作流表、项目表同步 | `check-workflow-doc-sync.sh` 通过 |
| LAT-12 | test-plan 更新（新增集成用例 + 测试数量） | 数量与实际运行一致 |
| LAT-13 | CI 增加 Code Quality job：`ruff format --check` + `ruff check`（版本取 `requirements-dev.txt`） | job 名 `LLM Agent Tutorial / Code Quality`；Unit Tests `needs` 它 |
| LAT-14 | 新增 `docs/architecture/ARCHITECTURE.md`（简短）：组件、数据流、离线 / 集成测试边界 | 链接检查通过；README 链接到该文档 |

## Scope

| In | Out |
|----|-----|
| 上述 LAT-01~14 | `mini_agent.py` 功能改动 |
| | `mini_agent.py` 自动加载 `.env`（违背零依赖/显式配置） |
| | CI 中调用真实 LLM（不配置 secrets） |
| | `vibe-testing-demo`（用 Copilot CLI，不读该 key） |

## 可行性评估

| 项 | 结论 |
|----|------|
| 本机 Python | 3.15.2，**无 3.11** → 用 Docker `python:3.11-slim` 复现 CI 版本（2026-12-05 复审补充） |
| 真实 API | `source ai-lab/.env` 已验证，DeepSeek 调用成功 ✅ |
| CI 环境 | ubuntu + setup-python（`python-version-file`），仅需 pytest + ruff（`requirements-dev.txt`），无外部服务 ✅ |
| worktree 中 `.env` | `.env` 不入库，worktree 无该文件 → 集成测试 source 主仓库路径 |
| 成本 | 集成测试约 2 条用例 × 2~3 次调用/次，可忽略 |

## 依赖

| 依赖 | 用途 | 引入方式 |
|------|------|---------|
| pytest 9.2.0 | 测试框架 | `requirements-dev.txt`（新增） |
| ruff 0.17.6 | lint + format（LAT-13） | `requirements-dev.txt`（新增） |
| actions/checkout、actions/setup-python | CI | 沿用仓库现有版本 |
| `ai-lab/.env` | 本地集成测试 key | 已存在，不入库 |
