---
name: dependency-governance
description: 治理本仓库（QA Portfolio）的 Dependabot 依赖更新：分诊开放的 routine 版本更新 PR（跨目录必过 workflow 核验、共享文件冲突组与合并顺序、action bump 事后验证），以及安全告警修复验证、合并后 fixed 复查、缺陷台账与 workaround 到期清理。当用户说「处理依赖告警」「Dependabot 告警」「核对原告警」「合并后复查告警」「关闭 PDEF-041」「到期复查 #1172/#1167」「分析 Dependabot PR」「哪些 PR 值得 merge」「合并 routine PR」，或贴出依赖告警 / 依赖更新 PR 时使用。
user-invocable: true
argument-hint: <issue 号|URL|--audit|--verify <issue/PR>|--expiry <issue>|--prs>
allowed-tools: Read, Grep, Glob, Bash, Write, Edit, TaskCreate, TaskUpdate
---

# Dependency Governance — 依赖安全告警、routine PR 分诊与兼容覆盖治理

处理本仓库（`zhoujuxi2028/michael-zhou-qa-portfolio`）的 Dependabot 依赖告警与临时覆盖到期项。与 `/bugfix` 分工：本 skill 管「告警快照 → 修复与验证 → 合并后原告警 ID 复核 → 缺陷台账与 issue 收口 → workaround 到期清理」；PR CI 失败交给 `/pr-triage`；`--prs` 模式管开放的 routine 版本更新 PR 分诊与合并（不涉及安全告警）。

## Usage

```
/dependency-governance #1171                  # 全流程：原告警核对 → 修复 PR → 合并后复查 → 台账/关闭
/dependency-governance --audit                # 只审计当前 open/fixed 告警、活跃 workaround 与到期项
/dependency-governance --verify #1171         # 合并后只做原告警 ID fixed 复查、台账与关闭
/dependency-governance --expiry #1172         # 兼容覆盖到期复查（#1172 / #1167 类）
/dependency-governance --prs                   # routine PR 分诊：跨目录 workflow 核验 → 冲突组与合并顺序 → 合并与事后验证
```

## 流程

### 0. 明确范围与授权

1. 读 issue / PR：`gh issue view <N> --json title,body,labels,state,comments` 或 `gh pr view <N>`；确认基准日期、原告警 ID 列表、项目范围、兼容跟踪 issue（如 `workaround` label 的 #1172 / #1167）。
2. 查台账与计划：`docs/project-management/defect-tracking/defect-register.md`（PDEF）、`docs/project-management/defect-tracking/cicd-defects-log.md`（DEF）、`docs/superpowers/plans/` 中相关修复记录、`docs/process/workaround-tracking.md`、`docs/process/dependabot-maintenance.md`、`CLAUDE.md` 的 Dependabot / native 依赖规则。
3. 分支：依赖修复用 `fix/*`，文档收口用 `docs/*`，**禁止在 `main` 上修改**。PR 合并、评论、关闭 issue 等共享写操作先经用户授权（用户已明确授权处理完该 issue 时按授权范围执行）。

### 1. 拉取告警快照，建立基线

```bash
REPO=$(gh repo view --json nameWithOwner -q .nameWithOwner)

# open 总数（注意：--paginate 直接接 --jq 'length' 会按页输出，必须 --slurp 合并后计算）
gh api --paginate "repos/$REPO/dependabot/alerts?state=open&per_page=100" --slurp \
  | jq 'add // [] | length'

# 明细：编号 / 严重度 / 包 / manifest
gh api --paginate "repos/$REPO/dependabot/alerts?state=open&per_page=100" --slurp \
  | jq -r 'add // [] | sort_by(.number)[] | [.number, .security_advisory.severity, .dependency.package.name, .dependency.manifest_path] | @tsv'
```

- 保存基线：日期、open/fixed 数、按严重度与项目/manifest 分布、**原告警 ID 列表**（来自 issue / 修复计划的编号，例如 cypress 152/153/154/157、api 80/81/…、cicd 9/10/…）。
- **验收口径是原告警 ID 的 Dependabot 状态 + 是否新增告警**，不是 `npm audit` 计数（`npm audit` 按受影响包计数，统计方式不同）。
- 识别已有 workaround：`package.json` 的 `overrides` / `postinstall`、`scripts/*-compat.cjs`、CI 中的临时绕过；确认每个 workaround 都有带 `workaround` label 和 `[expires: YYYY-MM-DD]` 的 follow-up issue，并记录到期日。
- 查活跃 workaround：`gh issue list --label workaround --state open --json number,title,createdAt,body`。

