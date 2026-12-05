# 架构说明｜Static Analysis & Coverage Lab

> 一条主线：**被测代码 → 两类证据（静态 / 动态）→ 统一事实 → 门禁判定 → 报告与外部消费**。

## 1. 数据流

```
src/*.c ──► analyze.sh ──► findings.txt（归一化，无行号）──┐
   │                  └──► findings-located.tsv（带行号）──┼─► sarif.py ─► findings.sarif ─► Code Scanning
   │                                                       │
   │      baseline/findings.baseline + waivers.txt ────────┤
   │                                                       ▼
tests/driver.c ─► cover.sh full|partial ─► coverage-*-report.json ─► lib/facts.py ─► gate.sh（5 关）
                                     └──► coverage-full.lcov ─► diff-cover.py ─┘        │
                                                                                         ▼
src/*.c ─► mutate.py（逐个变异 → 编译 → 跑 full 用例）─► mutation-report.md     report.sh --check
                                                                                 （报告数字防漂移）
```

## 2. 组件职责

| 组件 | 输入 | 输出 | 关键设计 |
|------|------|------|----------|
| `analyze.sh` | `src/` | `findings.txt`、`findings-located.tsv` | 归一化去行号/列号与 `aka` 别名 → 行漂移、跨平台不误报 |
| `cover.sh` | `src/` + `tests/driver.c` | summary / detail / JSON / lcov | `-fcoverage-mcdc`；`partial` 模式故意少 11 条用例 |
| `lib/facts.py` | findings、基线、豁免、覆盖率 JSON、缺陷台账 | shell 变量（`eval`） | gate 与 report **同源**计算，避免两处口径不一 |
| `gate.sh` | facts + `quality-gates.json` | 退出码 0/1/2 | 1 豁免治理 → 2 新增静态问题 → 3 覆盖率 → 4 增量 → 5 缺陷处置；任一失败退出 1 |
| `diff-cover.py` | `git diff` + lcov | `diff-coverage.{txt,json}` | 改动行 ∩ 可执行行；无改动 = 不判定 |
| `mutate.py` | `src/` | `mutation-report.md` | 3 类变异；等价变异体人工判定、不计分母 |
| `readme_facts.py` | facts 环境变量、`mutation-report.json` | README `AUTO:readme` 区块 | 由 `report.sh` 调用；`--check` 漂移即失败，缺变异报告时沿用该行现值 |
| `regress.py` | 用例程序输出、覆盖率、findings、缺陷台账 | `releases/<配置项>/<版本>.json`、`regression-report.md` | 快照与比对；用例失败 / 覆盖率下降 / 新增问题 / 缺陷复发即回归 |
| `asm-view.sh` | `src/gateway_log.c` | 汇编（stdout） | 只编译 `gw_classify`，统计条件跳转数 |
| `sarif.py` | `findings-located.tsv` | `findings.sarif` | SARIF 2.1.0；URI 换算为相对仓库根（Code Scanning 才能跳转源码）；「未使用」类规则为 note |
| `report.sh` | 产物 | 报告 `AUTO:facts` 区块 | `--check` 不一致即失败 |
| `inject-defect.sh` | `src/`、豁免、台账 | 演练日志 | 6 个场景逐个注入 → 比对 gate「失败的门禁」集合 → 恢复 → PASS |
| `check-partial-gap.py` | partial 覆盖率 JSON | 退出码 | CI 与 verify-linux 共用，防两份逻辑漂移 |
| `verify-linux.sh` | 仓库根 | `LOCAL LINUX VERIFY: PASS` | 本地镜像缓存工具链，复现 CI 的 8 步 |

## 3. 设计决策

| 决策 | 理由 | 代价 |
|------|------|------|
| 基线只拦**新增** | 存量问题不阻塞交付，新问题零容忍 | 基线需评审，标识含消息文本，升级编译器需刷新 |
| 豁免强制 4 段 + 到期日 | 防"已知问题"永久沉睡 | 到期必须复核，否则门禁失败 |
| 门禁与报告共用 `facts.py` | 判定与报告数字永不分叉 | — |
| findings 去行号 / SARIF 留行号 | 比对要稳定，定位要精确，两种需求分开存 | 多一份产物 |
| 增量覆盖率单独设关 | 全局覆盖率可被无关用例"刷"高 | 依赖 git 历史（CI 需 full checkout） |
| 变异测试人工判定等价体 | 等价变异体不可能被杀，计入分母会稀释真实杀伤率 | 需要人写理由 |
| 缺陷处置进门禁（读台账） | 文档里的退出准则不执行就会被忽略（DEF-005 教训） | 台账表头与状态值成为契约，改格式需同步 `facts.py` |
| 门禁自测断言失败集合而非退出码 | 门禁因别的原因失败（环境坏、其他关拦截）时，只看退出码会误判 PASS；实测把 4/5 改坏后旧演练仍 PASS | gate 输出「失败的门禁」一行成为契约 |
| CI 独立检查用 `!cancelled()` | 一次运行暴露全部问题，避免修一个冒一个 | 依赖产物的步骤可能出次生报错 |
| CI 固定 clang/llvm 18 | 告警文本随版本变，影响基线比对 | 升级需评审 |

## 4. 边界

- 单模块、单语言；版本回归基线只有一个配置项（CI-01）
- 等价工具链演练，**不代表** Testbed（LDRA）/ Klocwork 实操
