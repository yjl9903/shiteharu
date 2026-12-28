"""Reflow source-atlas triplets into three events per contact sheet."""
from pathlib import Path
import json
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parents[2]
atlas = root / "frames/style-a-triplets"
entries = json.loads((atlas / "index.json").read_bytes())["windows"]
for offset in range(0, len(entries), 9):
    batch = entries[offset:offset + 9]
    sheet = Image.new("RGB", (1920, 386 * ((len(batch) + 2) // 3)), "#222222")
    draw = ImageDraw.Draw(sheet)
    for index, entry in enumerate(batch):
        frame = entry["frames"][0]
        x, y = index % 3 * 640, index // 3 * 386
        with Image.open(root / frame["file"]) as im:
            sheet.paste(im, (x, y + 26))
        draw.text((x + 4, y + 4), f"a{(offset + index) // 3 + 1:03} {('first', 'mid', 'last')[index % 3]} {frame['pts']:.6f}s", fill="white", font_size=17)
    sheet.save(atlas / f"contact-{offset // 9:03}.jpg", quality=95)
