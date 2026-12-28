# CLAUDE.md - selenium-demo

## 项目定位
- Selenium + Pytest UI 自动化示例
- 面向 IWSVA 场景，包含页面校验、日志与失败产物采集

## 常用命令
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
HEADLESS=true pytest tests/smoke/test_webdriver_smoke.py -m smoke -v
```

## 提交前检查
```bash
black --check src tests
flake8 src tests --max-line-length=120
HEADLESS=true pytest tests/smoke/test_webdriver_smoke.py -m smoke -v
```

## 注意事项
- 项目要求 Python 3.11+；离线 smoke test 使用 headless Chrome 和 data URI，不依赖 IWSVA。
- 完整 UI/SSH 测试需要本地浏览器、真实 IWSVA、有效凭据及网络；不要将其作为无环境 CI 的唯一检查。
- GitHub Actions 的 `Selenium Demo CI` 运行 lint 与离线 WebDriver smoke test；完整测试仍需具备上述外部环境。
