"""Real ffmpeg integration: a second project needs no tool changes."""
from functools import partial
from http.server import ThreadingHTTPServer
import tomlkit
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
import urllib.error
import urllib.request

TOOL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOL))
from project import Project, probe
from loupe import Handler, Preview, ffmpeg, lock_snapshot, render_index
from ffmpeg_args import media_path
from fonts import export_fonts


class SnapshotLock(unittest.TestCase):
    def test_another_writer_waits_for_close(self):
        waiting, acquired = threading.Event(), threading.Event()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / '.sync.lock'

            def writer():
                with path.open('a+b') as second:
                    waiting.set()
                    lock_snapshot(second)
                    acquired.set()

            with path.open('a+b') as first:
                lock_snapshot(first)
                thread = threading.Thread(target=writer, daemon=True)
                thread.start()
                self.assertTrue(waiting.wait(5))
                self.assertFalse(acquired.wait(.2))
            thread.join(5)
            self.assertTrue(acquired.is_set())


class FontSpans(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        fixture = TOOL/'tests/fixtures/portable'
        for name in ('preview.toml', 'timeline.json'):
            shutil.copyfile(fixture/name, self.root/name)

    def font(self, name, chars):
        from fontTools.fontBuilder import FontBuilder
        from fontTools.pens.ttGlyphPen import TTGlyphPen
        builder = FontBuilder(1000, isTTF=True)
        names = ['.notdef', *chars]
        builder.setupGlyphOrder(names)
        builder.setupCharacterMap({ord(c): c for c in chars})
        builder.setupGlyf({n: TTGlyphPen(None).glyph() for n in names})
        builder.setupHorizontalMetrics({n: (600, 0) for n in names})
        builder.setupHorizontalHeader(ascent=800, descent=-200)
        builder.setupNameTable({'familyName': name, 'styleName': 'Regular',
            'uniqueFontIdentifier': name, 'fullName': name, 'psName': name})
        builder.setupOS2(); builder.setupPost(); builder.save(self.root/(name+'.ttf'))
        return {'file': name+'.ttf', 'family': name}

    def timeline(self, runs):
        rows = [{'id': 'mixed', 'start': 0, 'end': 1, 'text': 'AB',
                 'style': {'font_role': 'base', 'text_runs': runs}}]
        (self.root/'timeline.json').write_text(json.dumps(rows), encoding='utf-8')
        project = Project(self.root/'preview.toml')
        return project, project.timeline()

    def test_mixed_font_coverage_and_secondary_role(self):
        config = {'base': self.font('base', 'A'), 'secondary': self.font('secondary', 'B')}
        project, events = self.timeline([{'length': 1}, {'length': 1, 'font_role': 'secondary'}])
        self.assertEqual(events[0]['font_roles'], ['base', 'secondary'])
        faces = export_fonts(project, config, events, self.root/'export')
        self.assertEqual([f['missing'] for f in faces], [[], []])
        self.font('secondary', 'A')
        faces = export_fonts(project, config, events, self.root/'export')
        self.assertEqual(faces[1]['missing'], [{'id': 'mixed', 'characters': 'B'}])
        self.assertEqual(faces[0]['missing'], [])

    def test_source_line_checks_original_in_its_own_face(self):
        style = dict(font_role='translation', source_line=dict(font_role='original', fontsize=14, y=100, outline=1))
        rows = [dict(id='pair', start=0, end=1, source_text='A', text='B', style=style),
                dict(id='card', start=1, end=2, source_text='C', text='B', style=style, supplemental=True)]
        (self.root/'timeline.json').write_text(json.dumps(rows), encoding='utf-8')
        project = Project(self.root/'preview.toml')
        events = project.timeline()
        self.assertEqual(events[0]['font_roles'], ['original', 'translation'])
        self.assertEqual(events[1]['font_roles'], ['translation'])
        fonts = {'translation': self.font('translation', 'B'), 'original': self.font('original', 'B')}
        faces = export_fonts(project, fonts, events, self.root/'export')
        self.assertEqual(faces[0]['missing'], [])
        self.assertEqual(faces[1]['missing'], [{'id': 'pair', 'characters': 'A'}])

    def test_malformed_or_unknown_font_runs_fail(self):
        for runs in ([], [{'length': 1}], [{'length': True}, {'length': 1}],
                     [{'length': -1}, {'length': 3}]):
            with self.subTest(runs=runs), self.assertRaisesRegex(ValueError, 'text_runs'):
                self.timeline(runs)
        config = {'base': self.font('base', 'AB')}
        project, events = self.timeline([{'length': 1}, {'length': 1, 'font_role': 'unknown'}])
        with self.assertRaisesRegex(ValueError, 'Unknown font role unknown'):
            export_fonts(project, config, events, self.root/'export')


class InitialDocument(unittest.TestCase):
    def test_geometry_caption_and_safe_embedded_snapshot(self):
        snapshot = dict(title='Title </script><script>alert(1)</script>',
                        media={"original": {"display_ratio": 4 / 3}, "rendered": {"display_ratio": 9 / 16}},
                        timeline=[dict(id='caption-1', start=0, end=2, source_text='A & B', text='<字幕>\n第二行')])
        page = render_index(snapshot).decode()
        self.assertIn('--video-aspect:1.3333333333333333', page)
        self.assertIn('--video-aspect:0.5625', page)
        self.assertIn('<p>A &amp; B</p>', page)
        self.assertIn('<p>&lt;字幕&gt;\n第二行</p>', page)
        self.assertNotIn('<script>alert(1)</script>', page)
        embedded = page.split('<script id="initialSnapshot" type="application/json">', 1)[1].split('</script>', 1)[0]
        self.assertEqual(json.loads(embedded), snapshot)

    def test_empty_timeline(self):
        snapshot = dict(title='Empty', media={side: {"display_ratio": 1} for side in ('original', 'rendered')}, timeline=[])
        self.assertIn('没有匹配的字幕', render_index(snapshot).decode())


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "ffmpeg and ffprobe required")
class PreviewIntegration(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="Loupe 100% [校对] ")
        self.root = Path(self.temp.name)
        fixture = Path(__file__).resolve().parent / "fixtures/portable"
        for name in ("preview.toml", "timeline.json"):
            shutil.copyfile(fixture / name, self.root / name)
        (self.root / "media").mkdir()
        self.video("original", "red", "180x320", 12)
        self.video("rendered", "blue", "320x240", 24)
        self.preview = Preview(self.root / "preview.toml")

    def tearDown(self):
        self.temp.cleanup()

    def video(self, name, color, size, fps, duration=2):
        ffmpeg(["-f", "lavfi", "-i", f"color=c={color}:s={size}:r={fps}:d={duration}",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", self.root / "media" / (name + ".mp4")])

    def test_second_project_and_source_switch(self):
        first = self.preview.sync()
        self.assertEqual(len(first["timeline"]), 2)
        self.assertEqual(first["labels"]["source_text"], "English")
        self.assertEqual(first["media"]["rendered"]["fps"], 24)
        self.assertEqual(first["fonts"], [])
        for row in first["frames"]:
            self.assertAlmostEqual(row["time"] * 24, row["frame"])
        # The two sides have different aspect ratios; neither becomes a 16:9 thumbnail.
        def image_size(side):
            return json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "json", media_path(self.preview.output / first["frames"][0][side])]))["streams"][0]
        a, b = image_size("original"), image_size("rendered")
        self.assertEqual((a["width"], a["height"]), (240, 426))
        self.assertEqual((b["width"], b["height"]), (240, 180))
        self.assertEqual(self.preview.sync()["revision"], first["revision"])
        self.video("original", "green", "180x320", 12)
        second = self.preview.sync()
        self.assertNotEqual(first["revision"], second["revision"])
        for side in ("original", "rendered"):
            self.assertTrue((self.preview.output / first["media"][side]["url"]).exists())
        self.assertNotEqual(first['media']['original']['url'], second['media']['original']['url'])
        self.assertEqual(first['media']['rendered']['url'], second['media']['rendered']['url'])

    def test_inline_content_is_published_and_changes_invalidate_snapshot(self):
        cfg = self.root / "preview.toml"
        document = tomlkit.parse(cfg.read_text(encoding='utf-8'))
        content = {"description": "页面说明",
                   "notes": ["待核对"], "role_labels": {"body": "正文"},
                   "links": [{"label": "来源", "url": "https://example.com/source"}],
                   "video": {"channel": "作者", "published": "2026-09-26"}}
        document["content"] = content
        cfg.write_text(tomlkit.dumps(document), encoding='utf-8')
        first = self.preview.sync()
        self.assertEqual(first["content"], content)
        document["content"]["notes"] = ["已核对"]
        cfg.write_text(tomlkit.dumps(document), encoding='utf-8')
        second = self.preview.sync()
        self.assertNotEqual(first["revision"], second["revision"])
        self.assertEqual(second["content"]["notes"], ["已核对"])
        self.assertEqual(first["timeline"], second["timeline"])
        document["content"] = "removed-content.toml"
        cfg.write_text(tomlkit.dumps(document), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, r"\[content\]"):
            Project(cfg)

    def test_long_timeline_extracts_every_selected_frame(self):
        self.video("rendered", "blue", "320x240", 100)
        timeline = [{"id": f"caption-{i}", "start": i / 100, "end": (i + .8) / 100,
                     "source_text": "Hello", "text": "你好", "style": {}}
                    for i in range(160)]
        (self.root / "timeline.json").write_text(json.dumps(timeline), encoding='utf-8')
        snapshot = self.preview.sync()
        self.assertEqual(len(snapshot["frames"]), 160)
        for side in ("original", "rendered"):
            self.assertEqual(len({row[side] for row in snapshot["frames"]}), 160)

    def test_failure_preserves_snapshot_and_never_falls_back(self):
        self.preview.sync()
        before = (self.preview.output / "snapshot.json").read_bytes()
        source = self.root / "media/rendered.mp4"
        source.rename(source.with_name("old-preview.mp4"))
        with self.assertRaisesRegex(ValueError, "不会回退"):
            self.preview.sync()
        self.assertEqual((self.preview.output / "snapshot.json").read_bytes(), before)
        self.assertEqual(json.loads((self.preview.output / "status.json").read_bytes())["state"], "error")
        self.video("rendered", "blue", "320x240", 24, duration=.5)
        with self.assertRaisesRegex(ValueError, "时长不一致"):
            self.preview.sync()
        self.video("rendered", "green", "320x240", 24)
        with patch("loupe.extract_frames", side_effect=ValueError("模拟抽帧失败")):
            with self.assertRaisesRegex(ValueError, "模拟抽帧失败"):
                self.preview.sync()
        self.assertEqual((self.preview.output / "snapshot.json").read_bytes(), before)
        self.assertFalse(list((self.preview.output / "snapshots").glob("pending-*")))

    def test_declarative_toml_overlay_and_new_file(self):
        cfg = self.root / "preview.toml"
        text = cfg.read_text(encoding='utf-8').replace('file = "timeline.json"', '''file = "segments.toml"
collection = "rows"
text = "translated"
source_text = "original"
overlays = ["styles/*.toml"]
supplemental_text = "extra_text"
supplemental_source_text = "extra_original"''')
        cfg.write_text(text, encoding='utf-8-sig', newline='\r\n')
        (self.root / "segments.toml").write_text('[[rows]]\nid="a"\nstart=0\nend=1\ntranslated="Hola"\noriginal="Hello"\n', encoding='utf-8-sig', newline='\r\n')
        (self.root / "styles").mkdir()
        first = Project(cfg).inputs()
        (self.root / "styles/a.toml").write_text(tomlkit.dumps({"events": [
            {"id": "a", "fontsize": 42},
            {"id": "b", "start": 1, "end": 1.9, "supplemental": True, "extra_text": "Adiós", "extra_original": "Goodbye"},
        ]}), encoding='utf-8')
        second = Project(cfg).inputs()
        self.assertNotEqual(first["revision"], second["revision"])
        self.assertEqual(second["timeline"][0]["style"]["fontsize"], 42)
        self.assertEqual(second["timeline"][1]["text"], "Adiós")
        (self.root / "styles/b.toml").write_text('[[events]]\nid="unknown"\n', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, "没有时间轴来源"):
            Project(cfg).inputs()

    def test_validation_and_empty_timeline(self):
        file = self.root / "timeline.json"
        for events in ([{"id":"bad","start":0,"end":-1}], [{"id":"same","start":0,"end":1}]*2):
            file.write_text(json.dumps(events), encoding='utf-8')
            with self.assertRaises(ValueError):
                Project(self.root / "preview.toml").inputs()
        file.write_text('[]', encoding='utf-8')
        self.assertEqual(self.preview.sync()["frames"], [])
        cfg = self.root / "preview.toml"
        cfg.write_text(cfg.read_text(encoding='utf-8').replace('output = "preview-output"', 'output = "../outside"'), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, "子目录"):
            Project(cfg)

    def test_input_changes_during_build_are_not_published(self):
        first = self.preview.sync()
        self.video("rendered", "green", "320x240", 24)
        from loupe import extract_frames
        def mutate(*args):
            result = extract_frames(*args)
            (self.root / "timeline.json").write_text('[]', encoding='utf-8')
            return result
        with patch("loupe.extract_frames", side_effect=mutate):
            with self.assertRaisesRegex(ValueError, "输入发生变化"):
                self.preview.sync()
        self.assertEqual(json.loads((self.preview.output / "snapshot.json").read_bytes())["revision"], first["revision"])

    def test_default_cache_is_outside_project(self):
        cfg = self.root / "preview.toml"
        cfg.write_text(cfg.read_text(encoding='utf-8').replace('output = "preview-output"\n', ''), encoding='utf-8')
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        cache_dir = Path(tmp.name) / ('editor-' * 14) / ('preview-' * 14) / '100% [审阅]'
        with patch("project.CACHE_ROOT", cache_dir):
            preview = Preview(cfg)
            result = preview.sync()
            self.assertEqual(preview.output.parent, cache_dir)
            self.assertFalse(preview.output.is_relative_to(self.root))
            self.assertTrue((preview.output / result["media"]["rendered"]["url"]).is_file())
            self.assertFalse((self.root / "preview-output/snapshot.json").exists())
            other = self.root / "alternate.toml"
            other.write_text(cfg.read_text(encoding='utf-8'), encoding='utf-8')
            self.assertNotEqual(Project(other).output, preview.output)

    def test_server_range_and_private_paths(self):
        data = self.preview.sync()
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, preview=self.preview))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_port}/"
        try:
            url = base + data["media"]["rendered"]["url"]
            for value, expected in (("bytes=0-31", 32), ("bytes=-16", 16)):
                with urllib.request.urlopen(urllib.request.Request(url, headers={"Range":value})) as r:
                    self.assertEqual(r.status, 206)
                    self.assertEqual(len(r.read()), expected)
            for path in (".sync.lock", "snapshots/", "assets/../loupe.py", "snapshots/../../preview.toml"):
                with self.assertRaises(urllib.error.HTTPError) as e:
                    urllib.request.urlopen(base + path)
                self.assertEqual(e.exception.code, 404)
                e.exception.close()
            request = urllib.request.Request(base+"api/rebuild", data=b"", headers={"X-Preview-Rebuild":"1","Origin":"http://untrusted.invalid"})
            with self.assertRaises(urllib.error.HTTPError) as e:
                urllib.request.urlopen(request)
            self.assertEqual(e.exception.code, 403)
            e.exception.close()
            with urllib.request.urlopen(base) as r:
                page = r.read()
                self.assertIn(b'assets/preview.js', page)
                self.assertIn(data['revision'].encode(), page)
                self.assertNotIn(b'<script id="initialSnapshot" type="application/json">null</script>', page)
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

    def test_font_coverage_uses_configured_face(self):
        try:
            from fontTools.fontBuilder import FontBuilder
            from fontTools.pens.ttGlyphPen import TTGlyphPen
        except ImportError:
            self.skipTest("fonttools is optional for projects without fonts")
        builder = FontBuilder(1000, isTTF=True)
        builder.setupGlyphOrder([".notdef", "A"])
        builder.setupCharacterMap({65: "A"})
        builder.setupGlyf({name: TTGlyphPen(None).glyph() for name in (".notdef", "A")})
        builder.setupHorizontalMetrics({name: (600, 0) for name in (".notdef", "A")})
        builder.setupHorizontalHeader(ascent=800, descent=-200)
        builder.setupNameTable({"familyName":"Fixture Face","styleName":"Regular","uniqueFontIdentifier":"fixture","fullName":"Fixture Face","psName":"FixtureFace"})
        builder.setupOS2(sTypoAscender=800, sTypoDescender=-200, usWinAscent=800, usWinDescent=200)
        builder.setupPost()
        builder.save(self.root / "fixture.ttf")
        (self.root / "fonts.toml").write_text(tomlkit.dumps({"title":{"file":"fixture.ttf","family":"Fixture Face"}}), encoding='utf-8')
        cfg = self.root / "preview.toml"
        cfg.write_text('fonts = "fonts.toml"\n' + cfg.read_text(encoding='utf-8'), encoding='utf-8')
        (self.root / "timeline.json").write_text(json.dumps([{"id":"letters","start":0,"end":1,"text":"AB","style":{"font_role":"title"}}]), encoding='utf-8')
        result = self.preview.sync()
        self.assertEqual(result["fonts"][0]["missing"], [{"id":"letters","characters":"B"}])
        self.assertTrue((self.preview.output / result["fonts"][0]["url"]).is_file())

    def enable_live_stills(self):
        from fontTools.fontBuilder import FontBuilder
        from fontTools.pens.ttGlyphPen import TTGlyphPen
        builder = FontBuilder(1000, isTTF=True)
        names = ['.notdef', 'A', 'B']
        builder.setupGlyphOrder(names)
        builder.setupCharacterMap({65: 'A', 66: 'B'})
        glyphs = {}
        for name in names:
            pen = TTGlyphPen(None)
            pen.moveTo((50, 0)); pen.lineTo((500, 0)); pen.lineTo((250, 700)); pen.closePath()
            glyphs[name] = pen.glyph()
        builder.setupGlyf(glyphs)
        builder.setupHorizontalMetrics({name: (600, 0) for name in names})
        builder.setupHorizontalHeader(ascent=800, descent=-200)
        builder.setupNameTable(dict(familyName='Fixture', styleName='Regular', uniqueFontIdentifier='live',
                                    fullName='Fixture', psName='Fixture'))
        builder.setupOS2(); builder.setupPost(); builder.save(self.root / 'fixture.ttf')
        (self.root / 'fonts.toml').write_text(tomlkit.dumps({'base': {'file': 'fixture.ttf', 'family': 'Fixture'}}), encoding='utf-8')
        defaults = dict(font_role='base', fontsize=32, x=90, y=200, align=2, outline=1,
                        shadow=0, color='FFFFFF', outline_color='000000', effect='none', max_width=160)
        (self.root / 'defaults.toml').write_text(tomlkit.dumps({'default': defaults}), encoding='utf-8')
        rows = [dict(id='a', start=0, end=1, source_text='A', text='A'),
                dict(id='b', start=0, end=1.9, source_text='B', text='B', y=130),
                dict(id='c', start=1, end=1.9, source_text='A', text='A')]
        (self.root / 'timeline.json').write_text(json.dumps(rows), encoding='utf-8')
        config = dict(version=1, title='Live fixture', canvas=[180, 320], duration=2,
                      media='media/original.mp4', timeline='timeline.json', source_text='source_text', text='text',
                      fonts='fonts.toml', defaults='defaults.toml', overlays=[], default_font='base',
                      max_width=160, output='media', performance_ass='zh.ass', review_ass='ja.ass',
                      source_srt='ja.srt', text_srt='zh.srt', font_cache='.cache/render-fonts',
                      review=dict(font='base', fontsize=20, x=90, y=10, max_width=160, outline=1,
                                  shadow=0, line_height=1.3, gap=4),
                      ass_style=dict(fontsize=32, bold=0, outline=1, shadow=0, align=2,
                                     margin_left=0, margin_right=0, margin_vertical=0),
                      render={'full': dict(file='rendered.mp4', crf=25, audio_bitrate='96k')})
        (self.root / 'forge.toml').write_text(tomlkit.dumps(config), encoding='utf-8')
        cfg = self.root / 'preview.toml'
        doc = tomlkit.parse(cfg.read_text(encoding='utf-8'))
        doc['fonts'] = 'fonts.toml'
        doc['stills'] = {'forge': 'forge.toml'}
        doc['timeline']['defaults'] = 'defaults.toml'
        doc['timeline']['defaults_key'] = 'default'
        cfg.write_text(tomlkit.dumps(doc), encoding='utf-8')

    def test_live_stills_update_overlaps_without_encoding_video_or_fonts(self):
        self.enable_live_stills()
        first = self.preview.sync()
        self.assertTrue(first['video_state']['dirty'])
        initial = {row['id']: row for row in first['frames']}
        for side in ('original', 'rendered'):
            self.assertTrue(first['media'][side]['url'].startswith('snapshots/assets/media/'))
            self.assertTrue(initial['a'][side].startswith('snapshots/assets/frames/'))
        font_file = self.preview.output / first['fonts'][0]['url']
        font_mtime = font_file.stat().st_mtime_ns
        source = self.root / 'media/rendered.mp4'
        video_mtime = source.stat().st_mtime_ns
        rows = json.loads((self.root / 'timeline.json').read_bytes())
        rows[0]['x'] = 110
        (self.root / 'timeline.json').write_text(json.dumps(rows), encoding='utf-8')
        with patch('loupe.snapshot_video', side_effect=AssertionError('must reuse full videos')):
            second = self.preview.sync()
        updated = {row['id']: row for row in second['frames']}
        for name in ['a', 'b']:
            self.assertNotEqual(initial[name]['rendered'], updated[name]['rendered'])
        self.assertEqual(initial['c']['rendered'], updated['c']['rendered'])
        self.assertEqual(second['stills']['changed_images'], 2)
        self.assertEqual(font_file.stat().st_mtime_ns, font_mtime)
        self.assertEqual(source.stat().st_mtime_ns, video_mtime)
        self.assertEqual(first['media'], second['media'])
        for name in initial:
            self.assertEqual(initial[name]['original'], updated[name]['original'])
        # An explicitly requested full render writes the matching receipt and clears dirty.
        result = subprocess.run([sys.executable, str(TOOL.parent / 'forge/forge.py'),
                                 '--config', str(self.root / 'forge.toml'), 'render', 'full'],
                                capture_output=True, encoding='utf-8')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.preview.sync()['video_state']['dirty'])
        # Editing after export marks the unchanged full video dirty again.
        rows[2]['text'] = 'B'
        (self.root / 'timeline.json').write_text(json.dumps(rows), encoding='utf-8')
        self.assertTrue(self.preview.sync()['video_state']['dirty'])
        # Invalid current libass design cannot replace a valid published preview.
        published = (self.preview.output / 'snapshot.json').read_bytes()
        rows[0]['line_breaks'] = [99]
        (self.root / 'timeline.json').write_text(json.dumps(rows), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'Forge 快速预览准备失败'):
            self.preview.sync()
        self.assertEqual((self.preview.output / 'snapshot.json').read_bytes(), published)

    def test_live_stills_follow_stencil_edits(self):
        self.enable_live_stills()
        config = self.root / 'forge.toml'
        doc = tomlkit.parse(config.read_text(encoding='utf-8'))
        doc['overlays'] = ['events.toml']
        config.write_text(tomlkit.dumps(doc), encoding='utf-8')
        plate = dict(width=60, height=30, color='FFFFFF', stencil='plate.toml')
        (self.root / 'events.toml').write_text(tomlkit.dumps({'events': [dict(id='a', backplate=plate)]}), encoding='utf-8')
        stencil = self.root / 'plate.toml'
        fill = dict(color='FF0000', drawing='m 0 0 l 60 0 60 30 0 30')
        stencil.write_text(tomlkit.dumps({'fills': [fill]}), encoding='utf-8')
        first = self.preview.sync()
        fill['color'] = '0000FF'
        stencil.write_text(tomlkit.dumps({'fills': [fill]}), encoding='utf-8')
        second = self.preview.sync()
        self.assertNotEqual(first['revision'], second['revision'])
        before = {row['id']: row for row in first['frames']}
        after = {row['id']: row for row in second['frames']}
        def image(frames):
            return (self.preview.output / frames['a']['rendered']).read_bytes()
        self.assertNotEqual(image(before), image(after))
        self.assertEqual(before['a']['original'], after['a']['original'])
        self.assertEqual(before['c'], after['c'])

    def test_live_stills_watches_forge_media_session(self):
        self.enable_live_stills()
        config = self.root / 'forge.toml'
        doc = tomlkit.parse(config.read_text(encoding='utf-8'))
        doc.pop('media')
        doc['media_session'] = 'session.toml'
        config.write_text(tomlkit.dumps(doc), encoding='utf-8')
        session = self.root / 'session.toml'
        session.write_text(tomlkit.dumps({'input': {'media': 'media/original.mp4'}}), encoding='utf-8')
        self.preview.sync()
        published = (self.preview.output / 'snapshot.json').read_bytes()
        session.write_text(tomlkit.dumps({'input': {'media': 'media/rendered.mp4'}}), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, '原片不一致'):
            self.preview.sync()
        self.assertEqual((self.preview.output / 'snapshot.json').read_bytes(), published)

    def test_live_stills_before_first_export(self):
        self.enable_live_stills()
        cfg = self.root / 'preview.toml'
        doc = tomlkit.parse(cfg.read_text(encoding='utf-8'))
        rendered = doc['media'].pop('rendered')
        cfg.write_text(tomlkit.dumps(doc), encoding='utf-8')
        (self.root / rendered).unlink()
        snapshot = self.preview.sync()
        self.assertEqual(set(snapshot['media']), {'original'})
        self.assertTrue(snapshot['stills']['live'])
        self.assertNotIn('video_state', snapshot)
        self.assertTrue(all((self.preview.output / row['rendered']).is_file() for row in snapshot['frames']))
        self.assertIn(b'initialSnapshot', render_index(snapshot))
        doc['media']['rendered'] = rendered
        cfg.write_text(tomlkit.dumps(doc), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'rendered 视频不存在'):
            self.preview.sync()

    def test_live_stills_rejects_another_forge_project_root(self):
        cfg = self.root / 'preview.toml'
        doc = tomlkit.parse(cfg.read_text(encoding='utf-8'))
        doc['stills'] = {'forge': 'nested/forge.toml'}
        cfg.write_text(tomlkit.dumps(doc), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, '同一工程根目录'):
            Project(cfg)


if __name__ == "__main__":
    unittest.main()
