"""Read-only migration preflight; never repair inputs or use cached substitutes."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from fontTools.ttLib import TTCollection, TTFont, TTLibError

from ..paths import PROJECT, REPOSITORY, CONFIG, is_relative, read_config
from captions import render_asset_paths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--no-media', action='store_true')
    args = parser.parse_args()
    errors = []
    checked = set()

    def require(value):
        relative = Path(value)
        if not is_relative(value):
            errors.append(f'{relative.name}: expected project-relative path')
            return None
        file = PROJECT / relative
        if not file.resolve().is_relative_to(REPOSITORY):
            errors.append(f'{value}: outside repository')
            return None
        if any(p.is_symlink() for p in [file, *file.parents]):
            errors.append(f'{value}: symlink input; prepare real files')
            return None
        if not file.is_file():
            errors.append(f'{value}: missing input')
            return None
        checked.add(file.resolve())
        return file

    timeline = require(CONFIG['timeline'])
    defaults = require(CONFIG['defaults'])
    if 'clips' in CONFIG:
        require(CONFIG['clips'])
    overlays = []
    for pattern in CONFIG['overlays']:
        if not is_relative(pattern):
            errors.append('overlays: expected project-relative pattern')
            continue
        matches = sorted(PROJECT.glob(pattern))
        if not matches:
            errors.append(f'{pattern}: no design inputs')
        for file in matches:
            if require(file.relative_to(PROJECT).as_posix()):
                overlays.extend(read_config(file)['events'])
    if timeline and defaults:
        data = read_config(timeline) if timeline.suffix == '.toml' else json.loads(timeline.read_bytes())
        rows = data[CONFIG['collection']] if CONFIG.get('collection') else data
        for asset in render_asset_paths(read_config(defaults)['default'], rows, overlays):
            require(asset)

    manifest = REPOSITORY / 'fonts/local-fonts.toml'
    local_fonts = {f['file']: f for f in read_config(manifest)['fonts']} if manifest.is_file() else {}
    checked_fonts = set()

    def font(value):
        file = require(value)
        if not file or not file.resolve().is_relative_to(REPOSITORY / 'fonts/local') or file.resolve() in checked_fonts:
            return
        checked_fonts.add(file.resolve())
        record = local_fonts.get(file.name)
        if not record:
            errors.append(f'{value}: missing entry in fonts/local-fonts.toml')
            return
        try:
            collection = file.suffix.lower() in ('.ttc', '.otc')
            with (TTCollection if collection else TTFont)(file, lazy=True) as resource:
                faces = resource.fonts if collection else [resource]
                names = [face['name'].getDebugName(6) for face in faces]
                versions = {face['name'].getDebugName(5) for face in faces}
            if names != record['postscript_names'] or versions != {record['version']}:
                errors.append(f'{value}: font face or version mismatch')
        except TTLibError as exc:
            errors.append(f'{value}: invalid font ({exc})')

    fonts_file = require(CONFIG['fonts'])
    if fonts_file:
        for item in read_config(fonts_file).values():
            font(item['file'])
    if CONFIG.get('research'):
        recipe_file = require(CONFIG['research'])
        if recipe_file:
            recipe = read_config(recipe_file)
            for section, keys in [('diamond', ('source', 'license')),
                                  ('ripple', ('source', 'license')),
                                  ('fracture', ('original', 'fallback', 'license'))]:
                for key in keys:
                    if key in recipe.get(section, {}):
                        require(recipe[section][key])
            if recipe.get('label_font'):
                font(recipe['label_font'])

    session = None
    if CONFIG.get('media_session'):
        session_file = require(CONFIG['media_session'])
        if session_file:
            session = read_config(session_file)['input']
    if not args.no_media:
        if session:
            media = require(session['media'])
            if not session.get('media_sha256'):
                errors.append('session input: missing media_sha256')
            elif media:
                with media.open('rb') as stream:
                    if hashlib.file_digest(stream, 'sha256').hexdigest() != session['media_sha256']:
                        errors.append(f'{session["media"]}: SHA-256 mismatch')
        elif CONFIG.get('media'):
            require(CONFIG['media'])
            print('NOTE: direct media configuration has no session SHA-256 baseline')
        for executable, option, capabilities in [
            ('ffmpeg', '-filters', ('ass',)),
            ('ffmpeg', '-encoders', ('libx264', 'aac')),
            ('ffprobe', '-version', ()),
        ]:
            try:
                result = subprocess.run([executable, '-hide_banner', option],
                                        capture_output=True, encoding='utf-8', timeout=20, check=True)
                names = {fields[1] for line in result.stdout.splitlines() if len(fields := line.split()) >= 2}
                for capability in capabilities:
                    if capability not in names:
                        errors.append(f'{executable}: missing {capability}')
            except (OSError, subprocess.SubprocessError):
                errors.append(f'{executable}: unavailable or failed {option}')

    for error in errors:
        print(f'ERROR: {error}')
    print(f'{len(checked)} input files checked; {len(errors)} errors. '
          + ('Media/tool checks SKIPPED.' if args.no_media else 'Media/tool checks included.'))
    print('Preparation: docs/migration.md and fonts/SOURCES.md. '
          'This does not validate rendered output, evidence images or optional research candidates.')
    raise SystemExit(1 if errors else 0)


if __name__ == '__main__':
    main()
