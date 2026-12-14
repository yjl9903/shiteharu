# 『幸せになれる薬』があるらしい

原作者：してはる。原片：[YouTube](https://www.youtube.com/watch?v=Mz2iziPWG1U)；2026-11-10 20:00（北京时间）发布。

用户已确认当前成片，并于 2026-11-11 [投稿至 B 站](https://www.bilibili.com/video/BV1VzW162EJN/)。中日文工作稿、演出设计与对应交付文件保留；原音及内嵌日文保留，不使用平台自动字幕。源资料仍有遮挡与未独立听审的限制，见 `description.md`。

## 素材与编辑入口

| 文件 | 用途 |
| --- | --- |
| [原片](<../../downloads/『幸せになれる薬』があるらしい [Mz2iziPWG1U].mkv>) | 最高可用分辨率 1920×1080，实际帧率 30000/1001（约 29.97 fps），时长 274.761 秒；按 `bestvideo+bestaudio` 选择 `399+251`，AV1 视频与 Opus 音频以流复制合并为 MKV，不重编码。 |
| [封面](cover.webp) | 平台提供的 1280×720 原始封面。 |
| [来源与媒体信息](source.info.json) | 标题、作者、完整原简介、来源、下载格式和媒体参数。 |
| [语境与制作要求](description.md) | 后续转写、翻译与画面字幕设计的内容入口。 |
| [日文工作稿](transcript/work/segments.toml)／[中文工作稿](translation/work/segments.toml) | rajio 可编辑内容与时间轴；原始 ASR 单独保存在 `transcript/raw/`，人工修订在 `patches/`。 |
| [逐条设计](design/SCHEMA.md)／[字体角色](design/fonts.toml) | `design/events-*.toml` 为正式演出，独立画面文字、源字证据及呈现取舍在 `research/evidence/`。 |
| [中文演出 ASS](deliverables/zh.performance.ass)／[日文审阅 ASS](deliverables/ja.review.ass) | 与已确认成片对应的字幕，ASS 包含排版与动态；同目录附中日 SRT，rajio 标准导出在 `output/`。 |
| [1080p 投稿视频](deliverables/zh.performance.1080p.mp4)／[可切换字幕 MKV](deliverables/editable-tracks.mkv) | 当前已确认交付；MKV 复制原始 AV1／Opus 并附中日字幕轨，播放 ASS 须有对应字体。 |
| [投稿清单](bilipack.toml)／[投稿封面](deliverables/cover.jpg) | Bilipack 引用当前投稿视频与封面；封面由原始 WebP 转为 1280×720 JPG，原图保留。 |
| [历史局部对照](review/comparisons/)／[Loupe 配置](preview.toml) | 对照片段保留制作期间的效果，不保证与最终稿一致；Loupe 读取当前交付视频与工作数据。 |

`downloads/` 下与原片同名的 `.webp`、`.description` 和 `.info.json` 分别保存下载封面、原文简介和 yt-dlp 原始元数据。原片及这些下载文件不入库；精简来源信息和工程封面随工程保存。

## 制作资料

当前字幕以工作稿和 `design/` 为准；历史试排及补丁用于查阅依据，不作为新的制作入口。

| 目录 | 内容 |
| --- | --- |
| `patches/transcript/`、`patches/translation/` | 已应用过的人工修订与逐项理由；当前内容以相应工作稿为准。 |
| `research/evidence/`、`research/evidence/plans/` | 源字与设计判断，以及独立归档的取帧配方。 |
| `frames/source/` | 原画取证，按转写段落、概览和补充文字归类。 |
| `frames/design/` | 按 a、b、c 三段保存演出研究的原画、合成图和动态取证。 |
| `frames/review/` | 修订试排、局部比较与选定参数，保留历史效果。 |
| `frames/export/` | 已投稿成片的抽帧核验图。 |
| `review/comparisons/`、`review/history/` | 历史局部对照，以及旧完整审阅版、被取证引用的字幕构建。 |

## 恢复原片

准备 uv、Node.js 和 FFmpeg（含 ffprobe），参考仓库[运行环境](../../docs/migration.md#python-运行环境)；另行安装 [aria2](https://aria2.github.io/)（需提供 `aria2c` 命令）。本次使用 yt-dlp 2026.10.26、Node.js 24.22.2、FFmpeg 9.0.2、aria2 1.37.0。

从仓库根目录执行以下命令；首次运行会获取 yt-dlp 及其官方 EJS 挑战解析组件，现有文件不会覆盖：

```sh
UV_CACHE_DIR=.cache/uv UV_TOOL_DIR=.cache/uv-tools \
  uv tool run --from 'yt-dlp[default]==2026.10.26' yt-dlp \
  --ignore-config --cache-dir .cache/yt-dlp \
  --js-runtimes node --remote-components ejs:github --no-playlist \
  -f '399+251' --merge-output-format mkv \
  --downloader aria2c --downloader-args 'aria2c:-x 8 -s 8 -k 1M --file-allocation=none' \
  --abort-on-unavailable-fragments \
  --no-write-subs --no-write-auto-subs \
  --write-info-json --write-description --write-thumbnail --no-overwrites \
  -o 'downloads/%(title)s [%(id)s].%(ext)s' \
  'https://www.youtube.com/watch?v=Mz2iziPWG1U'
```

固定格式 ID 用于恢复本次所选的视频、音频流；平台不再提供时命令会失败。若要重新评估平台当时的最高质量，将 `-f '399+251'` 改为 `-f 'bestvideo+bestaudio'`，下载到独立目录并核对画质和时间基准后再用于制作。

## 构建与审阅

先准备仓库锁定的 Python 环境及共享[本机字体](../../fonts/local-fonts.toml)：本片使用 MiSans Bold／Regular／Light、LXGW WenKai、Songti SC Regular 和日文 W6 TTC；可分发字体直接使用仓库 `fonts/` 中资源。FFmpeg 必须包含 `ass`、`libx264` 与 AAC。macOS 的 Homebrew 普通 `ffmpeg` 若缺少 `ass`，安装 `ffmpeg-full` 并在当前终端执行 `export PATH="$(brew --prefix ffmpeg-full)/bin:$PATH"`。

以下从仓库根目录执行；已有工作稿的重建不需要重新转写或云服务凭据：

```sh
uv sync --locked
uv run --locked python tools/forge/forge.py --config production/shiawase/forge.toml check-inputs
uv run --locked python tools/forge/forge.py --config production/shiawase/forge.toml build
uv run --locked python tools/forge/forge.py --config production/shiawase/forge.toml fonts-prepare
uv run --locked python tools/forge/forge.py --config production/shiawase/forge.toml render full
uv run --locked python tools/forge/forge.py --config production/shiawase/forge.toml render soft
uv run --locked python tools/forge/forge.py --config production/shiawase/forge.toml compare-clips
uv run --locked python tools/forge/forge.py --config production/shiawase/forge.toml compare-stills
uv run --locked python tools/loupe/loupe.py --config production/shiawase/preview.toml --serve --port 8975
```

`design/clips.toml` 控制局部对照。`frames/`、`review/` 中的证据媒体及交付视频虽被 Git 忽略，仍须按需备份；取帧配方在 `research/evidence/plans/`，索引随对应画面保存。缓存可重建，不能替代人工工作稿或历史证据。

`deliverables/` 只保留当前已确认交付。历史试排不另存字体副本，所用字库来自仓库共享 `fonts/`；正式派生字体见[ShiawaseFractureSC](../../fonts/derived/fracture/ShiawaseFractureSC.ttf)，研究配方为 `research/fonts/recipe.toml`。

修订期间只修改工作稿与设计，Loupe 根据 `[stills].forge` 自动更新下方逐条画面对照，不运行 `render full`。顶部完整视频读取 `deliverables/zh.performance.1080p.mp4`，有未导出修改时保持 dirty。用户确认并要求导出后，再运行 Forge 渲染，直接覆盖 `deliverables/` 中的现有视频和字幕，不另建版本目录；成功渲染生成对应 `.render.json` 记录，供 Loupe 核对并清除 dirty。
