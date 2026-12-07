# llm-agent-tutorial — 风险登记册

| 等级 | 含义 |
|------|------|
| 🔴 HIGH | 可能阻断阶段推进 |
| 🟡 MEDIUM | 导致额外工作 |
| 🟢 LOW | 可接受，监控 |

## 活跃风险

| ID | 风险 | 等级 | 类别 | 缓解措施 | 状态 |
|----|------|------|------|---------|------|
| RSK-LAT-001 | **离线测试误联网**：环境已 export key 时，未打 mock 的用例可能调真实 API（同类：DEF-AI-004） | 🟢 LOW | 技术 | 现有 autouse fixture 已重置 `CONFIG = Config()`（key 为空，env 只在 `load_config()` 读取）；集成测试放独立文件，LAT-06 用假 key 回归验证 | ✅ 已缓解（2026-12-02 评审确认） |
| RSK-LAT-002 | **模型输出非确定性**：措辞、是否调用工具存在波动 | 🟡 MEDIUM | 技术 | 只断言工具调用与关键值（LAT-05）；问题设计为必须用工具 | ✅ 已缓解（#1009）：每周定时运行真实模型，失败自动开 Issue；V8 在 main 上 2 passed |
| RSK-LAT-003 | **模型名无效/变更**：`deepseek-flash` 下线或改名导致集成测试失败 | 🟢 LOW | 依赖 | 通过 `OPENAI_MODEL` 覆盖；失败信息打印模型名 | ✅ 已缓解（#1009）：模型名错误时 V2 实测红灯，错误信息为 `you passed no-such-model`；`model` 输入可快速试新模型 |
| RSK-LAT-004 | **key 泄露**：日志、报告或提交中出现 key | 🟡 MEDIUM | 安全 | 不打印 key；`.env` 已被 `.gitignore`；commit-guard secret scan 兜底 | ✅ 已缓解（CI 无 secrets；PR #1007 Secret Scan 通过；输出与 diff 均无 key） |
| RSK-LAT-005 | **`${LLM_MODEL}` 展开依赖 shell**：非 shell 工具（如 python-dotenv）不展开该写法 | 🟢 LOW | 环境 | 文档注明仅支持 `source` 加载 | ✅ 已接受（README、`.env.example` 已注明仅支持 `source`） |
| RSK-LAT-006 | **Python 3.15 本地 vs CI 3.11 差异**：本机无 3.11 | 🟡 MEDIUM | 环境 | Stage 4 在 Docker `python:3.11-slim` 中跑 `pip install -r requirements-dev.txt` + ruff + pytest（Task 8） | ✅ 已缓解（Docker 3.11.18 与 CI 3.11.18 均 32 passed） |
| RSK-LAT-008 | **ruff 版本漂移**：pre-commit 钩子用根 venv 的 ruff 0.15.6（不报 I001），CI 固定 0.17.6（报 I001）→ 本地钩子通过、CI 红灯 | 🟡 MEDIUM | 工具 | 提交前一律用项目 venv 中固定版本的 ruff 在项目目录运行（Task 1/3 已含）；Task 8 在 Docker 中复核 | ✅ 已关闭：仓库级钩子已改为按项目 venv ruff 检查（#1010 / PR #1014） |
| RSK-LAT-007 | **workflow 文档不同步**：新增 workflow 未登记导致 repo-meta-ci 红灯 | 🟢 LOW | 流程 | 提交前跑 `check-workflow-doc-sync.sh`（LAT-11） | ✅ 已缓解（PR #1007 doc-sync / lint 通过） |
| RSK-LAT-009 | **key 暴露给非 main 代码**：公开仓库中，若 workflow 被 PR 或其他分支触发，改过的代码可能读到 secret | 🔴 HIGH | 安全 | 只用 schedule 和 dispatch 触发（LAT-15）；environment 只允许 main 使用（LAT-16）；secret 只注入需要它的 step（LAT-17）；Stage 4 从非 main 分支触发，验证会被拒绝（V5 / V9）。可接受的残留风险：`read_file` 没有路径限制，模型可能读取 `/proc/self/environ` 并在断言失败信息中输出，GitHub 日志会自动打码 | ✅ 已缓解：push 路径（V5）与手动触发路径（V9）都被 environment 拒绝，0 个 step 执行；V6 日志无 key；`read_file` 残留风险已接受 |
| RSK-LAT-010 | **偶发波动产生噪声 Issue**：模型偶尔不调用工具 → 单次失败就开 Issue | 🟡 MEDIUM | 技术 | 不重试（失败要能被看到）；同名 Issue 只追加评论、恢复后自动关闭；连续 3 次失败才认定为真实问题（checklist 的 flaky 定义） | 🟡 监控：不重试；V4 实测同名 Issue 只追加评论、成功后自动关闭 |
| RSK-LAT-011 | **空变量覆盖默认值**：未设置的 `vars.*` 求值为空字符串 → `load_config()` 得到 `''`（PoC 实测） | 🟡 MEDIUM | 技术 | 预检要求 key、base_url、model 都非空，否则带明确信息失败（LAT-18） | ✅ 已关闭：预检在 CI 中实际拦截了被写成空值的 secret（V1 首次尝试） |
| RSK-LAT-012 | **runner 无法访问 API、余额耗尽或 key 过期** | 🟢 LOW | 依赖 | 这类失败正是需要被通知的情况（会开 Issue）；Stage 4 实测 runner 连通性 | ✅ 已关闭：V1 实测 GitHub runner 能访问 `api.deepseek.com` |
| RSK-LAT-013 | **Stage 4 无法在 feature 分支验证**：environment 只允许 main 使用 | 🟡 MEDIUM | 流程 | Stage 4 临时把**探针分支** `feature/llm-agent-integration-probe` 加入 environment 的允许列表，验证完移除，再从该分支推送一次确认被拒绝（V5，同时验证 LAT-16）；每次改动需用户确认 | ✅ 已关闭：探针分支已从 environment 中移除，现只允许 main 使用；探针分支已删除 |
| RSK-LAT-014 | **合并前无法手动触发**：GitHub 只允许手动触发已存在于默认分支的 workflow | 🟡 MEDIUM | 流程 | 用探针分支 + 临时 push 触发验证 V1~V5；合并后在 main 上手动触发一次正式文件（V8） | ✅ 已关闭：实测返回 404；改用探针分支完成 V1~V5，合并后做 V8/V9 |

## 最终风险确认（2026-12-05，Stage 5）

无阻塞发布的风险。遗留项已登记：#1009（真实 LLM 集成测试定期运行）、#1010（pre-commit ruff 版本与项目固定版本不一致）、#1011（Wiki CI-CD 页过期，非本项目风险）。

## 最终风险确认（2026-12-07，#1009 Stage 5）

无阻塞风险。RSK-LAT-002/003 由每周定时运行覆盖；RSK-LAT-009/011~014 已关闭或已缓解。保留监控：RSK-LAT-010（偶发波动导致的通知已由「同名 Issue 只追加评论、成功后自动关闭」消化，不另开 Issue）。不在范围：ai-testing-platform 的 25 个 LLM 用例（如需定时运行，需另开 Issue）。
