# 圣诞蛋糕半价部演出

[双语工作稿](../translation/work/segments.toml)的 `id` 对应各场景的 `[[events]]`。未单列的口播沿用[默认样式](defaults.toml)。独立定时的画内文字设置 `supplemental = true` 并填写 `start`、`end`、`text_ja` 和 `text_zh`。时间单位为秒，局部动效的毫秒数相对事件起点。

## 布局与字形

- 1920×1080 画面以左上角为原点。`source_boxes` 按左、上、右、下标出避让范围。普通口播贴近日文上方居中。三次「嗯——」和紧接的「原价」成对移顶，第三次放大。试吃特写大字避开眼睛，烤鸡和牛奶给右边的半价贴纸留空。
- [字体角色](fonts.toml)中 `round` 用于日常口播，`mincho` 用于明朝体强调，`brush` 用于手写大字，`hand` 用于手写旁注，`bold` 和 `sans` 用于角标、图表和帖文。`fracture` 和 `diamond` 分别表现静态破损和菱形收笔，[字集配方](../research/fonts/recipe.toml)按本片台词取字。`calligraphy` 用于「直接啃吧」「忘了蛋糕啥味部」等[手绘粗笔字](../../../fonts/derived/brush/HangakubuBrushSC.json)。
- 中文观众能直接读懂的原画文字（如「不買」「飲料」「結果！」）用 `source_only` 保留，不再叠加译文。[开场](events-opening.toml)的「カキク」与箭头也保留原画。账单逐项跟随口播译出，保留人物遮住部分底账的构图。

## 画内文字与动效

- [论坛](events-board.toml)用 `slide_keyframes` 同步标题和底板。滚动时先保持当前帧坐标，再移至下一帧，避免百分之一秒的 ASS 时间量化使底板提前。推近后沿用原行译文，保留回复数与表情。均价图切近时撤下图题，放大估价并对齐虚线终点。
- [巡店角标](events-shops.toml)和[深夜清单](events-list.toml)用 `shop` 粗黑体，按原片时间数字的上下边缘对齐。[回放角标](events-echo.toml)按内框缩放，保留灰度。巡店近景中的大字贴近日文，给说话时的嘴部留空。22 点全家的角标与「落下了帷幕」逐段调暗字色，底板保持不透明，切黑时一起撤下。
- [推文和回帖](events-posts.toml)仅覆盖正文区域。[票券、旁注和口播补充](events-notes.toml)各自定时。
- [晚宴](events-dinner.toml)用 `wipe` 跟随晴空塔和筷子的揭字。[乌鸦段](events-crows.toml)保留音量提示，第一轮叫完才淡入自评。[回放](events-replay.toml)按切点放大，干扰带跟随雪花。第三次推近前，保留五帧地图句和一帧原价句的局部回闪。[试吃](events-tasting.toml)的「真好吃啊」随合盖渐隐。

[口播](../research/dialogue.toml)、[巡店](../research/shops.toml)和[插入画面](../research/inserts.toml)的取帧计划以 `centers` 标记切点，查看切换前后两帧。口播补充以原声为准。
