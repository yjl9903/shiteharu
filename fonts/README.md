# 中文字幕字样库

[特效字样](#特效字样) · [基础字样](#基础字样) · [新片缺字怎么办](#新片缺字怎么办) · [字库文件、来源与许可](SOURCES.md)

## 用本句试排

在仓库根目录运行，保留句中的标点、空格、数字和西文。混排时可以只试要强调的几个字。

```sh
uv run --locked python tools/forge/font_sheet.py '勉强算寿司'
```

终端逐款列出缺字，能排全的给出 `family` 和工程相对路径。打开 `.cache/font-sheet/preview.png` 对比笔画。比如源界明朝的「强」有字符映射却没有轮廓，银泽的 `GinzawaFractureSC` 补了这个字。试排只用[字样表](specimens.toml)中的入库字体，排除本机字体和许可待核实的庞门正道粗书体。

选中后，在本片 `design/fonts.toml` 配置角色，事件中用 `font_role` 指向它。下例可直接用于这句字幕。

```toml
[fracture]
family = "GinzawaFractureSC"
file = "../../fonts/derived/fracture/GinzawaFractureSC.ttf"
weight = 900
bold = false
```

样张只展示字形，长句会等比缩小。看实际字幕时，用本片字号和描边复核字高、字距和缺口，尤其注意小字的细横、排线与括号内侧。相邻帧里缺口和弧线始终跟着同一笔画时，用静态字形。整行移动或局部撕裂另做演出。

## 特效字样

![按各片用字试排的七类派生字形](samples/derived.png)

同一类里的片名标识不同字集。**每个字体角色要覆盖分给它的全部文字**，相同角色名也可能指向不同底字。各款的字集与来源见[派生记录](SOURCES.md#派生字体)。

| 画面特征 | 选字与调整 | 可对照的设计 |
| --- | --- | --- |
| 粗圆笔画内有弧线，收笔带排线 | `speed` 以资源圆体 Heavy 为底。留出排线间隙，JAPAN 单独绘过，其他拉丁字母须另查。 | [赏枫 1-s89](../production/momijigari/design/events-mountain.toml) |
| 粗笔强调词，折角和收笔不规则 | `brush-yozai` 逐字改绘「奇葩队员」。大字要留住「葩」的内部空隙。 | [赏枫 1-s216b](../production/momijigari/design/events-tasting.toml) |
| 手写字整笔轻弯，粗细相近 | `ripple-yozai` 从悠哉体弯曲笔画，同字重复时波形固定。 | [失踪主播 1-s5](../production/shissou/design/events-a.toml) |
| 波形中仍有横细竖粗的对比 | `ripple-fengyasong` 先收圆风雅宋笔端、调粗细，再弯曲。 | [赏枫 1-s158b](../production/momijigari/design/events-hunt.toml) |
| 字身直立，细横两端有菱角 | `diamond` 先加强风雅宋的细横，再装饰笔端。看「喜」「型」的横画，避免厚描边吞掉尖角。 | [信号灯 1-s16](../production/shingouki/design/events-a.toml) · [工厂夜景 lock](../production/koujouyakei/design/events-notes.toml) |
| 明朝体笔画破损，有不规则缺口 | `fracture` 先试源界明朝，再查已有子集。含引号、括号时看内侧留白，混排时看西文字高。 | [银泽 a044](../production/ginzawa/design/events-a.toml) · [幸福药 1-s36](../production/shiawase/design/events-a.toml) |
| 单字像受热扭曲，边缘有缺口 | `melt` 用思源宋体 Heavy 做固定切口和起伏，目前只有「烫」及空格。 | [信号灯 1-s212](../production/shingouki/design/events-c.toml) |

## 基础字样

![圆体、宋体、源界明朝和手写字对照](samples/base.png)

| 原画用途 | 先试哪一款 | 现成角色配置 |
| --- | --- | --- |
| 胖圆口播、较轻的圆体旁注 | 资源圆体 Heavy／Bold。两者的家族名和 `bold` 设置不同。 | [幸福药的 round、round_bold](../production/shiawase/design/fonts.toml) |
| 明朝大标题、清秀的装饰字 | 思源宋体 Heavy 的竖画更厚，风雅宋更修长。原字有剥落时试源界明朝。 | [赏枫的 mincho、display、fracture](../production/momijigari/design/fonts.toml) |
| 气泡细字、记号笔、毛笔、俏皮短句 | 依次试悠哉体、龙珠体、马善政楷书、站酷快乐体。注意起收笔和重心。 | [初配信的 casual、marker、brush](../production/hatsuhaishin/design/fonts.toml) · [幸福药的 playful](../production/shiawase/design/fonts.toml) |
| 日文审阅轨、日文专名 | 日文思源黑体 Bold，使用日文字形。 | [赏枫的 ja](../production/momijigari/design/fonts.toml) |
| 宋体注释、提示框正文 | 简体思源宋体 Regular，需加重时用 Bold。 | [工厂夜景的 serif_regular 和 serif_bold](../production/koujouyakei/design/fonts.toml) |
| 推文、界面、批注和等宽文字 | 按需准备[本机字面](local-fonts.toml)。推文正文先看 MiSans Regular，区分 Normal、Light 和 Bold。 | [失踪主播的 MiSans 与宋体](../production/shissou/design/fonts.toml) · [银泽的 hand、mono、ja](../production/ginzawa/design/fonts.toml) |

## 新片缺字怎么办

先看是否只需换用同效果的另一份子集。仍缺字时，把对应配方段和所需子表放进本片 `research/fonts/recipe.toml`，设置 `directory`，从本片 `forge.toml` 的 `research` 引用。给新字集取独立的 `family`，保留源字体和许可字段。

| 复用方法 | 取字依据 | Forge 命令与配方 |
| --- | --- | --- |
| 裂纹、融化 | 在 `[[fracture.jobs]]` 的 `text` 写本片所需字符。裂纹用源界明朝，有缺字或空轮廓时按配方从思源宋体 Heavy 补字。融化设 `melt = true`。 | `research-fracture` · [信号灯](../production/shingouki/research/fonts/recipe.toml) |
| 菱形收笔 | `[diamond]` 下的 `events` 选本片事件 ID，从译文取字。 | `research-diamond` · [工厂夜景](../production/koujouyakei/research/fonts/recipe.toml) |
| 手写波形 | `[ripple]` 下的 `role` 选已配置的字体角色，包含补充字幕和混排中该角色的部分。 | `research-ripple` · [失踪主播](../production/shissou/research/fonts/recipe.toml) |
| 宋体波形、粗笔手绘、排线粗圆 | 按赏枫的[字形记录](SOURCES.md#派生字体)比对底字与笔端，新增字需另行设计。 | 无通用生成配方 |

在仓库根目录运行对应命令，候选文件写入配方指定的 `directory` 下的 `derived/`。例如给失踪主播片的手写波形字扩字时，运行以下命令。

```sh
uv run --locked python tools/forge/forge.py --config production/shissou/forge.toml research-ripple
```

先在本片试排，采纳后将字体、同名 JSON 和适用许可放入 `fonts/derived/<效果>/`，更新工程引用、[来源](SOURCES.md)和[字样表](specimens.toml)。保留其他工程引用的文件。
