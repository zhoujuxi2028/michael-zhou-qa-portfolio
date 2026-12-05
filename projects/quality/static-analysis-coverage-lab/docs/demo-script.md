# 5 分钟演示脚本

> 主线：**规则集 → 基线 → 未覆盖分析 → 分级门禁 → 工具盲区与归零**。每一步都是"命令 + 真实输出 + 一句结论"。
> 输出摘录来自 2026-12-05 macOS（clang 21）实测；Linux 结论一致（`bash scripts/verify-linux.sh`）。

## 演示前准备（2 分钟，不计时）

| 检查项 | 命令 / 动作 |
|--------|-------------|
| 进入项目目录 | `cd projects/quality/static-analysis-coverage-lab` |
| 工作区干净 | `git status --short` 无输出（`inject-defect.sh` 要求） |
| 预热产物 | `bash scripts/cover.sh full && bash scripts/gate.sh` → `GATE PASS` |
| 终端 | 字号放大；宽度 ≥ 160 列（覆盖率表很宽） |
| 备用 | 提前跑一遍并保留终端输出，现场环境出问题时直接讲输出 |

## 时间线

| 时间 | 环节 | 命令 | 要讲的一句话 |
|------|------|------|--------------|
| 0:00–0:30 | 开场 | — | 用 clang + llvm-cov 演练代码级测评闭环，方法可迁移到 Testbed / Klocwork，工具实操我没有 |
| 0:30–1:20 | ① 静态分析与基线 | `bash scripts/analyze.sh` | 工具报 4 条，全部已评审：3 条基线接受、1 条风险豁免，门禁只拦新增 |
| 1:20–2:20 | ② 未覆盖分析 | `bash scripts/cover.sh partial` | MC/DC 0% 不是代码不可达，是缺了三对独立性用例 |
| 2:20–3:00 | ③ 分级门禁 | `bash scripts/gate.sh --level A ...` | 达标线按安全等级选，不是一刀切 |
| 3:00–4:20 | ④ DEF-005 | 复现命令 + 归零报告 | 覆盖率 100%、工具零告警，空指针缺陷照样存在 |
| 4:20–5:00 | ⑤ 收尾 | `bash scripts/inject-defect.sh --scenario approver` | 文档审查与独立性：测评方不能批准豁免 |

## ① 静态分析与基线（0:30–1:20）

```bash
bash scripts/analyze.sh
```

```text
  - src/gateway_log.c :: -Wliteral-conversion :: implicit conversion from 'double' to 'int' changes value from 100.5 to 100
  - src/gateway_log.c :: -Wshift-sign-overflow :: signed shift result (0x80000000) sets the sign bit ...
  - src/gateway_log.c :: -Wsign-compare :: comparison of integers of different signs: 'int' and 'size_t'
  - src/gateway_log.c :: -Wunused-variable :: unused variable 'legacy_mode'
```

| 要点 | 指向 |
|------|------|
| 每条告警都映射到 CWE / CERT / MISRA | [规则映射](qa/rule-mapping.md) |
| 基线必须评审，豁免必须写理由、批准角色、到期日 | `baseline/findings.baseline`、`baseline/waivers.txt` |
| 判定的是"新增"，存量问题走处置流程 | 门禁 2/5 |

## ② 未覆盖分析（1:20–2:20）

```bash
bash scripts/cover.sh partial
sed -n 48,70p build/coverage-partial-detail.txt
```

```text
（覆盖率表摘要）Lines 62.71%   Branches 53.57%   MC/DC 0.00%

  |  Executed MC/DC Test Vectors:
  |     C1, C2, C3    Result
  |  1 { T,  T,  T  = T      }
  |
  |  C1-Pair: not covered
  |  C2-Pair: not covered
  |  C3-Pair: not covered
```

要讲清楚三点：

- 三条件 `&&` 判定，MC/DC 最少 n+1 = 4 条用例：TTT 基线，再逐个翻转 FTT / TFT / TTF
- 只跑了 TTT，三对独立性证据全缺，所以 0%；补 TC-012~014 即 100%
- 每个缺口都能说清"缺哪条用例"，不是"代码不可达"，见 [RTM 第二节](qa/rtm.md)

## ③ 分级门禁（2:20–3:00）

```bash
bash scripts/gate.sh --level A --coverage-report build/coverage-partial-report.json   # 期望 FAIL
bash scripts/cover.sh full && bash scripts/gate.sh --level A                          # 期望 PASS
```

```text
  ✗ 行覆盖：62.71% < 100%
  ✗ 分支覆盖：53.57% < 100%
  ✗ MC/DC覆盖：0.00% < 100%
失败的门禁：3/5
GATE FAIL（等级 A）
---
  ✓ MC/DC覆盖：100.00% ≥ 100%
GATE PASS（等级 A）
```

一句话：A/B/C/D 四档阈值在 `quality-gates.json`，真实项目按软件安全关键等级和体系规定选档。

## ④ DEF-005：工具盲区与归零（3:00–4:20）

先复现修复前的崩溃（命令在仓库根目录执行，见 [缺陷台账 2.3](qa/defects/register.md)）：

```text
Segmentation fault: 11     "$T/repro"
exit=139
```

| 事实 | 结论 |
|------|------|
| 修复前 full 覆盖率已是 100% | 覆盖率衡量不了"缺失的代码"（少一句 `NULL` 判断） |
| clang 严格告警与 cppcheck 都没报 | 规则集不做跨函数空指针来源分析，属于静态分析盲区 |
| 人工代码审查发现 | 静态分析和代码审查是两个独立活动，不能互相替代 |

然后打开 [归零报告](qa/defects/register.md)，按五条走一遍：定位准确、机理清楚、问题复现、措施有效、举一反三（排查全部公开接口的指针入参）。

## ⑤ 收尾：文档审查与独立性（4:20–5:00）

```bash
bash scripts/inject-defect.sh --scenario approver
```

```text
== 场景 approver（等级 B，期望失败：1/5）
  ✓ 退出码 1，失败门禁 = 1/5，命中「测评方不能批准」
```

| 要点 | 指向 |
|------|------|
| 测评方只提处理建议，豁免由研制方 / 评审组 / 委托方批准，门禁强制 | `quality-gates.json` 的 `waiverApproverRoles` |
| 文档审查：DR-004 只有把需求、源码、MC/DC 用例三方对照才能发现 | [文档审查记录](qa/doc-review/review-record.md) |

## 追问备答

| 可能的问题 | 回答要点 |
|------------|----------|
| 为什么不用 Testbed / Klocwork | 商业授权拿不到，不做盗版演示；方法可迁移，工具细节和报告模板需要上手 |
| MC/DC 为什么是 4 条不是 8 条 | n 个条件最少 n+1 条；8 条是穷举组合覆盖，不是 MC/DC |
| 覆盖率 100% 能说明什么 | 只说明代码被执行过；能不能抓错看变异测试（杀伤率 100%，23 / 23），缺失的代码看审查 |
| 误报怎么处理 | 进豁免：理由 + 批准角色 + 到期日，过期或批准角色不合规，门禁 1/5 直接失败 |
| 规则映射准不准 | CWE / CERT 可公开核对；MISRA 不确定的标"待核对"；GJB 8114 一律待对照原文，不凭记忆填 |

## 演示后恢复

`inject-defect.sh` 不带 `--keep` 时会自动恢复；带了 `--keep` 用 `git checkout -- src baseline docs/qa/defects` 恢复。
