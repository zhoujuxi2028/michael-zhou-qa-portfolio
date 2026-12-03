# performance-testing-platform Defect & Waiver Register

> **项目:** Performance Testing Platform
> **维护人:** QA Lead
> **更新规则:** 每次 Stage Gate 执行 / Issue 状态变化时同步；Issue 关闭后保留 Closed 历史行
> **制度参考:** `copilot/update-defect-tracking-system/docs/project-management/defect-tracking/README.md`
> **相关文档:** [测试计划](../test-plan.md) | [Stage 4 Gate Template](../gates/stage4-template.md)

---

## 严重度定义

| 级别              | 含义                              | Gate 影响                               |
| ----------------- | --------------------------------- | --------------------------------------- |
| **P0 / Critical** | 核心功能不可用，数据不可信        | 立即 BLOCKED，必须修复后重新执行        |
| **P1 / High**     | 重要功能降级，影响验收结论        | 标记 Blocking 时 BLOCKED；否则可 waiver |
| **P2 / Medium**   | 非核心功能异常，有合理 workaround | 不阻塞，可 waiver                       |
| **P3 / Low**      | 轻微问题，不影响功能或结论        | 不阻塞，记录即可                        |

---

## 矛盾结果处理规则

> 同一用例输出“既 FAIL 又 PASS”时，默认 **BLOCKED**，直至根因明确并完成登记。

---

## 活跃缺陷登记表（Active Defects）

