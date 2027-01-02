# CLAUDE.md - iwsva-cypress-e2e

## 项目定位
- IWSVA Web 管理界面的 Cypress E2E 示例
- 以 kernel version 校验为核心场景

## 常用命令
```bash
npm ci
cp cypress.env.json.example cypress.env.json
npm test
npm run test:all
npm run cypress:open
npm run test:ci
```

## 提交前检查
```bash
npm run test:ci
```

## 注意事项
- `cypress.env.json` 含环境凭据，只保留本地，不提交
- `npm run test:ci` 运行不访问 IWSVA 的 headless Chrome smoke 和配置兼容测试。
- 真实 IWSVA E2E 的执行要求与验证边界见 [README.md](README.md#ci-验证边界)。
- GitHub Actions 的 `IWSVA Cypress E2E CI` 运行离线 smoke 和配置兼容测试，不能作为完整 IWSVA E2E 已通过的证据。
