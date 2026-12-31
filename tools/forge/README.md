# Forge

仓库共用的字幕制作工具：读取工程配置与人工确认的数据，构建 ASS/SRT、准备字体、渲染视频、生成对照。字体研究也使用同一套实现，具体字体、事件选择和提案决策由工程数据提供。

## 使用

先在仓库根目录执行 `uv sync --locked`；视频命令需要含 libass 的 FFmpeg 和 ffprobe。TOML 配置通过 tomlkit 写回以保留注释；所有 Python 依赖共用仓库根目录环境，见[运行环境](../../docs/migration.md#python-运行环境)。

从仓库根目录执行：

```sh
uv run --locked python tools/forge/forge.py --config production/shingouki/forge.toml build
uv run --locked python tools/forge/forge.py --config production/shingouki/forge.toml render preview
uv run --locked python tools/forge/forge.py --config production/shingouki/forge.toml --help
```

`--config` 指向工程根目录的 TOML 配置。配置内的路径，包括研究配方里的路径，都相对该工程目录解析。启动命令可在任意目录执行，只需正确指定入口与配置位置。工程不需要 Python 文件、启动器或兼容入口。

## 配置与输入

[现有工程配置](../../production/shingouki/forge.toml)列出实际制作参数；[小型测试配置](tests/fixtures/portable/forge.toml)展示独立输入结构，不在 `production/` 添加样例工程。

| 配置 | 用途 |
| --- | --- |
| `title`、`canvas`、`duration` | ASS 标题、设计坐标系和允许的时间范围。坐标系属于设计输入，不随预览缩放改变；`duration` 使纯字幕构建不必读取视频。 |
| `timeline`、`collection`、`source_text`、`text` | 人工确认的 TOML/JSON 时间轴、集合名与双语字段。JSON 数组可省略 `collection`。 |
| `defaults`、`fonts`、`overlays` | 默认演出、字体角色及逐事件设计文件。事件文件使用 `[[events]]`，片段文件使用 `[[clips]]`；格式与[设计说明](../../production/shingouki/design/SCHEMA.md)一致；工程内容保存在各自文件中。 |
| `media_session` 或 `media` | 唯一原片来源：读取指定会话的 `input.media`，或直接指定视频。两者只配置一个。 |
| `ass_style`、`default_font`、`review`、`max_width` | ASS 基础样式、主轨默认字体角色、审阅轨排版和默认宽度限制。 |
| `output` 与 `*_ass`、`*_srt` | 输出目录及字幕文件名。 |
| `font_cache`、`shared_fonts` | 渲染字体缓存与已采纳字体的保存目录。 |
| `render` | preview/full/soft 输出文件、预览宽度、编码参数和软字幕语言标签。缩放保留视频比例，完成后用 ffprobe 校验时长。 |
| `clips`、`comparisons`、`comparison_width` | 对照片段列表、输出位置与单侧宽度。 |
| `calibration` | 顶部校准的可见边距与筛选位置。 |
| `research` | 可选研究配方 TOML。普通构建、渲染和 Loupe 不读取它。 |

研究配方包含候选来源、字体映射、样例 ID、派生字体名称和许可，以及逐角色／逐事件提案规则。规则的 `set` 为固定值，`per_fontsize` 为按字号计算并保留两位小数的系数，`scale_x_cap` 为横向缩放上限。新增工程只需提供自己的配置、时间轴、设计和资源；需要研究时再提供配方。不要把单片 ID、字体选择或结论加入公共 Python。

## 命令与写入范围

| 命令 | 作用及输出 |
| --- | --- |
| `check-inputs [--no-media]` | 只读检查时间轴、设计、正式/本机字体、派生源资产、原片 SHA-256 以及 FFmpeg 的 ass/libx264/AAC 能力；本机字体按版本和 PostScript 字面名核对，清单见 `fonts/local-fonts.toml`。`--no-media` 跳过原片与工具检查，不检查历史证据及其他候选。准备方法见 [迁移与恢复指南](../../docs/migration.md)。 |
| `build [--output DIR]` | 生成主轨、审阅轨 ASS 与两份 SRT。输出目录可覆盖，用于回归比较。 |
| `prepare-trial` | 将旧片的字幕与设计复制到独立缓存目录，用重下的片源和工程字体生成 Forge 与 Loupe 配置。见[迁移试排](../../docs/migration.md#在独立副本中试排)。 |
| `fonts-prepare` | 校验并复制配置字体到缓存，移除缓存中不再配置的字体。 |
| `render [preview\|full\|soft]` | 构建字幕、准备字体、渲染所选视频；成功并通过时长校验后才替换目标。烧录视频同时生成 `.render.json` 字幕签名，供 Loupe 判断完整视频是否 dirty。 |
| `compare-clips [FILTER]`、`compare-stills` | 按工程选定片段生成原片／译文对照视频和截图。截图默认取片段中点，片段可用 `still_at` 指定原片时间（秒）。 |
| `source-frames --start S [--end E --step N --label NAME]` | 采样原片并生成联系表；标签是请求时间，不是字幕边界认证。 |
| `source-boundary TIME [--radius R --crop x,y,w,h --label NAME]` | 提取时间附近的全部解码帧，标注真实 PTS，保存捕获参数。 |
| `review-stills [--start S --end E --label NAME --at TIME]` | 按每条事件中点或指定时间生成原片／译文对照；使用当前构建的 ASS。 |
| `preview-plan` | 为 Loupe 输出当前 ASS、逐事件签名和字体签名；只准备缓存，不导出完整视频。 |
| `audit [--output PATH]` | 检查所有事件字形、逐帧状态、设计描述、证据引用及机器路径，记录字体路径和使用的字面。 |
| `audit-layout [--start S --end E --label NAME]` | 渲染透明背景墨迹，标记与源字框重叠、触边的候选；仍须人工查看。 |
| `calibrate-top` | **修改设计位置**，通过实际 libass 渲染测量顶部字形。结果仍需人工检查。 |
| `fonts-merge` | **修改设计与共享字体**，预检后合并已审阅的提案；不属于日常构建。 |
| `research-discover`、`research-download`、`research-download-extra` | 查询候选发布记录与下载工程指定资源。 |
| `research-capture`、`research-specimens`、`research-sheets` | 生成指定样例画面、字体试样与研究对照图。 |
| `research-diamond`、`research-fracture`、`research-ripple` | 生成菱形、裂纹与融化、手写波形字。取字方式和配方见[派生字扩字说明](../../fonts/README.md#新片缺字怎么办)。 |
| `research-propose` | 应用数据中的字体提案规则，检查覆盖并生成试排；不修改正式设计。 |
| `research-reel`、`research-render` | 输出研究提案的摘录或全片视频，不发布到 Loupe。 |

每条命令支持 `--help`。参数校验在加载实际实现之前完成，帮助和非法参数不会触发写入。下载后的 7z 等外部素材准备步骤按工程研究说明执行；缺少素材会明确失败，不自动换用系统字体。

`fonts-merge` 将新字体放到 `shared_fonts/<文件名去扩展名>-<内容哈希前16位>/`，已在共享目录内的资产保留原路径。任何已有文件（包括许可）的内容冲突都会在写入设计前报错，不覆盖另一工程正在引用的资产。提案中的 `old_` 角色仅用于研究对照，合入时还原为原角色；若原角色已被替换或提案过期则报错，须重新生成提案。

字体合入携带同目录的同名字体说明文件，以及 `OFL*`、`LICENSE*`、`LICENCE*`、`COPYRIGHT*`、`README*` 和 `provenance` 文档（TXT/MD/JSON/TOML）。研究输入按工程说明准备。

混合字体使用 `text_runs = [{length = 3, font_role = "brush"}, ...]`，只指定连续字符数量和字体角色，不复制正文。数量之和必须等于译文长度，不能同时使用逐行布局、竖排或逐字动画。`typewriter` 可用 `reveal_ms` 为每个非换行字符提供递增的出现时刻；未指定时继续使用 `char_ms`。这些参数必须有原片依据。

双语口播在默认样式中用 `source_line` 指定原文行的 `font_role`、`fontsize`、`outline` 和 `y`。原文和译文共用起止时间，独立的 SRT 和日文审阅轨保持单语。补充事件不加原文行。双语 `typewriter` 用 `word_reveal_ms` 按词定时，两行用单个半角空格分词，词数与时间点数须一致。双语口播不使用单语的 `reveal_ms`、`text_runs` 或 `line_breaks`。

双轮廓使用 `outer_outline = {width = 9, color = "FFFFFF"}`，总宽度须大于 `outline`；内外描边共享字面、时间、裁切与运动。可同时使用 `soft_shadow`，叠放顺序为柔影、外描边、内描边与字面。

原画文字无需重复叠加时，事件设置 `source_only = true`：中文 ASS/SRT 不输出该条，日文审阅轨与工作时间轴保留。

审计字段 `source_boxes` 使用画布坐标的 `[left, top, right, bottom]` 矩形；`evidence` 为工程相对截图路径，`timing_status = "frame-confirmed"` 只适用于确实查看过相邻源帧的事件。技术审计不会自动做出这个判断，且联系表采样不能冒充完整动态观看。

## 共享字体试排

还没建立工程时，在仓库根目录运行 `uv run --locked python tools/forge/font_sheet.py '本句译文'`，按[字样表](../../fonts/specimens.toml)检查字符映射和空轮廓，输出完整覆盖这句的字体对照图到 `.cache/font-sheet/preview.png`。不带文字时输出基础和派生两张样图，更新字样表后核对并采纳到 `fonts/samples/`。

## 实现与验证

`forge.py` 解析参数；`pipeline/paths.py` 载入显式工程上下文；`subtitles/`、`fonts/`、`delivery/`、`research/` 分别负责对应流程。完整渲染和快速预览共用 `subtitles/render_plan.py`，把 ASS 与字体固定到工程缓存，避免编辑或预览刷新改变正在渲染的输入；失败编码清理临时文件，保留已有视频和签名。复制工具时一并保留与 Loupe 共用的 `tools/captions/` 和 `tools/ffmpeg_args.py`。内部模块由 CLI 在配置完成后运行，不作为独立脚本或多工程常驻服务接口。

```sh
uv run --locked python -m unittest discover -s tools/forge/tests -v
```

测试使用临时工程与生成的测试字体，验证异地构建、错误输入、提案缩放、真实 FFmpeg 导出，不依赖现有成片或本机字体。缺少 FFmpeg 时视频集成测试会明确跳过；自动检查不代表字幕人工验收。

`source-atlas --plan research/evidence/c-exact.toml --label c-exact` 从工程相对路径读取 TOML 取证配方。配方包含 `windows = [{start=..., end=...}]`，或 `centers`、`offset`、`duration`；可设置 `crop=[x,y,width,height]`、`width`、`stride`、`columns`、`groups_per_sheet`。指定 `white_threshold` 时，按相邻白色像素掩码变化选出一个候选，`candidate_neighbors` 控制上下文帧数。输出记录真实 PTS 和全部配方；候选不是字幕边界判定，仍须人工查看。

连续擦出使用 `effect="wipe"`、`reveal_box=[left,top,right,bottom]` 与 `in_ms`；可选 `reveal_initial_width` 保留首帧已出现的笔画。它使用固定锚点的动画矩形裁切，适合源画连续露出半字的情况，和 `typewriter` 的整字显现不同。实际中间帧与末帧仍需对照核验。
