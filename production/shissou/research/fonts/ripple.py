"""Draw the captions that use gently bent strokes."""
from math import ceil, dist, sin, tau
from pathlib import Path
import shutil
import tomllib

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.basePen import BasePen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

PROJECT = Path(__file__).resolve().parents[2]
FONTS = PROJECT.parents[1] / 'fonts'
FAMILY = 'ShissouRippleSC'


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
    timeline = tomllib.loads((PROJECT/'translation/work/segments.toml').read_text())['segments']
    captions = {s['id']: s['zh'] for s in timeline}
    phrases = []
    for design in sorted((PROJECT/'design').glob('events-*.toml')):
        for event in tomllib.loads(design.read_text())['events']:
            if event.get('font_role') == 'ripple':
                phrases.append(event['text_zh'] if event.get('supplemental') else captions[event['id']])
    letters = sorted(set(''.join(phrases)))
    glyphs = {'.notdef': TTGlyphPen(None).glyph()}
    widths = {'.notdef': (500, 0)}
    cmap = {}
    with TTFont(FONTS/'casual/Yozai-Regular.ttf') as source:
        units = source['head'].unitsPerEm
        original = source.getGlyphSet()
        for char in letters:
            name = source.getBestCmap()[ord(char)]
            target = TTGlyphPen(None)
            original[name].draw(RipplePen(original, target, units, char))
            result = target.glyph()
            result.recalcBounds(None)
            key = f'uni{ord(char):04X}'
            glyphs[key] = result
            cmap[ord(char)] = key
            widths[key] = (round(original[name].width*1000/units), getattr(result,'xMin',0))
        copyright_text = source['name'].getDebugName(0)
    builder = FontBuilder(1000, isTTF=True)
    builder.setupGlyphOrder(list(glyphs))
    builder.setupCharacterMap(cmap)
    builder.setupGlyf(glyphs)
    builder.setupHorizontalMetrics(widths)
    builder.setupHorizontalHeader(ascent=900, descent=-150)
    builder.setupOS2(sTypoAscender=900, sTypoDescender=-150, usWinAscent=1000, usWinDescent=200)
    builder.setupNameTable(dict(familyName=FAMILY,styleName='Regular',fullName=FAMILY,
                                psName=FAMILY,uniqueFontIdentifier=FAMILY+' Regular 1',
                                copyright=copyright_text,licenseDescription='SIL Open Font License 1.1'))
    builder.setupPost()
    builder.setupMaxp()
    builder.font.recalcTimestamp = False
    builder.font['head'].created = builder.font['head'].modified = 2082844800
    output = FONTS / 'shissou-ripple'
    output.mkdir(exist_ok=True)
    builder.save(output/(FAMILY+'.ttf'))
    shutil.copyfile(FONTS/'casual/OFL.txt', output/'OFL.txt')


if __name__ == '__main__':
    main()
