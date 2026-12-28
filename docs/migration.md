# 迁移与恢复指南

用于换机器、恢复本地资源或从仓库重建结果。单片具体构建与审阅命令仍以对应工程 README 为准。

下文以信号灯、银泽工程为例；各工程的实际输入以其 README 和配置为准。未跟踪文件、未提交修改和 Git 忽略的媒体不会自动随克隆迁移。

## 目标机器操作顺序

1. 复制当前仓库（包括尚未提交的必要修改），或检出包含这些修改的提交。被 Git 忽略的必要资源按下文清单另行备份。
2. 按下文清单恢复原片、本机字体，以及需要保留的历史证据/确切成片。源代码、正式字体与人工结果来自 Git；凭据独立准备。
3. 安装 uv 与符合要求的 FFmpeg，运行 `uv sync --locked`。Git 检出按下文启用 `.githooks`。
4. 执行下列只读检查。缺文件、字体字面或版本不符、原片哈希不匹配或缺必要编码功能均返回非零；不会改写配置或从缓存补资源。
5. 按工程 README 构建、准备字体、渲染并启动 Loupe。先核对字幕文件差异，再对代表画面和边界复核；需要交付时重新完成相应验收。

```sh
uv run --locked python tools/forge/forge.py --config production/shingouki/forge.toml check-inputs
uv run --locked python tools/forge/forge.py --config production/ginzawa/forge.toml check-inputs
```

仅准备字幕/字体输入时可加 `--no-media`，会明确跳过原片和视频工具检查。检查同时核对派生字体源输入与研究标注字体，但不验证任意研究候选、证据截图、旧成片是否最新、凭据或人工内容。正式字体文件由版本管理保留；未入库字体按 `fonts/local-fonts.toml` 核对版本和 PostScript 字面名。

## 迁移时带什么

各工程资源的准备方法见对应 README。未跟踪文件不会随克隆迁移，须自行保留或纳入版本管理。

| 数据或资源 | Git 跟踪状态 | 迁移与恢复方式 |
| --- | --- | --- |
| `translation/work/`、`design/`、`description.md` | Git | 已确认的中文与演出源，不能用重新 ASR 或旧导出替代。 |
| `transcript/raw/`、`transcript/work/`、`patches/`、`session.toml` | Git | 保留原始转写、日文校对及阶段状态。会话中的旧阶段哈希不是当前设计的验收结论。 |
| `source.info.json`、工程配置、研究配方 | Git | 保存来源、路径和操作参数；原片哈希以会话 `input.media_sha256` 为准。 |
| `downloads/` | 忽略 | 优先备份现有原片。网络重下载只用于恢复候选，必须核对哈希与 PTS，见下文。原始下载元数据可能带临时 URL，不作为共享配置。 |
| `fonts/` 中正式字库、完整派生源字体与许可 | Git | 直接保留，普通渲染无需重建字库。信号灯派生配方已脱离候选目录。 |
| `fonts/local/` | 忽略 | 按工程使用的字体，从 `fonts/local-fonts.toml` 查找文件名和准备来源。 |
| `frames/` 中的取证、逐事件合成图与最终成片采样 | 多数忽略 | 既是派生媒体，也是历史审阅的证据。若要保留制作数据引用的历史图片，迁移时一起备份；取帧配方能恢复采样，但未必恢复历史命名和联系表。不能仅因忽略规则而一概删除。 |
| `review/comparisons/` | 忽略 | 局部左右对照视频及中点图。需要保留旧审阅效果时另行备份；用当前字幕重跑对照命令会覆盖同名样片，不能还原历史设计。选段配置随 `design/clips.toml` 保留。 |
| `audio/`、校对片段媒体 | 忽略 | 从同一原片重新提取即可继续取证；原 ASR 文字已保存。恢复旧会话的音频阶段可能影响下游状态，不作为成片重建步骤。 |
| `output/`、`deliverables/` | 字幕与部分文字/封面入库，视频忽略 | 当前源可以重建字幕与视频；要保留已验收文件的确切字节，另外备份原成片。使用前按工程命令从当前工作稿重建所需输出。 |
| `.cache/loupe/`、工程 `.cache/` | 忽略 | 预览副本、抽帧、字体缓存和日志，可由当前输入重建。 |
| `.cache/migrations/` 等历史备份 | 忽略 | 历史快照可能含唯一人工成果；删除前须确认内容已归档。它们不作为日常重建输入。 |
| `.venv/`、工具下载缓存 | 忽略 | 重新 `uv sync --locked`，无需搬运旧虚拟环境。 |
| `.env`、服务授权、下载 cookies | 忽略 | 在目标机另行配置。已有字幕的 Forge 构建、渲染和 Loupe 不需要云服务凭据。 |

