# 突然失踪した配信者について【削除覚悟】

原作者：してはる。原片：[YouTube](https://www.youtube.com/watch?v=o5EOiarXUoE)；2026-12-01 19:00（北京时间）发布。

已投稿至 B 站：[【熟肉】关于那位突然失踪的主播【已做好视频被删的准备】 してはる](https://www.bilibili.com/video/BV1s1kiziEYN/)。本次[投稿配置](bilipack.toml)使用 [1080p 中文字幕正片](deliverables/zh.performance.1080p.mp4)和[投稿封面](deliverables/cover.jpg)。另附[可切换中日字幕的 MKV](deliverables/editable-tracks.mkv)，ASS 字体由播放端提供。

## 素材与编辑入口

| 文件 | 用途 |
| --- | --- |
| [原片](<../../downloads/突然失踪した配信者について【削除覚悟】 [o5EOiarXUoE].mkv>) | 1920×1080，约 23.98 fps（`23428/977`），时长 735.261 秒；VP9 + Opus（格式 `616+251`）。 |
| [封面](cover.webp) | 平台原始封面，投稿时直接转存不加字。 |
| [来源与媒体信息](source.info.json) | 标题、作者、完整原简介、来源与媒体参数。 |
| [语境、术语与制作要求](description.md) | 术语表、固定开场、说话人、无底字口播清单及从历史翻译沉淀的全部要求。 |
| [日文工作稿](transcript/work/segments.toml)／[中文工作稿](translation/work/segments.toml) | 全片 290 条中日文主轨字幕，画面标题按原帧切换，补入口播按逐词转写定时；原始 ASR 保留在 `transcript/raw/`，人工修订补丁在 `patches/`。 |
| [并发画面文字清单](research/evidence/supplemental-source.toml) | 全片 0–735.261s 并发弹幕/吐槽、推文/评论截图、Discord、公寓告示、章节角标与重点特效观察。 |
| [标准导出字幕](output/) | `rajio` 导出的标准 `.ja.srt`、`.zh.srt` 与双语 `.ja-zh.ass`。 |
| [Forge 配置](forge.toml)／[设计约束](design/SCHEMA.md)／[字体角色](design/fonts.toml) | [逐段演出](design/)、[裂纹与手写波形字配方](research/fonts/recipe.toml)、[局部选段](design/clips.toml)与 [Loupe 入口](preview.toml)。 |

## 已有取证画面

- `frames/source/overview/`：全片每 5 秒概览联系表（3 张）。
- `frames/source/scan-1fps/`：全片 1 fps 高清（480×270）联系表（37 张）。
- `frames/source/transcript-a/` 至 `transcript-f/`：按 6 段提取的逐帧边界联系表与 1080p 细节原图；精确帧 PTS 缓存于 `.cache/frame-pts.json`。

## 构建与审阅

在仓库根目录运行，环境准备见[运行环境](../../docs/migration.md#python-运行环境)。字体角色引用的本机字面按[字体来源](../../fonts/SOURCES.md)准备。原片缺失时，按[原片恢复方法](../../docs/migration.md)及本工程来源记录恢复。

```sh
forge() { uv run --locked python tools/forge/forge.py --config production/shissou/forge.toml "$@"; }
forge check-inputs
forge build
forge fonts-prepare
forge audit
forge audit-layout
forge compare-clips
forge compare-stills
uv run --locked python tools/loupe/loupe.py --config production/shissou/preview.toml --serve --port 8975
```

Loupe 上方播放原片，下方每条字幕都有当前 ASS 合成图。横滚、线索叠留、截图切换和片尾渐隐可播放[左右并排对照片段](review/comparisons/)。技术审计的 `timing_not_frame_confirmed` 单列音频口播及未核实起止邻帧的事件。

运行 `forge render full` 和 `forge render soft` 可重新生成两种成片。Loupe 当前读取 1080p 正片。投稿封面由原图 `cover.webp` 按原尺寸转为 JPEG。
