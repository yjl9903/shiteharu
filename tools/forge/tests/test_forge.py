"""Independent project, relocated checkout and real FFmpeg regression coverage."""
import importlib.util
import json
import tomllib
import tomlkit
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

TOOL = Path(__file__).resolve().parents[1]
FIXTURE = TOOL / 'tests/fixtures/portable'
sys.path.insert(0, str(TOOL))
import forge
sys.path.insert(0, str(TOOL.parent))
from ffmpeg_args import ass_filter, media_path


def write_data(path, value):
    path.write_text(tomlkit.dumps(value) if path.suffix == '.toml' else json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def copy_tool(target):
    for folder in (TOOL, TOOL.parent / 'captions'):
        shutil.copytree(folder, target.parent / folder.name, ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copyfile(TOOL.parent / 'ffmpeg_args.py', target.parent / 'ffmpeg_args.py')


def create_font(target):
    from fontTools.fontBuilder import FontBuilder
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    target.parent.mkdir(parents=True, exist_ok=True)
    names = ['.notdef', 'space', 'A', 'B']
    glyphs = {}
    for name in names:
        pen = TTGlyphPen(None)
        if name != 'space':
            pen.moveTo((100, 0)); pen.lineTo((500, 0)); pen.lineTo((500, 700)); pen.lineTo((100, 700)); pen.closePath()
        glyphs[name] = pen.glyph()
    font = FontBuilder(1000, isTTF=True)
    font.setupGlyphOrder(names); font.setupCharacterMap({32:'space', 65:'A', 66:'B'})
    font.setupGlyf(glyphs); font.setupHorizontalMetrics({n:(600, 0) for n in names})
    font.setupHorizontalHeader(ascent=800, descent=-200)
    font.setupNameTable({'familyName':'ForgeFixture', 'styleName':'Regular', 'uniqueFontIdentifier':'ForgeFixture', 'fullName':'ForgeFixture', 'psName':'ForgeFixture', 'version':'Version 1.0'})
    font.setupOS2(); font.setupPost(); font.setupMaxp(); font.save(target)


class ForgeTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='forge portable ')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.project = self.root / 'project'
        shutil.copytree(FIXTURE, self.project)
        self.config = self.project / 'forge.toml'

    def command(self, *args, tool=TOOL, cwd=None, success=True):
        result = subprocess.run([sys.executable, str(tool / 'forge.py'), '--config', str(self.config), *args],
                                cwd=cwd or self.root, encoding='utf-8', capture_output=True)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
        return result

    def test_help_and_bad_args_never_load_mutating_modules(self):
        with patch.object(forge.runpy, 'run_module') as module, patch('sys.stdout'), patch('sys.stderr'):
            for command in forge.COMMANDS:
                with self.assertRaises(SystemExit) as caught:
                    forge.main(['--config', 'missing.toml', command, '--help'])
                self.assertEqual(caught.exception.code, 0)
            for args in (['render', 'invalid'], ['fonts-merge', '--unknown'], ['boundary']):
                with self.assertRaises(SystemExit) as caught:
                    forge.main(['--config', 'missing.toml', *args])
                self.assertEqual(caught.exception.code, 2)
        module.assert_not_called()

    def test_second_project_builds_in_relocated_tool_and_any_cwd(self):
        relocated = self.root / 'checkout/tools/forge'
        copy_tool(relocated)
        for cwd, name, tool in [(self.root,'first',TOOL),(self.project,'second',relocated)]:
            self.command('build', '--output', name, cwd=cwd, tool=tool)
        first = {p.name:p.read_bytes() for p in (self.project/'first').iterdir()}
        self.assertEqual(first, {p.name:p.read_bytes() for p in (self.project/'second').iterdir()})
        self.assertEqual(set(first), {'translated.ass','source.ass','source.srt','translated.srt'})
        text = first['translated.ass'].decode()
        self.assertIn('PlayResX: 320',text); self.assertIn('PlayResY: 240',text)
        self.assertIn(',320,',text)  # distress clipping uses the configured canvas
        self.assertIn('00:00:01,000 --> 00:00:02,000\nA',first['translated.srt'].decode())
        self.assertNotIn('shingouki',text)

    def test_windows_toml_edits_preserve_subtitle_bytes(self):
        self.command('build', '--output', 'reference')
        rows = json.loads((self.project/'timeline.json').read_bytes())
        config = tomllib.loads(self.config.read_text(encoding='utf-8'))
        config.update(timeline='timeline.toml', collection='rows')
        write_data(self.config, config)
        write_data(self.project/'timeline.toml', {'rows': rows})
        for path in self.project.glob('*.toml'):
            path.write_text(path.read_text(encoding='utf-8'), encoding='utf-8-sig', newline='\r\n')
        self.command('build', '--output', 'rebuilt')
        for expected in (self.project/'reference').iterdir():
            self.assertEqual(expected.read_bytes(), (self.project/'rebuilt'/expected.name).read_bytes())

    def test_unicode_export_and_preview_plan(self):
        config = tomllib.loads(self.config.read_text(encoding='utf-8'))
        config['media'] = '素材/原片 [01].mp4'
        write_data(self.config, config)
        source = self.project / config['media']
        source.parent.mkdir()
        source.touch()
        create_font(self.project / 'fonts/fixture.ttf')
        rows = json.loads((self.project / 'timeline.json').read_bytes())
        rows[0].update(source='春だ！', translation='春天到了🌸')
        write_data(self.project / 'timeline.json', rows)
        self.command('build', '--output', '字幕 [01]')
        for file in (self.project / '字幕 [01]').iterdir():
            raw = file.read_bytes()
            self.assertNotIn(b'\r', raw)
            self.assertIn(rows[0]['source' if file.stem == 'source' else 'translation'], raw.decode())
        plan = json.loads(self.command('preview-plan').stdout)
        self.assertEqual(plan['events'][0]['text'], rows[0]['translation'])
        self.assertEqual(plan['source'], config['media'])
        for field in ('ass', 'fontsdir'):
            self.assertTrue(plan[field].startswith('.cache/render-inputs/'))
            self.assertNotIn('\\', plan[field])

    def test_missing_input_and_bad_timing_publish_nothing(self):
        (self.project/'timeline.json').unlink()
        self.command('build',success=False)
        self.assertFalse((self.project/'output').exists())
        shutil.copy2(FIXTURE/'timeline.json',self.project/'timeline.json')
        events=json.loads((self.project/'timeline.json').read_bytes());events[1]['end']=3
        write_data(self.project/'timeline.json',events)
        self.command('build',success=False)
        self.assertFalse((self.project/'output').exists())
        self.command('research-propose',success=False)
        self.assertFalse((self.project/'research').exists())

    def test_source_only_omits_translated_tracks_and_preserves_source(self):
        timeline=(self.project/'timeline.json').read_bytes()
        events=tomllib.loads((self.project/'events.toml').read_text(encoding='utf-8'))
        events['events'].append({'id':'first','source_only':True})
        write_data(self.project/'events.toml',events)
        self.command('build')
        out=self.project/'output'
        self.assertNotIn(',first,',(out/'translated.ass').read_text(encoding='utf-8'))
        self.assertIn(',second,',(out/'translated.ass').read_text(encoding='utf-8'))
        self.assertIn(',first,',(out/'source.ass').read_text(encoding='utf-8'))
        self.assertIn('00:00:00,000 --> 00:00:01,000',(out/'source.srt').read_text(encoding='utf-8'))
        translated=(out/'translated.srt').read_text(encoding='utf-8')
        self.assertNotIn('00:00:00,000 --> 00:00:01,000',translated)
        self.assertTrue(translated.startswith('1\n00:00:01,000'))
        self.assertEqual(timeline,(self.project/'timeline.json').read_bytes())
        events['events'][-1]['source_only']='true'
        write_data(self.project/'events.toml',events)
        self.command('build',success=False)

    def test_migration_preflight_rejects_missing_changed_and_external_inputs(self):
        from fontTools.ttLib import TTFont
        checkout = self.root / 'checkout'
        tool = checkout / 'tools/forge'
        copy_tool(tool)
        self.project = checkout / 'production/portable'
        shutil.copytree(FIXTURE, self.project)
        self.config = self.project / 'forge.toml'
        local = checkout / 'fonts/local/fixture.ttf'
        local.parent.mkdir(parents=True)
        create_font(local)
        write_data(checkout / 'fonts/local-fonts.toml', {'fonts': [{
            'file': local.name, 'version': 'Version 1.0', 'postscript_names': ['ForgeFixture']}]})
        write_data(self.project / 'fonts.toml', {'plain': {
            'file': '../../fonts/local/fixture.ttf', 'family': 'Fixture'}})
        write_data(self.project/'events.toml', {'events': [
            {'id': 'first', 'backplate': {'width': 40, 'height': 25, 'color': 'FFFFFF', 'stencil': 'plate.toml'}}]})
        result = self.command('check-inputs', '--no-media', tool=tool, success=False)
        self.assertIn('plate.toml: missing input', result.stdout)
        write_data(self.project/'plate.toml', {'fills': [{'color': 'FFFFFF', 'drawing': 'm 0 0 l 40 0 40 25 0 25'}]})
        self.command('check-inputs', '--no-media', tool=tool)
        config = tomllib.loads(self.config.read_text(encoding='utf-8'))
        config['research'] = 'recipe.toml'
        write_data(self.config, config)
        write_data(self.project / 'recipe.toml', {'ripple': {
            'source': '../../fonts/local/fixture.ttf', 'license': 'OFL.txt'}})
        result = self.command('check-inputs', '--no-media', tool=tool, success=False)
        self.assertIn('OFL.txt: missing input', result.stdout)
        (self.project / 'OFL.txt').write_text('fixture license', encoding='utf-8')
        self.command('check-inputs', '--no-media', tool=tool)
        with TTFont(local) as fixture:
            for name in fixture['name'].names:
                if name.nameID == 6:
                    name.string = 'DifferentFace'
            fixture.save(local)
        result = self.command('check-inputs', '--no-media', tool=tool, success=False)
        self.assertIn('font face or version mismatch', result.stdout)
        local.unlink()
        result = self.command('check-inputs', '--no-media', tool=tool, success=False)
        self.assertIn('missing input', result.stdout)
        external = self.root / 'external.ttf'
        external.write_bytes(b'font identity')
        try:
            local.symlink_to(external)
        except OSError as exc:
            if getattr(exc, 'winerror', None) != 1314:
                raise
            # Windows without symlink privileges can still exercise the repository boundary.
            write_data(self.project/'fonts.toml', {'plain': {'file': '../../../external.ttf'}})
        result = self.command('check-inputs', '--no-media', tool=tool, success=False)
        self.assertIn('outside repository', result.stdout)
        self.assertFalse((self.project / 'output').exists())

    def test_trial_keeps_project_fonts_and_isolates_outputs(self):
        checkout = self.root / 'checkout'
        tool = checkout / 'tools/forge'
        copy_tool(tool)
        self.project = checkout / 'production/portable'
        shutil.copytree(FIXTURE, self.project)
        self.config = self.project / 'forge.toml'
        config = tomllib.loads(self.config.read_text(encoding='utf-8'))
        config.pop('media')
        config.update(media_session='session.toml', fonts='design/fonts.toml',
                      defaults='design/defaults.toml', overlays=['design/events.toml'], clips='design/clips.toml')
        write_data(self.config, config)
        (self.project/'design').mkdir()
        for name in ('defaults.toml', 'events.toml', 'clips.toml'):
            shutil.copyfile(FIXTURE/name, self.project/'design'/name)
        write_data(self.project/'preview.toml', {'version': 1, 'media': {'rendered': 'old.mp4'}})
        write_data(self.project/'session.toml', {'input': {'media': '../../downloads/input.mp4'}})
        shutil.copyfile(FIXTURE/'fonts.toml', self.project/'design/fonts.toml')
        original = {p: p.read_bytes() for p in self.project.rglob('*.toml')}
        self.command('prepare-trial', tool=tool, success=False)
        candidate = checkout / 'downloads/reacquired/input.mp4'
        candidate.parent.mkdir(parents=True)
        candidate.touch()
        result = self.command('prepare-trial', tool=tool)
        trial = checkout / result.stdout.splitlines()[-1]
        self.assertEqual(trial.parent, checkout/'.cache')
        trial_config = tomllib.loads((trial/'forge.toml').read_text(encoding='utf-8'))
        self.assertEqual(trial_config['render'], config['render'])
        self.assertNotIn('media_session', trial_config)
        # macOS can expose the same temporary directory under two path prefixes.
        self.assertTrue((trial/trial_config['media']).samefile(candidate))
        self.assertEqual((trial/'design/fonts.toml').read_bytes(), (FIXTURE/'fonts.toml').read_bytes())
        self.config = trial / 'forge.toml'
        self.command('build', tool=tool)
        self.assertTrue((trial/'trial-output/translated.ass').exists())
        self.assertTrue(all(p.read_bytes() == raw for p, raw in original.items()))
        self.assertFalse((self.project/'output').exists())

    def test_font_sheet_excludes_missing_and_blank_glyphs(self):
        from fontTools.ttLib import TTFont
        import font_sheet
        source = self.project / 'fixture.ttf'
        create_font(source)
        with TTFont(source) as font:
            font['glyf']['B'] = font['glyf']['space']
            self.assertEqual(font_sheet.missing_chars(font, 'A BBC'), 'BC')
        with patch.object(font_sheet, 'FONTS', self.project), patch('sys.stdout'):
            entries = {'fixture.ttf': {'label': 'Fixture', 'text': 'A'}}
            self.assertFalse(list(font_sheet.candidates(entries, 'AC')))
            rows = list(font_sheet.candidates(entries, None))
            self.assertEqual(rows, [('Fixture', 'ForgeFixture', source, 'A')])
            font_sheet.draw_sheet(rows, source, self.project / 'proof.png')
            self.assertTrue((self.project / 'proof.png').is_file())

    def test_ripple_uses_only_requested_runs_and_supplemental_captions(self):
        from fontTools.ttLib import TTFont
        source = self.project / 'fonts/fixture.ttf'
        create_font(source)
        config = tomllib.loads(self.config.read_text(encoding='utf-8'))
        config['research'] = 'recipe.toml'
        write_data(self.config, config)
        write_data(self.project / 'recipe.toml', {'directory': 'research', 'ripple': {
            'source': 'fonts/fixture.ttf', 'license': 'fonts/OFL.txt',
            'family': 'FixtureRipple', 'role': 'wave'}})
        fonts = tomllib.loads((self.project / 'fonts.toml').read_text(encoding='utf-8'))
        fonts['wave'] = fonts['plain']
        write_data(self.project / 'fonts.toml', fonts)
        rows = json.loads((self.project / 'timeline.json').read_bytes())
        rows[0]['translation'] = 'CA'
        write_data(self.project / 'timeline.json', rows)
        events = [{'id': 'first', 'text_runs': [{'length': 1}, {'length': 1, 'font_role': 'wave'}]},
                  {'id': 'second', 'source_only': True, 'font_role': 'wave'},
                  {'id': 'extra', 'supplemental': True, 'start': 1, 'end': 2,
                   'text_ja': 'A', 'text_zh': 'B', 'font_role': 'wave'}]
        write_data(self.project / 'events.toml', {'events': events})
        (source.parent / 'OFL.txt').write_text('fixture license', encoding='utf-8')
        self.command('research-ripple')
        output = self.project / 'research/derived/FixtureRipple.ttf'
        first = output.read_bytes()
        with TTFont(output) as font:
            self.assertEqual(set(font.getBestCmap()), {65, 66})
        record = json.loads(output.with_suffix('.json').read_text(encoding='utf-8'))
        self.assertEqual(record['events'], ['first', 'extra'])
        self.assertEqual(record['coverage'], 'AB')
        self.assertEqual((output.parent / 'OFL.txt').read_text(encoding='utf-8'), 'fixture license')
        self.command('research-ripple')
        self.assertEqual(first, output.read_bytes())
        events[-1]['text_zh'] = 'C'
        write_data(self.project / 'events.toml', {'events': events})
        self.assertIn('Missing source glyph', self.command('research-ripple', success=False).stderr)
        self.assertEqual(first, output.read_bytes())

    def test_diamond_rebuild_inherits_source_timestamps(self):
        from fontTools.ttLib import TTFont
        source = self.project / 'fonts/fixture.ttf'
        create_font(source)
        font = TTFont(source)
        font['head'].created = 3500000000
        font['head'].modified = 3500000001
        font.recalcTimestamp = False
        font.save(source)
        (source.parent / 'OFL.txt').write_text('fixture license', encoding='utf-8')
        config = tomllib.loads(self.config.read_text(encoding='utf-8'))
        config['research'] = 'recipe.toml'
        write_data(self.config, config)
        write_data(self.project / 'recipe.toml', {'directory': 'research', 'diamond': {
            'source': 'fonts/fixture.ttf', 'license': 'fonts/OFL.txt',
            'license_name': 'OFL.txt', 'events': ['first', 'second'],
            'family': 'FixtureDiamond', 'provenance': {}}})
        self.command('research-diamond')
        output = self.project / 'research/derived/FixtureDiamond.ttf'
        first = output.read_bytes()
        derived = TTFont(output)
        self.assertEqual(derived['head'].created, 3500000000)
        self.assertEqual(derived['head'].modified, 3500000001)
        self.command('research-diamond')
        self.assertEqual(first, output.read_bytes())

    def test_proposal_rules_scale_without_changing_editorial_decisions(self):
        from pipeline.research.rules import proposal
        rules={'roles':{'body':{'set':{'font_role':'round','soft_shadow':{'alpha':'20'}},'per_fontsize':{'outline':.04,'soft_shadow':{'blur':.02}},'reason':'reviewed','scale_x_cap':80}},'events':{},'black_outline_roles':[]}
        result,reason=proposal({'id':'caption','font_role':'body','fontsize':50,'scale_x':70},rules)
        self.assertEqual(result,{'font_role':'round','outline':2.0,'soft_shadow':{'alpha':'20','blur':1.0},'scale_x':70})
        self.assertEqual(reason,'reviewed')

    def test_mixed_fonts_and_irregular_reveal_preserve_timeline_text(self):
        rows=json.loads((self.project/'timeline.json').read_bytes())
        rows[0]['translation']='AB';rows[1]['translation']='BA'
        write_data(self.project/'timeline.json',rows)
        fonts=tomllib.loads((self.project/'fonts.toml').read_text(encoding='utf-8'))
        fonts['alternate']={'family':'AlternateFixture','file':'fonts/alternate.ttf','bold':True}
        write_data(self.project/'fonts.toml',fonts)
        events={'events':[
            {'id':'first','text_runs':[{'length':1,'font_role':'plain'},{'length':1,'font_role':'alternate'}]},
            {'id':'second','effect':'typewriter','reveal_ms':[0,650]}]}
        write_data(self.project/'events.toml',events)
        self.command('build')
        ass=(self.project/'output/translated.ass').read_text(encoding='utf-8')
        self.assertIn(r'{\fnAlternateFixture\b1}B',ass)
        self.assertIn(r'\t(650,651,\alpha&H00&)',ass)
        self.assertIn('AB',(self.project/'output/translated.srt').read_text(encoding='utf-8'))
        self.assertIn('BA',(self.project/'output/translated.srt').read_text(encoding='utf-8'))
        first = events['events'][0]
        first['color'] = 'FFFFFF'
        first['text_runs'][0]['color'] = 'CC1020'
        first['text_runs'][0]['fontsize'] = 61
        first['soft_shadow'] = dict(color='881A30', x=1, y=1, spread=2, blur=2, alpha='50')
        write_data(self.project/'events.toml',events)
        self.command('build')
        layers = [line for line in (self.project/'output/translated.ass').read_text(encoding='utf-8').splitlines() if ',first,' in line]
        self.assertEqual(len(layers), 2)
        self.assertIn(r'\1c&H301A88&', layers[0])
        self.assertNotIn('&H2010CC&', layers[0])
        self.assertIn(r'\fs61\1c&H2010CC&}A', layers[1])
        self.assertIn(r'\1c&HFFFFFF&}B', layers[1])
        events['events'][1]['reveal_ms']=[650,0]
        write_data(self.project/'events.toml',events)
        self.command('build',success=False)
        events['events'][1]['reveal_ms']=[0,650]
        events['events'][0]['text_runs'][0]['length']=2
        write_data(self.project/'events.toml',events)
        self.command('build',success=False)

    def test_source_line_shares_word_onsets_and_skips_supplemental_text(self):
        rows = json.loads((self.project/'timeline.json').read_bytes())
        rows[1].update(source='AB A', translation='B BA')
        write_data(self.project/'timeline.json', rows)
        defaults = tomllib.loads((self.project/'defaults.toml').read_text(encoding='utf-8'))
        defaults['default']['source_line'] = dict(font_role='plain', fontsize=17, y=180, outline=1)
        write_data(self.project/'defaults.toml', defaults)
        events = [dict(id='second', effect='typewriter', word_reveal_ms=[0, 470]),
                  dict(id='card', supplemental=True, start=0, end=1, text_ja='BA', text_zh='AB')]
        write_data(self.project/'events.toml', {'events': events})
        self.command('build')
        output = self.project/'output'
        ass = (output/'translated.ass').read_text(encoding='utf-8').splitlines()
        first = [line for line in ass if ',first,' in line]
        self.assertEqual([line.split('}')[-1] for line in first], ['A', 'B'])
        self.assertIn(r'\pos(160,180)', first[0])
        self.assertIn(r'\pos(160,210)', first[1])
        second = [line for line in ass if ',second,' in line]
        self.assertEqual([line.count(r'\t(470,471,') for line in second], [2, 3])
        self.assertEqual([line.split('}')[-1] for line in ass if ',card,' in line], ['AB'])
        self.assertIn('AB A', (output/'source.srt').read_text(encoding='utf-8'))
        self.assertNotIn('AB A', (output/'translated.srt').read_text(encoding='utf-8'))
        rows[1]['source'] = 'ABA'
        write_data(self.project/'timeline.json', rows)
        self.assertIn('word_reveal_ms', self.command('build', success=False).stderr)

    def test_distress_only_during_observed_windows(self):
        style = dict(id='first', effect='distress', glitch_windows_ms=[[200, 300], [500, 600]])
        write_data(self.project/'events.toml', {'events': [style]})
        self.command('build')
        lines = (self.project/'output/translated.ass').read_text(encoding='utf-8').splitlines()
        ranges = {tuple(line.split(',')[1:3]) for line in lines if ',first,' in line and r'\clip' in line}
        self.assertEqual(ranges, {('0:00:00.20', '0:00:00.30'), ('0:00:00.50', '0:00:00.60')})
        self.assertTrue(any(r'\clip' not in line and ',0:00:00.30,0:00:00.50,' in line for line in lines))
        style['glitch_windows_ms'] = [[200, 300], [250, 400]]
        write_data(self.project/'events.toml', {'events': [style]})
        self.command('build', success=False)

    def test_keyframed_slide_keeps_shadow_with_ink(self):
        keys = [dict(ms=0, x=20, alpha=90, scale=100), dict(ms=100, x=80, y=180, alpha=0, scale=110),
                dict(ms=1000, x=125, y=160, alpha=255, scale=0)]
        style = dict(id='first', effect='slide', slide_keyframes=keys,
                     soft_shadow=dict(x=2, y=3, spread=2, blur=2, alpha='40'))
        write_data(self.project/'events.toml', {'events': [style]})
        self.command('build')
        lines = [line for line in (self.project/'output/translated.ass').read_text(encoding='utf-8').splitlines() if ',first,' in line]
        self.assertEqual(len(lines), 4)
        for line in lines[:2]:
            self.assertIn(',0:00:00.00,0:00:00.10,', line)
            self.assertIn(r'\fade(90,0,0,0,100,100,100)', line)
            self.assertIn(r'\t(0,100,\fscx110\fscy110)', line)
        for line in lines[2:]:
            self.assertIn(r'\t(0,900,\fscx0\fscy0)', line)
        self.assertIn(r'\move(22,213,82,183,0,100)', lines[0])
        self.assertIn(r'\move(80,180,125,160,0,900)', lines[3])
        self.assertIn(',0:00:00.10,0:00:01.00,', lines[3])
        self.assertIn(r'\fade(0,255,255,0,900,900,900)', lines[3])
        keys[1]['ms'] = 0
        write_data(self.project/'events.toml', {'events': [style]})
        self.command('build', success=False)

    def test_zooming_comment_scales_second_row_and_plate(self):
        timeline_path = self.project/'timeline.json'
        timeline = json.loads(timeline_path.read_bytes())
        timeline[0]['translation'] = 'A\nB'
        write_data(timeline_path, timeline)
        keys = [dict(ms=0, x=80, y=50, alpha=0, scale=100),
                dict(ms=200, x=80, y=50, alpha=0, scale=100),
                dict(ms=1000, x=70, y=45, alpha=0, scale=110)]
        style = dict(id='first', align=7, effect='slide', line_advance=20,
                     slide_keyframes=keys, backplate=dict(width=140, height=50,
                     x_offset=-10, color='FFFFFF', color_ramp=dict(start='222222', ms=200)))
        write_data(self.project/'events.toml', {'events': [style]})
        self.command('build')
        lines = [line for line in (self.project/'output/translated.ass').read_text(encoding='utf-8').splitlines()
                 if ',first,' in line and ',0:00:00.20,0:00:01.00,' in line]
        self.assertEqual(len(lines), 3)
        self.assertIn(r'\move(70,50,59,45,0,800)', lines[0])
        self.assertNotIn('&H222222&', lines[0])
        self.assertIn(r'\move(80,70.0,70,67.0,0,800)', lines[2])
        for line in lines:
            self.assertIn(r'\t(0,800,\fscx110\fscy110)', line)

    def test_clipped_backplate_follows_moving_caption(self):
        style = dict(id='first', x=105, y=90, from_x=85, from_y=110, align=5,
                     effect='slide', in_ms=500, extra_tags=r'\clip(0,0,200,200)',
                     backplate=dict(width=100, height=30, color='FFAA00', alpha='20', x_offset=5,
                                    color_ramp=dict(start='111213', ms=170, accel=0.6)))
        write_data(self.project/'events.toml', {'events': [style]})
        self.command('build')
        lines = [line for line in (self.project/'output/translated.ass').read_text(encoding='utf-8').splitlines() if ',first,' in line]
        self.assertEqual(len(lines), 2)
        self.assertIn(r'\move(40,95,60,75,0,500)\clip(0,0,200,200)', lines[0])
        self.assertIn(r'\1a&H20&\p1\1c&H131211&\t(0,170,0.6,\1c&H00AAFF&)}m 0 0 l 100 0 100 30 0 30', lines[0])
        self.assertIn(r'\move(85,110,105,90,0,500)', lines[1])

    def test_font_merge_preflights_and_uses_effective_size(self):
        config=tomllib.loads(self.config.read_text(encoding='utf-8'));config['research']='research/recipe.toml';write_data(self.config,config)
        research=self.project/'research';research.mkdir()
        write_data(research/'recipe.toml',{'directory':'research'})
        (research/'candidate.ttf').write_bytes(b'test font')
        write_data(research/'font-config.proposed.toml',{'new':{'family':'New','file':'research/candidate.ttf'}})
        patch_file=research/'event-font-patches.json'
        patches=[{'id':'second','base_fontsize':12,'set':{'font_role':'new','outline':1,'soft_shadow':{'blur':2},'x':0}}]
        write_data(patch_file,patches)
        events_file=self.project/'events.toml'
        events_file.write_text('# Keep editorial note\n'+events_file.read_text(encoding='utf-8'), encoding='utf-8')
        original=events_file.read_bytes()
        self.command('fonts-merge',success=False)
        self.assertEqual(original,(self.project/'events.toml').read_bytes())
        self.assertFalse((self.project/'fonts').exists())
        del patches[0]['set']['x'];write_data(patch_file,patches)
        self.command('fonts-merge')
        event=tomllib.loads((self.project/'events.toml').read_text(encoding='utf-8'))['events'][0]
        self.assertIn('# Keep editorial note',events_file.read_text(encoding='utf-8'))
        self.assertEqual(event['outline'],2)
        self.assertEqual(event['soft_shadow']['blur'],4)
        fonts=tomllib.loads((self.project/'fonts.toml').read_text(encoding='utf-8'))
        asset=self.project/fonts['new']['file']
        self.assertTrue(asset.is_file())
        self.assertTrue(asset.parent.name.startswith('candidate-'))

    def test_font_merge_preserves_shared_assets_and_rejects_conflicting_documents(self):
        config=tomllib.loads(self.config.read_text(encoding='utf-8'));config['research']='research/recipe.toml'
        config['shared_fonts']='../shared-fonts';write_data(self.config,config)
        research=self.project/'research';research.mkdir()
        write_data(research/'recipe.toml',{'directory':'research'})
        candidate=research/'candidate.ttf';candidate.write_bytes(b'new version')
        (research/'OFL.txt').write_text('license', encoding='utf-8')
        shared=self.root/'shared-fonts';approved=shared/'new/candidate.ttf'
        approved.parent.mkdir(parents=True);approved.write_bytes(b'approved other project version')
        write_data(research/'font-config.proposed.toml',{'new':{'family':'New','file':'research/candidate.ttf'}})
        write_data(research/'event-font-patches.json',[{'id':'second','base_fontsize':24,'set':{'font_role':'new'}}])
        self.command('fonts-merge')
        fonts=tomllib.loads((self.project/'fonts.toml').read_text(encoding='utf-8'))
        published=self.project/fonts['new']['file']
        self.assertTrue(fonts['new']['file'].startswith('../shared-fonts/'))
        self.assertEqual(approved.read_bytes(),b'approved other project version')
        self.assertEqual(published.read_bytes(),b'new version')
        self.assertEqual((published.parent/'OFL.txt').read_text(encoding='utf-8'),'license')
        original=(self.project/'events.toml').read_bytes()
        (research/'OFL.txt').write_text('conflicting license', encoding='utf-8')
        result=self.command('fonts-merge',success=False)
        self.assertIn('Refusing to overwrite',result.stderr)
        self.assertEqual((self.project/'events.toml').read_bytes(),original)
        self.assertEqual((published.parent/'OFL.txt').read_text(encoding='utf-8'),'license')

    def test_font_merge_restores_old_roles_and_rejects_unknown_runs_before_writes(self):
        config=tomllib.loads(self.config.read_text(encoding='utf-8'));config['research']='research/recipe.toml';write_data(self.config,config)
        research=self.project/'research';research.mkdir();write_data(research/'recipe.toml',{'directory':'research'})
        fonts=tomllib.loads((self.project/'fonts.toml').read_text(encoding='utf-8'))
        write_data(research/'font-config.proposed.toml',{'old_plain':fonts['plain']})
        patch_file=research/'event-font-patches.json'
        changes={'font_role':'old_plain','text_runs':[{'length':1,'font_role':'old_plain'}]}
        write_data(patch_file,[{'id':'second','base_fontsize':24,'set':changes}])
        self.command('fonts-merge');self.command('build')
        self.assertNotIn('old_plain',(self.project/'events.toml').read_text(encoding='utf-8'))
        before={name:(self.project/name).read_bytes() for name in ['fonts.toml','events.toml']}
        changes['text_runs'][0]['font_role']='missing'
        write_data(patch_file,[{'id':'second','base_fontsize':24,'set':changes}])
        self.command('fonts-merge',success=False)
        self.assertEqual(before,{name:(self.project/name).read_bytes() for name in before})

    @unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg required')
    def test_outer_outline_keeps_both_contours_during_reveal(self):
        from PIL import Image
        create_font(self.project/'fonts/fixture.ttf')
        write_data(self.project/'events.toml', {'events':[{
            'id':'first', 'effect':'wipe', 'fontsize':100, 'align':7,
            'x':60, 'y':30, 'color':'FF0000', 'outline_color':'00FF00',
            'outline':4, 'outer_outline':{'width':10,'color':'0000FF'},
            'soft_shadow':{'x':3,'y':3,'spread':12,'blur':3,'alpha':'40'},
            'reveal_box':[0,0,320,240], 'in_ms':700,
        }]})
        self.command('build'); self.command('fonts-prepare')
        bounds=[]
        for number,time in enumerate([.3,.8]):
            target=self.project/f'contour-{number}.png'
            subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i',
                'color=c=black@0:s=320x240,format=rgba','-vf',
                f'setpts=PTS+{time}/TB,{ass_filter("output/translated.ass", ".cache/fonts", self.project)}:alpha=1',
                '-frames:v','1','-update','1',media_path(target)],cwd=self.project,check=True)
            with Image.open(target) as im:
                pixels=list(im.convert('RGBA').get_flattened_data())
                for channel in range(3):
                    self.assertTrue(any(p[3]>220 and p[channel]>180 and
                        all(p[c]<80 for c in range(3) if c!=channel) for p in pixels))
                bounds.append(im.getchannel('A').getbbox())
        self.assertEqual(bounds[0][0],bounds[1][0])

    @unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg required')
    def test_wipe_reveals_partial_ink_without_moving_anchor(self):
        from PIL import Image
        create_font(self.project/'fonts/fixture.ttf')
        rows=json.loads((self.project/'timeline.json').read_bytes())
        rows[0]['translation']='AB'
        write_data(self.project/'timeline.json',rows)
        write_data(self.project/'events.toml',{'events':[{'id':'first','effect':'wipe',
            'fontsize':100,'align':7,'x':20,'y':20,'outline':0,'shadow':0,
            'reveal_box':[20,0,140,240],'in_ms':700}]})
        self.command('build');self.command('fonts-prepare')
        boxes=[]
        for number,time in enumerate([.2,.5,.8]):
            path=self.project/f'wipe-{number}.png'
            subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i',
                'color=c=black@0:s=320x240,format=rgba','-vf',
                f'setpts=PTS+{time}/TB,{ass_filter("output/translated.ass", ".cache/fonts", self.project)}:alpha=1',
                '-frames:v','1','-update','1',media_path(path)],cwd=self.project,check=True)
            with Image.open(path) as im:boxes.append(im.getchannel('A').getbbox())
        self.assertTrue(all(boxes),boxes)
        self.assertEqual(len({box[0] for box in boxes}),1)
        self.assertLess(boxes[0][2],boxes[1][2])
        self.assertLess(boxes[1][2],boxes[2][2])

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'FFmpeg required')
    def test_render_uses_frozen_inputs_and_keeps_delivery_on_failure(self):
        create_font(self.project/'fonts/fixture.ttf')
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',
            'color=c=blue:s=320x240:r=12:d=2','-c:v','libx264',
            '-pix_fmt','yuv420p',str(self.project/'input.mp4')],check=True)
        self.command('render','full')
        target=self.project/'output/full.mp4'
        def frame():
            return subprocess.check_output(['ffmpeg','-v','error','-ss','0.5',
                '-i',str(target),'-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'])
        expected=frame()
        # Simulate an editor/rebuilder changing mutable exports and font inputs
        # after the render has prepared its inputs, immediately before FFmpeg opens them.
        script='''
import pathlib, shutil, subprocess, sys
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')
sys.path.insert(0, sys.argv[1])
import forge
real_run = subprocess.run
def changed_exports(args, **kwargs):
    if args[0] == 'ffmpeg':
        root = pathlib.Path(kwargs['cwd'])
        (root / 'output/translated.ass').write_text('invalid subtitle', encoding='utf-8')
        (root / 'fonts/fixture.ttf').write_bytes(b'font changed during encode')
        shutil.rmtree(root / '.cache/fonts', ignore_errors=True)
    return real_run(args, **kwargs)
subprocess.run = changed_exports
forge.main(['--config', sys.argv[2], 'render', 'full'])
'''
        result=subprocess.run([sys.executable,'-c',script,str(TOOL),str(self.config)],
                              encoding='utf-8',capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(frame(),expected)
        video=target.read_bytes()
        receipt=target.with_name(target.name+'.render.json')
        receipt_bytes=receipt.read_bytes()
        create_font(self.project/'fonts/fixture.ttf')
        script='''
import pathlib, subprocess, sys
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')
sys.path.insert(0, sys.argv[1])
import forge
real_run = subprocess.run
def failed_encode(args, **kwargs):
    if args[0] == 'ffmpeg':
        pathlib.Path(args[-1]).write_bytes(b'incomplete encode')
        raise subprocess.CalledProcessError(1, args)
    return real_run(args, **kwargs)
subprocess.run = failed_encode
forge.main(['--config', sys.argv[2], 'render', 'full'])
'''
        result=subprocess.run([sys.executable,'-c',script,str(TOOL),str(self.config)],
                              encoding='utf-8',capture_output=True)
        self.assertNotEqual(result.returncode,0)
        self.assertEqual(target.read_bytes(),video)
        self.assertEqual(receipt.read_bytes(),receipt_bytes)
        self.assertEqual(list(target.parent.glob('.render-*')),[])

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'FFmpeg required')
    def test_research_renders_with_portable_paths_and_real_font_copies(self):
        folder = "研究 100% [A,B]/editor's proof"
        config = tomllib.loads(self.config.read_text(encoding='utf-8'))
        config['research'] = 'recipe.toml'
        write_data(self.config, config)
        write_data(self.project / 'recipe.toml', {
            'directory': folder, 'default_role': 'old_plain', 'fonts': {},
            'label_font': 'fonts/fixture.ttf', 'capture_ids': ['first'], 'reel_ids': ['first'],
            'proposal_rules': {'events': {}, 'roles': {}},
        })
        create_font(self.project / 'fonts/fixture.ttf')
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=s=320x240:r=12:d=2',
                        '-c:v', 'libx264', str(self.project / 'input.mp4')], check=True)
        self.command('research-capture')
        self.command('research-propose')
        proof = self.project / folder
        font = proof / 'render-fonts/old_plain.ttf'
        self.assertFalse(font.is_symlink())
        self.assertEqual(font.read_bytes(), (self.project / 'fonts/fixture.ttf').read_bytes())
        self.assertTrue((proof / 'renders/first-after-type.png').is_file())
        self.command('research-reel')
        self.command('research-render')
        self.assertTrue((proof / 'font-proof-reel.mp4').is_file())
        self.assertTrue((proof / 'current-full.mp4').is_file())

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'FFmpeg required')
    def test_video_pipeline(self):
        # This checkout contains no real production project or system font input.
        checkout=self.root/'100% 完成 [🌸]';tool=checkout/'tools/forge'
        copy_tool(tool)
        self.project=checkout/'production/portable';shutil.copytree(FIXTURE,self.project)
        self.config=self.project/'forge.toml'
        config = tomllib.loads(self.config.read_text(encoding='utf-8'))
        config['font_cache'] = ".cache/editor's [A,B] fonts"
        write_data(self.config, config)
        create_font(self.project/'fonts/fixture.ttf')
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=blue:s=320x240:r=12:d=2','-f','lavfi','-i','anullsrc=r=48000:cl=stereo','-t','2','-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac',str(self.project/'input.mp4')],check=True)
        event_file=self.project/'events.toml'
        event_file.write_text('# Keep layout note\n[[events]]\nid="second"\nalign=8\nx=160\ny=10\nface_boxes=[[0,0,320,240]]\nevidence=["frames/probe/000000.200.jpg"]\n', encoding='utf-8')
        self.command('calibrate-top',tool=tool)
        self.assertIn('# Keep layout note',event_file.read_text(encoding='utf-8'))
        self.assertNotEqual(tomllib.loads(event_file.read_text(encoding='utf-8'))['events'][0]['y'],10)
        for mode in ['preview','full','soft']:
            self.command('render',mode,tool=tool)
        log = (self.project/'.cache/logs/render-full.log').read_bytes()
        self.assertRegex(log, rb'fontselect: .*-> [^\r\n]*ForgeFixture')
        def probe(file):
            return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(file)]))
        preview=probe(self.project/'output/preview.mp4')
        video=next(s for s in preview['streams'] if s['codec_type']=='video')
        self.assertEqual((video['width'],video['height']),(160,120))
        self.assertLess(abs(float(preview['format']['duration'])-2),.25)
        tracks=probe(self.project/'output/tracks.mkv')
        translated, original = [s for s in tracks['streams'] if s['codec_type'] == 'subtitle']
        # Matroska muxers may emit the bibliographic ISO 639-2 code for German.
        self.assertIn(translated['tags']['language'], ('deu', 'ger'))
        self.assertEqual(original['tags']['language'], 'eng')
        for stream, title, default in [(translated, 'Translation', 1), (original, 'Source', 0)]:
            self.assertEqual(stream['codec_name'], 'ass')
            self.assertEqual(stream['tags']['title'], title)
            self.assertEqual(stream['disposition']['default'], default)
        self.command('compare-clips',tool=tool);self.command('compare-stills',tool=tool)
        self.assertTrue((self.project/'review/comparisons/sample.jpg').is_file())
        self.command('source-frames','--start','0.2','--end','0.3','--label','probe',tool=tool)
        self.command('source-boundary','1','--radius','0.1','--label','boundary',tool=tool)
        boundary=json.loads((self.project/'frames/boundary/index.json').read_bytes())
        self.assertTrue(boundary)
        self.assertTrue(all(frame['file'].startswith('frames/boundary/') for frame in boundary))
        write_data(self.project/'capture.toml', {'windows':[{'start':.5,'end':1.2}],
            'crop':[0,120,320,120],'width':160,'white_threshold':210,'candidate_neighbors':1})
        self.command('source-atlas','--plan','capture.toml','--label','atlas',tool=tool)
        atlas=json.loads((self.project/'frames/atlas/index.json').read_bytes())
        self.assertEqual(len(atlas['windows']),1)
        self.assertGreaterEqual(atlas['windows'][0]['candidate_pts'],.5)
        self.assertTrue(all(f['file'].startswith('frames/atlas/000/') for f in atlas['windows'][0]['frames']))
        self.command('review-stills','--label','probe',tool=tool)
        self.command('audit-layout','--label','probe',tool=tool)
        report=json.loads((self.project/'review/layout-probe.json').read_bytes())
        self.assertEqual(len(report['samples']),2)
        self.assertTrue(all(s['mask'].startswith('.cache/layout-audit/probe/') for s in report['samples']))
        self.assertTrue(all(sample['ink_bounds'][2]<=320 for sample in report['samples']))
        self.assertEqual(next(sample for sample in report['samples'] if sample['id']=='second')['face_ink_intersections'],[[0,0,320,240]])
        self.command('audit',tool=tool,success=False)  # No manual source evidence in the fixture.
        audit=json.loads((self.project/'review/technical-audit.json').read_bytes())
        self.assertEqual(audit['missing_glyphs'],[])
        self.assertEqual(audit['event_count'],2)


if __name__ == '__main__':
    unittest.main()