### 2. 修复并本地/CI 验证（合并前）

1. **定位受影响项目**：按 manifest_path 映射到项目目录；必要时对每个项目核对 `package.json` / lockfile / `requirements.txt`。
2. **最小升级**：优先升级到上游已修复版本；不得回退到已知受影响版本。原生依赖（`better-sqlite3`、`bcrypt`、`sharp`、`canvas` 等）保持精确版本（无 `^`），并按 `CLAUDE.md` 做 Linux 预验证（macOS 绿 ≠ Linux 安全）。
3. **临时兼容措施**：上游暂无修复时，才允许最小 `overrides` / 适配器（如 Faker、csv-parse 的 API 兼容层）；必须：
   - 创建或更新 follow-up issue：标题含 `[expires: YYYY-MM-DD]`（默认今天 + 5 自然日），带 `workaround` label，写明位置、原因、退出条件、验证项；
   - 在 `docs/process/workaround-tracking.md` 活跃表登记；
   - 适配器不得改变业务断言或降低测试强度；如替换了调用方式，补足等价验证。
4. **修复计划文档**：在 `docs/superpowers/plans/YYYY-MM-DD-*.md`（或 issue 指定位置）记录基线、各项目变更与验证证据；若为新缺陷，在 `defect-register.md` 登记 PDEF（Active，状态 Fixing）并在 `cicd-defects-log.md` 登记 DEF，编号互引。
5. **逐项目验证**：干净安装（`npm ci` / `pip install -r requirements.txt`）→ `npm audit` / 依赖树检查 → 按 `AGENTS.md` 跑受影响项目回归与覆盖率门禁；兼容适配器额外验证对应场景（如 CSV 数据驱动、动态变量）。禁止 `|| true`、`continue-on-error`、跳过用例、削弱断言、`--collect-only` 作为最终命令。
6. **提交与 PR**：
   - Conventional Commits，subject ≤ 72、无结尾句号；
   - `bash scripts/create-pr.sh --title "<PR 标题>" --body-file <body.md>`（禁止 `--fill`/`--web`/`--editor`），body 写 Summary + Test Plan，并引用 issue；
   - **若需合并后复核才关闭 issue，PR 正文只写「跟踪于 #N / 合并后按原告警 ID 核对」，不要写 `Closes #N`**，避免未复核就自动关闭；
   - 改 workflow 时同步 `README.md` / `CLAUDE.md` 登记并跑 `bash scripts/check-workflow-doc-sync.sh <changed-files>`；改 Markdown 跑 `bash scripts/check-markdown-links.sh <changed .md>`；
   - 沙箱内 push 优先用 HTTPS：`git -c credential.helper='!gh auth git-credential' push https://github.com/<owner>/<repo>.git <branch>:refs/heads/<branch>`（默认 SSH 会卡 host key）；分支含 `.github/workflows/*.yml` 时 gh token 缺 `workflow` scope 会被 HTTPS 拒绝，改用非交互 SSH：`GIT_SSH_COMMAND='ssh -o BatchMode=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null' git push git@github.com:<owner>/<repo>.git <branch>:refs/heads/<branch>`。
   - CI 失败转 `/pr-triage`；合并默认等用户确认（用户已授权按范围合并时除外）。

### 3. 合并后复核 fixed 状态

1. 同步并确认合并信息：`git fetch https://github.com/$REPO.git main:refs/remotes/origin/main`（沙箱内 SSH `git fetch origin` 会挂起）、`git log --oneline origin/main -N`，记录 squash merge commit SHA；检查 main 工作流 `gh run list --branch main --limit 20 --json workflowName,status,conclusion,headSha`，只认该 merge SHA 对应的 run。
2. 工作流失败先读日志分类：
   - 代码/配置失败 → `/pr-triage` 处理，禁止用重跑掩盖；
   - 明确的基础设施瞬时失败（如镜像仓库连接重置）→ 记录原始日志与原因后 `gh run rerun <run-id> --failed`，并等重跑结果；
   - 不要自动把所有失败重跑成绿。
