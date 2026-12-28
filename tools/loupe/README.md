# Loupe

字幕与字体审阅工具，名称取自放大镜。播放器、字幕搜索、画面对照、自动同步、媒体探测和字体覆盖检查只在这里维护。工程提供 `production/<工程>/preview.toml`、素材和时间轴；公共代码不导入工程 Python 模块。

## 启动

在仓库根目录运行，需要 uv、FFmpeg 和 FFprobe。Python 和 fonttools 等依赖由仓库根目录的 uv 配置统一管理，准备方法见 [运行环境](../../docs/migration.md#python-运行环境)。

```sh
uv sync --locked
uv run --locked python tools/loupe/loupe.py --config production/shingouki/preview.toml --serve --port 8973
```

浏览器打开输出的本地地址。首次启动准备预览，随后每秒检查输入。`--validate` 只读验证；省略 `--serve` 只生成一次；`--watch` 持续同步但不提供网页。端口被占用时换一个端口，不自动终止其他服务。

首页直接携带当前快照、视频显示比例和首条字幕，避免等视频加载完成后才撑开页面。修改首页服务逻辑后需重启 Loupe 服务；单独修改前端资源只需刷新页面。

字幕区和选句菜单跟随播放或拖动进度自动切换。手动选句、单句重播和循环保持该句，恢复普通播放后继续跟随。搜索筛选保留。

上一条和下一条按筛选后的字幕时间跳转。同屏且起点相差不超过 180 毫秒的字幕共用一个跳转位置，下拉菜单仍可单独选择每条字幕。句间空档按 ↑ 回到前一句，按 ↓ 到下一句。快速连按从上次跳转目标继续，停止连按后恢复原来的播放或暂停状态。

频繁用 ← / → 回看时，可在倍速旁开启「预解码」。浏览器提前解码当前时间前后各 5 秒处的画面，所有可见视频都准备好时直接切换，否则按原方式定位。此功能默认关闭，不生成额外视频文件。双路对照时最多增加四路静音解码，会增加内存占用和媒体读取量。关闭开关或切到后台会释放这些播放器。

## 快捷键

悬停或用 Tab 聚焦按钮可查看按键提示。鼠标移到进度条上会预览指针位置的时间码，点击或拖动才会跳转。输入文字、使用下拉菜单或查看大图时，播放器快捷键暂停响应。

| 按键 | 操作 |
| --- | --- |
| 空格 / K | 播放或暂停。按钮获得焦点时空格操作该按钮 |
| ← / → | 后退 / 前进 5 秒 |
| , / . | 后退 / 前进约一帧 |
| ↑ / ↓ | 上一个 / 下一个匹配字幕时间点 |
| R / L | 重播此句 / 切换单句循环 |
| [ / ] | 降低 / 提高一档播放速度 |
| 1 / 2 / 3 | 并排 / 上下 / 擦除 |
| F / S | 切换全屏 / 重新检查输入 |
| / | 聚焦字幕搜索，Esc 返回播放器并保留筛选 |
| C | 展开或收起评论 |
| Ctrl + Enter / ⌘ + Enter | 在评论区提交，单按 Enter 换行 |
| Esc | 收起评论并保留草稿，或关闭大图 |

## 给会话留评论

启动时选择一个接收评论的会话。省略会话参数时隐藏评论按钮。

**在 Lody 中审片**，使用 Lody 会话 ID 或 `lody://session/…` 链接。给子标签页发送时直接填子会话 ID。在 Lody 会话环境内启动，可以只写 `--lody-session`，目标取自 `LODY_SESSION_ID`。

```sh
uv run --locked python tools/loupe/loupe.py --config production/shingouki/preview.toml --serve --lody-session "<Lody 会话 ID>"
```

Loupe 使用 `lody session chat --delivery-mode queue` 提交到 Lody 会话记录。会话忙时排队，空闲时可立即开始处理。需要已登录且支持 `--prompt-file -` 和 `--json` 的 Lody CLI。可用 `LODY_CLI_PATH` 指定可执行文件或 CLI 的 `index.js`。未指定时，Windows 优先使用默认安装位置的 Lody 桌面版 CLI 脚本，其余情况查找 PATH 中的 `lody`。脚本需要 Node.js。提交超时或未收到有效回执时，先检查目标会话，避免重复发送。

**直接使用 Codex CLI** 时，指定 Codex 线程 UUID 或完整名称。`codex queue` 写入 Codex 本地队列，不能保证 Lody 会话界面能看到这条消息。

```sh
uv run --locked python tools/loupe/loupe.py --config production/shingouki/preview.toml --serve --codex-session "<会话 UUID>"
```

启动环境需要能用 `codex queue` 访问目标会话。使用同一个 `CODEX_HOME`，优先使用 `CODEX_PATH` 指定的程序，未设置时查找 PATH 中的 `codex`。Windows 上若启动器使用批处理或无法传递多行文本，请将 `CODEX_PATH` 指向原生 `codex.exe`。

### 提交评论

点击字幕选择框右侧的「评论」，播放器暂停，输入区浮在字幕工具栏下方。下方空间不足时，输入区会向上移到窗口内。全屏时入口位于倍速菜单左侧，输入区浮在播放器底部。评论固定在展开时的播放位置。核对时间码和目标会话后点击「加入队列」。Loupe 会附上工程配置路径、视频来源、时间码、原片估算帧号，以及所选和同屏字幕的 ID、区间、原文和译文。排队不会打断正在执行的任务。

收起评论或提交失败时，草稿保留在当前页面。重新展开会按新的播放位置定位。若预览在填写期间更新，请重新展开评论区核对位置后再发送。刷新页面会清空草稿。

## 工程配置与输入适配

配置统一使用 TOML，入口配置必须位于工程根目录。所有配置文件中的路径（包括字体资源）均相对于该工程，不相对于配置所在的子目录。默认快照写入仓库 `.cache/loupe/<工程名>-<配置标识>/`，工程无需预览目录、启动脚本或独立环境。只有显式指定可选 `output` 时才写入该工程的指定子目录。媒体和字体可使用指向仓库共享目录的相对路径。本机字体放在被忽略的 `fonts/local/`。

最小配置参见 [最小配置](tests/fixtures/portable/preview.toml)，只有两份视频和一个 JSON 时间轴即可运行：

```json
[{"id":"caption-1","start":0,"end":2,"source_text":"Hello","text":"你好","style":{}}]
```

时间以秒表示，ID 唯一，开始时间不小于零，结束时间必须大于开始时间。允许空时间轴与重叠字幕。规范事件统一为 `id/start/end/source_text/text/style`，语言标签由 `[labels]` 提供。

`[timeline]` 支持声明式适配已有数据：

| 配置项 | 作用 |
| --- | --- |
| `file` | JSON 数组或 TOML/JSON 对象的相对路径 |
| `collection` | 对象中的事件数组键；数组文件不填 |
| `source_text` / `text` | 原文、译文字段名，默认同名 |
| `defaults` / `defaults_key` | 可选默认样式文件及对象键 |
| `overlays` | 可选相对 glob 列表，新增匹配文件自动纳入同步 |
| `overlay_collection` | 覆盖文件的事件数组键，默认 `events` |
| `supplemental_flag` | 补充字幕标识字段，默认 `supplemental` |
| `supplemental_source_text` / `supplemental_text` | 补充字幕的文本字段 |

覆盖配置使用 TOML 的 `[[events]]` 数组表（键名可用 `overlay_collection` 指定）。普通覆盖按 ID 合并，未知或重复 ID 明确报错；补充字幕提供自己的 ID、时间和文本。其他工程可以自行导出规范 JSON，再交给公共工具；无需在公共代码加入项目分支。现有 shingouki 适配仅使用配置，未执行字幕构建脚本。

可选 `fonts` 指向字体角色配置 TOML：

```toml
[body]
file = "fonts/body.ttf"
family = "Example"
weight = 400
```

TTC 可用 `face_index` 指定字面，否则根据家族和字重选择。只导出配置字面，检测对应角色的全部译文和页面输入的试样；字体读取失败、家族不符会报错，缺字显示方框。无字体配置时跳过字体功能。

混排 `text_runs` 与 Forge 共用 `tools/captions/` 的字符分段规则：每段按实际字体角色及字重检查缺字，长度不符或未知角色会报错。字体筛选和搜索包含段内角色。复制工具时还需保留共用的 `tools/ffmpeg_args.py`。

入口配置中的可选 `[content]` 表直接保存页面展示内容，不引用独立内容文件。支持 `description`、`[content.role_labels]`、`notes` 和 `[[content.links]]`（`label`、`url`）形式的外部链接。字体识别结论和项目介绍属于工程内容。具体参数在画面卡片中展示；实际特效通过成片验收，通用工具不生成项目字体提案。

## 快速修订预览

Forge 工程可配置：

```toml
[stills]
forge = "forge.toml"
```

Forge 配置须位于同一工程根目录。此时 `[media].rendered` 指向上次确认导出的完整视频。修改工作稿、设计或字体后，Loupe 调用公共 Forge `preview-plan` 接口准备当前 ASS，直接从原片合成下方单帧预览，不运行整片渲染。每张图按取帧位置、当前同屏字幕及字体内容缓存；修改一条字幕也会更新它影响到的其他字幕卡片。未变化的原片视频、原图和 WOFF 文件直接复用。

首次导出前，配置 `[stills]` 并省略 `[media].rendered`，播放器显示原片，每条字幕下方展示原片和当前中文演出的对照图。初次导出后将成片相对路径填入 `[media].rendered` 即可双路播放。显式填写的文件缺失时会报错。

字幕修改后，播放器将成片标为「上次导出」，下方对照图随工作数据更新。图片刷新不会打断播放。确认后运行 Forge `render full`，Loupe 会根据视频对应的 `.render.json` 核对字幕签名，恢复成片标签。

这里的单帧预览使用与导出相同的 libass 演出，但不代替动画过程和全片验收。无 `[stills]` 配置的工程继续从显式指定的两路视频抽帧。

页面标题直接使用入口配置的 `title`。各工程统一填写视频原始标题，与 `description.md` 中的标题一致，不添加工具名称、版本编号或「字幕与字体对照」等功能说明。标题下使用一张默认收起的「视频信息」卡片。入口配置可用 `[content.video]` 提供 `channel`、`channel_url`、`published`（日期字符串）、`url`、`thumbnail`（封面 HTTP(S) 地址）和 `description`（原视频简介），展开后集中展示。封面从声明的来源加载，需要网络；时长、分辨率及平均帧率由原片探测结果提供。未填写的资料项不显示。

## 输入与发布保证

- `[media].original` 和 `[media].rendered` 是两路完整视频的唯一来源，不扫描其他交付文件。快速预览的当前字幕由显式配置的 Forge 输入提供；缓存仅复用已验证输入对应的派生资源。
- FFprobe 读取时长、尺寸、像素比例、旋转和帧率。两路时长差默认允许 0.25 秒，可通过 `duration_tolerance` 调整；字幕超出片长或解码失败会阻止发布。这不能证明外部制作流程已结束，因此发布前还会重新检查输入是否变化。
- 两路按当前版平均帧率采样，缩略图分别保留显示比例。逐帧按钮和变帧率视频的采样均为近似定位。`thumbnail_width` 默认 960。
- VP8/VP9 视频换装为 WebM，H.264 换装为 MP4，其他视频转为 H.264。原片保留一条音轨并转换为浏览器支持的音频；当前版静音。
- 视频、预览图和字体以各自的输入签名缓存，完整准备并验证输入未变后原子切换 `snapshot.json`。失败时保留旧快照并显示明确错误；恢复后自动重试。已发布资源保留供已打开的页面使用，可在停止服务后清理该工程的 Loupe 缓存目录。
- 仅监听本机地址，支持视频 HTTP Range。只提供公共静态资源和生成快照，不提供工程目录、隐藏文件或目录列表。

## 验收

```sh
uv run --locked python -m unittest discover -s tools/loupe/tests -v
```

集成测试从工具内部的 fixtures 复制配置到临时工程，生成无音轨、不同帧率及画面比例的视频，验证同步、抽帧、时长检查、缺失来源、输入中途变化、失败保留、空时间轴、覆盖文件新增、字体缺字以及 Range 请求。测试使用临时目录，不改生产素材。