| Defect ID | GitHub Issue                                                                  | 标题摘要                                                                | 严重度      | Blocking?          | 发现日期   | 状态             | 关联 Waiver | 备注                                                                                                                                                                 |
| DEF-029   | [#977](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/977)  | `capacity:test` 单个 `&` 使 k6 不等服务器启动即运行，100% 失败仍退出 0 | P1 / High   | ❌ Non-blocking    | 2026-12-02 | 🔴 Open          | —           | 仅登记，待 `fix/` 分支 TDD 修复；阻塞根 README OPT-058 复现入口 |
| --------- | ----------------------------------------------------------------------------- | ----------------------------------------------------------------------- | ----------- | ------------------ | ---------- | ---------------- | ----------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| DEF-005   | [#202](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/202)  | `k6:smoke` 在 API 未启动时直接 `connection refused`                     | P1 / High   | ⚠️ 条件性 Blocking | 2026-04-25 | 🟡 Fix in review | —           | 本地已实现 wrapper 修复主路径；Issue 仍 open，待合并、关闭并补 RCA / postmortem                                                                                      |
| DEF-006   | [#203](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/203)  | `profile.js` 使用 `open('../../profiles/...')` 触发 k6 future warning   | P2 / Medium | ❌ Non-blocking    | 2026-04-25 | 🟡 Fix in review | —           | 本地已改为 `import.meta.resolve()`；warning 已消失，但 Issue 尚未关闭                                                                                                |
| DEF-007   | [#204](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/204)  | `BASE_URL` 与 `PORT` 组合时目标 URL 归一化不完整                        | P1 / High   | ✅ Blocking        | 2026-04-25 | 🔴 Open          | —           | `BASE_URL=http://localhost PORT=3001` 时，wrapper / health / k6 目标可能不一致；需补 canonical target URL 修复                                                       |
| DEF-008   | [#205](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/205)  | 远端 smoke 目标误触发本地 autostart                                     | P1 / High   | ✅ Blocking        | 2026-04-25 | 🔴 Open          | —           | 非本地目标健康检查失败时仍会执行 `server.sh start single`；会污染远端 smoke 结果                                                                                     |
| DEF-011   | [#230](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/230)  | `baseline-export.js` 不兼容当前 k6 summary `p(95)` 字段                 | P1 / High   | ✅ Blocking        | 2026-04-27 | 🟡 Fix in review | —           | 阻塞本机 `reports/baseline.json` 生成；已兼容 `http_req_duration.values['p(95)']` 与 `http_req_failed.value`，等待 PR #231 合并并关闭 Issue                          |
| DEF-012   | [PR #231](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/231) | `baseline-export.test.js` 在 CI 下 `run_id` 断言失败（GITHUB_SHA 注入） | P1 / High   | ✅ Blocking        | 2026-04-27 | 🟡 Fix in review | —           | CI 自动注入 `GITHUB_SHA` 导致 `run_id` 取到 commit SHA，断言 `'local'` 失败；修复：spawn 子进程时显式清除 `GITHUB_SHA` / `GITHUB_RUN_ID`，让单测在 CI 与本地行为一致 |
| DEF-014   | —                                                                             | Grafana dashboard 面板空白：datasource uid 未固定导致 InfluxDB 绑定失效  | P2 / Medium | ❌ Non-blocking    | 2026-05-24 | ✅ Fixed         | —           | `influxdb.yml` / `influxdb-jmeter.yml` 未设置 `uid` 字段，Grafana 自动生成随机 uid，与 dashboard JSON 中引用的 `influxdb` / `influxdb-jmeter` 不匹配；修复：在两个 provisioning 文件中显式添加 `uid` 字段 |
| DEF-015   | —                                                                             | Grafana 容器继承宿主机代理（port 7890）导致无法查询 InfluxDB              | P1 / High   | ✅ Blocking        | 2026-05-24 | ✅ Fixed         | —           | 宿主机配置了 Clash 代理（127.0.0.1:7890），Grafana 容器继承后尝试通过代理访问内部 `influxdb:8086`，在容器内 127.0.0.1 指向容器自身导致 502；修复：docker-compose.yml Grafana 服务添加 `NO_PROXY=influxdb,localhost,127.0.0.1` |
| DEF-016   | —                                                                             | `jest.config.js` branches 覆盖率阈值 70% 低于其他指标 80%，标准不一致    | P2 / Medium | ❌ Non-blocking    | 2026-05-24 | ✅ Fixed         | —           | 修复：`branches: 70` → `branches: 80`，与 functions/lines/statements 统一 |
| DEF-017   | —                                                                             | `scripts/analysis/*.js` 未纳入 `collectCoverageFrom`，覆盖统计不完整     | P2 / Medium | ❌ Non-blocking    | 2026-05-24 | 🟡 Deferred      | —           | 初次修复（`collectCoverageFrom` 加入 `scripts/analysis/**/*.js`）触发 DEF-019 阻塞；已回退，待补齐 analysis 脚本单测后再纳入 |
| DEF-018   | —                                                                             | `coverage.test.js` 全部用 mock 数据自验证，不测真实覆盖行为               | P2 / Medium | ❌ Non-blocking    | 2026-05-24 | ✅ Fixed         | —           | 修复：重写为真实配置验证（阈值断言、collectCoverageFrom 内容、reporters、.gitignore）；移除 CI-COV-01/03/04 mock 逻辑 |
| DEF-020   | [PR #255](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/255) | Portfolio 缺陷登记主表链接断链：feature 分支指向旧路径 `docs/qa/defect-register.md` | P2 / Medium | ❌ Non-blocking    | 2026-05-24 | ✅ Fixed         | —           | main 已修复（PDEF-001），feature 分支需合并 main 或手动修正为 `docs/qa/defects/register.md` |
| DEF-021   | [PR #255](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/255) | `stage4-defect-waiver-register.md` 引用不存在的 `stage4-gate-template.md`   | P3 / Low    | ❌ Non-blocking    | 2026-05-24 | ✅ Fixed         | —           | 修复：更正为 `gates/stage4-template.md`（实际路径） |
| DEF-023   | [#278](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/278) / [PR #276](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/276) | BATS 9.1 分支白名单缺少 `docs/` 前缀，PR #276 CI 红灯 | P2 / Medium | ✅ Blocking (PR)  | 2026-05-26 | 🟡 Fix in review | —           | `stage4-selftest-fast.bats:144` pattern 未含 `docs/`；修复：加入 `docs/`；pre-push 改进见 PR #277；[RCA](../../project-management/postmortems/RCA-2026-05-26-DEF-023-bats-branch-whitelist.md) |
| DEF-024   | [#586](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/586) / [PR #585](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/585) | `better-sqlite3` v13 在 Ubuntu 24.04 触发 SIGSEGV，CI 持续红灯 | P1 / High | ✅ Blocking (CI)  | 2026-08-10 | ✅ Fixed         | —           | PR #561 将 v12→v13，Linux native binary 在 Ubuntu 24.04 (glibc 2.39) 崩溃；macOS 本地不复现；修复：降回 `12.11.1`（精确锁定）；防护：`scripts/test-linux.sh` + CLAUDE.md native 依赖规则 |
| DEF-025   | [run 44992089942](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/actions/runs/44992089942) | Weekly Capacity Test 不稳定：5000 VU 下 p95<500ms 阈值近 6 次 4 次失败 | P2 / Medium | ❌ Non-blocking (nightly) | 2026-11-22 | 🟡 Fix in review | —           | 结果双峰：PASS 227–330ms / ~2900 rps，FAIL 1.18–2.6s / ~1800–2260 rps；0 请求失败；event loop lag p95 最高 6.3s（CPU 饱和）。**纠正误判**：最初归因于 `ubuntu-latest` 24.04→26.04，但 24.04 对照 [run 45020406390](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/actions/runs/45020406390) 同样失败（p95 2.4s），且镜像切换前 10-18/10-25/11-08 已在 24.04 失败；pin 修复已 revert。根因：k6 5000 VU 与被测 API 同机运行于共享 runner，处于饱和临界点，宿主机差异即触发排队雪崩。修复：CI 设 `CAPACITY_TARGET_VUS=2500` + 记录 runner 硬件（nproc/lscpu）。验证：3/3 PASS（runs 45023266801 / 45023818426 / 45024329468），p95 50.8–58.2ms，~1540 rps，lag p95 ≤ 17.7ms；3 次分配到 3 种 CPU（EPYC 7763 / 9V45 / 9V74，均 4 vCPU），证实宿主机异构；7763 上 lag 最高，与「旧 CPU 宿主机在 5000 VU 下失败」假设一致（待累积数据确认） |
| DEF-026   | [PR #351](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/351)（引入） | Express 5 无请求体时 `req.body` 为 `undefined`：POST 解构抛 TypeError，logout 误报 401、其余 5 个 POST 路由返回 500 | P1 / High | ✅ Blocking | 2026-11-22 | 🟡 Fix in review | — | CROSS-INT-03 暴露：logout 不带 body → 401 `Invalid token`，但 token 已入黑名单（操作成功却报失败）；register/login/refresh/products/orders 无 body → 500。根因：Dependabot #351（2026-06-06）Express 4→5，单测均 `.send({})` 未覆盖；集成测试不在 CI 中，失败未被发现。修复：`src/app.js` 在 `express.json()` 后补默认 `req.body = {}`；新增 UT-AUTH-11 + UT-BODY-01~05。Express 5 迁移审计（2026-11-23）：路由语法、已移除 API、query 解析、尾斜杠/HEAD、Swagger、畸形 JSON、async 异常均无其他不兼容；另发现（非 Express 5 引入）：无自定义错误处理器，非 production 下 4xx/5xx 返回含堆栈与绝对路径的 HTML（CWE-209），见 DEF-028 |
| DEF-027   | — | TREND-INT-03 硬编码日期 `2026-04-1x` 超出 90 天保留期被过滤，报告为空（时间炸弹）；`appendTrend` 误删无效日期条目 | P2 / Medium | ❌ Non-blocking | 2026-11-22 | 🟡 Fix in review | — | 测试自 2026-07-12 起必然失败（集成测试不在 CI，未被发现）。修复：改用相对日期。排查中另发现 `appendTrend` 注释称保留无效日期，但 `new Date('bad')` 不抛异常，Invalid Date 比较为 false 被删除；修复：`Number.isNaN(getTime())` 判定；新增单测 |
| DEF-028   | — | API 无自定义错误处理器：4xx/5xx 返回 Express 默认 HTML，非 production（含 `NODE_ENV` 未设置）泄露堆栈与绝对路径（CWE-209） | P2 / Medium | ❌ Non-blocking | 2026-11-23 | 🟡 Fix in review | — | 影响：畸形 JSON 400、413、415 返回含堆栈 HTML；`npm start` 与 CI smoke 均未设 `NODE_ENV`，即实际运行环境全部泄露；production 下仍为 HTML，违反 ERR-INT-05「错误响应统一含 error 字段」。Express 4 同样存在，非 Express 5 引入。修复：新增 `src/middleware/errorHandler.js`（JSON 404 + 错误处理器：5xx 统一 `Internal server error`，详情仅写服务端 stderr；4xx 仅返回状态文本，畸形 JSON 为 `Invalid JSON body`）；新增 UT-ERR-01~09，ERR-INT-01 补断言 |
| DEF-029   | — | `npm run capacity:test` 先于服务器启动 k6 且退出码恒为 0（假绿）：单个 `&` 把 preflight→restart→collect 整链放后台，k6 并行启动 connection refused（http_req_failed 100%），末尾 `echo` 覆盖 k6 退出码 | P2 / Medium | ❌ Non-blocking | 2026-12-02 | 🟡 Fix in review | — | 修复：新增 `scripts/capacity-test.sh`（串行 preflight → restart:clean → 健康检查 → 后台 collector → k6；`trap` 清理 collector；返回 k6 退出码）；新增 `capacity-test.test.js` 覆盖服务器未启动/k6 失败非 0 退出 |

---

## Waiver 登记表

> Waiver 仅用于 **P1（非核心） / P2 / P3**；P0 缺陷不得 waiver。

| Waiver ID | 关联 Defect | 关联 Issue                                                                   | 豁免理由                                                                                            | 风险评估         | 审批人 | 审批日期   | 有效期 | 状态                    |
| --------- | ----------- | ---------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- | ---------------- | ------ | ---------- | ------ | ----------------------- |
| WAV-001   | DEF-002     | [#193](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/193) | `version` 字段为废弃 warning，Docker Compose 已忽略该字段，容器行为不受影响；已随 #193 修复直接删除 | 极低：无功能影响 | QA     | 2026-04-24 | —      | ✅ 已关闭（随修复失效） |

---

## 已关闭缺陷历史（Closed Defects）

> Closed 行永不删除，供审计追溯。`DEF-001` ~ `DEF-004` 为 Stage 4（Phase 7 验收）历史记录，已统一收口至本表。

| Defect ID | GitHub Issue                                                                 | 标题摘要                                                       | 严重度    | 关闭日期   | 关闭方式                                                                                        | 关联 Commit / PR              |
| --------- | ---------------------------------------------------------------------------- | -------------------------------------------------------------- | --------- | ---------- | ----------------------------------------------------------------------------------------------- | ----------------------------- |
| DEF-001   | [#192](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/192) | Grafana readiness 超时                                         | P1 / High | 2026-04-24 | 代码修复（healthcheck + timeout 120s）                                                          | `fix/issue-192-193`           |
| DEF-002   | [#193](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/193) | `docker-compose.yml` `version` 字段过时                        | P3 / Low  | 2026-04-24 | 代码修复（删除 `version` 字段）                                                                 | `fix/issue-192-193`           |
| DEF-003   | [#194](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/194) | JM-GRF-01 k6 阈值与 InfluxDB 断言耦合                          | P1 / High | 2026-04-24 | 修复：`--no-thresholds` + metric count 断言                                                     | `feature/performance-testing` |
| DEF-004   | [#195](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/195) | K6-SOAK-INT-01 named scenario 执行冲突与矛盾输出               | P1 / High | 2026-04-24 | 修复：env vars 替代 CLI 覆盖；条件化第二段 check                                                | `feature/performance-testing` |
| DEF-009   | [#214](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/214) | Grafana sqlite lock 导致 setup 阶段容器退出                    | P1 / High | 2026-04-26 | 修复：Grafana `query_retries` / `transaction_retries` / `max_open_conn` + 统一 readiness helper | `a44aa326`                    |
| DEF-010   | [#215](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/215) | Phase 6 rate limiter pipeline 因 `grep -q` SIGPIPE 误判为 FAIL | P1 / High | 2026-04-26 | 修复：k6 输出先落盘再 grep，避免 `pipefail` 捕获上游 SIGPIPE 141                                | `950ceb00`                    |
| DEF-013   | [#252](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/252) | JMeter 运行时在项目目录创建字面量 `?` 文件夹（user.home 解析异常） | P3 / Low  | 2026-05-24 | 修复：`jmeter-dryrun.sh` JVM_ARGS 默认值追加 `-Duser.home=${HOME}`；删除已生成的 `?` 目录      | `fix/def-013-jmeter-question-mark-dir` |
| DEF-019   | [#259](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/259) | DEF-016+017 修复组合导致 CI 覆盖率回归：analysis 脚本 0-25% 拖低整体至 68% | P1 / High | 2026-05-25 | 修复：`jest.config.js` 回退 `scripts/analysis/**/*.js`（已 merge 至 main，line 5 验证），同步 `tests/unit/utils/coverage.test.js` CI-COV-02 断言；336/336 PASS，整体 95.77%/90.54%/100%/97.09% | [PR #257](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/257) |
| DEF-022   | [#260](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/260) | `Conventional Commits (subject rules)` CI 红：3 个 commit subject 不合规（含逗号 scope / >72 字符） | P1 / High | 2026-05-25 | 通过 PR #257 squash-merge 自然消解违规 subjects；本地 Commit Guard 校验全绿；附 PDEF-003 RCA 固化 Cloud Agent 自查规则 | [PR #257](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/257) |

---

## 历史遗留问题

| Issue | 问题描述                                         | 关闭方式                               | Commit                                         |
| ----- | ------------------------------------------------ | -------------------------------------- | ---------------------------------------------- |
| #105  | Rate limiter env binding：模块加载时读取 env var | 修复：改为 request-time check          | `ce5c094b`                                     |
| #106  | k6 JSONL 格式与 `generate-summary.sh` 不兼容     | 修复：添加格式检测 + graceful fallback | `acf21e92`                                     |
| #107  | 集成测试端口冲突                                 | 修复：显式 stop/start + sleep 延迟     | `698d7082`                                     |
| #114  | Breakpoint validation 缺失                       | 补充：ENT-BREAKPOINT-01/02 验收标准    | `681513bc`                                     |
| #116  | ENT-CONSISTENCY 与 ENT-RESILIENCE-03 验收缺失    | 补充：验收表格与验证报告               | `reports/phase6-stage4-verification-report.md` |

---

## 变更日志

| 日期       | 变更内容                                                                                                                                | 操作人 |
| ---------- | --------------------------------------------------------------------------------------------------------------------------------------- | ------ |
| 2026-12-02 | 登记 `DEF-029`（#977）：`capacity:test` 运算符优先级导致 k6 先于服务器运行、退出码被 `echo` 覆盖（假绿）；仅登记 | QA     |
| 2026-11-23 | 登记 `DEF-028`（CWE-209）：默认错误处理器泄露堆栈；新增 JSON 404 + 错误处理中间件，UT-ERR-01~09 | QA     |
| 2026-11-23 | `DEF-026` 补充 Express 5 迁移审计结论；集成测试纳入 `performance-ci.yml`（`Performance Testing / Integration Tests`，进入 Gate） | QA     |
| 2026-11-22 | 登记 `DEF-026`（Express 5 空请求体，CROSS-INT-03）与 `DEF-027`（TREND-INT-03 硬编码日期 + `appendTrend` 无效日期）；集成测试 69/71 → 71/71 | QA     |
| 2026-11-22 | 登记 `DEF-025`：Weekly Capacity Test 在 5000 VU 下 flaky（近 6 次 4 次失败）；纠正「26.04 镜像导致」的误判（24.04 对照同样失败），revert runner pin；CI 降为 2500 VU 并记录 runner 硬件 | QA     |
| 2026-08-10 | 登记并关闭 `DEF-024`（#586 / PR #585）：`better-sqlite3` v13 在 Ubuntu 24.04 触发 SIGSEGV；降回 v12.11.1（精确锁定），添加 `scripts/test-linux.sh`，补充 CLAUDE.md native 依赖检查规则 | QA     |
| 2026-05-26 | 登记 `DEF-023`（PR #276）：BATS 9.1 分支白名单缺 `docs/` 前缀，导致 CI 红灯；修复 `stage4-selftest-fast.bats` 第 144 行 pattern，加入 `docs/` | QA     |
| 2026-05-25 | 同步 Issue #259 / #260 至 DEF-019 / DEF-022：根因均已在 main 修复（PR #257 已 merge），按生命周期搬迁至 Closed 区并补齐 Issue 反链；活跃数 11 → 9 | QA     |
| 2026-05-24 | 登记 `DEF-019`（PR #255 覆盖率回归，P1）、`DEF-020`（Portfolio 登记表断链，P2）、`DEF-021`（stage4 register 断链，P3）；DEF-019 已修复，DEF-017 回退为 Deferred | QA     |
| 2026-04-26 | 登记并关闭 `DEF-010`（#215）：修正 Stage 4 register 复用 `DEF-005` 的 ID 冲突                                                           | QA     |
| 2026-04-26 | 关闭 `DEF-009`（#214）：full integration 已通过；补充 RCA 并关闭 Issue                                                                  | QA     |
| 2026-04-26 | 登记 `DEF-009`（#214）：Grafana sqlite lock 导致 integration test setup 阻塞                                                            | QA     |
| 2026-04-25 | 新建 `docs/qa/defect-register.md`；迁移 `DEF-001` ~ `DEF-004` 历史记录；登记 `DEF-005` ~ `DEF-008`（#202 ~ #205）                       | QA     |
| 2026-04-27 | 登记 `DEF-011`（#230）：`baseline-export.js` 不兼容当前 k6 summary，阻塞本机 baseline 生成                                              | QA     |
| 2026-04-27 | 登记 `DEF-012`（PR #231）：`baseline-export.test.js` 在 CI 下因 `GITHUB_SHA` 注入导致 `run_id` 断言失败；修复后单测在本地 / CI 表现一致 | QA     |
| 2026-05-24 | 登记并关闭 `DEF-013`（#252）：JMeter 运行时 `user.home` 解析异常，在项目目录创建字面量 `?` 文件夹；修复 `jmeter-dryrun.sh` JVM_ARGS，删除污染目录 | QA     |
| 2026-04-27 | 合并 `stage4-waiver-register.md` 至本表（SSoT 单一事实来源）；迁移 `WAV-001` 至 Waiver 表；删除 Stage 4 单独 register 文件 | QA     |
| 2026-05-24 | 登记 `DEF-016`（branches 阈值不一致）、`DEF-017`（scripts/analysis/ 未纳入覆盖）、`DEF-018`（coverage.test.js mock 自验证） | QA     |
