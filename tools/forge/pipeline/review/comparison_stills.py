#!/usr/bin/env python3
"""Extract the selected frame, or the midpoint, from each comparison clip."""
import json, subprocess
from ffmpeg_args import media_path
from ..paths import PROJECT, setting_path, read_config
from pathlib import Path

root = PROJECT
for clip in read_config(setting_path('clips'))['clips']:
    path = setting_path('comparisons') / (clip['name'] + '.mp4')
    sample = clip.get('still_at', (clip['start'] + clip['end']) / 2)
    if not clip['start'] <= sample < clip['end']:
        raise ValueError(f'Comparison still outside clip: {clip["name"]}')
    t = sample - clip['start']
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', str(t), '-i',
                    media_path(path), '-frames:v', '1', '-q:v', '2', '-update', '1',
                    media_path(path.with_suffix('.jpg'))], check=True)
print('Extracted comparison stills')
