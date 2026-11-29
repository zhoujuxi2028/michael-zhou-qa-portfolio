# av-testing-demo 架构

## 数据流

```
media.synthesize (testsrc + sine)
        │ original.mp4
        ├── reencode / reencode_audio / encode_video  → 劣化或多编码样本
        ├── probe            → MediaInfo（解析 ffmpeg -i stderr）
        ├── psnr / ssim      → 视频客观画质
        ├── audio_asdr       → 音频信号失真比
        └── extract_frame → difference_image → mean_gray → 帧差可视化
```

## 模块

| 模块 | 职责 |
|------|------|
| `src/media.py` | ffmpeg 封装（合成、重编码、探测、质量指标、帧抽取与差异图） |
| `tests/conftest.py` | 会话级 fixture：原片 / 相同副本 / 低码率 / 降质音频 |
| `tests/test_media.py` | 19 个用例，见 [test-plan](../qa/test-plan.md) |
| `scripts/codec_report.py` | h264 / hevc / vp9 / mpeg4 对比报告 |

设计取舍与局限见 [README](../../README.md#关键设计取舍)。
