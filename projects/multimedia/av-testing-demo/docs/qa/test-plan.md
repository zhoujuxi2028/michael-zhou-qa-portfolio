# av-testing-demo 测试计划

运行：`pytest -v`（19 tests，CI：`av-testing-ci.yml`）。素材确定性合成，无外部依赖。

| 需求 | 用例 | 数量 | 断言 |
|------|------|------|------|
| AV-01 | `test_probe_duration` / `_video_resolution` / `_video_codec_and_fps` / `_audio_layout` | 4 | 时长、分辨率、编码、fps、采样率、声道符合合成参数 |
| AV-01 | `test_spec_conformance_catches_resolution[320x240, 640x360]` | 2 | 规格检查反映实际编码分辨率 |
| AV-02 | `test_psnr_identical_is_infinite` / `test_ssim_identical_is_one` | 2 | 相同片 PSNR = ∞、SSIM = 1.0 |
| AV-02 | `test_lowbitrate_degrades_psnr` / `_ssim` | 2 | 低码率客观劣化 |
| AV-03 | `test_audio_asdr_identical_is_infinite` / `_detects_degradation` | 2 | 相同音频 ASDR = ∞；8 kHz / 16k 明显失真 |
| AV-04 | `test_multi_codec_encodes_and_matches_tag[h264, hevc, vp9, mpeg4]` | 4 | 各编码可编出且 codec tag 正确 |
| AV-05 | `test_extract_frame_creates_png` / `test_frame_diff_identical_is_black` / `_detects_change` | 3 | 抽帧成功；相同帧差 ≈ 0；劣化帧差 > 0 |
