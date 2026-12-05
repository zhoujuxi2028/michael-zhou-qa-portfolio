# 需求追溯矩阵（项目内 RTM）

> 需求来源：[QUAL 需求台账](../requirements/req-register.md)（QUAL-REQ-001~022）
> 用例来源：[用例索引](test-cases/README.md)（TC-001~021）
> 维护规则：新增用例或需求时同步更新本表；证据列必须指向可复现的产物或命令。

## 一、需求 → 用例 → 证据

| 需求 ID | 需求摘要 | 关联用例 | 证据（产物 / 命令） | 状态 |
|---------|----------|----------|---------------------|:----:|
| QUAL-REQ-001 | 静态分析闭环：规则集 → 基线 → 新增拦截 → 误报/风险豁免 | TC-001~021（全量回归） | `bash scripts/analyze.sh` → `build/findings.txt`；`bash scripts/inject-defect.sh` 6 场景门禁自测 | ✅ |
| QUAL-REQ-002 | 结构覆盖率可量化：语句 / 分支 / MC-DC | TC-001~014（功能与 MC-DC） | `bash scripts/cover.sh full` → `build/coverage-full-report.json` | ✅ |
| QUAL-REQ-003 | 质量门禁：新增 = 0 且覆盖率达标 | 全量 + partial 对照 | `bash scripts/gate.sh --level B`；`build/new-findings.txt` | ✅ |
| QUAL-REQ-004 | 报告与口径：缺陷定级、未覆盖分析、豁免理由、工具边界 | 报告引用 TC 与台账 | `bash scripts/report.sh --check`；[报告](reports/static-coverage-report.md) | ✅ |
| QUAL-REQ-005 | Linux CI：固定 clang/llvm，跑 analyze + gate | 全量 | `.github/workflows/static-analysis-ci.yml`；`bash scripts/verify-linux.sh` | ✅ |
| QUAL-REQ-006 | 测评交付物链条：测试计划、用例文档、缺陷台账、项目内 RTM | 本文件 + 计划 + 台账 | 交付物见 [测试计划 §8](test-plan.md) | ✅ |
| QUAL-REQ-007 | 分级门禁与豁免治理 | 门禁等级 A/B/C/D | `quality-gates.json`；`baseline/waivers.txt`（格式/期限校验） | ✅ |
| QUAL-REQ-008 | 增量覆盖率：只判定本次改动行 | 全量 + 探针用例 | `python3 scripts/diff-cover.py` → `build/diff-coverage.json`；`gate.sh` 门禁 4/5 | ✅ |
| QUAL-REQ-009 | 变异测试：用例集有效性 | 全量（29 个有效变异体，6 个等价）；TC-020~021 杀死 L80 存活变异体 | `python3 scripts/mutate.py` → `build/mutation-report.md` | ✅ |
| QUAL-REQ-010 | SARIF 导出与工具链消费 | 全量 | `python3 scripts/sarif.py` → `build/findings.sarif`；CI `upload-sarif` | ✅ |
| QUAL-REQ-011 | 缺陷处置门禁 | 缺陷台账 DEF-001~005 | `gate.sh` 门禁 5/5 → `build/defect-blockers.txt`；台账改 Open 实测 FAIL | ✅ |
| QUAL-REQ-012 | 用例编号同步 TC-001~021 | — | README、`requirements.md`、本文件头部 | ✅ |
| QUAL-REQ-013 | 缺陷分级与问题类别映射 | 缺陷台账 DEF-001~005 | [测试计划 §7.1 / §7.2](test-plan.md)；台账「测评级别」「问题类别」列；加列后 `gate.sh` PASS | ✅ |
| QUAL-REQ-014 | DEF-005 归零报告 | TC-017、TC-019 | [缺陷台账 §二](defects/register.md)：复现命令 exit=139；公开接口指针入参排查表 | ✅ |
| QUAL-REQ-015 | 文档审查样例 | 需求规格 SR-01~07 → TC-001~021 | [文档审查记录](doc-review/review-record.md)：检查单 C1~C6、DR-001~004、需求 → 用例映射 | ✅ |
| QUAL-REQ-016 | 规则映射 | 全部工具规则（clang 4 + cppcheck 2）+ DEF-005 | `python3 scripts/sarif.py`：规则带 CWE 标签；删文档 CWE 实测退出码 2；[规则映射](rule-mapping.md) | ✅ |
| QUAL-REQ-017 | 豁免批准独立性 | inject-defect 场景 approver | `bash scripts/inject-defect.sh --scenario approver` → 门禁 1/5 FAIL，命中「测评方不能批准」；[TDD 记录](../tdd.md) | ✅ |
| QUAL-REQ-018 | 演示脚本 | ①~⑤ 环节命令 | [演示脚本](../demo-script.md)：命令逐条实测 | ✅ |
| QUAL-REQ-019 | 汇编视角 MC/DC | TC-011~014 | `bash scripts/asm-view.sh [--opt O2] [--target aarch64-linux-gnu]`；[说明](mcdc-assembly.md) | ✅ |
| QUAL-REQ-020 | 说法中性化 | — | README、需求说明、测试计划、报告 | ✅ |
| QUAL-REQ-021 | 版本化回归基线 | TC-001~021（逐条比对） | `python3 scripts/regress.py compare`；`tests/test_regress.py` 13 条；[说明](regression-baseline.md) | ✅ |
| QUAL-REQ-022 | README 当前结果防漂移 | — | `bash scripts/report.sh --check`；`tests/test_readme_facts.py` 9 条；篡改 README 实测退出 1 | ✅ |

## 二、覆盖率缺口追溯（partial 模式）

| 缺口 | 缺失用例 | 结论 |
|------|----------|------|
| 级别解析的 INF / 未知 / 短行 / 无分隔符分支 | TC-003 ~ TC-006 | 用例缺失，非不可达 |
| MC-DC 三对独立性证据 | TC-012 ~ TC-014 | 用例缺失，MC-DC 0% |
| `gw_risk_score` 整函数 | TC-015 ~ TC-018 | 未调用，函数覆盖 80% |
| `gw_parse_severity` 的 `NULL` 入口 | TC-019 | 用例缺失，非不可达 |

## 三、缺陷关联

| 缺陷 | 关联用例 | 说明 |
|------|----------|------|
| DEF-001 ~ DEF-004 | 全量回归 | 基线接受或豁免，门禁不阻断 |
| DEF-005 | TC-019、TC-017 | 人工审查发现，已修复并归零；TC-019 回归通过，TC-017 覆盖同类排查中的 `out` 入参 |

## 四、变更日志

| 日期 | 操作 | 内容 |
|------|------|------|
| 2026-12-03 | 初始化 | 建立 QUAL-REQ-001~007 → TC-001~018 追溯 |
| 2026-12-04 | 修复 | DEF-005 Fixed，新增 TC-019 追溯 |
| 2026-12-04 | 新增 | QUAL-REQ-011 → 门禁 5/5 追溯 |
| 2026-12-05 | 新增 | QUAL-REQ-009 → TC-020~021 追溯 |
| 2026-12-05 | 新增 | QUAL-REQ-012~014 追溯；DEF-005 关联补 TC-017（举一反三） |
| 2026-12-05 | 新增 | QUAL-REQ-015 → 文档审查记录追溯 |
| 2026-12-05 | 新增 | QUAL-REQ-016~018 追溯 |
| 2026-12-05 | 新增 | QUAL-REQ-019~021 追溯 |
| 2026-12-05 | 新增 | QUAL-REQ-022 追溯 |
