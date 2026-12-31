# 为了让你在新年的第一个梦里梦见茄子，给你念点茄子知识【助眠】

してはる于 2026-12-30 20:08（北京时间）发布[原片](https://www.youtube.com/watch?v=iviuXYNb-Po)，片长 1 小时 13 分 50 秒。

[中日双语版](https://www.bilibili.com/video/BV1Qs2mzWEU8)于 2026-12-31 03:34（北京时间）在 B 站发布，日文在上，中文在下。

[原片信息](source.info.json) · [语境与译法](description.md) · [日文校对](transcript/work/segments.toml) · [双语工作稿](translation/work/segments.toml) · [校订补丁](patches/) · [演出说明](design/SCHEMA.md)

[1080p 中日双语视频](deliverables/zh.performance.1080p.mp4) · [中日双语演出 ASS](deliverables/zh.performance.ass) · [日文审阅 ASS](deliverables/ja.review.ass) · [中文 SRT](deliverables/zh.srt) · [日文 SRT](deliverables/ja.srt) · [原片封面](deliverables/cover.jpg) · [Bilipack 投稿清单](bilipack.toml)

## 审片入口

在仓库根目录启动 [Loupe](preview.toml)，打开终端显示的本地地址。新检出需先准备原片、字体并渲染。视频和[左右对照片段](review/comparisons/)仅在本地保存。

```sh
uv run --locked python -X utf8 tools/loupe/loupe.py --config production/nasu/preview.toml --serve --port 8979
```

| 对照片段 | 原片时间 | 关注点 |
| --- | --- | --- |
| [开场](review/comparisons/opening.mp4) | 00:00–00:25 | 说明字卡和四拍开场 |
| [营养表](review/comparisons/nutrition.mp4) | 13:12–13:34 | 数值和单位 |
| [各地菜名](review/comparisons/dishes.mp4) | 22:44–23:21 | 连续报菜名时的换字节奏 |
| [传播史](review/comparisons/usage.mp4) | 31:30–31:42 | 「美容文化」与底稿「利用文化」的听辨 |
| [开始计数](review/comparisons/first-count.mp4) | 52:54–53:15 | 从词源讲解转入数茄子 |
| [数到 300](review/comparisons/last-count.mp4) | 1:06:58–1:07:19 | 由计数转为逐词显示 |
| [加速](review/comparisons/faster.mp4) | 1:12:06–1:12:22 | 「ナスビ」改念「ナス」 |
| [晚安](review/comparisons/goodnight.mp4) | 1:13:14–1:13:50 | 口播渐弱与谐音字卡 |

## 准备原片

在仓库根目录执行。需要 uv、Node.js 24 以上、支持 AV1、Opus、libass、libx264 和 AAC 的 FFmpeg 及 ffprobe。

```sh
uv sync --locked
uvx --from 'yt-dlp[default]==2026.12.12' yt-dlp --ignore-config --js-runtimes node --no-playlist --no-overwrites --abort-on-unavailable-fragments -f '399,251' -o 'downloads/media/%(format_id)s.%(ext)s' 'https://www.youtube.com/watch?v=iviuXYNb-Po'
ffmpeg -n -i downloads/media/399.mp4 -i downloads/media/251.webm -map 0:v -map 1:a -c copy -metadata:s:a:0 language=jpn downloads/iviuXYNb-Po.mkv
```

rajio 使用独立的 251 音轨，Forge 与 Loupe 使用合流后的 MKV。原始转写由本机 faster-whisper 1.2.1 的 large-v3-turbo 通过 OpenAI 兼容接口完成，配置中的 whisper-1 是接口模型名。已有[转写](transcript/raw/segments.toml)，重建无须运行识别服务。改字后用 `npx --yes rajio@0.2.1 production/nasu --reset export --commit --continue=until-manual` 更新 [SRT 和双语 ASS](output/)。rajio 在 Windows 下写回会话时需将路径整理为相对工程的正斜杠路径。

## 构建与渲染

[Forge 配置](forge.toml)指定交付文件和字幕来源，对照片段与截图时间见[选段配置](design/clips.toml)。

```sh
uv run --locked python -X utf8 tools/forge/forge.py --config production/nasu/forge.toml check-inputs
uv run --locked python -X utf8 tools/forge/forge.py --config production/nasu/forge.toml source-atlas --plan research/cards.toml --label cards
uv run --locked python -X utf8 tools/forge/forge.py --config production/nasu/forge.toml build
uv run --locked python -X utf8 tools/forge/forge.py --config production/nasu/forge.toml fonts-prepare
uv run --locked python -X utf8 tools/forge/forge.py --config production/nasu/forge.toml audit
uv run --locked python -X utf8 tools/forge/forge.py --config production/nasu/forge.toml audit-layout
uv run --locked python -X utf8 tools/forge/forge.py --config production/nasu/forge.toml compare-clips
uv run --locked python -X utf8 tools/forge/forge.py --config production/nasu/forge.toml compare-stills
uv run --locked python -X utf8 tools/forge/forge.py --config production/nasu/forge.toml render full
```