3. **按原告警 ID 核对**（逐条查询最可靠）：

```bash
REPO=$(gh repo view --json nameWithOwner -q .nameWithOwner)
for n in 152 153 154 157; do
  gh api "repos/$REPO/dependabot/alerts/$n" \
    --jq '[.number, .state, (.fixed_at // "-"), .dependency.package.name, .dependency.manifest_path] | @tsv'
done
```

4. **整体复核**：`state=open` 数量必须为 0；原告警 ID 全部为 `fixed`，记录 `fixed_at`（应不早于合并时间）、包名与 manifest；同时记录同次合并额外转 fixed 的告警数（如有）；确认没有新增 open 告警。
   - Dependabot 重新评估可能有延迟：可等待并带时间戳重试；**在 `fixed` 状态确认前不得关闭 issue / 标记完成**。
   - 若原告警仍未 fixed：不要关闭 issue；检查对应 lockfile 是否已更新、manifest 是否仍解析到受影响版本、是否有其他依赖路径或新告警，继续修复或在 issue 记录阻塞。
5. 复核结论（日期时间、merge SHA、open 数、原 N/N fixed、额外 fixed、main 工作流结果与重跑说明、未关闭的 workaround issue）写入 issue 评论或修复计划。

### 4. 更新缺陷台账并关闭 issue

1. 在新 `docs/*` 分支（从最新 `main` 切出）更新三处：
   - `docs/project-management/defect-tracking/defect-register.md`：把 PDEF 行从 **Active** 表移到 **Closed** 表，关闭方式写「DEF-xxx + 原告警 N/N fixed、open 0 + workaround 跟踪 issue 仍开放」，关联 PR / merge commit / 修复计划；在 §7 变更日志加一行；
   - `docs/project-management/defect-tracking/cicd-defects-log.md`：DEF 行状态 → `Closed`，写明 PR 号、merge SHA、复核证据与仍开放的跟踪 issue；
   - `docs/superpowers/plans/YYYY-MM-DD-*.md`：追加「合并后验收」小节（或更新对应验证记录），包含上述证据。
2. 收口 PR：
   - 标题示例：`docs: close dependency alert defect PDEF-xxx and DEF-yyy`（用 Commit Guard 预检）；
   - **正文必须包含 `Closes #<issue>`**（普通提及「跟踪于 #N」不会自动关闭 issue —— 这是 #1171 的教训），或在合并后按用户授权显式关闭并附证据；
   - 跑 `bash scripts/check-markdown-links.sh <changed .md>`，用 `bash scripts/create-pr.sh` 创建；CI 通过后按授权合并。
3. 合并后验证：`gh issue view <N> --json state,stateReason,closedAt` 应为 `CLOSED` / `COMPLETED`；若仍 open（例如早期 PR 未写关闭关键字），在 issue 评论复核证据，并按授权关闭或补一个含 `Closes #N` 的收口 PR。随后同步本地 `main`、清理已合并分支，保留 workaround 跟踪 issue 开放。

### 5. 兼容覆盖 / 到期项跟踪（#1172、#1167 类）

- 修复 PR 合并时**不关闭** workaround / 兼容覆盖跟踪 issue；保持 `workaround` label、到期日与退出条件清单。
- 到期前（建议提前 1 天）复查：
  1. 读 issue 的到期日与退出条件，检查各项目 `package.json` 的 `overrides` / `postinstall` 与 `scripts/*-compat.cjs`；
  2. 查阅上游最新版本与依赖关系，例如 `npm view newman version`、`npm view postman-runtime version`、`npm view postman-collection version`；核对上游是否已原生修复、是否仍需覆盖；
  3. 分项尝试移除覆盖/适配器：重建锁文件 → 干净安装与完整审计 → CSV 数据驱动 / 动态变量 / 受影响项目回归 → CI；
  4. 全部通过：提交移除 PR，在 issue 写入证据与 PR 链接，按授权关闭 issue 并更新 `workaround-tracking.md`；
  5. 上游仍未修复：在 issue 记录阻塞与复核结果，**不得回退到受影响版本**；已超期按 `docs/process/workaround-tracking.md` 升级为 P1 并提示用户，可设置到期前提醒（如环境支持定时任务）。
