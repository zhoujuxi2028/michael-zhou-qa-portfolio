# Bug 修复总结

## 📝 修复的问题

### Bug #1: Newman HTMLExtra 报告缺失 ⚠️
- **问题**: 官方镜像没有 htmlextra reporter
- **修复**: 创建自定义 `Dockerfile.newman`
- **文件**: `Dockerfile.newman`, `docker-compose.yml` (line 66-68)

### Bug #2: Cypress 测试被中断 🔴
- **问题**: 任何容器退出都会中断其他容器
- **修复**: 使用后台运行 + 等待完成 (`up -d` + `wait`)
- **文件**: `docker-compose.yml`, `package.json`, `QUICK-START.md`, `BUG-LIST.md`

### Bug #3: 回归测试脚本日志解析错误 🟡
- **问题**: 日志解析逻辑错误导致显示错误的测试统计（Cypress: 39/16, Newman: "assertions"）
- **修复**: 使用 awk 和 Perl regex 精确提取数字，添加整数验证
- **文件**: `run-regression-test-with-logs.sh` (line 172-189)

---

## 🚀 快速验证

### 方法1: 带日志的完整测试（推荐）
```bash
cd test-project

# 运行回归测试并生成详细日志
./run-regression-test-with-logs.sh

# 查看测试总结
cat test-logs/test-summary-*.txt
```

### 方法2: 快速手动测试（30秒）
```bash
cd test-project

# 运行测试
docker compose up -d
docker compose wait cypress newman

# 验证结果
ls -lh newman/api-report.html
ls cypress/videos/*.mp4 | wc -l  # 应该是 2

# 清理
docker compose down
```

---

## 📖 手动验证步骤

### 验证 Bug #1
```bash
docker compose build newman
docker compose up newman
ls -lh newman/api-report.html  # ✅ 应该存在
```

### 验证 Bug #2
```bash
rm -rf cypress/videos/*
docker compose up --exit-code-from cypress
ls cypress/videos/*.mp4 | wc -l  # ✅ 应该是 2
```

---

## ✅ 预期结果

运行 `./run-regression-test.sh` 后应该看到：

```
✅ 所有 Bug 已修复！

生成的文件：
  - newman/api-report.html
  - cypress/videos/01-api-tests.cy.js.mp4
  - cypress/videos/02-api-tests.cy.js.mp4
```

---

## 📂 修改的文件

1. ✅ **新建**: `Dockerfile.newman`
2. ✅ **修改**: `docker-compose.yml`
3. ✅ **修改**: `package.json`
4. ✅ **修改**: `QUICK-START.md`
5. ✅ **更新**: `CICD-COMPLETE-ANALYSIS.md`
6. ✅ **新建**: `BUG-LIST.md`（详细的Bug文档）
7. ✅ **新建**: `run-regression-test.sh`（自动化测试脚本）

---

## 🎯 面试要点

**问题**: "你遇到过什么 Docker 相关的问题？"

**回答**:
"我配置 Docker Compose 测试时遇到两个问题：

1. **Newman HTMLExtra 缺失**: 官方镜像没包含这个 reporter，我创建了自定义 Dockerfile 扩展它
2. **Cypress 被提前终止**: `--abort-on-container-exit` 在 Newman 完成时杀掉了 Cypress，改用 `--exit-code-from cypress` 解决

结果是 16/16 测试全部通过，所有报告都正常生成。"

---

**详细文档**: 查看 `BUG-LIST.md`

## PDEF-039 / DEF-027 · Newman 执行入口分离

2026-12-29 已关闭。[PR #1164](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/pull/1164) 合并后 staging 外部冒烟 18/18，详见[关闭记录](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1165#issuecomment-8177026468)。关联[缺陷记录](BUG-LIST.md)和[验收标准](../requirements/REQUIREMENTS.md)。

### 根因与漏出阶段

原 package.json 的 test:newman 直接加载 postman/environment.json，功能回归和部署冒烟共用公网目标。postman/api-collection.json 第 41–42 行要求首请求严格低于 2000 ms。三轮中 HTTP 200 的 3664 ms 响应正确触发了性能失败，造成误判的是功能回归依赖公网的设计。没有分段耗时证据可归因到 DNS、TLS 或服务端。

设计阶段未区分功能回归与可用性检查。原 PR 检查集合结构和断言数量，未执行断网回归。原命令在 HTTPS 代理指向不可用的回环端口时访问公网并返回 1。新增 scripts/run-newman.js 和 scripts/newman-mock.js，将本地入口绑定临时回环端口，显式外部入口校验目标。两者共用原集合，并分别输出 HTML 和 JUnit。统计脚本在运行后立即保留 Newman 失败状态。

### 自测证据

Node 20.20.0，Newman 6.2.3。未改断言和环境文件，未自动重试。

| 检查 | 结果 |
|---|---|
| npm run test:newman:contracts | 7/7，覆盖目标校验、并发、错误状态、字段缺失、慢响应、断连和监听失败恢复 |
| HTTPS_PROXY=http://127.0.0.1:1，NO_PROXY=127.0.0.1，连续执行 npm run test:newman | 10 轮均为 7 个回环请求、18 条断言，首请求 26–40 ms，逐轮核对 HTML 与 JUnit |
| 隔离副本去掉用户 email | npm 返回 1，JUnit 记录 First user has required properties 失败 |
| npm run test:newman:external | 单轮 18/18，GET /users 为 1967 ms，仅代表当次结果 |

预防措施为将本地入口与负向验证接入 PR，部署仍执行真实冒烟。PR 工作流执行本地集合与异常用例，部署使用外部入口。远程验证与关闭状态见[缺陷主表](../../../../../docs/project-management/defect-tracking/defect-register.md)。项目问题无需调整仓库通用流程。
