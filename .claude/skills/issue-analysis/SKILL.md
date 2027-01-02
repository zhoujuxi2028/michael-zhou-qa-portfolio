---
name: issue-analysis
description: 只读分析本仓库（QA Portfolio）GitHub issue 的可行性与进度：读取 issue 正文与评论、定位关联 PR，对照台账与 main 实际代码/配置逐项核对，输出「进度对账表 + 可行性/依赖/风险 + 缺口与下一步」。默认只读，评论、改台账、关闭 issue 等写操作先经用户确认。当用户说「分析这个 issue」「这个 issue 进度如何」「可行性分析」「#1178 进展到哪了」，或贴出 issue 链接时使用。
user-invocable: true
argument-hint: <issue 号|URL>
allowed-tools: Read, Grep, Glob, Bash, Write, Edit
---

# Issue Analysis — issue 可行性与进度分析

分析本仓库（`zhoujuxi2028/michael-zhou-qa-portfolio`）的 GitHub issue「做到哪、还差什么、能不能做、风险在哪」。与其它 skill 分工：`/bugfix` 从 issue 出发改代码；`/dependency-governance` 管 Dependabot 告警与 routine PR；`/phase-gate` 管五阶段门禁。本 skill **默认只读**：只输出分析与建议，任何写操作先列清单征询用户。

## Usage

```
/issue-analysis 1178          # 读 issue+评论+关联 PR → 对照台账与 main 核对 → 三段输出
/issue-analysis <issue URL>
```

## 第 1 步：读 issue、评论与关联 PR

1. **issue 本体**：

```bash
REPO=$(gh repo view --json nameWithOwner -q .nameWithOwner)
gh issue view <N> --repo "$REPO" \
  --json number,title,state,stateReason,labels,author,createdAt,closedAt,body,comments
```

   - 提取：目标/验收标准、清单（checkbox）、实施计划、关联引用（`#N`、PR 号、`OPT-` / `PDEF-` / `DEF-` / `AUDIT-` 编号）。
   - checkbox 统计并逐条列出未勾选项：
     `gh issue view <N> --json body --jq .body | awk '/^- \[x\]/{x++} /^- \[ \]/{o++; print "UNCHECKED: " $0} END{print "checked="x" unchecked="o}'`
2. **评论**：按时间序通读。计划变更、范围收缩、阻塞说明以最新评论为准——正文清单可能已过时；发现冲突要明确写出（如「正文写 X，评论已改为 Y」）。
3. **关联 PR 与事件**：
   - `gh pr list --repo "$REPO" --state all --search "<N>" --json number,title,state,mergedAt,mergeCommit --jq '.[] | [.number,.state,.mergedAt,.title] | @tsv'`，再按 `OPT-` / `PDEF-` / 关键词补搜；
   - 逐个 `gh pr view <PR> --repo "$REPO" --json title,state,mergedAt,mergeCommit,files,body`，核对实际改动文件与 merge SHA；
   - 交叉引用与关闭事件：`gh api --paginate "repos/$REPO/issues/<N>/timeline?per_page=100" --slurp`；
   - 区分三类：**已合并**（进 main）、**已关闭未合并**（未应用，不算完成）、**开放 PR**（在途）。
4. **定位台账 SSOT**（按 issue 类型读对应文件，不凭记忆）：

| issue 类型（编号/关键词） | 台账 / 计划 SSOT |
|---|---|
| 优化项 / 巡检（`OPT-`、`AUDIT-`） | `docs/project-management/optimization-backlog.md`、`docs/design/plans/`、`docs/superpowers/plans/` |
| 缺陷（`PDEF-`、`DEF-`） | `docs/project-management/defect-tracking/defect-register.md`、`cicd-defects-log.md` |
| 依赖告警 / workaround | `docs/process/workaround-tracking.md`、`docs/process/dependabot-maintenance.md` |
| 需求 / 测试 | `docs/requirements/req-register.md`、`docs/qa/test-plan.md` |
| 其它 | issue 正文清单与计划文档本身即验收口径 |

