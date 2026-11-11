"""Stable libass inputs shared by full renders and incremental still previews."""
from contextlib import redirect_stdout
from io import StringIO
import errno
import hashlib
import json
import os
from pathlib import Path
import tempfile
from ..paths import PROJECT, CONFIG, source_media, setting_path, read_config
from .build import load, header, render_event
from .shadow_render import render_with_shadow
from ..fonts.prepare_fonts import main as prepare_fonts


def checksum(value):
    return hashlib.sha256(value).hexdigest()


def describe():
    events, fonts = load()
    preamble = header(fonts[CONFIG['default_font']]['family'])
    rows = []
    for event in events:
        ass = render_with_shadow(event, fonts, render_event)
        rows.append(dict(id=event['id'], start=event['start'], end=event['end'],
                         text=event['zh'], signature=checksum(ass.encode()), ass=ass))
    text = preamble + ''.join(row['ass'] for row in rows)
    font_keys = {role: checksum((PROJECT / spec['file']).read_bytes()) for role, spec in fonts.items()}
    source = source_media()
    stat = source.stat()
    revision = checksum(json.dumps([text, font_keys, stat.st_size, stat.st_mtime_ns],
                                   sort_keys=True).encode())
    return dict(revision=revision, header=checksum(preamble.encode()), events=rows,
                fonts=font_keys, source=os.path.relpath(source, PROJECT)), text


def prepare(plan, text):
    """Publish immutable ASS and font copies, independent of editable export files."""
    output = PROJECT / '.cache/render-inputs'
    output.mkdir(parents=True, exist_ok=True)
    ass = output / (plan['revision'] + '.ass')
    if not ass.exists():
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=output, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(text)
        try:
            temporary.replace(ass)
        finally:
            temporary.unlink(missing_ok=True)
    fonts_root = output / 'fonts'
    fonts_root.mkdir(exist_ok=True)
    fonts = fonts_root / checksum(json.dumps(plan['fonts'], sort_keys=True).encode())
    if not fonts.exists():
        with tempfile.TemporaryDirectory(prefix='pending-', dir=fonts_root) as staging:
            stage = Path(staging)
            with redirect_stdout(StringIO()):
                prepare_fonts(output=stage)
            specs = read_config(setting_path('fonts'))
            if specs.keys() != plan['fonts'].keys():
                raise RuntimeError('Font inputs changed during preparation; retry the render')
            for role, signature in plan['fonts'].items():
                prepared = stage / (role + Path(specs[role]['file']).suffix)
                if checksum(prepared.read_bytes()) != signature:
                    raise RuntimeError('Font inputs changed during preparation; retry the render')
            try:
                stage.rename(fonts)
            except OSError as exc:
                # Another preview/render may have published the same immutable font set.
                if exc.errno not in (errno.EEXIST, errno.ENOTEMPTY) or not fonts.is_dir():
                    raise
    return ass, fonts
