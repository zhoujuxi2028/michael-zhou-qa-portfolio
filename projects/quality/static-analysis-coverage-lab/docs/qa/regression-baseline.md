# 版本化回归基线

> 回答"这一版和上一个发布版相比，有没有退步"：按配置项保存版本快照，新版本逐项比对，退步即失败。
> 脚本：`scripts/regress.py`；配置项清单：`config-items.json`；快照：`releases/<配置项>/<版本>.json`。

## 一、快照内容

| 字段 | 来源 | 用途 |
|------|------|------|
| `tests` | 运行 `build/gw_test`，按 `tests/driver.c` 的 TC 注释映射 | 逐条用例 PASS / FAIL / NOT RUN |
| `coverage` | `build/coverage-full-report.json` | 行 / 分支 / MC-DC |
| `findings` | `build/findings.txt` | 静态问题标识 |
| `analyzers` | 快照时可用的分析器（clang，是否有 cppcheck） | 跨环境只比对共同分析器 |
| `defects` | 缺陷台账首张表 | 缺陷状态，判定复发 |
| `sourceDigest` | 配置项源码 + 用例驱动的 SHA-256 | 确认快照对应的代码版本 |
| `sourceCommit` | 最后一次改动配置项源码 / 用例驱动的提交 | 在 main 上追溯；不受分支、rebase、squash 影响 |
| `toolchain`、`date` | `clang --version` / 快照日期 | 追溯 |

## 二、回归判定

| # | 规则 | 判定 |
|---|------|------|
| 1 | 基线 PASS 的用例在当前版本 FAIL、缺失或未执行 | 回归 |
| 2 | 行 / 分支 / MC-DC 任一低于基线 | 回归 |
| 3 | 相对基线新增静态问题（只比对双方都启用的分析器） | 回归 |
| 4 | 基线 Fixed 的缺陷状态回退，或台账行被删除 | 回归（缺陷复发） |
| — | 新增用例通过、覆盖率提高、问题消除、缺陷修复 | 记为改进 |
| — | 分析器不一致、缺陷状态其他变化、新登记缺陷 | 记为说明，不判定 |

## 三、已发布基线（CI-01 网关日志模块）

| 版本 | 构建来源 / 源码提交 | 用例 | 覆盖率（行 / 分支 / MC-DC） | DEF-005 | 说明 |
|------|----------|:----:|:---------------------------:|:-------:|------|
| v0.9 | `9639d4a1^` 检出构建 / `6ce892e5` | 18 | 100 / 100 / 100 | Open | DEF-005 修复前；用 `git worktree` 检出该提交实际构建后快照 |
| v1.0 | 当前版本 / `d7f84f12` | 21 | 100 / 100 / 100 | Fixed | 新增 TC-019~021 |

> v0.9 的覆盖率同样是 100%，DEF-005 却仍是 Open——这正是"覆盖率衡量不了缺失的代码"的版本级证据。

## 四、实测结果（2026-12-05）

| 场景 | 命令 | 结果 |
|------|------|------|
| 正向升级 | `python3 scripts/regress.py compare --base v0.9 --current v1.0` | PASS：改进 4（TC-019~021 新增通过；DEF-005 Open → Fixed） |
| 当前构建 | `python3 scripts/regress.py compare` | PASS：与 v1.0 无差异 |
| 版本回退 | `python3 scripts/regress.py compare --base v1.0 --current v0.9` | FAIL：回归 4（TC-019~021 缺失；DEF-005 Fixed → Open） |
| 改坏源码 | `CRI` 返回值 5 → 4 后 `cover.sh full` + `compare` | FAIL：`TC-001（severity CRI）PASS → FAIL`，恢复后 PASS |
| 跨环境 | Linux（clang + cppcheck）对比 macOS 快照（仅 clang） | PASS，并说明"只比对共同分析器 clang 的规则" |

## 五、操作

```bash
# 发布新版本：先生成产物，再保存快照
bash scripts/analyze.sh && bash scripts/cover.sh full
python3 scripts/regress.py snapshot --version v1.1

# 从历史提交补建基线（示例：v0.9）
git worktree add --detach /tmp/v09 9639d4a1^
(cd /tmp/v09/projects/quality/static-analysis-coverage-lab && bash scripts/analyze.sh && bash scripts/cover.sh full)
python3 scripts/regress.py snapshot --version v0.9 --root /tmp/v09/projects/quality/static-analysis-coverage-lab
git worktree remove --force /tmp/v09
```

## 六、边界

| 项 | 说明 |
|----|------|
| 配置项数量 | 目前只有 CI-01；`config-items.json` 与 `releases/<配置项>/` 的结构支持多个配置项，未实际演练多配置项并行 |
| 基线环境 | v0.9 / v1.0 均在 macOS（仅 clang）生成，cppcheck 结果不在基线内；如需纳入，在 Linux 镜像内重新生成快照 |
| 消息文本 | 静态问题标识含编译器消息，升级 clang 主版本后需重新评审并发布新基线 |
| 与门禁的关系 | 门禁（`gate.sh`）判定"本版是否达标"；版本回归判定"相对上一发布版是否退步"，两者独立 |
