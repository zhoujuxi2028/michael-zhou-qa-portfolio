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
| RSK-LAT-002 | **模型输出非确定性**：措辞、是否调用工具存在波动 | 🟡 MEDIUM | 技术 | 只断言工具调用与关键值（LAT-05）；问题设计为必须用工具 | 监控（Stage 3：deepseek-flash 两条链路均调用了工具并通过） |
| RSK-LAT-003 | **模型名无效/变更**：`deepseek-flash` 下线或改名导致集成测试失败 | 🟢 LOW | 依赖 | 通过 `OPENAI_MODEL` 覆盖；失败信息打印模型名 | 监控（Stage 3：`OPENAI_MODEL=deepseek-flash` 实测可用） |
| RSK-LAT-004 | **key 泄露**：日志、报告或提交中出现 key | 🟡 MEDIUM | 安全 | 不打印 key；`.env` 已被 `.gitignore`；commit-guard secret scan 兜底 | 监控（Stage 3：集成测试输出无 key；diff 扫描无 key / 绝对路径） |
| RSK-LAT-005 | **`${LLM_MODEL}` 展开依赖 shell**：非 shell 工具（如 python-dotenv）不展开该写法 | 🟢 LOW | 环境 | 文档注明仅支持 `source` 加载 | 监控 |
| RSK-LAT-006 | **Python 3.15 本地 vs CI 3.11 差异**：本机无 3.11 | 🟡 MEDIUM | 环境 | Stage 4 在 Docker `python:3.11-slim` 中跑 `pip install -r requirements-dev.txt` + ruff + pytest（Task 8） | 监控（2026-12-05 复审上调） |
| RSK-LAT-008 | **ruff 版本漂移**：pre-commit 钩子用根 venv 的 ruff 0.15.6（不报 I001），CI 固定 0.17.6（报 I001）→ 本地钩子通过、CI 红灯 | 🟡 MEDIUM | 工具 | 提交前一律用项目 venv 中固定版本的 ruff 在项目目录运行（Task 1/3 已含）；Task 8 在 Docker 中复核 | ✅ 已缓解（Stage 3 Task 1 实际触发 I001，用项目 venv 的 ruff 0.17.6 修复；CI 同版本） |
| RSK-LAT-007 | **workflow 文档不同步**：新增 workflow 未登记导致 repo-meta-ci 红灯 | 🟢 LOW | 流程 | 提交前跑 `check-workflow-doc-sync.sh`（LAT-11） | 监控 |
