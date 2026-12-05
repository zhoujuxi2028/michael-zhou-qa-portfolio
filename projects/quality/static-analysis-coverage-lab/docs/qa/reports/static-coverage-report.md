# 静态分析与结构覆盖率报告

| 项 | 内容 |
|----|------|
| 被测对象 | `src/gateway_log.c`（网关日志解析与判定，演示用） |
| 版本 | 分支 `feature/static-analysis-coverage-lab`，首次评审 2026-12-03 |
| 工具链（macOS） | Apple clang 21.0.0、llvm-cov 21.0.0（无 cppcheck） |
| 工具链（Linux） | Ubuntu 24.04 容器：clang 18.1.3、llvm-cov 18.1.3、cppcheck 2.13.0 |
| 规则集 | 编译器 12 项严格告警 + cppcheck `warning,style,portability` |
| 结论 | 见下方「事实」区块（由构建产物自动生成，非手写） |

> **边界声明**：本报告是等价工具链演练（clang/llvm-cov），不是 Testbed（LDRA）或 Klocwork 的实操记录，也不是第三方测评交付物。标准条款仅作方法对照，不引用原文。

## 事实（自动生成）

<!-- AUTO:facts -->
> 本节由 `scripts/report.sh` 从构建产物生成，请勿手改；漂移会被 CI 拦截。

| 指标 | 值 |
|------|----|
| 用例数（TC-001 ~ TC-021） | 21 |
| 基线接受条目 | 4 |
| 豁免条目 | 2 |
| 新增（基线 + 豁免之外） | 0 |
| 门禁等级 / 阈值（行 / 分支 / MC-DC） | B / 95% / 90% / 90% |
| 门禁结论 | PASS |
| full 覆盖率（行 / 分支 / MC-DC） | 100.00% / 100.00% / 100.00% |
| partial 覆盖率（行 / 分支 / MC-DC） | 62.71% / 53.57% / 0.00% |
| 生成方式 | `bash scripts/report.sh` |
<!-- /AUTO:facts -->

## 一、被测对象与缺陷注入

为验证"工具能抓到什么、抓不到什么"，代码中刻意保留 5 处缺陷（状态与处置见 [缺陷台账](../defects/register.md)）：

| ID | 缺陷 | 位置 | 工具是否检出 | 处置 |
|----|------|------|:---:|----------|
| DEF-001 | 有符号 / 无符号比较（`int` 与 `size_t`） | `gw_parse_severity` 循环条件 | ✅ `-Wsign-compare` | 基线接受（演示保留） |
| DEF-002 | 浮点字面量隐式截断（`100.5` → `100`） | `gw_clamp_score` | ✅ `-Wliteral-conversion` | 基线接受（演示保留） |
| DEF-003 | 未使用变量 | `gw_risk_score` 的 `legacy_mode` | ✅ clang `-Wunused-variable` + cppcheck `unreadVariable` | 基线接受（演示保留） |
| DEF-004 | 有符号左移溢出（`1 << 31`） | `gw_mask_bit` | ✅ clang `-Wshift-sign-overflow` + cppcheck `shiftTooManyBitsSigned` | 风险接受（豁免至 2027-06-30） |
| DEF-005 | `strlen` 前未检查 `NULL` | `gw_parse_severity` 首行 | ❌ 工具均未报 | **Fixed**（人工审查发现，TC-019 回归） |

**DEF-005 是本报告最重要的结论**：编译器与 cppcheck 都沉默，问题由人工代码审查发现；且修复前 full 覆盖率已是 100%——覆盖率衡量不了"缺失的代码"（缺一句 `NULL` 判断）。静态分析降低漏检概率，但不替代审查——这正对应测评流程里"静态分析"与"代码审查"是两个独立活动的原因。

## 二、静态分析结果

### 2.1 规则与缺陷的对应关系

完整映射（含 cppcheck 规则、核对状态与判断依据）见 [规则映射](../rule-mapping.md)，数据源 `baseline/rule-map.json`。

