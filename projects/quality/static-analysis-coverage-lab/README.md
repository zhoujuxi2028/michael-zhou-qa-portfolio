# 静态分析与结构覆盖率实验室

**Static Analysis & Coverage Lab** — code-level quality verification: strict compiler warnings, baseline/waiver gate, and statement / branch / MC/DC coverage, all reproducible from the command line.

> 用等价工具链（clang + llvm-cov）演练代码级质量验证的完整闭环：**规则集 → 基线 → 新增拦截 → 误报豁免 → 报告**。
> 用于说明方法可迁移，**不代表** Testbed（LDRA）或 Klocwork 的实操能力。

## 为什么有这个项目

测试能力通常只被看到"功能验证"那一半。安全关键软件的第三方测评里，另一半同样吃重：文档审查、静态分析、代码审查、结构覆盖率、缺陷归零与评审闭环。这个实验室把后半段做成可运行证据：不是"了解静态分析"，而是一条命令给出结论，并能追溯结论怎么来的。

> 需求登记：Issue [#984](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/984) ｜ 项目台账 [QUAL-REQ](docs/requirements/req-register.md) ｜ Portfolio 台账 PREQ-022 ｜ **PR [#985](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/985) 已合并（2026-12-03）** ｜ 测评口径补强：Issue [#996](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/996)（QUAL-REQ-012~021，已全部关闭）

## 快速开始

```bash
cd projects/quality/static-analysis-coverage-lab

bash scripts/analyze.sh                    # 静态分析 → build/findings.txt
bash scripts/cover.sh full                 # 达标用例集（21 条）：行 100% / MC/DC 100%
bash scripts/cover.sh partial              # 缺口用例集（7 条）：对照未覆盖分析
bash scripts/gate.sh                       # 门禁（默认 B 级）
bash scripts/gate.sh --level A             # 按 A 级判定（100% / 100% / 100%）
bash scripts/report.sh                     # 重写报告事实区块 + README「当前结果」区块
bash scripts/report.sh --check             # 校验报告与 README 都与产物一致（CI 用）
bash scripts/inject-defect.sh              # 门禁自测：6 个注入场景，断言恰好是预期门禁失败 → 恢复
python3 scripts/diff-cover.py              # 增量覆盖率：只判定本次改动的可执行行
python3 scripts/mutate.py                  # 变异测试：验证用例集抓不抓得住注入的错误
python3 scripts/sarif.py                   # 导出 SARIF（Code Scanning / IDE 可消费）
python3 scripts/regress.py compare         # 版本回归：当前构建 vs 最新发布基线
bash scripts/asm-view.sh --opt O2          # 汇编视角：gw_classify 的条件跳转（O0 为 3 条，O2 为 0 条）
python3 -m unittest discover -s tests -p 'test_*.py'   # 单元测试：回归工具 + README 区块
```

环境要求：macOS（Xcode Command Line Tools 自带 `llvm-cov`）或 Linux（clang + llvm）。`cppcheck` 可选，缺失时脚本降级并提示。

### 本地复现 CI（Linux）

```bash
bash scripts/verify-linux.sh                # 首次自动构建工具链镜像，之后秒起
bash scripts/verify-linux.sh --with-mutation  # 额外跑变异测试（Linux 容器约 +2s；macOS 本机单跑约 30s；CI 每次都跑）
bash scripts/verify-linux.sh --rebuild      # 强制重建工具链镜像
# 网络需要代理时
HTTP_PROXY=http://<proxy-ip>:7890 bash scripts/verify-linux.sh
```

在 Ubuntu 24.04 容器里按 10 步跑：版本 → 静态分析 → full 覆盖率 + 门禁（含增量覆盖率）→ partial 缺口守护 → 变异测试（可选）→ SARIF 导出 → 报告一致性 → 门禁自测 → 单元测试 → 版本回归，输出 `LOCAL LINUX VERIFY: PASS`。

工具链（clang/llvm 18 + cppcheck）装在本地镜像 `static-analysis-coverage-lab:verify-llvm18` 里（见 `scripts/Dockerfile.verify`），**只在首次构建时下载**；改了 Dockerfile、`LLVM_MAJOR` 或 `APT_MIRROR` 后用 `--rebuild` 重建。

不覆盖 GitHub Actions 专有部分（checkout、artifact 上传、paths/concurrency 触发），这些由 CI 首跑验证。

## 三道自证：增量覆盖率 / 变异测试 / SARIF

全局覆盖率可以靠补一批与本次改动无关的用例刷上去，所以这里再加三道只看证据不看表态的关卡。

| 能力 | 脚本 | 回答什么问题 | 产物 |
|------|------|--------------|------|
| 增量覆盖率 | `scripts/diff-cover.py` | 本次改动的可执行行，有多少被覆盖？ | `build/diff-coverage.{txt,json}` |
| 变异测试 | `scripts/mutate.py` | 用例集是"跑过了"还是"真的能抓错"？ | `build/mutation-report.md` |
| SARIF 导出 | `scripts/sarif.py` | 结果能否被工业工具链（Code Scanning / IDE）消费？ | `build/findings.sarif` |

- **增量覆盖率**接在 `gate.sh` 的第 4 关（共 5 关，第 5 关为缺陷处置）：`git diff` 取改动行 ∩ lcov 命中行，低于 `quality-gates.json` 的 `diffCoverage`（默认 80%）即失败；无改动时打印"无需判定"。
- **变异测试**只做三类可解释的变异（关系运算取反、逻辑运算取反、数值 +1），逐个编译并跑 full 用例集。**等价变异体必须人工判定并写明理由**，不计入分母——否则杀伤率会被"改不出差别的变异"稀释。
- **SARIF** 走标准 2.1.0，CI 里用 `upload-sarif` 推到 Code Scanning，PR 中可直接看到问题行号；每条规则带 CWE 标签与 CERT / MISRA 对照（数据源 `baseline/rule-map.json`，基线 / 豁免规则缺映射即失败）。

> 杀伤率见下方「当前结果」（自动生成）。L80 曾存活的变异体由 TC-020~021 补齐。

## 当前结果

<!-- AUTO:readme -->
> 本表由 `bash scripts/report.sh` 从构建产物生成，请勿手改；漂移会被 CI 拦截。

| 指标 | 结果 |
|------|------|
| 用例数 | 21（TC-001~021） |
| full 覆盖率（行 / 分支 / MC-DC） | 100.00% / 100.00% / 100.00% |
| partial 覆盖率（行 / 分支 / MC-DC） | 62.71% / 53.57% / 0.00% |
| 静态问题 | 新增 0 条（基线 4 条，豁免 2 条） |
| 缺陷台账 | 5 条：Fixed 1、Accepted 3、Risk Accepted 1 |
| 门禁（B 级） | PASS |
| 变异杀伤率 | 100.00%（23 / 23 计分；有效 29，等价 6 已人工判定） |
| 规则映射 | 6 条工具规则映射到 CWE / CERT / MISRA |
| 版本回归基线 | CI-01：v0.9 → v1.0 |
| 单元测试（回归工具 + README 区块） | 20 条 |
<!-- /AUTO:readme -->

| 说明项 | 内容 |
|--------|------|
| 分级门禁 | 默认 B 级与 A 级均 PASS；A 级 + partial 产物实测 FAIL（3/5） |
| 报告一致性 | `scripts/report.sh --check` 同时校验测试报告与本表，篡改数字即报红 |
| 门禁自测 | `scripts/inject-defect.sh`：豁免过期 / 批准角色不独立 / 静态告警 / 增量覆盖 / 全局覆盖 / 台账 Open 6 个场景，各自断言**恰好**是预期门禁失败（多一道少一道都算失败），CI 每次运行 |
| 版本回归 | `scripts/regress.py compare`：当前构建对比最新发布基线；v1.0 → v0.9 回退实测报 4 条回归 |
| 跨平台 | macOS（clang 21）+ Ubuntu 24.04（clang 18.1.3 / cppcheck 2.13）结论一致 |

完整分析见 [静态分析与结构覆盖率报告](docs/qa/reports/static-coverage-report.md)；计划与用例见 [测试计划](docs/qa/test-plan.md)、[用例索引](docs/qa/test-cases/README.md)；缺陷与追溯见 [缺陷台账](docs/qa/defects/register.md)、[RTM](docs/qa/rtm.md)。

## 交付物一览

| 交付物 | 位置 | 说明 |
|--------|------|------|
| 测试计划 | `docs/qa/test-plan.md` | 范围、环境、进入/退出准则、缺陷处置 |
| 用例索引 | `docs/qa/test-cases/README.md` | TC-001~021，按功能 / MC-DC / 异常分组 |
| 缺陷台账 | `docs/qa/defects/register.md` | DEF-001~005，含状态、测评级别与问题类别、关闭条件；DEF-005 归零报告 |
| 需求追溯 | `docs/qa/rtm.md` | 需求 → 用例 → 证据 |
| 规则映射 | `docs/qa/rule-mapping.md` | 工具规则 → CWE / CERT C / MISRA C:2012；GJB 8114 待对照原文 |
| 版本回归 | `docs/qa/regression-baseline.md` | 按配置项保存版本快照；v0.9（DEF-005 修复前）→ v1.0 比对与回退演练 |
| 汇编视角 | `docs/qa/mcdc-assembly.md` | MC/DC 用例与 `-O0` 条件跳转的对应；`-O2` 下跳转消失 |
| TDD 记录 | `docs/tdd.md` | 先失败 / 后通过的提交与命令证据 |
| 演示脚本 | `docs/demo-script.md` | 5 分钟演示：命令、真实输出、要点与追问备答 |
| 文档审查 | `docs/qa/doc-review/review-record.md` | 自拟需求规格样例的审查：检查单 C1~C6、DR-001~004、需求 → 用例映射 |
| 测试报告 | `docs/qa/reports/static-coverage-report.md` | 数字由 `report.sh` 自动生成 |
| 门禁配置 | `quality-gates.json` | A/B/C/D 四级阈值 |
| 架构说明 | `docs/architecture/ARCHITECTURE.md` | 数据流、组件职责、设计决策 |

## 目录

| 路径 | 内容 |
|------|------|
| `src/` | 被测 C 模块（含演示缺陷 DEF-001~004，人工审查缺陷 DEF-005 已修复） |
| `tests/driver.c` | 用例驱动（TC-001~021），`--partial` 模式演示覆盖率缺口 |
| `scripts/analyze.sh` | 编译器严格告警 + cppcheck，归一化为可对比的问题标识 |
| `scripts/cover.sh` | clang source-based coverage，输出语句/分支/MC-DC |
| `scripts/gate.sh` | 5 关门禁：豁免治理 → 新增问题 → 分级覆盖率（`--level`）→ 增量覆盖率 → 缺陷处置 |
| `scripts/report.sh` | 从产物生成报告事实区块，`--check` 防漂移 |
| `scripts/inject-defect.sh` | 缺陷注入演练 |
| `scripts/diff-cover.py` | 增量覆盖率（gate.sh 第 4 关，共 5 关） |
| `scripts/mutate.py` | 变异测试，等价变异体人工判定 |
| `scripts/sarif.py` | 导出 SARIF 2.1.0 |
| `scripts/verify-linux.sh` + `Dockerfile.verify` | 本地 Docker 复现 CI |
| `scripts/lib/facts.py` | 门禁、报告、README 共用的事实计算 |
| `scripts/lib/readme_facts.py` | 生成 / 校验 README「当前结果」区块 |
| `scripts/regress.py` + `config-items.json` + `releases/` | 版本化回归基线：按配置项快照与比对 |
| `scripts/asm-view.sh` | 输出 `gw_classify` 汇编，统计条件跳转数 |
| `tests/test_*.py` | 单元测试（标准库 unittest）：回归工具、README 区块 |
| `quality-gates.json` | A/B/C/D 四级覆盖阈值 |
| `baseline/` | 已评审基线、豁免记录（必须写理由 / 批准角色 / 到期日，测评方不能批准）、规则映射 `rule-map.json` |
| `docs/` | 计划、用例、缺陷台账、RTM、报告、文档审查、规则映射、版本回归、汇编视角、演示稿、TDD 记录 |

## 口径与边界

1. **不是 Testbed / Klocwork 实操**：没有真机、没有其规则库与报告模板，也没有安全关键软件测评的交付经验。
2. **可迁移的是流程与判断**：规则集、基线、增量门禁、误报豁免、缺陷定级、未覆盖分析；不可迁移的是工具细节与项目经验。
3. **代码是演示用的**：`src/` 里的缺陷是刻意保留的，不要直接复用。
4. **不含真实客户与产品信息**，不出现公司名。

## 进度

- [x] Linux CI：固定 clang/llvm 18，跑 analyze + gate（`static-analysis-ci.yml`）
- [x] 根 `README.md` 与 `CLAUDE.md` 注册项目、`proj:quality` label
- [x] 测试计划、用例索引、缺陷台账、项目内 RTM
- [x] 分级门禁、豁免治理、报告一致性检查、缺陷注入演练
- [x] 增量覆盖率、变异测试、SARIF 导出（PR #988）
- [x] DEF-005 修复 + 缺陷处置门禁（门禁 5/5，QUAL-REQ-011）
- [x] 测评口径补强：缺陷分级对照、DEF-005 归零报告、文档审查样例（QUAL-REQ-013~015）
- [x] 规则映射、豁免批准独立性、演示脚本（QUAL-REQ-016~018）
- [x] 汇编视角 MC/DC、说法中性化、版本化回归基线（QUAL-REQ-019~021）
- [x] README「当前结果」自动生成并防漂移（QUAL-REQ-022）
- [ ] 多配置项并行演练（当前只有 CI-01）

## 已知限制

- 单模块、单语言；版本回归基线已有 v0.9 / v1.0，但只有一个配置项，未演练多配置项并行
- 覆盖率阈值 A/B/C/D 为示例档位，真实项目应按体系规定选取
- 基线标识含消息文本，编译器升级后需重新评审刷新
- DEF-005 已修复，但检出方式保留为"工具漏报、人工审查补位"的案例