- 每次上游升级或到期复查都记录日期、版本、审计结果与结论，避免「覆盖长期悬挂无人复核」。

### 6. `--prs`：routine Dependabot PR 分诊与合并

仅 `--prs` 模式使用；安全告警修复走 §1–§5。目录映射与合并规则以 `docs/process/dependabot-maintenance.md` 为 SSOT。

1. **拉取快照**：`gh pr list --state open --limit 100 --json number,title,author,isDraft,mergeable,mergeStateStatus,headRefName,labels,reviewDecision,statusCheckRollup`；区分 `app/dependabot` 与人工 PR（人工 PR 转 `/pr-triage` 或人工评审，不按本流程机械合并）。
2. **逐 PR 分类**：`gh pr view <N>` + `gh pr diff <N> --name-only`，读 from → to 判断 major / minor / patch；major breaking change 关闭并备注（先与用户确认）；涉及 native 依赖先按 `CLAUDE.md` 跑项目 `scripts/test-linux.sh` 预验证。
3. **跨目录必过 workflow 核验**：按 `docs/process/dependabot-maintenance.md` 的目录 → workflow 映射，用 PR 的 `statusCheckRollup` 核对每个改动目录对应 workflow 均实际运行且 SUCCESS；`SKIPPED` 的 job 单独判断原因（如 k8s integration 仅手动 dispatch 触发）。缺检查不得以任意绿色检查代替。
4. **action bump 特判**：确认 SHA-pin 保留且注释更新为 `@<sha> # vX`；`gh api repos/<owner>/<repo>/commits/<sha>` 核对新 SHA 存在；改动落在 PR CI 不执行的 job（deploy / nightly / dispatch-only）时，在结论中标注合并后验证方式（main push 自动触发或手动 dispatch）。
5. **共享文件冲突组与合并顺序**：汇总被多个 PR 改动的同一文件（如 `package.json` 相邻依赖行、lockfile、`requirements.txt`）；同组逐个合并，每合一个后对组内其余 PR 评论 `@dependabot rebase`（异步，完成后确认分支父提交包含最新 main，见 PDEF-007）；约 2 分钟无响应改 `gh pr update-branch <N>` 并核验新 head 父提交包含最新 main。等新 head 的 CI 重新全绿且 `mergeable=CLEAN` 再合下一个；不共享文件的 PR 可随时合并。
6. **合并与事后验证**：用户授权后 `gh pr merge <N> --squash`（沙箱内不带 `--delete-branch`，其隐式 SSH fetch 会挂起；远端分支自动删除，合并后本地 `git branch -D`）；用 HTTPS refspec 同步 `main` 并观察 main 上对应 workflow run，按第 4 步对未覆盖项补验证。

**阻断、自动关闭与断点续跑**：

- **update-branch / rebase 冲突**：`gh pr update-branch <N>` 返回 `Cannot update PR branch due to conflicts` 时停止该 PR 的合并（不强行合并、不手改冲突掩盖），在输出表标记「阻塞」并记录冲突文件；同组其余 PR 与其他组 / 独立 PR 继续处理，单 PR 阻塞不阻断整批。
- **合并前 head 复核**：`gh pr merge` 前确认当前 head 与已验证绿 checks 的 head 一致（rebase / update-branch 是异步的，Dependabot 迟到推送会使 head 变化）；不一致需等新 head 的 checks 全绿且 `CLEAN`，不得用旧 head 的绿色结论下结论。绿色判定以 commit 级 check-runs（`repos/<owner>/<repo>/commits/<sha>/check-runs`）为准，避免 statusCheckRollup 滞后展示旧提交结果。
- **Dependabot 自动关闭**：PR 变为 `CLOSED` 且非本人操作时，查 timeline（`gh api repos/<owner>/<repo>/issues/<N>/timeline`）确认 actor 与留言（如 `no longer updatable, so this is no longer needed`）；关闭 ≠ 合并成功，该 bump 未应用，在输出表「未合并 / 未应用项」列标注并提示待下次 Dependabot 调度重建或人工补升。
- **幂等续跑**：流程中途出错（脚本非零退出、冲突等）后，重新拉 `--state open` 快照续跑：已 MERGED 的核对 `mergeCommit` 后跳过；OPEN 的刷新 `mergeable`（GitHub 懒计算，刚变更后可能为 `UNKNOWN`）并核验当前 head 的 checks 再继续；已合并清单与断点写入输出表。

