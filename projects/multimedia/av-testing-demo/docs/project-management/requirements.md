# av-testing-demo 需求

来源：[#887](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/887)、[#889](https://github.com/zhoujuxi2028/michael-zhou-qa-portfolio/issues/889)。

| ID | 需求 | 验证 |
|----|------|------|
| AV-01 | 媒体规格断言（分辨率 / 时长 / fps / 编码 / 采样率 / 声道） | [test-plan](../qa/test-plan.md) |
| AV-02 | 视频画质回归（PSNR / SSIM） | 同上 |
| AV-03 | 音频质量（ASDR） | 同上 |
| AV-04 | 多编码对比（h264 / hevc / vp9 / mpeg4） | 同上 + `scripts/codec_report.py` |
| AV-05 | 帧抽取差异可视化 | 同上 |
| AV-06 | 零系统依赖、确定性素材，CI 可复现 | `av-testing-ci.yml` |
