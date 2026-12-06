# 盗まれた自転車で走り出したかった工場夜景【自転車返せ】

してはる于 2026-12-06 19:00（北京时间）发布。[YouTube 原视频](https://www.youtube.com/watch?v=8K9TGb4DhEo)

第四版已定稿，已[投稿至 B 站](https://www.bilibili.com/video/BV1xyCgzNERP)。已准备[原片](<../../downloads/盗まれた自転車で走り出したかった工場夜景【自転車返せ】 [8K9TGb4DhEo].mkv>)。封面、日文简介与下载元数据保存在原片同目录。[来源与媒体参数](source.info.json)

## 获取原片

准备 uv、Node.js 和 FFmpeg，在仓库根目录运行。YouTube 要求登录验证时，在本机使用已登录的浏览器，例如添加 `--cookies-from-browser edge`。

```sh
uvx --from 'yt-dlp[default]==2026.12.06' yt-dlp \
  --ignore-config --js-runtimes node --no-playlist --no-overwrites \
  -f '399+251' --merge-output-format mkv --abort-on-unavailable-fragments \
  --write-info-json --write-description --write-thumbnail \
  -o 'downloads/%(title)s [%(id)s].%(ext)s' \
  'https://www.youtube.com/watch?v=8K9TGb4DhEo'
```

## 字幕与审片

- [本片语境与译名](description.md) · [日文校对稿](transcript/work/segments.toml) · [简中工作稿](translation/work/segments.toml)
- [演出约定](design/SCHEMA.md) · [口播样式](design/events-speech.toml) · [画内译字](design/events-notes.toml)
- [1080p 定稿视频](deliverables/zh.performance.1080p.mp4) · [演出 ASS](deliverables/zh.performance.ass) · [简中 SRT](deliverables/zh.srt)
- [Bilipack 投稿清单](bilipack.toml) · [原片封面](deliverables/cover.jpg)。在 B 站投稿页选择本工程目录即可导入。

准备支持 libass 的 FFmpeg，在仓库根目录准备[本机字体](../../fonts/SOURCES.md#本机准备的字体)，然后构建并启动 Loupe。

```sh
uv sync --locked
uv run --locked python tools/forge/forge.py --config production/koujouyakei/forge.toml fonts-prepare
uv run --locked python tools/forge/forge.py --config production/koujouyakei/forge.toml render full
uv run --locked python tools/loupe/loupe.py --config production/koujouyakei/preview.toml --serve --port 8981
```

需要查看原画切换帧时，用 Forge 的 `source-atlas --plan research/evidence/cuts.toml --label cuts` 生成取帧对照表。