`--prs` 模式输出表：

| 项 | 内容 |
|---|---|
| PR | `#N` 更新内容（from → to，major/minor/patch）与作者 |
| 影响目录 → 必过 workflow | 每个改动目录映射的 workflow 及检查结论（含 SKIPPED 说明） |
| 建议 | 合并 / 合并后补验证 / 关闭（理由） |
| 合并顺序 | 共享文件冲突组与组内顺序、需 rebase 的 PR |
| 未合并 / 未应用项 | 阻塞（冲突 / CI 红）与被 Dependabot 自动关闭的 PR、原因与后续（续跑 / 待重建 / 人工补升） |
| 事后验证 | PR CI 未覆盖项的合并后验证方式与结果 |

## 输出格式

`--prs` 模式使用 §6 的输出表，其余模式用下表。结论必须附证据（命令输出 / API 字段 / PR 或 run 链接）：

| 项 | 内容 |
|---|---|
| 范围 / 模式 | issue / PR、分支、已获授权的写操作 |
| 告警基线 | 基线日期、open/fixed 数、原告警 ID 数、受影响项目与 manifest |
| 原告警核对 | 原 N/N fixed、未 fixed 列表、`fixed_at` vs merge、当前 open 数、新增告警 |
| 修复与验证 | 依赖/适配器变更、干净安装与 audit、项目回归、CI 结果 |
| main 工作流 | merge SHA 对应 run 结论；重跑仅记录有证据的瞬时失败 |
| 台账与 issue | PDEF/DEF 状态、修复计划、issue 是否 CLOSED/COMPLETED |
| 后续跟踪 | 仍开放的 workaround issue、到期日、下一步 |

## 硬规则

1. **禁止掩盖失败**：不写 `|| true`、`continue-on-error`，不跳过用例、不削弱断言、不以 `--collect-only` 作为最终测试命令；不把真实失败重跑成绿。
2. **验收看原告警 ID**：以 Dependabot 原始告警编号的 state 与新增告警为准，不用 `npm audit` 计数代替；记录复核时间与证据，不凭记忆或旧 run 下结论。
3. **合并后复核前不关闭 issue**：修复 PR 只在复核通过后才收口；收口 PR 正文必须写 `Closes #N`（或经授权显式关闭）并在合并后复查 `gh issue view` 状态。
4. **Workaround 必须有跟踪**：新增覆盖/适配器必须有带 `workaround` label、`[expires: YYYY-MM-DD]` 的 issue 并登记 `docs/process/workaround-tracking.md`；到期项保持开放，上游未修复时记录阻塞、不回退到受影响版本、超期升级 P1。
5. **共享写操作先确认**：评论、合并、关闭 issue、force push 等，除非用户已明确授权处理该 issue / PR 全流程，否则先说明再执行。
6. **仓库门禁**：不在 `main` 修改；PR 经 `scripts/create-pr.sh` 创建；subject ≤ 72 无结尾句号；文档跑 markdown link 检查；workflow 变更同步根 `README.md` / `CLAUDE.md`；原生依赖精确锁定并做 Linux 预验证。
7. **保持两处 skill 同步**：修改本 skill 时同步更新 `.claude/skills/dependency-governance/SKILL.md` 与 `.qoder/skills/dependency-governance/SKILL.md`，并维护 `AGENTS.md` 与 `.qoder/README.md` 索引。
8. **routine PR 必核全部必过 workflow**：每个改动目录按 `docs/process/dependabot-maintenance.md` 映射的 workflow 必须实际运行且 SUCCESS，`SKIPPED` / 缺失检查不得用其它绿色检查代替；action bump 须保留 SHA-pin，PR CI 未覆盖的 job 合并后补验证。
9. **阻断不吞、关闭不等于成功**：单 PR 阻塞或 Dependabot 自动关闭不得被其他 PR 的合并掩盖——阻塞项保留并标记，被关闭的 bump 标注未应用；续跑与合并只依据当前 head 的绿色 checks 与 `mergeable=CLEAN`，不得沿用旧 head 或旧 run 的结论。
