# llm-agent-tutorial 测试计划

> 架构与测试边界见 [ARCHITECTURE.md](../architecture/ARCHITECTURE.md)。需求编号见 [requirements.md](../project-management/requirements.md)（LAT-01~23；#1009 定时集成见 LAT-15~23）。

## 一、测试类型与运行

| 类型 | 命令 | 数量 | LLM / 网络 | 运行位置 |
|------|------|:--:|------|----------|
| 离线单测 | `python -m pytest` | 42 | Mock LLM 或打桩 `urlopen`；不联网 | 本地 + CI（Python 3.11） |
| 真实 LLM 集成 | `set -a; source ../.env; set +a; python -m pytest -m integration` | 2 | 真实 API | 本地：默认排除，无 key 自动 skip |
| 定时真实 LLM 集成（#1009） | `llm-agent-integration.yml`：每周一 05:00 UTC 定时运行，或在 main 上手动触发 | 2 | 真实 API（environment `llm-integration`） | GitHub Actions；缺配置直接失败（不 skip）；失败自动开 Issue |
| 代码质量 | `ruff format --check mini_agent.py tests && ruff check .` | — | — | 本地 + CI（版本取 `requirements-dev.txt`，在项目目录运行） |

## 二、用例

| 范围 | 用例 | 断言 |
|------|------|------|
| 工具 | calculator / read_file / list_files / execute_tool | 四则运算正确；`__import__`、函数调用、变量、字符串、除零均返回错误；读文件 500 字截断；隐藏 `__*`；未知工具报错 |
| Context | 窗口裁剪 | 保留 system；超限从最旧消息裁剪；清理孤儿 tool 消息 |
| Mock LLM | 路由 | 算式 → calculator、读文件 → read_file、目录 → list_files、其他直接回答 |
| Agent Loop | 端到端 | 计算链路 `结果是：54`；工具错误上报；连续失败后提示放弃并止于 max_steps；reset 清空 |
| 真实 API 路径 | 非流式 / SSE 流式 / 重试 | content 与 tool_calls 分片累积；503 退避重试后成功；401 不重试；网络错误重试耗尽后报错 |
| 配置加载（新增，OPT-061） | `load_config` / `Context.__repr__` | 读取 `OPENAI_API_KEY` / `OPENAI_BASE_URL` / `OPENAI_MODEL`；CLI 参数优先于环境变量；`--no-stream` 关闭流式；`repr(context)` 为 JSON |
| 离线保护（新增，TC-LAT-01 → `test_env_key_does_not_trigger_real_api`） | 环境存在 key | `Config()` 不读 env，`use_real_api` 为 False，不发起网络请求（LAT-06） |
| 定时集成预检（新增，#1009；TC-LAT-04 → `test_precheck_passes_when_all_set`，TC-LAT-05~07 → `test_precheck_fails_when_missing[unset/empty-<变量>]`，共 6 个参数组合） | `scripts/require-llm-env.sh` | 三项齐全 → 0，输出 base_url / model；任一项未设置或为空 → 1 并指明该项；stdout 和 stderr 中都不含 key（LAT-18/22） |
| 真实 LLM（新增，integration；TC-LAT-02 → `test_real_llm_uses_calculator`，TC-LAT-03 → `test_real_llm_uses_read_file`） | calculator / read_file | 调用了对应工具；答案含 3349 / 工具结果与答案含 `hello from data.txt`（忽略大小写）；不匹配措辞（LAT-04/05） |

## 三、覆盖目标与门槛

| 项 | 目标 |
|----|------|
| 离线用例 | 42 全部通过；`OPENAI_API_KEY=sk-fake` 时仍 42 通过（LAT-06） |
| 集成用例 | 本地有 key：2 通过；无 key：2 skip，不报错（LAT-04）。定时 workflow：2 通过；缺 key / base_url / model 时失败（LAT-18） |
| 行覆盖率 | 离线 **≥ 80%**（CI 门禁 `--cov-fail-under=80`；2026-12-06 实测 81.50%，新增 `load_config` 与 `Context.__repr__` 用例）。未覆盖：CLI 入口、交互循环、verbose 打印 |
| CI 报红验证 | 2026-12-05 临时分支植入失败断言，`workflow_dispatch` 运行：Code Quality ✓、Unit Tests ✗（`test_ci_red_probe`），确认 CI 能检出失败；分支已删除 |
| CI | Code Quality + Unit Tests 绿灯；PR CI 无 `secrets.*`、无 `continue-on-error`（LAT-08） |
| 定时集成验证（#1009，Stage 4） | V1 手动触发 → 2 passed；V2 `model=<不存在>` → 红灯，失败信息含模型名；V3 预检脚本 `scripts/require-llm-env.sh` 本地测试：任一项为空 → 退出 1 并指明缺哪一项，且不输出 key；V4 `notify_test=failure` 创建 Issue、`=success` 将其关闭；V5 从非 main 分支触发 → 被 environment 拒绝；V6 运行日志不含 key |
| 定时集成结果（2026-12-07，探针分支 `feature/llm-agent-integration-probe`，已删除） | V1 run 47724282461（第 2 次尝试）：`deepseek-flash` **2 passed**（3.70s）。首次尝试因 secret 被写成空值，预检报「缺少配置：OPENAI_API_KEY」后失败，正是 LAT-18 要拦截的情况，CI 实测有效。V2 run 47732546874：`no-such-model` → 红灯，错误信息 `you passed no-such-model`。V3：本地 7/7，macOS bash 3.2 下行为一致。V4 run 47723444976 / 47723519931 / 47723563889：首次失败创建 #1021，再次失败只追加评论，成功后关闭。V5 run 47732738246：从探针分支触发被拒绝（`not allowed to deploy to llm-integration`），0 个 step 执行。V6：V1 与 V2 共 840 行日志中，形似 key 的字符串为 0，`OPENAI_API_KEY` 显示为 `***`。V7：CI 3.11.18 42 passed，覆盖率 81.50%，PR #1019 检查全绿 |
| 合并后验证（2026-12-07，Stage 5） | V8 run 47737400798：在 main（`bdfebc8c`）手动触发，**2 passed**（3.54s），notify 按设计跳过。V9 run 47737549244：从临时分支用 `--ref` 手动触发，被 environment 拒绝，0 个 step 执行；临时分支已删除 |
| 合并前确认 | 手动触发要求 workflow 已在默认分支：`gh workflow run --ref <feature>` 返回 404 `not found on the default branch`（RSK-LAT-014 实测） |

## 四、环境差异

| 项 | 本地 | CI | 处理 |
|----|------|----|------|
| Python | 3.15（本机无 3.11） | 3.11（`.python-version`） | Stage 4 在 Docker `python:3.11-slim` 复现（2026-12-05 PoC：3.11.18 下依赖安装、ruff、31 用例均通过） |
| ruff | 提交钩子按项目 venv 运行 ruff（#1010） | 0.17.6 | 一致（RSK-LAT-008 已关闭） |
| 真实 LLM | `source ../.env`（本地 key） | environment `llm-integration` 的 secret 与变量 | 同一 base_url / model；key 分开保存 |
