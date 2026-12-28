"""Render configured video outputs, publishing only completed encodes."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from ffmpeg_args import ass_filter, media_path
from ..paths import PROJECT, CONFIG, source_media, setting_path
from ..subtitles.build import main as build
from ..subtitles.render_plan import describe, prepare


def write_receipt(video, revision):
    stat = video.stat()
    target = video.with_name(video.name + '.render.json')
    temporary = target.with_name(target.name + '.tmp')
    try:
        temporary.write_text(json.dumps(dict(revision=revision, size=stat.st_size,
                                             mtime_ns=stat.st_mtime_ns)) + '\n', encoding='utf-8', newline='\n')
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)


def main(mode):
    source = source_media()
    if not source.is_file():
        raise FileNotFoundError(f'Missing source media: {source.name}')
    build()
    options = CONFIG['render'][mode]
    output = setting_path('output')
    target = output / options['file']
    args = ['ffmpeg', '-hide_banner', '-y', '-i', media_path(source)]
    with tempfile.TemporaryDirectory(prefix=f'.render-{mode}-', dir=output) as staging:
        stage = Path(staging)
        temporary = stage / target.name
        if mode == 'soft':
            translated, original = stage / 'translated.ass', stage / 'source.ass'
            translated.write_bytes((output / CONFIG['performance_ass']).read_bytes())
            original.write_bytes((output / CONFIG['review_ass']).read_bytes())
            args += ['-i', media_path(translated), '-i', media_path(original),
                     '-map', '0:v', '-map', '0:a?', '-map', '1:0', '-map', '2:0', '-c', 'copy',
                     '-metadata:s:s:0', 'language=' + options['text_language'],
                     '-metadata:s:s:0', 'title=' + options['text_title'],
                     '-metadata:s:s:1', 'language=' + options['source_language'],
                     '-metadata:s:s:1', 'title=' + options['source_title'],
                     '-disposition:s:0', 'default', '-disposition:s:1', '0']
        else:
            plan, current_ass = describe()
            if (output / CONFIG['performance_ass']).read_text(encoding='utf-8') != current_ass:
                raise RuntimeError('Subtitle inputs changed during build; retry the render')
            ass, fonts = prepare(plan, current_ass)
            subtitle_revision = plan['revision']
            filters = ass_filter(ass.relative_to(PROJECT), fonts.relative_to(PROJECT), PROJECT)
            if options.get('width'):
                filters += f",scale={options['width']}:-2"
            args += ['-vf', filters, '-c:v', 'libx264', '-preset', 'fast', '-crf', str(options['crf']),
                     '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', options['audio_bitrate'], '-movflags', '+faststart']
        log_dir = PROJECT / '.cache/logs'
        log_dir.mkdir(parents=True, exist_ok=True)
        env = {**os.environ, 'XDG_CACHE_HOME': str(PROJECT / '.cache/fontconfig')}
        with (log_dir / f'render-{mode}.log').open('wb') as log:
            subprocess.run([*args, media_path(temporary)], cwd=PROJECT, env=env, stderr=log, check=True)
        def duration(path):
            return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries',
                    'format=duration', '-of', 'default=nw=1:nk=1', media_path(path)]))
        if abs(duration(source) - duration(temporary)) > .25:
            raise RuntimeError('Rendered duration differs from source; output was not published')
        temporary.replace(target)
        if mode != 'soft':
            write_receipt(target, subtitle_revision)
    print(target)


if __name__ == '__main__':
    main(sys.argv[1])
