# 茄子朗读字幕

[双语工作稿](../translation/work/segments.toml)以原声音轨的秒数定时。画布 1920×1080，原点在左上角。[字体](fonts.toml)中的 body 是资源圆体 Heavy，round_bold 是资源圆体 Bold，jp 是日文审阅轨用的思源黑体。

- [默认口播](defaults.toml)固定在人物胸口以下，白字黑边，日文在上、中文在下。上行 `source_line` 用 Bold，下行用 Heavy。两行共用工作稿的起止时间。以音频定时的条目标为 `audio-aligned`。
- [片头和片尾](cards.toml)沿用画面已有的日文，在下方加中文。片头左齐，片尾居中。取帧窗口见[字卡取帧计划](../research/cards.toml)。[译注](notes.toml)在双语口播上方用小一号圆体，随读到的词出现。
- 开场四拍和数完 300 只后的[逐词显示](repetitions.toml)用工作稿 ID 关联。两种语言各按半角空格分词，`word_reveal_ms` 记录每个词相对句首的毫秒数。「ナスビ」或「ナス」与「茄子」同步出现。改词数或调整句首后须复核这组时间。
- 片尾转黑后口播仍在继续，最后三组字色逐组变暗，末组随尾音淡出。
