# 首次直播幕后

原题：同接1万を置き去りにした初配信、その裏側とは…。原作者：してはる。

原片：[YouTube](https://www.youtube.com/watch?v=-JWRBhLtfaA)；发布日期：2026-06-30。素材整理日期：2026-10-18。

当前为审阅版，尚未发布。主轨与补充字幕的可编辑源见下方制作入口，原音疑点及内容取舍见 [description.md](description.md)。

## 当前交付

| 文件 | 用途 |
| --- | --- |
| [1080p中文演出视频](deliverables/zh.performance.1080p.mp4) | 1920×1080、30fps，中文已烧录，原日文保留。 |
| [720p预览](deliverables/zh.preview.720p.mp4) | 较小的观看副本。 |
| [中文ASS](deliverables/zh.performance.ass) | 364事件的字体、排版及动画；改动应回到工作稿与设计源。 |
| [日文审阅ASS](deliverables/ja.review.ass)、[日文SRT](deliverables/ja.srt)、[中文SRT](deliverables/zh.srt) | SRT不包含演出，补充项可以并发。 |
| [软字幕MKV](deliverables/editable-tracks.mkv) | 原视频/音频流复制，附中日ASS轨；未嵌入字体，需按下文准备字体才能正确显示。 |
| 仓库内可编辑工程 | 本目录的工作稿、设计、补丁、证据和研究配方，连同仓库共享工具及字体；按用户决定不生成ZIP。 |
| [对照目录](review/comparisons/) | 20个原片／中文并排视频及中点图片，范围见`design/clips.toml`。 |

不明语音直接保留「听不清」或暂定解释；图表脚注仅短暂无遮挡、Grok未朗读长文等未挤入画面的译文保存在研究清单，取舍见[设计说明](design/SCHEMA.md#补充文字的呈现取舍)。字体与部分动画是同类近似，非源字体鉴定或逐帧运动拟合。

## 素材

- 原片：[`同接1万を置き去りにした初配信、その裏側とは… [-JWRBhLtfaA].mkv`](<../../downloads/同接1万を置き去りにした初配信、その裏側とは… [-JWRBhLtfaA].mkv>)。
- 1920×1080，平均 30.000 fps，796.808 秒，63.88 MiB。
- yt-dlp 按 `bestvideo+bestaudio` 选择 `399+251`：AV1 视频、Opus 音频；所选视频流标记为 `1080p`。恢复时以流复制合并为 MKV。
- `downloads/` 同名 `.webp` 为封面，`.description` 为原文简介，`.info.json` 为 yt-dlp 下载元数据。这些下载文件不入库。
- [source.info.json](source.info.json) 保存标题、作者、原简介、来源和媒体参数。

## 重新下载

准备 uv、Node.js 和 FFmpeg（含 ffprobe），安装方式参考 [uv](https://docs.astral.sh/uv/getting-started/installation/)、[Node.js](https://nodejs.org/en/download)、[FFmpeg](https://ffmpeg.org/download.html)。uv 会获取命令中指定的 yt-dlp。

从仓库根目录执行：

```sh
UV_CACHE_DIR=.cache/uv UV_TOOL_DIR=.cache/uv-tools \
  uv tool run --from 'yt-dlp[default]==2026.8.19' yt-dlp \
  --ignore-config --js-runtimes node --no-playlist \
  -f '399+251' --merge-output-format mkv --concurrent-fragments 8 --abort-on-unavailable-fragments \
  --write-info-json --write-description --write-thumbnail \
  -o 'downloads/%(title)s [%(id)s].%(ext)s' \
  'https://www.youtube.com/watch?v=-JWRBhLtfaA'
```

固定格式 ID 用于重新获取本次所选的视频、音频流；平台不再提供时命令会失败。若需重新评估平台当时的最高质量，可将 `-f '399+251'` 改为 `-f 'bestvideo+bestaudio'`，并检查视频参数和字幕时序。

## 制作入口

- [description.md](description.md)：语境、术语、翻译要求及疑点。
- `transcript/raw/`：不可改写的原始 ASR；`transcript/work/`：日文工作稿。
- `translation/work/`：已润色的中日工作稿；`patches/`：逐项修订与依据。
- [forge.toml](forge.toml)、[设计说明](design/SCHEMA.md)：共用 Forge 构建入口和本片设计数据。
- [preview.toml](preview.toml)：共用 Loupe 审阅入口，成片生成后可启动。
- `review/`：对照媒体与工具生成的结构化检查数据。
- `review/comparisons/`：局部原片／中文字幕对照视频及截图，选段范围由 `design/clips.toml` 指定。
- `deliverables/`：当前字幕、成片和预览；制作状态见本页开头。

## 运行环境与重建

沿用仓库根目录 `pyproject.toml`、`uv.lock`、`.python-version`，先执行 `UV_CACHE_DIR=.cache/uv uv sync --locked`。转写使用 rajio 0.2.1、ElevenLabs scribe_v2、FFmpeg 7.1.1。原始转写保存后，字幕重建不再调用外部转写服务。

字体复用共享 `fonts/`；本机字体文件按 [来源](../../fonts/SOURCES.md) 和 [本机字体清单](../../fonts/local-fonts.toml) 准备到 `fonts/local/`，不随仓库分发。实际引用见 `design/fonts.toml`，缺少输入时不回退到系统字体。

本片有限字集碎裂衬线字体从共享轮廓重建，配方、逐字来源与近似限制见 [字体说明](research/fonts/README.md)。首次构建前执行下列 `research-fracture` 命令；其余可分发字体已在共享目录中。

从仓库根目录运行以下命令可重建当前审阅版；重建成功不代表听审或连续观看验收：

```sh
UV_CACHE_DIR=.cache/uv uv run --locked python tools/forge/forge.py --config production/hatsuhaishin/forge.toml research-fracture
UV_CACHE_DIR=.cache/uv uv run --locked python tools/forge/forge.py --config production/hatsuhaishin/forge.toml check-inputs
UV_CACHE_DIR=.cache/uv uv run --locked python tools/forge/forge.py --config production/hatsuhaishin/forge.toml build
UV_CACHE_DIR=.cache/uv uv run --locked python tools/forge/forge.py --config production/hatsuhaishin/forge.toml render preview
UV_CACHE_DIR=.cache/uv uv run --locked python tools/forge/forge.py --config production/hatsuhaishin/forge.toml render full
UV_CACHE_DIR=.cache/uv uv run --locked python tools/forge/forge.py --config production/hatsuhaishin/forge.toml render soft
UV_CACHE_DIR=.cache/uv uv run --locked python tools/forge/forge.py --config production/hatsuhaishin/forge.toml compare-clips
UV_CACHE_DIR=.cache/uv uv run --locked python tools/forge/forge.py --config production/hatsuhaishin/forge.toml compare-stills
UV_CACHE_DIR=.cache/uv uv run --locked python tools/loupe/loupe.py --config production/hatsuhaishin/preview.toml --serve --port 8974
```

`compare-clips` 读取已构建的 ASS 和字体缓存生成局部对照视频，`compare-stills` 再提取中点图。只重做局部对照时，先执行 `build` 和 `fonts-prepare`；工作稿不会自动同步到已有样片，重跑会覆盖同名文件。

原片、音频、截图与渲染视频只保留本地；取证配方、源文与制作决策随工程保存。需要保留的历史审阅媒体另行备份，当前工作稿重新渲染不能还原旧设计。
