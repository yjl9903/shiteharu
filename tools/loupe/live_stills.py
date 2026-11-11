"""Content-addressed preview assets and fresh libass stills; never encode a full film."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
from PIL import Image
from project import REPOSITORY


def key(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()[:24]


def media_key(source):
    stat = source.stat()
    return key([stat.st_size, stat.st_mtime_ns])


def same_media(previous, metadata, source):
    return previous.get('source') == metadata['source'] and previous.get('input_key') == media_key(source)


def cached_media(output, source, metadata, side, previous, convert):
    old = (previous or {}).get('media', {}).get(side, {})
    identity = media_key(source)
    if same_media(old, metadata, source) and (output / old.get('url', '__missing__')).is_file():
        return {**old, 'input_key': identity}
    folder = output / 'snapshots/assets/media' / key([side, metadata['source'], identity])
    record = folder / 'media.json'
    if record.is_file():
        result = json.loads(record.read_text())
        if (output / result['url']).is_file():
            return result
    folder.mkdir(parents=True, exist_ok=True)
    name, measured = convert(source, metadata, folder, side)
    result = {**metadata, **measured, 'input_key': identity,
              'url': str((folder / name).relative_to(output))}
    record.write_text(json.dumps(result) + '\n')
    return result


def prepare_plan(project):
    config = project.config['stills']['forge']
    result = subprocess.run([sys.executable, str(REPOSITORY / 'tools/forge/forge.py'),
                             '--config', str(project.resolve(config)), 'preview-plan'],
                            capture_output=True, text=True)
    if result.returncode:
        print(result.stderr, file=sys.stderr)
        raise ValueError('Forge 快速预览准备失败，请检查字幕设计和字体')
    plan = json.loads(result.stdout)
    if project.resolve(plan['source']) != project.resolve(project.config['media']['original']):
        raise ValueError('Forge 与 Loupe 的原片不一致')
    expected = {e['id']: (e['start'], e['end'], e['text']) for e in project.timeline()}
    actual = {e['id']: (e['start'], e['end'], e['text']) for e in plan['events']}
    if actual != expected:
        raise ValueError('Forge 与 Loupe 的字幕时间轴不一致')
    return plan


def video_state(source, plan):
    receipt = source.with_name(source.name + '.render.json')
    exported = json.loads(receipt.read_text()) if receipt.is_file() else {}
    stat = source.stat()
    clean = (exported.get('revision') == plan['revision'] and exported.get('size') == stat.st_size
             and exported.get('mtime_ns') == stat.st_mtime_ns)
    return dict(dirty=not clean, revision=exported.get('revision'), current_revision=plan['revision'])


def filter_path(path):
    return str(path).replace('\\', '\\\\').replace("'", "'\\''").replace(':', '\\:')


def render_frames(project, inputs, output, plan, previous, width, run):
    source = inputs['videos'][0]
    metadata = inputs['media']['original']
    fps = metadata['fps']
    limit = metadata['duration']
    height = max(2, round(width / metadata['display_ratio'] / 2) * 2)
    folder = output / 'snapshots/assets/frames'
    folder.mkdir(parents=True, exist_ok=True)
    source_key = media_key(source)
    previous_rows = {row['frame']: row for row in (previous or {}).get('frames', [])}
    reusable = same_media((previous or {}).get('media', {}).get('original', {}), metadata, source)
    renderer = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    rows, jobs = [], {}
    for event in inputs['timeline']:
        requested = event['start'] + min(.6, (event['end'] - event['start']) / 2)
        frame = max(0, min(round(requested * fps), math.ceil(limit * fps) - 1))
        time = frame / fps
        active = [e['signature'] for e in plan['events']
                  if math.floor(e['start'] * 100 + 1e-7) / 100 <= time
                  < math.floor(e['end'] * 100 + 1e-7) / 100]
        base = [metadata['source'], source_key, frame, fps, width, height, renderer]
        row = dict(id=event['id'], time=time, frame=frame)
        for side in ('original', 'rendered'):
            identity = key(base + ([plan['header'], plan['fonts'], active] if side == 'rendered' else []))
            target = folder / (identity + '.jpg')
            row[side] = str(target.relative_to(output))
            if target.is_file():
                continue
            old = previous_rows.get(frame, {}).get(side)
            if side == 'original' and reusable and old and (output / old).is_file():
                with Image.open(output / old) as image:
                    if image.size == (width, height):
                        row[side] = old
                        continue
            jobs[identity] = (side, time, target)
        rows.append(row)

    def render(job):
        side, time, target = job
        filters = f'setpts=PTS+{time}/TB'
        if side == 'rendered':
            filters += f",ass='{filter_path(plan['ass'])}':fontsdir='{filter_path(plan['fontsdir'])}'"
        filters += f',scale={width}:{height},setsar=1'
        temporary = target.with_name(target.stem + '.tmp.jpg')
        try:
            run(['-threads', '2', '-ss', str(time), '-i', source, '-frames:v', '1',
                 '-vf', filters, '-q:v', '3', '-threads', '1', temporary], cwd=project.root)
            if not temporary.is_file():
                raise ValueError('快速预览未生成画面')
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)

    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(render, jobs.values()))
    return rows, len(jobs)
