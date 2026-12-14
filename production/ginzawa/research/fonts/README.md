# 银泽破损字幕字形

正式字库直接使用 [GinzawaFractureSC](../../../../fonts/derived/fracture/GinzawaFractureSC.ttf)。需要修改字集或字形时，更新 `recipe.toml` 后从仓库根目录运行：

```sh
uv run --locked python tools/forge/forge.py --config production/ginzawa/forge.toml research-fracture
```

源界明朝已有的字形保留其原有剥落结构；不覆盖的简体字使用思源宋体 Heavy 加固定种子的裂纹。字体家族另命名为 `GinzawaFractureSC`，不声称已识别原作者字体。[逐字记录](../../../../fonts/derived/fracture/GinzawaFractureSC.json)随正式字库保存。生成候选后需检查并显式采纳。

源字体已保存在共享字体目录。对照候选位于本地 `frames/fracture-proposal/`，采用的字体与位置以 `design/fonts.toml` 和 `design/events-*.toml` 为准（相对工程根目录）。
