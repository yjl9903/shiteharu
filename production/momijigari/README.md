# 紅葉を狩猟して食おう【もみじ狩り】

してはる于 2026-12-14 19:00（北京时间）发布。[YouTube 原视频](https://www.youtube.com/watch?v=Zo09-4Pyahw)

中文版[《去狩猎几只红叶来吃吧【红叶狩】》](https://www.bilibili.com/video/BV1XYUFz8Enu/)已在 B 站发布，采用第二版定稿。已准备[原片](<../../downloads/紅葉を狩猟して食おう【もみじ狩り】 [Zo09-4Pyahw].mkv>)。原始封面、日文简介与下载元数据保存在原片同目录。[来源与媒体参数](source.info.json)

## 获取原片

准备 uv、Node.js 和 FFmpeg，在仓库根目录运行。

```sh
uvx --from 'yt-dlp[default]==2026.12.06' yt-dlp \
  --ignore-config --js-runtimes node --no-playlist --no-overwrites \
  -f '616+251' --merge-output-format mkv --abort-on-unavailable-fragments \
  --write-info-json --write-description --write-thumbnail \
  -o 'downloads/%(title)s [%(id)s].%(ext)s' \
  'https://www.youtube.com/watch?v=Zo09-4Pyahw'
```

## 字幕与交付

- [本片语境与译法](description.md) · [日文校对稿](transcript/work/segments.toml) · [中日对照工作稿](translation/work/segments.toml) · [rajio 标准字幕](output/)
- [演出约定](design/SCHEMA.md) · [画内译字](design/events-notes.toml) · [演出 ASS](deliverables/zh.performance.ass) · [简中 SRT](deliverables/zh.srt)
- [1080p 定稿视频](deliverables/zh.performance.1080p.mp4) · [原片封面](deliverables/cover.jpg) · [Bilipack 投稿清单](bilipack.toml)

在 B 站投稿页选择「上传 Bilipack 目录」，导入本工程目录。正片已烧录中文字幕。

按[字体来源](../../fonts/SOURCES.md#本机准备的字体)准备本机字体。确保 ffprobe 和支持 libass、libx264、AAC 的 FFmpeg 在 PATH 中。使用 Homebrew 的 ffmpeg-full 时可先执行 `export PATH="$(brew --prefix ffmpeg-full)/bin:$PATH"`。

在仓库根目录构建正片并启动 Loupe。已有正片时只需运行最后一行。

```sh
uv sync --locked
uv run --locked python tools/forge/forge.py --config production/momijigari/forge.toml check-inputs
uv run --locked python tools/forge/forge.py --config production/momijigari/forge.toml render full
uv run --locked python tools/loupe/loupe.py --config production/momijigari/preview.toml --serve --port 8976
```
