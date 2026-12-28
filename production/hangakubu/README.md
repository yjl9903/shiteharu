# 圣诞蛋糕半价部

してはる于 2026-12-28 19:00（北京时间）发布[原视频](https://www.youtube.com/watch?v=qAm6RWdI8qo)。[原片与媒体参数](source.info.json) · [本片语境与译法](description.md)

中文版[《圣诞蛋糕半价部，豁出一切在东京转了两天【跑了150多家店】【抠门】》](https://www.bilibili.com/video/BV1FU2wz3ETE)已在 B 站发布，片长 16 分 11 秒。

[Bilipack 投稿清单](bilipack.toml) · [1080p 中文字幕正片](deliverables/zh.performance.1080p.mp4) · [原片封面](deliverables/cover.jpg) · [Loupe 配置](preview.toml)

## 审片入口

在仓库根目录执行以下命令，打开终端显示的本地地址。首次使用请等待对照图生成。新检出需先按下文准备原片、字体并渲染。

```sh
uv run --locked python -X utf8 tools/loupe/loupe.py --config production/hangakubu/preview.toml --serve --port 8977
```

| 左右对照片段 | 原片时间 | 关注点 |
| --- | --- | --- |
| [半价部登场](review/comparisons/opening.mp4) | 00:00–00:43 | 闪字和均价特写 |
| [论坛](review/comparisons/board.mp4) | 00:54–01:00 | 滚动标题和突然改口 |
| [均价与特写](review/comparisons/price.mp4) | 01:07–01:19 | 破损字和图表切近 |
| [原价三连](review/comparisons/shops.mp4) | 01:47–01:58 | 停顿、接话与第三次放大 |
| [晴空塔](review/comparisons/tower.mp4) | 06:10–06:17 | 「灯没亮」随口播揭开 |
| [筷子](review/comparisons/chopsticks.mp4) | 07:14–07:25 | 淡出、揭字和「直接啃吧」 |
| [乌鸦语](review/comparisons/crows.mp4) | 07:44–08:13 | 音量提示、两轮模仿和翻译 |
| [社员报战果](review/comparisons/posts.mp4) | 09:20–09:36 | 帖文、社团名和巡店角标同时切换 |
| [巡店近景](review/comparisons/store-closeups.mp4) | 10:25–10:48 | 大字与嘴部的间距、左上角店名和折扣的对齐 |
| [巡店淡出](review/comparisons/store-fade.mp4) | 10:56–11:03 | 角标和口播随画面变暗、切黑与下一句入点 |
| [回放](review/comparisons/replay.mp4) | 12:17–12:40 | 逐次放大、干扰和截句 |
| [饮料](review/comparisons/brush.mp4) | 13:11–13:23 | 停顿后切手写大字 |
| [盖盒](review/comparisons/lid.mp4) | 14:03–14:15 | 留白和淡出 |

## 编辑入口

- [原始转写](transcript/raw/segments.toml) · [日文校对](transcript/work/segments.toml) · [双语工作稿](translation/work/segments.toml) · [修订补丁](patches/)
- [演出约定](design/SCHEMA.md) · [对照片段](design/clips.toml) · [Forge 配置](forge.toml)
- [标准字幕](output/)由 rajio 0.2.1 导出。转写已保存，无须重新上传音频。修改工作稿后用 `rajio production/hangakubu --reset export --commit --continue=until-manual` 更新。
- [演出交付目录](deliverables/)包含中文演出 ASS、日文审阅 ASS、两份 SRT 和烧录版 MP4。视频及对照媒体保存在本地。

## 获取原片

准备 uv、Node.js 和支持 libass、libx264、AAC 的 FFmpeg 及 ffprobe。以下命令均在仓库根目录执行。

```sh
uv sync --locked
uvx --from 'yt-dlp[default]==2026.12.12' yt-dlp --ignore-config --js-runtimes node --no-playlist --no-overwrites -f '616+251' --merge-output-format mkv --abort-on-unavailable-fragments --write-info-json --write-description --write-thumbnail -o 'downloads/%(title)s [%(id)s].%(ext)s' 'https://www.youtube.com/watch?v=qAm6RWdI8qo'
```

## 构建与渲染

按[本机字体清单](../../fonts/local-fonts.toml)准备 MiSans Regular、MiSans Bold 和霞鹜文楷 Regular。获取方式见[字体来源](../../fonts/SOURCES.md)。下列取帧命令用于恢复审片依据，日常改字无须重复取帧。

```sh
uv run --locked python -X utf8 tools/forge/forge.py --config production/hangakubu/forge.toml check-inputs
uv run --locked python -X utf8 tools/forge/forge.py --config production/hangakubu/forge.toml source-atlas --plan research/dialogue.toml --label dialogue
uv run --locked python -X utf8 tools/forge/forge.py --config production/hangakubu/forge.toml source-atlas --plan research/shops.toml --label shops
uv run --locked python -X utf8 tools/forge/forge.py --config production/hangakubu/forge.toml source-atlas --plan research/inserts.toml --label inserts
uv run --locked python -X utf8 tools/forge/forge.py --config production/hangakubu/forge.toml build
uv run --locked python -X utf8 tools/forge/forge.py --config production/hangakubu/forge.toml fonts-prepare
uv run --locked python -X utf8 tools/forge/forge.py --config production/hangakubu/forge.toml audit
uv run --locked python -X utf8 tools/forge/forge.py --config production/hangakubu/forge.toml audit-layout
uv run --locked python -X utf8 tools/forge/forge.py --config production/hangakubu/forge.toml compare-clips
uv run --locked python -X utf8 tools/forge/forge.py --config production/hangakubu/forge.toml compare-stills
uv run --locked python -X utf8 tools/forge/forge.py --config production/hangakubu/forge.toml render full
```
