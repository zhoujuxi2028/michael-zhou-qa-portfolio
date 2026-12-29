# API Testing Demo

Postman + Newman API 自动化示例，配套 `json-server` 模拟服务与环境校验脚本。

## 快速开始

```bash
cd api-testing-demo
npm install
npm run validate
npm run server
```

新开一个终端执行：

```bash
cd api-testing-demo
npm test
```

## 常用命令

```bash
npm run validate          # 校验 collection / environment 文件
npm run server            # 启动本地 json-server（3001）
npm run server:staging    # 启动 staging mock 服务（3002）
npm test                  # dev 环境完整回归
npm run test:smoke        # 冒烟测试
npm run test:staging      # staging 环境测试
npm run test:prod         # prod 环境只读验证
npm run test:data-driven  # CSV 数据驱动测试
npm run clean:all         # 清理报告与日志
```

## 目录结构

```text
api-testing-demo/
├── collections/     # Postman collections
├── environments/    # Postman environments
├── data/            # 数据驱动测试数据
├── scripts/         # 校验脚本
├── reports/         # Newman 报告输出
├── logs/            # 运行日志
├── db.json          # json-server 数据源
└── package.json
```

## 说明
- 默认 mock 服务端口：`3001`
- staging mock 服务端口：`3002`
- 根目录 Husky 会调用 `npm --prefix api-testing-demo run validate`


## Newman 安装兼容性

运行 `npm ci` 时保留安装脚本。Newman 6.2.3 直接调用旧版 CSV 导出，postman-collection 4.4.0 使用 Faker 5 的接口。[安装脚本](scripts/newman-compat.cjs) 在本项目 node_modules 中调整这两个导入，使用 [Faker 适配器](scripts/faker-compat.cjs) 与 csv-parse 的命名导出。重复运行不会重复修改。上游版本或导入方式变化时需复核。禁用安装脚本会导致 Newman 无法启动。

Faker 10.6.0 要求 Node 20.19+（20 系列）、22.13+（22 系列）或更高的受支持版本。生成数据的格式与旧版本可能不同。后续移除适配器由 [#1172](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/1172) 跟踪。
