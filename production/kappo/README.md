# KAPPO

佐々木喫茶 feat. してはる，MOTTO MUSIC 发行。

## 歌曲信息

| 项目 | 内容 |
| --- | --- |
| 平台艺人署名 | MOTTO MUSIC, 佐々木喫茶 & してはる |
| 单曲发行日期 | 2026-11-05 |
| 所属专辑 | Layer. |
| 曲目 | KAPPO；KAPPO (Instrumental) |
| 时长 | 每首 3:23，两首共 6:46 |

## 来源与素材

- [官方发行页](https://linkco.re/8SYaeuQg?lang=en)
- [Layer. 官方专辑页](https://mottoms.net/re/16/)
- [Spotify](https://open.spotify.com/album/7KvHSjWRRqxs4ow72Pyuar)
- [mora 高解析度版](https://mora.jp/package/43000074/TCJPR0002019316_hires/)：人声版和伴奏版均提供 FLAC，24-bit / 48 kHz。
- [官方封面](cover.png)：来自官方发行页，PNG，800 × 800；版权归原权利人所有。

本目录保存歌曲资料和封面，音频素材放在仓库 `downloads/kappo/`，不纳入 Git：

| 素材 | 相对工程目录的路径 | 格式 |
| --- | --- | --- |
| 人声版 | `../../downloads/kappo/KAPPO.flac` | FLAC，24-bit / 48 kHz，双声道，3:23.333 |
| 伴奏版 | `../../downloads/kappo/KAPPO (Instrumental).flac` | FLAC，24-bit / 48 kHz，双声道，3:23.333 |

恢复工程时，将自行合法获取的对应音频放到上述路径；可从官方发行页所列商店获取，mora 提供相同规格的高解析度版本。现有文件由用户提供，保留原始音频和内嵌标签，使用与分发须遵守购买条款及权利人授权。

## 固定封面视频

`deliverables/KAPPO.mp4` 与 `deliverables/KAPPO (Instrumental).mp4` 分别配人声版和伴奏版。画面为原尺寸 800 × 800 固定封面，30 fps H.264；音频直接封装原始 24-bit / 48 kHz FLAC，不重新编码。原始 FLAC 保留，视频不纳入 Git。

准备上述音频后，使用带 `libx264` 编码器并支持 MP4 封装 FLAC 的 FFmpeg，在本工程目录运行：

```sh
mkdir -p deliverables
for track in 'KAPPO' 'KAPPO (Instrumental)'; do
  ffmpeg -hide_banner -nostdin -n \
    -loop 1 -framerate 30 -i cover.png \
    -i "../../downloads/kappo/$track.flac" \
    -map 0:v:0 -map 1:a:0 -map_metadata -1 \
    -c:v libx264 -preset medium -tune stillimage -crf 18 -pix_fmt yuv420p \
    -c:a copy -t 203.333333 -movflags +faststart \
    "deliverables/$track.mp4"
done
```

命令遇到已有输出时停止覆盖；重新生成前需先移走旧文件。

## 日文歌词时间轴

- [原词](transcript/raw/lyrics.ja.txt)：用户提供，保留原分行。
- [逐词识别结果](transcript/raw/lyrics.scribe.json)：ElevenLabs `scribe_v2` 的时间依据；识别文本不替代原词。
- [时间轴工作稿](transcript/work/segments.toml)：逐行日文歌词及秒制起止时间，时间轴已由用户确认。
- [日文 SRT](deliverables/ja.srt)：与人声版视频同一时间基准，可直接加载；尚未烧录进视频。

修改时间轴工作稿后，在本工程目录运行以下命令更新 SRT：

```sh
uv run --locked python - <<'PY'
from pathlib import Path
import tomllib

segments = tomllib.loads(Path('transcript/work/segments.toml').read_text(encoding='utf-8'))['segments']
def timestamp(seconds):
    seconds, ms = divmod(round(seconds * 1000), 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f'{hours:02}:{minutes:02}:{seconds:02},{ms:03}'
blocks = [f'{i}\n{timestamp(s["start"])} --> {timestamp(s["end"])}\n{s["ja"]}'
          for i, s in enumerate(segments, 1)]
Path('deliverables/ja.srt').write_text('\n\n'.join(blocks) + '\n', encoding='utf-8', newline='\n')
PY
```

## 歌词审阅工作台

在仓库根目录启动 [Loupe](../../tools/loupe/README.md)：

```sh
uv run --locked python tools/loupe/loupe.py --config production/kappo/preview.toml --serve --port 8975
```

打开命令输出的本地地址，点击歌词定位到对应时间。两侧显示同一份人声版固定封面视频，歌词在下方显示；工作台读取 `transcript/work/segments.toml`，修改后自动同步。

## Bilipack 投稿包

人声版投稿配置见 [bilipack.toml](bilipack.toml)。使用 [Bilipack](https://github.com/yjl9903/bilipack) 导入，配置包含音乐分区、转载来源、标题、简介、标签及互动设置。

在 B 站投稿页通过 Bilipack 直接选择本工程目录 `production/kappo/`。配置仅引用 `deliverables/KAPPO.mp4` 和 `cover.png`，投稿人声版；检查封面裁剪与投稿信息后手动提交。视频保留 FLAC 音轨；平台接收及后续转码结果需以实际上传为准。

![KAPPO 官方封面](cover.png)
