# 初配信裂纹字

`fracture` 直接使用 [HatsuhaishinFractureSC](../../../../fonts/derived/fracture/HatsuhaishinFractureSC.ttf)。[逐字记录](../../../../fonts/derived/fracture/HatsuhaishinFractureSC.json)区分源界明朝原字和思源宋体 Heavy 的固定裂纹补字。

修改字集时更新[配方](recipe.toml)的 `text`，在仓库根目录运行以下命令。检查生成的候选字形后再采纳。

```sh
uv run --locked python tools/forge/forge.py --config production/hatsuhaishin/forge.toml research-fracture
```