| 规则 | 缺陷类别 | CWE | CERT C | MISRA C:2012 |
|------|----------|-----|--------|--------------|
| `-Wsign-compare` | 有符号/无符号混用 | CWE-195 | INT02-C | Rule 10.4 |
| `-Wliteral-conversion` | 隐式窄化转换 | CWE-681 | 无直接对应 | Rule 10.3 |
| `-Wshift-sign-overflow` | 有符号左移溢出 | CWE-190 | INT34-C | Rule 10.1 |
| `-Wunused-variable` | 死代码/无效声明 | CWE-563 | MSC12-C | Rule 2.2（待核对） |
| （人工）`NULL` 未检查 | 空指针解引用 | CWE-476 | EXP34-C | Rule 1.3（待核对） |

> 2026-12-05 更正：`-Wshift-sign-overflow` 原对照 MISRA 12.2、`-Wliteral-conversion` 原对照 CERT FLP34-C，均不准确，理由见规则映射 §三。

### 2.2 结果

数字见「事实」区块（自动生成）。处置口径：

| 处置 | 对象 | 说明 |
|------|------|------|
| 基线接受 | DEF-001 ~ DEF-003 | 评审通过，写入 `baseline/findings.baseline`，门禁不阻断 |
| 风险接受 | DEF-004 | 写入 `baseline/waivers.txt`，必须写理由、批准角色（非测评方）、到期日 |
| 已修复 | DEF-005 | 人工审查发现，工具漏报；入口 NULL 校验 + TC-019 回归 |

误报为 0：本次所有检出项都能定位到真实缺陷，因此没有"误报豁免"；DEF-004 属于风险接受，不是误报。

### 2.3 基线策略

| 环节 | 做法 | 目的 |
|------|------|------|
| 标识 | `文件 :: 规则ID :: 消息摘要`（去掉行列号与平台括号说明如 `aka 'unsigned long'`） | 行号漂移、macOS/Linux 类型别名差异都不误报；同规则新实例仍可识别 |
| 准入 | 只有评审通过的问题才写入 `baseline/findings.baseline` | 基线是"已接受"，不是"已忽略" |
| 豁免 | `baseline/waivers.txt` 必须写理由、批准角色（非测评方）、日期 | 误报与风险接受可追溯 |
| 门禁 | 新增问题数 = 当前 − 基线 − 豁免，必须为 0 | 增量质量不倒退 |

### 2.4 跨工具一致性（同一缺陷的两份证据）

| 缺陷 | clang 18 / 21 | cppcheck 2.13 | 结论 |
|------|---------------|---------------|------|
| DEF-003 未使用变量 | `-Wunused-variable` | `unreadVariable` | 同一行同一变量，重复检出 |
| DEF-004 左移溢出 | `-Wshift-sign-overflow` | `shiftTooManyBitsSigned` | 同一行，重复检出 |
| DEF-001 / DEF-002 | 有 | 未检出 | 规则子集差异：编译器类型规则更细 |

两个工具**互补而非互替**：D1/D2 只有编译器报，cppcheck 的强项在可移植性与未使用变量。测评里"工具组合"的意义就在这里，单一工具会漏。

## 三、结构覆盖率

### 3.1 两种用例集的对比

数字见「事实」区块。用例集设计见 [用例索引](../test-cases/README.md)：

- `full`：21 条，覆盖功能与边界、MC-DC 四对独立性证据、异常入参、变异测试驱动的边界值
- `partial`：7 条，故意缺 14 条，用于证明"覆盖率取决于用例设计"

**同一份代码，只差 4 条 MC-DC 用例，MC-DC 从 100% 掉到 0%**。这说明覆盖率的决定因素是**用例设计**，不是工具本身。

### 3.2 MC-DC 逐条条件明细（full）

判定：`if (is_malware > 0 && is_url_blocked > 0 && is_dlp > 0)`

| 用例 | C1 | C2 | C3 | 结果 | 作用 |
|------|:--:|:--:|:--:|:--:|------|
| TTT | T | T | T | 拦截 | 基线 |
| FTT | F | T | T | 放行 | 证明 C1 独立影响结果 |
| TFT | T | F | T | 放行 | 证明 C2 独立影响结果 |
| TTF | T | T | F | 放行 | 证明 C3 独立影响结果 |

