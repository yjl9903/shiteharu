"""在选定工程前，用共享字体试排一句字幕。"""
import argparse
import sys
from pathlib import Path
import tomllib

from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FONTS = ROOT / 'fonts'


def missing_chars(font, text):
    """Some fonts map simplified characters to empty outlines."""
    cmap = font.getBestCmap()
    glyphs = font.getGlyphSet()
    missing = []
    for char in dict.fromkeys(text):
        glyph = cmap.get(ord(char))
        if not glyph:
            missing.append(char)
        elif not char.isspace():
            pen = BoundsPen(glyphs)
            glyphs[glyph].draw(pen)
            if pen.bounds is None:
                missing.append(char)
    return ''.join(missing)


def candidates(entries, text):
    for file, spec in entries.items():
        phrase = text or spec['text']
        with TTFont(FONTS / file, lazy=True) as face:
            family = face['name'].getDebugName(1)
            missing = missing_chars(face, phrase)
        if missing:
            if not text:
                raise ValueError(f'{file} 样张缺字 {missing!r}')
            print(f'缺字 {missing!r}  {family}')
        else:
            print(f'可用  {family}  ../../fonts/{file}')
            yield spec['label'], family, FONTS / file, phrase


def draw_sheet(rows, label_file, output):
    width, height = 1480, 138
    image = Image.new('RGB', (width, height * len(rows)), '#19212b')
    draw = ImageDraw.Draw(image)
    title = ImageFont.truetype(label_file, 32)
    detail = ImageFont.truetype(label_file, 23)
    for i, (label, family, file, text) in enumerate(rows):
        y = i * height
        if i:
            draw.line((32, y, width - 32, y), fill='#394451', width=2)
        draw.text((34, y + 46), label, font=title, anchor='lm', fill='#81dfcc')
        draw.text((34, y + 90), family, font=detail, anchor='lm', fill='#c8d3df')
        font = ImageFont.truetype(file, 88)
        left, top, right, bottom = font.getbbox(text)
        ink = Image.new('L', (right - left, bottom - top))
        ImageDraw.Draw(ink).text((-left, -top), text, font=font, fill=255)
        ink.thumbnail((width - 464, height - 28), Image.Resampling.LANCZOS)
        top = y + (height - ink.height) // 2
        image.paste('#ffffff', (430, top, 430 + ink.width, top + ink.height), ink)
    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('text', nargs='?', help='单行试排文字，省略时使用字样表中的示例')
    text = parser.parse_args().text
    if text is not None and (not text.strip() or text.splitlines() != [text]):
        parser.error('请提供一行非空字幕')
    spec = tomllib.loads((FONTS / 'specimens.toml').read_text(encoding='utf-8-sig'))
    pages = {'base': spec['base'], 'derived': spec['derived']}
    if text:
        pages = {'preview': spec['base'] | spec['derived']}
    for name, entries in pages.items():
        rows = list(candidates(entries, text))
        if not rows:
            raise SystemExit('没有完整覆盖的字体，未生成试排图')
        output = ROOT / '.cache/font-sheet' / f'{name}.png'
        draw_sheet(rows, FONTS / spec['label_font'], output)
        print(output.relative_to(ROOT))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
    main()
