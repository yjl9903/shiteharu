# 本片碎裂衬线字库

`recipe.toml` 保存本片实际字幕所需的有限字集，使用共享 Forge 的 `research-fracture` 生成。字体角色为 `fracture`，文件为 `research/fonts/derived/HatsuhaishinFractureSC.ttf`。

从仓库根目录重建：

```sh
UV_CACHE_DIR=.cache/uv uv run --locked python tools/forge/forge.py --config production/hatsuhaishin/forge.toml research-fracture
UV_CACHE_DIR=.cache/uv uv run --locked python tools/forge/forge.py --config production/hatsuhaishin/forge.toml fonts-prepare
```

源轮廓使用仓库共享的 Genkai Mincho 与思源宋体简体中文 Heavy，来源与许可见 [共享索引](../../../../fonts/SOURCES.md)。Genkai Mincho 缺少的简体中文字形由思源宋体进行固定随机种子的静态切割；逐字来源写入派生同名JSON。它复现所观察到的碎裂衬线类别，不代表鉴定出原视频的确切字体，也不提供未用字符的覆盖。

生成的字体可从配方和共享源轮廓重建，不依赖系统字体或缓存。生成配方、共享源轮廓和 OFL 许可随仓库保存，派生 TTF 在本地生成。若实际字幕更改，先更新配方中的必要字集，再重建并进行字形审计。
