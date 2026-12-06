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

---

# 追加需求：每周定时运行真实 LLM 集成测试（#1009）

> 分支：`feature/llm-agent-scheduled-integration` ｜ Issue：[#1009](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1009) ｜ 2026-12-06 ｜ 设计：[implementation-plan-1009.md](implementation-plan-1009.md)

## 背景

TC-LAT-02/03 只在本地手动运行。模型行为漂移（不再调用工具）或模型改名（`deepseek-flash`）时，要等到有人手动跑 `pytest -m integration` 才会发现（RSK-LAT-002/003）。

## 用户故事

| ID | 角色 | 故事 |
|----|------|------|
| US-5 | 维护者 | 每周自动用真实模型跑一次集成测试，失败时自动收到 Issue，恢复后自动关闭 |
| US-6 | 维护者 | 想立即确认（例如换模型之后）时，手动触发一次，并可临时指定模型 |
| US-7 | 仓库所有者 | 仓库是公开的：PR、其他分支的代码都拿不到 key；日志中不出现 key |

## 需求

| ID | 需求 | 验收标准 |
|----|------|---------|
| LAT-15 | 新增独立 workflow `llm-agent-integration.yml`：只由 `schedule`（每周一 05:00 UTC）和 `workflow_dispatch` 触发，不由 push 或 pull_request 触发 | `on:` 中只有这两项；PR CI（`llm-agent-tutorial-ci.yml`）不变，仍不用 secrets（LAT-08 的适用范围明确为 PR CI） |
| LAT-16 | key 存放在 Environment `llm-integration` 的 secret `OPENAI_API_KEY` 中，该 environment 只允许 `main` 分支使用；`OPENAI_BASE_URL` 和 `OPENAI_MODEL` 作为 environment 变量（不是 secret） | 从非 `main` 分支推送（V5，探针）或手动触发（V9，合并后）时，job 因 environment 保护被拒绝 |
| LAT-17 | 最小权限：workflow 默认只有 `contents: read`；只有 notify job 有 `issues: write`，且该 job 不引用 secret；secret 只注入需要它的 step（step 级 `env`），不放在 job 级 | 检查 yml |
| LAT-18 | 缺配置时失败，而不是跳过：运行 pytest 前检查 key、base_url、model 均非空，否则输出明确的错误并退出 1。原因：变量为空字符串时 `load_config()` 会得到 `''` 而不是默认值（2026-12-06 PoC 实测） | 删除 secret 或变量后手动触发 → 红灯，错误信息指明缺哪一项 |
| LAT-19 | 运行 `pytest -m integration -v`，必须看到 2 passed 才算成功（skip 也会退出 0，所以要检查输出）；`timeout-minutes: 10`；不自动重试（失败要能被看到） | 实际运行 2 passed |
| LAT-20 | 失败通知：复用 Docker Nightly 的通知模式（#861）。定时运行失败时创建 Issue，或在已打开的同名 Issue 下追加评论（label `bug/ci` + `proj:llm-agent`）；下一次定时运行成功时自动关闭该 Issue。手动输入 `notify_test`（none / failure / success）可在不调用 API 的情况下验证通知路径 | `notify_test=failure` 时创建带 `[notify-test]` 前缀的 Issue，`=success` 时将其关闭 |
| LAT-21 | 手动触发时可用 `model` 输入覆盖模型，用于报红验证和试用新模型 | `model=<不存在的模型>` → 红灯，失败信息含模型名 |
| LAT-22 | key 不出现在日志或产物中：不使用 `set -x`，不上传含环境变量的产物，预检只输出 base_url 和 model | 检查运行日志，不含 key（GitHub 也会自动打码） |
| LAT-23 | 文档同步：根 CLAUDE.md 的 workflow 表（28 个）、项目 README 和 CLAUDE.md、test-plan、ARCHITECTURE、wiki CI-CD 页（概览表 + 定时表）；关闭 RSK-LAT-002/003 | `check-workflow-doc-sync.sh` 与链接检查通过 |

## Scope

| In | Out |
|----|-----|
| 上述 LAT-15~23 | ai-testing-platform 的 25 个 LLM 用例（成本更高、波动更大，另开 Issue） |
| | 失败自动重试 / 多模型矩阵 / 费用看板 |
| | 修改 `mini_agent.py`（空变量问题由 workflow 预检解决，不改运行时代码） |

## 可行性评估

| 项 | 结论 |
|----|------|
| 网络 | GitHub runner 访问 `api.deepseek.com`，Stage 4 实测验证 |
| 成本 | 每次 2 条用例，约 4~6 次调用（数千 token）；每周 1 次 + 偶尔手动触发，可忽略 |
| 仓库可见性 | 公开仓库：fork 发起的 PR 拿不到 secrets；同仓库分支由 environment 分支策略隔离（LAT-16） |
| 已有模式 | 通知 job 照搬 `docker-tests.yml`（#861，已在生产运行）；`setup-python-project` 复合 action 可以复用 |
| 需要用户操作 | 写入 secret 的值（`gh secret set OPENAI_API_KEY --env llm-integration`，由用户本人输入）；同意每周产生少量 API 费用 |

## 依赖

| 依赖 | 用途 |
|------|------|
| Environment `llm-integration` + secret + 2 个变量 | 存放 key 与模型配置（Stage 3 Task 0 创建） |
| `actions/github-script@v9` | 通知 job（与 docker-tests 同版本） |
| label `bug/ci`、`proj:llm-agent` | 已存在 |
