"""Stable libass inputs shared by full renders and incremental still previews."""
from contextlib import redirect_stdout
from io import StringIO
import errno
import hashlib
import json
from pathlib import Path
import tempfile
from ..paths import PROJECT, CONFIG, source_media, setting_path, read_config
from .build import load, header, render_event
from .shadow_render import render_with_shadow
from ..fonts.prepare_fonts import main as prepare_fonts


def checksum(value):
    return hashlib.sha256(value).hexdigest()


def describe(*, for_stills=False):
    events, fonts = load()
    preamble = header(fonts[CONFIG['default_font']]['family'])
    dialogue = []
    rows = []
    for event in events:
        ass = render_with_shadow(event, fonts, render_event)
        dialogue.append(ass)
        if for_stills:
            rows.append(dict(id=event['id'], start=event['start'], end=event['end'],
                             text=event['zh'], signature=checksum(ass.encode())))
    text = preamble + ''.join(dialogue)
    sources = {role: (PROJECT / spec['file']).resolve() for role, spec in fonts.items()}
    signatures = {path: checksum(path.read_bytes()) for path in set(sources.values())}
    font_keys = {role: signatures[path] for role, path in sources.items()}
    source = source_media()
    stat = source.stat()
    revision = checksum(json.dumps([text, font_keys, stat.st_size, stat.st_mtime_ns],
                                   sort_keys=True).encode())
    plan = dict(revision=revision, fonts=font_keys, source=source.relative_to(PROJECT, walk_up=True).as_posix())
    if for_stills:
        plan.update(header=checksum(preamble.encode()), events=rows)
    return plan, text


def prepare(plan, text):
    """Publish immutable ASS and font copies, independent of editable export files."""
    output = PROJECT / '.cache/render-inputs'
    output.mkdir(parents=True, exist_ok=True)
    ass = output / (plan['revision'] + '.ass')
    if not ass.exists():
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='\n', dir=output, delete=False) as stream:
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
