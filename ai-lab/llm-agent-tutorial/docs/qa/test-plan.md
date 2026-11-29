# llm-agent-tutorial 测试计划

运行：`python3 -m pytest`（31 tests，离线：Mock LLM 或打桩 `urlopen`，不调用真实 API）。覆盖率 80%（未覆盖：CLI 入口、交互循环、verbose 打印）。

| 范围 | 用例 | 断言 |
|------|------|------|
| 工具 | calculator / read_file / list_files / execute_tool | 四则运算正确；`__import__`、函数调用、变量、字符串、除零均返回错误；读文件 500 字截断；隐藏 `__*`；未知工具报错 |
| Context | 窗口裁剪 | 保留 system；超限从最旧消息裁剪；清理孤儿 tool 消息 |
| Mock LLM | 路由 | 算式 → calculator、读文件 → read_file、目录 → list_files、其他直接回答 |
| Agent Loop | 端到端 | 计算链路 `结果是：54`；工具错误上报；连续失败后提示放弃并止于 max_steps；reset 清空 |
| 真实 API 路径 | 非流式 / SSE 流式 / 重试 | content 与 tool_calls 分片累积；503 退避重试后成功；401 不重试；网络错误重试耗尽后报错 |
