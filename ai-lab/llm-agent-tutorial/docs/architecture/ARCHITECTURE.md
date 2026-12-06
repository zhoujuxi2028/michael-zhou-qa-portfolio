# 架构说明｜llm-agent-tutorial

> 单文件教程：`mini_agent.py`（运行时仅标准库）。本文只描述组件、数据流与测试边界。

## 1. 组件

| 组件 | 位置 | 职责 |
|------|------|------|
| `Config` / `load_config()` | `mini_agent.py` | 配置：key、base_url、model、超时、重试；**只在 `load_config()` 读环境变量**，`Config()` 默认 key 为空 |
| `Context` | 同上 | 消息历史；超出 token 预算时从最旧消息裁剪，保留 system，清理孤儿 tool 消息 |
| 工具 | `calculator` / `read_file` / `list_files` + `TOOLS` | AST 白名单计算、读文件（截断）、列目录（隐藏 `__*`） |
| `call_llm()` | 同上 | 有 key → `_call_openai()`（urllib，SSE 流式，退避重试）；无 key → `_call_mock()`（规则路由） |
| `Agent` | 同上 | 循环：LLM → tool_calls → `execute_tool()` → 回填 → 直到给出答案或达到 `max_steps` |

## 2. 数据流

```
用户输入 → Context.append(user)
        → call_llm(messages) ──有 key──► OpenAI 兼容 API
                              └─无 key──► Mock 路由
        → tool_calls? ──是──► execute_tool() → Context.append(tool) → 再次 call_llm
                     └─否──► 返回答案
```

## 3. 测试边界

| 层 | 文件 | LLM | 网络 | 运行位置 |
|----|------|-----|------|----------|
| 离线单测（39） | `tests/test_mini_agent.py`、`tests/test_require_llm_env.py` | Mock / 打桩 `urlopen` | 禁止（LAT-06 用例守护） | 本地 + CI |
| 集成（2） | `tests/test_integration_real_llm.py` | 真实 API | 需要 | 本地（无 key 自动 skip）+ **每周定时 workflow**（缺 key 直接失败，见下）；PR CI 中 `integration` marker 默认排除 |

### 定时集成（#1009）

```
schedule（周一 05:00 UTC）/ workflow_dispatch（仅 main）
  → integration-tests  [environment: llm-integration — 只允许 main 使用]
       预检：key / base_url / model 非空，否则失败（不是 skip）
       pytest -m integration          （只有这两个 step 注入 secret）
  → notify             [只有 issues: write，不引用 secret]
       失败 → 创建或追加 Issue（bug/ci + proj:llm-agent）；成功 → 关闭该 Issue
```

## 4. 设计决策

| 决策 | 理由 | 代价 |
|------|------|------|
| 运行时零第三方依赖 | 教程可直接 `python3 mini_agent.py` | 测试依赖单独放 `requirements-dev.txt` |
| 不自动加载 `.env` | 显式 `source`，避免「离线」测试意外联网（参见 DEF-AI-004） | 用户需手动 `set -a; source ../.env; set +a` |
| 共享 `ai-lab/.env` | ai-lab 下 AI 项目共用一份 key | `OPENAI_MODEL=${LLM_MODEL}` 依赖 shell 展开 |
| PR CI 不配置 secrets | 不调用真实 API，PR 零成本、无泄露面 | 真实链路由每周定时 workflow 覆盖 |
| 定时集成用受保护的 environment secret（#1009） | 只有 main 能拿到 key；PR、分支、fork 都拿不到；失败自动开 Issue | 每周少量 API 费用；单次波动会产生通知（只追加评论，恢复后自动关闭） |
| 集成测试断言结构不断言措辞 | 模型输出非确定 | 只能证明「调用了工具且结果含关键值」 |
