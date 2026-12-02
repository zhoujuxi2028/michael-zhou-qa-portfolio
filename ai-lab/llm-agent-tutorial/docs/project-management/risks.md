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
| RSK-LAT-002 | **模型输出非确定性**：措辞、是否调用工具存在波动 | 🟡 MEDIUM | 技术 | 只断言工具调用与关键值（LAT-05）；问题设计为必须用工具 | 监控 |
| RSK-LAT-003 | **模型名无效/变更**：`deepseek-flash` 下线或改名导致集成测试失败 | 🟢 LOW | 依赖 | 通过 `OPENAI_MODEL` 覆盖；失败信息打印模型名 | 监控 |
| RSK-LAT-004 | **key 泄露**：日志、报告或提交中出现 key | 🟡 MEDIUM | 安全 | 不打印 key；`.env` 已被 `.gitignore`；commit-guard secret scan 兜底 | 监控 |
| RSK-LAT-005 | **`${LLM_MODEL}` 展开依赖 shell**：非 shell 工具（如 python-dotenv）不展开该写法 | 🟢 LOW | 环境 | 文档注明仅支持 `source` 加载 | 监控 |
| RSK-LAT-006 | **Python 3.15 本地 vs CI 3.11 差异** | 🟢 LOW | 环境 | CI 按 `.python-version` 跑 3.11（README 声明 3.10+）；代码仅用标准库 | 监控 |
| RSK-LAT-007 | **workflow 文档不同步**：新增 workflow 未登记导致 repo-meta-ci 红灯 | 🟢 LOW | 流程 | 提交前跑 `check-workflow-doc-sync.sh`（LAT-11） | 监控 |