三个条件的 `&&` 判定，MC/DC 最少 4 条用例即可达标；穷举 2³=8 条是条件组合覆盖，不是 MC/DC。这一区别常被混淆。

### 3.3 未覆盖分析（partial 模式）

| 未覆盖项 | 缺失用例 | 判定 |
|----------|----------|------|
| `gw_classify` 三条条件翻转用例 | TC-012 ~ TC-014 | 不合格：必须补齐 |
| `gw_risk_score` 整个函数 | TC-015 ~ TC-018 | 不合格：无用例即无证据 |
| `INF` / 未知前缀 / 长度不足分支 | TC-003 ~ TC-006 | 不合格：边界未验证 |
| `NULL` 入口分支 | TC-019 | 不合格：异常入参未验证 |

结论：partial 模式的缺口全部是**用例缺失**，不是代码不可达。真实项目中，未覆盖必须先证明不可达，再走豁免流程；"跑不到"不能直接当豁免理由。

## 四、门禁规则与实测

门禁按等级取阈值，定义在 `quality-gates.json`，默认 B 级（行 95% / 分支 90% / MC-DC 90%）。

| 门禁 | 规则 | 实测 |
|------|------|------|
| 豁免治理 | 4 段齐全、日期合法、未过期 | 缺字段或过期 → GATE FAIL |
| 静态 | 新增 = 0（基线 + 豁免之外） | 干净通过；`scripts/inject-defect.sh` 注入后报新增并 FAIL |
| 覆盖率 | 按等级取阈值 | full 通过；`--level A --coverage-report <partial>` 失败 |
| 报告一致性 | 事实区块与产物一致 | `scripts/report.sh --check`，漂移即失败 |

阈值可调的原因：等级越高要求越严，A 级要求语句/分支/MC-DC 全部 100%。真实项目应按软件安全关键等级选取，不得低于体系规定。

## 五、与商业工具的对应关系

| 本实验室实现 | Testbed（LDRA） | Klocwork | 差异 |
|--------------|-----------------|----------|------|
| `analyze.sh` 严格告警 + 基线/豁免 | TBvision 静态分析 | 缺陷分析、CWE/CERT/MISRA 规则包 | 规则库规模与报告模板不同；方法与流程同构 |
| `cover.sh` + `llvm-cov` | TBrun 单元测试与覆盖率 | —（Klocwork 不做动态覆盖） | 用例组织与报告格式不同 |
| `gate.sh` | 质量门禁/合规报告 | 增量分析与差异门禁 | 商业工具支持 CI 插件与集中管理 |

**迁移口径**：能迁移的是"规则集 → 基线 → 增量门禁 → 误报豁免 → 报告"这套流程与判断；不能迁移的是具体工具的规则库、报告模板与项目经验。

## 六、限制

1. 单模块、单语言；版本回归基线已建立（见 [版本回归基线](../regression-baseline.md)），但只有一个配置项。
2. 本地已验证 Linux（Ubuntu 24.04 + clang 18.1.3）链路；GitHub Actions 首跑随 PR 确认。
3. cppcheck 已在 Linux 环境执行；macOS 本机无 cppcheck，基线按两套规则的并集维护（见 `baseline/findings.baseline` 头部）。
4. 覆盖率阈值按等级分级（A/B/C/D），示例值不可直接作为交付标准。
5. 需求追溯见 [项目内 RTM](../rtm.md)，粒度到"需求 → 用例 → 证据"；尚未做用例与代码行的逐行追溯。

## 七、复现

```bash
cd projects/quality/static-analysis-coverage-lab

bash scripts/analyze.sh                    # 静态分析 → build/findings.txt
bash scripts/cover.sh full                 # 达标用例集（21 条）
bash scripts/cover.sh partial              # 缺口用例集（7 条，对照用）
bash scripts/gate.sh                       # 门禁（默认 B 级）
bash scripts/gate.sh --level A             # 按 A 级判定
bash scripts/report.sh                     # 重新生成报告事实区块
bash scripts/report.sh --check             # 校验报告与产物是否一致（CI 用）
bash scripts/inject-defect.sh              # 缺陷注入演练：注入 → 拦截 → 恢复
```
