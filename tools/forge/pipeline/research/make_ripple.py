"""Draw the captions that use gently bent strokes."""
from math import ceil, dist, sin, tau
import json
import shutil

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.basePen import BasePen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

from captions import font_runs
from ..paths import path, research
from ..subtitles.build import load


class RipplePen(BasePen):
    """Subdivide even straight edges before mapping the ink into the curved field."""
    def __init__(self, glyphs, target, units, char):
        super().__init__(glyphs)
        self.target = target
        self.units = units
        self.phase = (ord(char) * 0.61803398875 % 1) * tau

    def warp(self, point):
        x, y = (v / self.units for v in point)
        phase = self.phase
        dx = .041 * sin(tau * (.97*y + .18*x) + phase) + .020 * sin(tau * (1.49*y - .29*x) - .7*phase)
        dy = .022 * sin(tau * (.80*x + .22*y) - phase) + .011 * sin(tau * (1.52*x - .18*y) + phase)
        return (round(1000*(x+dx)), round(1000*(y+dy)))

    def _moveTo(self, point):
        self.first = point
        self.target.moveTo(self.warp(point))

    def curve(self, *points):
        points = (self._getCurrentPoint(), *points)
        length = sum(dist(a,b) for a,b in zip(points,points[1:]))
        count = max(1, ceil(length / (self.units * .07)))

        def at(t):
            coords = points
            while len(coords) > 1:
                coords = [tuple(a + (b-a)*t for a,b in zip(u,v)) for u,v in zip(coords,coords[1:])]
            return self.warp(coords[0])

        start = at(0)
        for i in range(count):
            middle, end = at((i+.5)/count), at((i+1)/count)
            control = tuple(round(2*m-(a+b)/2) for a,m,b in zip(start,middle,end))
            self.target.qCurveTo(control,end)
            start = end

    _lineTo = curve
    _qCurveToOne = curve
    _curveToOne = curve

    def _closePath(self):
        if self._getCurrentPoint() != self.first:
            self.curve(self.first)
        self.target.closePath()

    def _endPath(self):
        self.target.endPath()


def main():
    recipe = research()
    job = recipe['ripple']
    family = job['family']
    license_file = path(job['license'])
    events, fonts = load()
    phrases = {}
    for event in events:
        if event.get('source_only'):
            continue
        text = ''.join(run['text'] for run in font_runs(event['zh'], event, fonts, event['id'])
                       if run['font_role'] == job['role'])
        if text:
            phrases[event['id']] = text
    coverage = ''.join(phrases.values()).replace('\n', '')
    if not coverage.strip():
        raise ValueError(f"No caption text for ripple role {job['role']!r}")
    letters = sorted(set(coverage))
    glyphs = {'.notdef': TTGlyphPen(None).glyph()}
    widths = {'.notdef': (500, 0)}
    cmap = {}
    with TTFont(path(job['source'])) as source:
        units = source['head'].unitsPerEm
        original = source.getGlyphSet()
        source_family = source['name'].getDebugName(1)
        mapping = source.getBestCmap()
        for char in letters:
            name = mapping.get(ord(char))
            if not name:
                raise ValueError(f'Missing source glyph for {char!r} in {source_family}')
            target = TTGlyphPen(None)
            original[name].draw(RipplePen(original, target, units, char))
            result = target.glyph()
            if not char.isspace() and not result.numberOfContours:
                raise ValueError(f'Empty source glyph for {char!r} in {source_family}')
            result.recalcBounds(None)
            key = f'uni{ord(char):04X}'
            glyphs[key] = result
            cmap[ord(char)] = key
            widths[key] = (round(original[name].width*1000/units), getattr(result,'xMin',0))
        copyright_text = source['name'].getDebugName(0) or ''
    builder = FontBuilder(1000, isTTF=True)
    builder.setupGlyphOrder(list(glyphs))
    builder.setupCharacterMap(cmap)
    builder.setupGlyf(glyphs)
    builder.setupHorizontalMetrics(widths)
    builder.setupHorizontalHeader(ascent=900, descent=-150)
    builder.setupOS2(sTypoAscender=900, sTypoDescender=-150, usWinAscent=1000, usWinDescent=200)
    builder.setupNameTable(dict(familyName=family,styleName='Regular',fullName=family,
                                psName=family,uniqueFontIdentifier=family+' Regular 1',
                                copyright=copyright_text,licenseDescription='SIL Open Font License 1.1'))
    builder.setupPost()
    builder.setupMaxp()
    builder.font.recalcTimestamp = False
    builder.font['head'].created = builder.font['head'].modified = 2082844800
    output = path(recipe['directory']) / 'derived'
    output.mkdir(exist_ok=True)
    shutil.copyfile(license_file, output / 'OFL.txt')
    builder.save(output / (family + '.ttf'))
    record = dict(family=family, source_family=source_family, license='OFL.txt',
                  events=list(phrases), coverage=coverage,
                  adaptation='按字符固定波形相位，分段弯曲笔画轮廓。')
    (output / (family + '.json')).write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(f'Built {family} with {len(letters)} characters from {len(phrases)} captions.')


if __name__ == '__main__':
    main()
