# 静态分析与覆盖率实验室｜测试计划

| 项 | 内容 |
|----|------|
| 项目 | `projects/quality/static-analysis-coverage-lab` |
| 版本 | 2026-12-03（阶段 5 增强） |
| 依据 | [需求文档](../project-management/requirements.md)、[需求台账](../requirements/req-register.md)、[缺陷台账](defects/register.md) |
| 被测对象 | `src/gateway_log.c`（网关日志解析与判定，演示用，含刻意保留的缺陷 DEF-001~004；DEF-005 已修复） |
| 测试类型 | 静态分析（编译器严格告警 + cppcheck）、代码审查、单元测试、结构覆盖分析（语句 / 分支 / MC-DC） |

## 一、测试目的

1. 验证代码级质量链路可运行、可复核：规则集 → 基线 → 新增拦截 → 误报/风险豁免 → 报告。
2. 量化结构覆盖率，证明缺口来自"用例缺失"而非"代码不可达"。
3. 保留工具漏报案例（DEF-005：人工审查发现 → 修复 → TC-019 回归），说明静态分析不替代人工审查。

## 二、范围

| 在范围内 | 不在范围内 |
|----------|------------|
| `src/` 下 C 代码的静态分析与结构覆盖率 | Testbed（LDRA）/ Klocwork 真机操作 |
| `tests/driver.c` 用例的执行与结果 | 军工文档模板复刻、真实项目数据 |
| 基线、豁免、门禁、报告的一致性 | 多配置项、多版本回归（P2 后置） |

## 三、环境

| 环境 | 工具链 | 用途 |
|------|--------|------|
| macOS | Apple clang 21.0.0 + llvm-cov 21.0.0（无 cppcheck） | 日常开发与快速回归 |
| Linux（CI / 本地容器） | Ubuntu 24.04 + clang 18.1.3 + llvm-cov 18.1.3 + cppcheck 2.13.0 | 与 CI 一致的最终判定 |

本地复现：`bash scripts/verify-linux.sh`（需要代理时传 `HTTP_PROXY`）。

## 四、进入准则

- 工作区干净，`baseline/findings.baseline` 与 `baseline/waivers.txt` 已评审
- 工具链版本符合第三节
- 用例集可编译并全部通过（`RESULT PASS failures=0`）

## 五、退出准则（分级门禁）

阈值定义在 `quality-gates.json`，默认等级 B：

| 等级 | 行覆盖 | 分支覆盖 | MC-DC |
|:----:|:------:|:--------:|:-----:|
| A | 100% | 100% | 100% |
| B（默认） | 95% | 90% | 90% |
| C | 90% | 80% | 75% |
| D | 80% | 70% | — |

退出条件（全部满足）：

1. 新增静态问题 = 0（基线 + 豁免之外无新增）
2. 覆盖率满足所选等级的阈值
3. 豁免条目格式合法且未过期
4. 报告数字与构建产物一致（`scripts/report.sh --check`）
5. 缺陷处置：无 Open 的 P1；P2 及以下必须已处置（Accepted 或 Risk Accepted）——`gate.sh` 门禁 5/5 读取缺陷台账自动执行

## 六、用例组织

| 组 | 用例区间 | 覆盖重点 |
|----|----------|----------|
| 功能与边界 | TC-001~010 | 日志级别解析（含长度不足、无分隔符）、分数裁剪、位掩码 |
| 结构覆盖 | TC-011~014 | 三条件判定的 MC-DC 四对独立性证据 |
| 异常入参 | TC-015~019 | 空输出指针、非法行、空输入指针（DEF-005 回归） |
| 边界值（变异驱动） | TC-020~021 | 未知前缀 severity = 0 经 `gw_risk_score`（杀死 L80 存活变异体） |

索引见 [test-cases/README.md](test-cases/README.md)。`partial` 模式只执行 TC-001/002/007/008/009/010/011，用于演示覆盖率缺口。

## 七、缺陷处置

| 状态 | 含义 | 处理 |
|------|------|------|
| Open | 已确认、未修复 | 记录影响与建议，排期修复 |
| Fixed | 已修复 | 附回归用例与验证命令 |
| Accepted | 基线接受（演示保留） | 写入基线，评审通过 |
| Risk Accepted | 风险接受 | 写入豁免，必须有理由、批准人、到期日 |

台账见 [defects/register.md](defects/register.md)。

## 八、交付物

| 交付物 | 位置 |
|--------|------|
| 测试计划 | 本文件 |
| 用例索引 | `docs/qa/test-cases/README.md` |
| 缺陷台账 | `docs/qa/defects/register.md` |
| 需求追溯 | `docs/qa/rtm.md` |
| 测试报告 | `docs/qa/reports/static-coverage-report.md` |
| 门禁配置 | `quality-gates.json` |

## 九、风险

| 风险 | 应对 |
|------|------|
| 编译器版本差异导致基线漂移 | 标识归一化（去 `aka`），CI 固定 clang 18 |
| 无 cppcheck 的环境结论偏窄 | 基线按并集维护，缺工具时只比对子集 |
| 演示缺陷被误读为能力不足 | 台账标注"演示保留"并给修复建议 |
| 报告与实际产物脱节 | 数字自动生成 + `--check` 进 CI |
