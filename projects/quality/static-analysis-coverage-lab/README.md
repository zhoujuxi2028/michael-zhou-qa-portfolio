# 静态分析与结构覆盖率实验室

**Static Analysis & Coverage Lab** — code-level quality verification: strict compiler warnings, baseline/waiver gate, and statement / branch / MC/DC coverage, all reproducible from the command line.

> 用等价工具链（clang + llvm-cov）演练代码级质量验证的完整闭环：**规则集 → 基线 → 新增拦截 → 误报豁免 → 报告**。
> 用于说明方法可迁移，**不代表** Testbed（LDRA）或 Klocwork 的实操能力。

## 为什么有这个项目

测试能力通常只被看到"功能验证"那一半。军工第三方测评里另一半同样吃重：文档审查、静态分析、代码审查、结构覆盖率、缺陷归零与评审闭环。这个实验室把后半段做成可运行证据——面试时不是"我了解静态分析"，而是"一条命令给你看结论，以及结论怎么来的"。

> 需求登记：Issue [#984](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/984) ｜ 项目台账 [QUAL-REQ](docs/requirements/req-register.md) ｜ Portfolio 台账 PREQ-022

## 快速开始

```bash
cd projects/quality/static-analysis-coverage-lab

bash scripts/analyze.sh          # 静态分析 → build/findings.txt
bash scripts/cover.sh full       # 达标用例集：行 100% / MC/DC 100%
bash scripts/cover.sh partial    # 缺口用例集：对照未覆盖分析
bash scripts/gate.sh             # 门禁：新增=0 且覆盖率达标
```

环境要求：macOS（Xcode Command Line Tools 自带 `llvm-cov`）或 Linux（clang + llvm）。`cppcheck` 可选，缺失时脚本降级并提示。

### 本地复现 CI（Linux）

```bash
bash scripts/verify-linux.sh
# 网络需要代理时
HTTP_PROXY=http://<proxy-ip>:7890 bash scripts/verify-linux.sh
```

在 Ubuntu 24.04 容器里安装固定版本工具链（clang/llvm 18 + cppcheck），跑完静态分析、full 覆盖率、门禁与 partial 缺口守护，输出 `LOCAL LINUX VERIFY: PASS`。

不覆盖 GitHub Actions 专有部分（checkout、artifact 上传、paths/concurrency 触发），这些由 CI 首跑验证。

## 当前结果

| 指标 | 结果 |
|------|------|
| 静态问题（含 4 个演示注入缺陷） | 6 条（clang 4 + cppcheck 2，后者为重复检出），0 误报，0 豁免 |
| 新增问题（相对已评审基线） | 0 条 |
| 行覆盖 / 分支覆盖 / MC/DC（full） | 100% / 100% / 100% |
| 行覆盖 / MC/DC（partial，缺 11 条用例） | 63.64% / 0% |
| 门禁 | GATE PASS（干净状态）；新增缺陷与阈值不达标均实测可拦截 |
| 跨平台 | macOS（clang 21）+ Ubuntu 24.04（clang 18.1.3 / cppcheck 2.13）结论一致 |

完整分析见 [静态分析与结构覆盖率报告](docs/qa/reports/static-coverage-report.md)；需求与可行性见 [阶段 1 文档](docs/project-management/requirements.md)。

## 目录

| 路径 | 内容 |
|------|------|
| `src/` | 被测 C 模块（含演示注入缺陷 D1–D4，人工审查缺陷 D5） |
| `tests/driver.c` | 用例驱动，`--partial` 模式用于演示覆盖率缺口 |
| `scripts/analyze.sh` | 编译器严格告警 + cppcheck，归一化为可对比的问题标识 |
| `scripts/cover.sh` | clang source-based coverage，输出语句/分支/MC/DC |
| `scripts/gate.sh` | 增量门禁（基线 + 豁免 + 覆盖率阈值） |
| `baseline/` | 已评审基线、豁免记录（豁免必须写理由） |
| `docs/` | 需求、报告 |

## 口径与边界

1. **不是 Testbed / Klocwork 实操**：没有真机、没有其规则库与报告模板，也没有军工测评交付经验。
2. **可迁移的是流程与判断**：规则集、基线、增量门禁、误报豁免、缺陷定级、未覆盖分析；不可迁移的是工具细节与项目经验。
3. **代码是演示用的**：`src/` 里的缺陷是刻意保留的，不要直接复用。
4. **不含真实客户与产品信息**，不出现公司名。

## 后续（阶段 5 收尾）

- [x] Linux CI：固定 clang/llvm 18，跑 analyze + gate（`static-analysis-ci.yml`；Ubuntu 24.04 + clang 18.1.3 已本地实测通过，GitHub Actions 首跑随 PR）
- [x] 根 `README.md` 与 `CLAUDE.md` 注册项目、`proj:quality` label
- [ ] 需求追溯（RTM）与多配置项回归基线

## 已知限制

- 单模块、单语言；未覆盖多版本并行与回归基线管理
- 覆盖率阈值 90% / 75% 为示例值，真实项目应按软件安全关键等级上调
- 基线标识含消息文本，编译器升级后需重新评审刷新
