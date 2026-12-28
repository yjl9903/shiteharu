"""FFmpeg arguments shared by Forge and Loupe."""
from functools import cache
import os
from pathlib import Path
import subprocess


def _extended(value):
    if value.startswith('\\\\?\\'):
        return value
    if value.startswith('\\\\'):
        return '\\\\?\\UNC\\' + value[2:]
    return '\\\\?\\' + value


def media_path(path):
    """Long filenames for Windows builds of FFmpeg/ffprobe using MAX_PATH."""
    value = str(path)
    if os.name == 'nt' and len(value.encode('utf-16-le')) >= 260 * 2:
        return _extended(str(Path(path).resolve()))
    return value


def image_sequence(folder, pattern):
    # image2 interprets percent escapes in the entire path, including directories.
    parent, name = os.path.split(media_path(Path(folder) / pattern))
    return os.path.join(parent.replace('%', '%%'), name)


def _short_path(path):
    from ctypes import create_unicode_buffer, windll
    buf = create_unicode_buffer(32768)
    length = windll.kernel32.GetShortPathNameW(_extended(str(path)), buf, len(buf))
    if 0 < length < len(buf):
        alias = buf.value.removeprefix('\\\\?\\')
        if alias.isascii() and not alias.startswith('UNC\\'):
            return Path(alias)


def _stage_filter_inputs(files, cleanup):
    import shutil
    import tempfile
    tmp = tempfile.TemporaryDirectory(prefix='ass-')
    cleanup(tmp.cleanup)
    folder = Path(tmp.name)
    if not str(folder).isascii() or len(str(folder)) >= 240:
        folder = _short_path(folder)
    if not folder or len(str(folder)) >= 240:
        raise ValueError('请将 TEMP 指向较短的英文目录，再启动字幕渲染')
    for i, (source, _, _) in enumerate(files):
        shutil.copyfile(source, folder / (str(i) + source.suffix))
    return folder


@cache
def _command_copy(files):
    """Reuse the same fonts throughout a single Forge command."""
    import atexit
    return _stage_filter_inputs(files, atexit.register)


def _windows_filter_path(path, cwd, cleanup):
    """Older libass uses ANSI file APIs and can silently skip the entire font set."""
    source = (cwd / path).resolve()
    directory = source.is_dir()
    entries = sorted(p for p in source.iterdir() if p.is_file()) if directory else [source]
    names = [item.name for item in entries] if directory else []
    extra = max((1 + len(name) for name in names), default=0)
    full = str(source)
    ansi = full.encode('mbcs', 'replace')
    if (len(ansi) + extra < 260 and str(path).isascii() and all(n.isascii() for n in names)
            and ansi.decode('mbcs') == full):
        return Path(path).as_posix()
    alias = _short_path(source)
    if alias and len(str(alias)) + extra < 260 and all(n.isascii() for n in names):
        return alias.as_posix()
    files = []
    for entry in entries:
        stat = entry.stat()
        files.append((entry, stat.st_size, stat.st_mtime_ns))
    stage = _stage_filter_inputs(files, cleanup) if cleanup else _command_copy(tuple(files))
    return (stage if directory else stage / ('0' + source.suffix)).as_posix()


def filter_path(path, cwd, cleanup=None):
    """Quote a path for both FFmpeg's option parser and its filter graph parser."""
    value = _windows_filter_path(path, cwd, cleanup) if os.name == 'nt' else Path(path).as_posix()
    for special in ("\\':", "\\'[],;"):
        value = ''.join(('\\' if c in special else '') + c for c in value)
    return value


def ass_filter(ass, fonts, cwd, cleanup=None):
    return f'ass=filename={filter_path(ass, cwd, cleanup)}:fontsdir={filter_path(fonts, cwd, cleanup)}'


@cache
def options():
    help_text = subprocess.check_output(['ffmpeg', '-hide_banner', '-h', 'full'])
    return {line.split()[0].partition(b'[')[0] for line in help_text.splitlines() if line.startswith(b'-')}


def frame_sync(mode):
    # Each extraction has a single output. FFmpeg 4.4 sets the same mode globally.
    return ['-fps_mode' if b'-fps_mode' in options() else '-vsync', mode]


def video_filter_file(path):
    option = '-filter_script:v' if b'-filter_script' in options() else '-/filter:v'
    return [option, path]
