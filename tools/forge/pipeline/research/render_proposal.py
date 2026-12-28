"""Render the complete current font proof without modifying production output."""
from pathlib import Path
from ffmpeg_args import ass_filter, media_path
from ..paths import PROJECT, CONFIG, research, path, source_media, design_files, setting_path
RESEARCH=research()
import json,os,subprocess,tomllib,sys
H=path(RESEARCH['directory']);ROOT=PROJECT
source=source_media()
ass=H/'proposed-full.ass';out=H/'current-full.mp4';temp=H/'current-full.rendering.mp4'
with (H/'full-render.log').open('wb') as log:
 subprocess.run(['ffmpeg','-hide_banner','-y','-i',media_path(source),'-vf',ass_filter(ass.relative_to(H), 'render-fonts', H) + ',scale=1280:-2','-c:v','libx264','-preset','veryfast','-crf','21','-threads','4','-pix_fmt','yuv420p','-an','-movflags','+faststart','-progress',media_path(H/'full-render-progress.txt'),media_path(temp)],cwd=H,stderr=log,stdout=subprocess.DEVNULL,env={**os.environ,'XDG_CACHE_HOME':str(H/'cache')},check=True)
probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration:stream=width,height,codec_name','-of','json',media_path(temp)]))
source_info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','json',media_path(source)]))
if abs(float(probe['format']['duration'])-float(source_info['format']['duration']))>.25:raise RuntimeError('Incomplete full render')
temp.replace(out)
print('Font proposal video ready:',probe['format']['duration'],'seconds',flush=True)
