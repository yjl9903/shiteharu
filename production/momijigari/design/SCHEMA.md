# 本片字幕演出

[默认样式](defaults.toml)使用 1920×1080 画布，坐标原点在左上角。普通句用[字体表](fonts.toml)中的 `round`，以底部中心为锚点。明朝体大字的实边和柔影分别由 `outline` 和 `soft_shadow` 控制。每条 `[[events]]` 以工作稿的 `id` 覆盖默认值。

| 文件 | 重点镜头 |
| --- | --- |
| [登山](events-mountain.toml) | 开场长句从右向左滚过，镜头切走时仍留尾字。富士山前的吐槽从左向右逐渐显现。 |
| [狩猎](events-hunt.toml) | 短促喊声用窄毛笔字。先出「红叶」，鸡爪特写才揭底并淡出。 |
| [下厨](events-kitchen.toml) | 鲜度和前面的「JAPAN」「真舒坦」同用带排线的粗圆字，报菜名用带黑影的明朝体。 |
| [试吃](events-tasting.toml) | 银杏叶随回放淡出。末段保留「好吃！」和「我说的是面汁！」两拍。 |
| [画内译字](events-notes.toml) | `supplemental = true` 的独立图层自带秒数和双语正文。日历遮罩避开来源标志，拼盘回放用 `slide_keyframes` 跟随缩放和切近。 |

「秋」「高尾山」「煮沸」「粉」沿用原画。设置 `source_only = true` 的句子保留在标准字幕和日文审阅轨里，中文演出轨不重复叠字。

`source_boxes` 以左、上、右、下标记原字避让范围。原位覆盖的文字不设避让框。按[切换点](../research/evidence/cuts.toml)重建 `evidence` 所指的原画对照时，在仓库根目录运行以下命令，按 `frames/cuts/index.json` 中的实际帧时间核对。

```sh
uv run --locked python tools/forge/forge.py --config production/momijigari/forge.toml source-atlas --plan research/evidence/cuts.toml --label cuts
```
