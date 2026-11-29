# av-testing-demo — CLAUDE.md

## 项目概述

ffmpeg + pytest 多媒体测试 demo：媒体规格断言、音频 ASDR、PSNR/SSIM 画质回归、多编码对比、帧 diff 可视化。需求 [#887](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/887)、[#889](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/889)。

## 命令

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest -v                        # 19 tests
python scripts/codec_report.py   # → artifacts/codec-comparison.md（不入库）
```

## 约定

- ffmpeg 来自 `imageio-ffmpeg`（pip 静态二进制），不依赖系统 ffmpeg / ffprobe
- 测试素材由 ffmpeg `testsrc` + `sine` 合成，不入库任何外部媒体
- `src` 通过 `pytest.ini` 的 `pythonpath = .` 导入
- 产物写 `artifacts/`（已 gitignore）

## 文档

| 文档 | 内容 |
|------|------|
| [architecture](docs/architecture/architecture.md) | 模块与数据流 |
| [test-plan](docs/qa/test-plan.md) | 19 个用例与覆盖能力 |
| [requirements](docs/project-management/requirements.md) | 需求编号与追溯 |
