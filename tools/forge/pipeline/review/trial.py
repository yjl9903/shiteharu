"""Prepare a separate review copy. Never publish or change the session baseline."""
from pathlib import Path
import shutil
import sys
import tempfile
import tomlkit

from ..paths import CONFIG, PROJECT, REPOSITORY, read_config, setting_path, source_media


def main():
    if PROJECT.parent != REPOSITORY / 'production':
        raise ValueError('Trial copies require a production project')
    media = REPOSITORY / 'downloads/reacquired' / source_media().name
    if not media.is_file():
        raise FileNotFoundError(f'Missing trial media: downloads/reacquired/{media.name}')
    preview = read_config(PROJECT / 'preview.toml')
    # Keep the same depth as production/<project> for shared asset references.
    cache = REPOSITORY / '.cache'
    cache.mkdir(exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix=f'trial-{PROJECT.name}-', dir=cache))
    for source in [setting_path('timeline'), *(PROJECT / 'design').rglob('*.toml')]:
        dest = root / source.relative_to(PROJECT)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
    title = '【试排 · 候选片源】' + CONFIG['title']
    original = media.relative_to(root, walk_up=True).as_posix()
    config = {k: v for k, v in CONFIG.items() if k not in ('media_session', 'research')}
    config.update(title=title, media=original, output='trial-output')
    preview.update(title=title, media={'original': original}, stills={'forge': 'forge.toml'})
    preview.pop('output', None)
    for name, data in [('forge.toml', config), ('preview.toml', preview)]:
        dest = root / name
        if not dest.resolve().is_relative_to(root):
            raise ValueError('Trial configuration must stay inside the review copy')
        dest.write_text(tomlkit.dumps(data), encoding='utf-8', newline='\n')
    print(f'Trial only: {original}', file=sys.stderr)
    print(root.relative_to(REPOSITORY).as_posix())


if __name__ == '__main__':
    main()
