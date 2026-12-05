# TDD 记录

> 规则：先提交测试并记录失败，再提交实现并记录通过。证据是提交哈希与命令输出，不是事后描述。

## QUAL-REQ-017 豁免批准独立性（2026-12-05）

| 步骤 | 提交 | 命令 | 结果 |
|------|------|------|------|
| 1. 测试 | `271b93ab` | `bash scripts/inject-defect.sh --scenario approver` | **FAIL**：退出码 0，失败门禁 =（无），期望 1/5 且命中「测评方不能批准」 |
| 2. 实现 | `6daf3d5e` | `bash scripts/inject-defect.sh` | **PASS**：6 个场景均按预期拦截，approver 场景命中「测评方不能批准」 |
| 3. 补测 | 未提交（临时改动后还原） | 批准人去掉角色（`Michael Zhou`）后跑 `bash scripts/gate.sh` | **FAIL**（符合预期）：「批准人应写成「角色/姓名」」 |

### 失败输出（步骤 1）

```text
== 场景 approver（等级 B，期望失败：1/5）
  ✗ 退出码 0，失败门禁 = （无），期望 1/5 且命中「测评方不能批准」
    |   ✓ 豁免条目 2 条，格式与期限合法
```

### 接口

| 项 | 内容 |
|----|------|
| 豁免格式 | `<文件> :: <规则> :: <消息> \| <理由> \| <批准角色>/<批准人> \| <到期日>` |
| 配置 | `quality-gates.json` → `waiverApproverRoles: ["研制方", "评审组", "委托方"]` |
| 判定 | 角色不在名单内（含"测评方"）或缺角色 → 门禁 1/5 FAIL，跳过门禁 2~5 |

## QUAL-REQ-016 规则映射完整性（2026-12-05）

| 步骤 | 命令 | 结果 |
|------|------|------|
| 1. 校验先行 | `python3 scripts/sarif.py`（已有 `rule-map.json`，未写 `rule-mapping.md`） | **FAIL**：退出码 2，6 条"缺少规则" |
| 2. 补文档 | `python3 scripts/sarif.py` | **PASS**：4 条规则全部带 CWE 标签 |
| 3. 反向 | 删除文档中 `CWE-195` 后重跑 | **FAIL**（符合预期）：退出码 2，「缺少 CWE-195」 |

## QUAL-REQ-021 版本化回归基线（2026-12-05）

| 步骤 | 提交 | 命令 | 结果 |
|------|------|------|------|
| 1. 测试 | `17d61eed` | `python3 -m unittest discover -s tests -p 'test_*.py'` | **FAIL**：`regress` 模块不存在（ImportError） |
| 2. 实现 | `c4c63c05` | 同上 | **PASS**：13 / 13 |
| 3. 端到端反向 | 未提交（改后还原） | `CRI` 返回值 5 → 4，`cover.sh full` + `regress.py compare` | **FAIL**（符合预期）：`TC-001（severity CRI）PASS → FAIL` |

### 用例覆盖的判定

| 判定 | 用例 |
|------|------|
| 无变化不报回归 | `test_identical_has_no_regression` |
| 用例 PASS → FAIL / 缺失 | `test_test_pass_to_fail_is_regression`、`test_missing_test_is_regression` |
| 覆盖率下降 | `test_coverage_drop_is_regression` |
| 新增 / 消除静态问题 | `test_new_finding_is_regression`、`test_removed_finding_is_improvement` |
| 分析器不一致只比共同规则 | `test_analyzer_mismatch_only_compares_common_rules` |
| 缺陷复发 / 修复 | `test_fixed_defect_reopened_is_regression`、`test_defect_fixed_is_improvement` |
| 配置项不一致拒绝比对 | `test_different_config_item_is_rejected` |
| 运行输出解析 | `test_parse_test_results_*`（2 条） |

## QUAL-REQ-022 README「当前结果」防漂移（2026-12-05）

| 步骤 | 提交 | 命令 | 结果 |
|------|------|------|------|
| 1. 测试 | `dfd4b738` | `python3 -m unittest discover -s tests -p 'test_*.py'` | **FAIL**：`readme_facts` 模块不存在 |
| 2. 实现 | `cca60e5c` | 同上 | **PASS**：20 / 20 |
| 3. 测试 | `b6c97168` | 同上 | **FAIL**：`keep_row` 未实现（缺变异报告时会误报漂移） |
| 4. 实现 | `cd44c2ac` | 同上 | **PASS**：22 / 22 |
| 5. 端到端反向 | 未提交（改后还原） | README 中 62.71 → 70.00 后 `bash scripts/report.sh --check` | **FAIL**（符合预期）：退出码 1，diff 指向该行 |

> 步骤 3 源于实现后自查：`verify-linux.sh` 默认不跑变异测试，全新检出时变异一行会被误判漂移。补测试后修复，修复时还抓到一处真实漂移：单元测试数 20 → 22 未同步。