## 第 2 步：对照台账与 main 实际代码/配置核对

以 **main** 为准，先同步并确认基线：

```bash
git fetch https://github.com/$REPO.git main:refs/remotes/origin/main
git log --oneline origin/main -1
```

工作区有改动或不在 main 时，只读远端：`git show origin/main:<path>`、`git grep <pattern> origin/main -- <path>`。逐项核对：

1. **已勾选 / 声称完成项** → 找证据：合并 PR 的 merge SHA、main 上文件内容、workflow 配置值、依赖版本、测试/门禁结果。**找不到证据的勾选标「待复核」**，不能直接算完成。
2. **未勾选项** → 判真实状态：确实未做 / 已实施但清单未回写（「已实现未收口」）/ 已取消或移出范围（有评论或计划记录）。
3. **台账对账**：台账状态（Planned / Issue / In progress / Done）与 main 实际是否一致；关联 PR 号、变更日志行是否补齐。
4. **范围漂移**：issue 所列文件/范围是否仍存在（改名、合并、项目移除）；已不存在的标「不适用」。
5. **开放项**：`gh pr list --state open`、`gh issue list --state open --search "<关键词>"` 是否有仍引用该项的未关闭对象。

## 第 3 步：输出（默认只读）

固定三段，结论必须附证据（命令输出字段 / merge SHA / file:line / PR 链接）：

### 1. 进度对账表

| 项（issue 清单 / 批次） | issue 状态 | main 实际核对 | 台账状态 | 结论 |
|---|---|---|---|---|
| … | 已勾 / 未勾 | 已实现（证据）/ 未实现 / 不适用 | Done / Planned / 缺失 | 完成 / 已实现未收口 / 未开始 / 阻塞 / 取消 |

表后给：完成度（x/y 项）、issue 是否可关闭、与证据不符的勾选、缺失的台账回写。

### 2. 可行性 / 依赖 / 风险（针对未完成项；全部完成则写「无剩余待实施项」）

- **可行性**：与现有架构/约定是否兼容，最小方案一句话；
- **依赖与前置**：依赖的 issue / PR / 上游版本 / 工具链 / 环境（如 native 依赖的 Linux 预验证）；
- **风险**：影响面（workflow / 共享脚本 / 多项目）、破坏性、回滚难度、门禁约束（`AGENTS.md`、阶段流程）；
- **工作量粗估**与建议批次/顺序。

### 3. 缺口与下一步

- 收尾缺口：清单勾选、台账更新、变更日志、issue 关闭；
- 待实施项与推荐下一步（转 `/bugfix`、`/dependency-governance` 或人工）；
- 建议的写操作清单（用户确认后才执行）与需用户拍板的问题。

## 硬规则

1. **默认只读**：不改仓库文件，不评论、不编辑/关闭 issue，不合并 PR；写操作先列清单征询用户。获授权后的仓库文件改动走 `docs/*` 分支 + PR；`gh issue comment/edit/close` 等先说明再执行。
2. **证据优先**：区分「issue/评论声称」与「已核对事实」；结论引用命令输出、merge SHA、file:line 或 PR 链接，不凭记忆或旧摘要下结论。
3. **以 main 为准**：已关闭未合并的 PR 不算完成；台账状态与 main 不一致时以 main 证据为准并指出台账缺口。
4. **只读查询**：`gh issue view`、`gh pr view`、`gh api`（GET）、`git log/show/grep/diff`；`gh api --paginate` 必须配 `--slurp` 再 `jq 'add // []'`。沙箱内 `git fetch origin`（SSH）可能卡住，改用 HTTPS refspec。
5. **不臆测**：信息不足（如无验收标准、意图不清）明确列为缺失项并向用户确认；不替 issue 编造目标或范围。
6. **不越权**：需要实施/修复时建议转对应 skill，不顺手改代码；不替用户决定关闭/合并，不代替 `/phase-gate` 判定阶段门禁。