## Python 运行环境

仓库内的工程脚本、字体研究、Loupe 和维护检查共用根目录的 `pyproject.toml`、`uv.lock` 与 `.python-version`，由 uv 创建根目录 `.venv/`。依赖覆盖 Pillow 图像处理、NumPy 测量、fonttools 字体读写、skia-pathops 字形运算和 tomlkit 配置读写。不再维护工程或工具各自的 requirements 文件和独立环境。

先按 [uv 官方说明](https://docs.astral.sh/uv/getting-started/installation/) 安装 uv，然后在仓库根目录执行：

```sh
uv sync --locked
uv run --locked python tools/forge/forge.py --help
```

uv 会按 `.python-version` 选择 Python；本机缺少该版本时会下载。`uv sync --locked` 按锁文件安装依赖，清单与锁文件不一致时直接报错。无需激活虚拟环境或手动运行 pip。FFmpeg（含 libass）、ffprobe，以及各工程列出的素材和字体仍需单独准备。

在 `production/<工程>/` 或 `tools/loupe/` 内执行 `uv run --locked python ...` 时，uv 向上找到仓库配置，共用根目录环境。从仓库外启动时，使用 `uv run --locked --project <仓库位置> python <脚本位置>`。Forge 的构建与渲染准备步骤在同一 Python 进程内执行；工具中的 Python 子进程沿用 `sys.executable`。

若运行环境不允许写入用户级 uv 缓存，可从仓库根目录执行 `UV_CACHE_DIR=.cache/uv uv sync --locked`，后续 `uv run` 同样设置此变量。它只改变缓存位置，不改变锁定依赖。

### macOS 和 Windows 共用的工程输入

工程配置、报告和预览链接统一使用 `/`。字幕和配置保存为 UTF-8、LF。Forge 和 Loupe 也能读取带 BOM 或 CRLF 的 UTF-8 TOML。

两端都使用仓库内的日文思源黑体 Bold 和简体思源宋体 Regular／Bold，分别替代旧工程的 Hiragino Sans W6 和 Songti SC。其余本机字体按[字体清单](../fonts/local-fonts.toml)准备。先执行 `check-inputs --no-media` 核对。缺字体时仍可用 `build` 重建字幕。

### macOS

在启动制作工具的终端确认 FFmpeg 和 ffprobe 可用，且 FFmpeg 提供字幕滤镜和编码器。

```sh
command -v uv ffmpeg ffprobe
ffmpeg -hide_banner -filters | grep ' ass '
ffmpeg -hide_banner -encoders | grep -E ' libx264 | aac '
```

如果当前 FFmpeg 缺少 `ass` 滤镜，且已用 Homebrew 安装 `ffmpeg-full`，在当前终端执行 `export PATH="$(brew --prefix ffmpeg-full)/bin:$PATH"` 后重新检查。

### Windows

使用 Git for Windows、uv 和带 ffprobe 的 FFmpeg。PowerShell 可直接运行本文和工程 README 的单行 uv 命令。含反斜杠续行、行首环境变量赋值、函数、循环或 heredoc 的 sh 示例在 Git Bash 中运行。需要自定义 uv 缓存时，在仓库根目录的 PowerShell 会话中先执行 `$env:UV_CACHE_DIR = Join-Path $PWD '.cache/uv'`。

```powershell
Get-Command uv, ffmpeg, ffprobe
uv sync --locked
ffmpeg -hide_banner -filters | Select-String ' ass '
ffmpeg -hide_banner -encoders | Select-String ' libx264 | aac '
```

带方括号的原片名在 PowerShell 中用 `-LiteralPath` 指定。

旧版 libass 可能无法直接读取长路径或特殊字符。工具会为它准备临时副本，字体内容不变。若提示临时目录不可用，将当前 PowerShell 会话的 `$env:TEMP` 设为较短、可写的英文目录。

## 启用路径检查

在 Git 检出根目录执行：

```sh
git config core.hooksPath .githooks
```

提交检查通过 uv 使用仓库锁定的 Python，启动 Git 的终端或图形客户端需要能找到 uv。该设置不随克隆复制。已有其他 hooks 时先整合，避免覆盖其用途。

## 工具与阶段依赖

| 操作 | 必需输入与环境 | 不需要的输入 |
| --- | --- | --- |
| Forge `build` | 锁定的 Python 环境、时间轴、设计、字体配置 | 原片、字体文件本体、FFmpeg、ASR 服务 |
| `fonts-prepare`、字体/排版检查 | 配置中的字体文件 | 系统安装字体、历史字体缓存 |
| `render`、对照、原片取帧 | 同一原片、字幕输入、字体、FFmpeg/ffprobe | ASR 服务、候选字体目录 |
| Loupe | `preview.toml` 指定的媒体、时间轴、字体、FFmpeg/ffprobe；首次导出前的 Forge 单帧审阅只需原片 | 字体研究提案、旧 Loupe 缓存 |
| `research-fracture` / `research-diamond` / `research-ripple` | 配方、字集/时间轴、仓库完整源字库及许可、锁定的 Python 环境 | 网络下载和候选目录；不自动替换正式字库 |
| 其他字体研究 | `research/fonts/README.md` 与配方声明的候选、发布记录和下载工具 | 不属于日常成片复现；上游资源可能变更或下架 |

Python 包由 `uv.lock` 管理；FFmpeg 按 [官方入口](https://ffmpeg.org/download.html)单独准备，须包含 `ass` 滤镜（libass）、`libx264` 与 AAC 编码器。Loupe 预览带音轨的 VP8/VP9 原片还需要 `libopus`，字体提案摘录 `research-reel` 需要 `drawtext`。rajio 按现有工程说明使用。

## 原片恢复

首选从备份恢复 `session.toml` 指定的 MKV，并校验 SHA-256。

- 银泽：原下载元数据记录 `399+251`、yt-dlp 2026.03.17；时长 616.141 秒。
- 信号灯：未保留原下载格式选择记录，不能声称重新选择流一定获得原输入；时长 601.709 秒。原片备份是字节级恢复的可靠来源。

需要重新下载时，先写入独立目录，避免覆盖工作原片。以下从仓库根目录执行，准备 Node.js 与 FFmpeg：

```sh
uv tool run --from 'yt-dlp[default]==2026.3.17' yt-dlp \
  --ignore-config --js-runtimes node --no-playlist \
  -f '399+251' --merge-output-format mkv --abort-on-unavailable-fragments \
  --write-info-json --write-description \
  -o 'downloads/reacquired/石川県の存在しない街『銀沢』へ行こう [%(id)s].%(ext)s' \
  'https://www.youtube.com/watch?v=hNc8Em2PKeQ'

uv tool run --from 'yt-dlp[default]==2026.3.17' yt-dlp \
  --ignore-config --js-runtimes node --no-playlist \
  -f 'bestvideo[height=1080]+bestaudio' --merge-output-format mkv --abort-on-unavailable-fragments \
  --write-info-json --write-description \
  -o 'downloads/reacquired/『信号機の墓場』へ行こう [%(id)s].%(ext)s' \
  'https://www.youtube.com/watch?v=l_jfyIEddfw'
```

这些命令用于获取候选恢复素材。固定格式不可用、平台策略变化或旧下载器不再工作时应明确处理失败，不能静默换流。即使格式相同，平台重编码和 MKV 封装也可能改变哈希。先用 `shasum -a 256` 或 PowerShell 的 `Get-FileHash -Algorithm SHA256 -LiteralPath $file`（`$file` 为候选文件路径）与会话记录比对；不一致时保留原记录，核查流参数及字幕对应的真实 PTS，再决定是否接纳新素材，不能直接改哈希让检查通过。

## 在独立副本中试排

没有原片备份时，将重下的同名候选 MKV 放入 `downloads/reacquired/`。试排副本沿用工程字体和演出，原工程仍按会话记录检查片源。

从仓库根目录执行以下 PowerShell 示例。其他终端使用命令输出的副本目录替换 `$trial`。

```powershell
$trial = uv run --locked python tools/forge/forge.py --config production/ginzawa/forge.toml prepare-trial
uv run --locked python tools/forge/forge.py --config "$trial/forge.toml" check-inputs
uv run --locked python tools/loupe/loupe.py --config "$trial/preview.toml" --serve
```

每次创建新的 `.cache/trial-*/` 快照。Loupe 使用候选原片与实时合成图。用副本的 Forge 配置运行 `build` 或 `render` 时，结果写到副本内的 `trial-output/`。副本通过输入检查只说明候选文件可用。仍须核对原片哈希、字幕边界、缺字和画面排版，再决定是否采用。源稿变化后重新生成副本。
