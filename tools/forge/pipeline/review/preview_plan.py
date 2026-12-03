"""Describe current libass output for incremental Loupe stills, without exporting video."""
import json
import os
from ..paths import PROJECT
from ..subtitles.render_plan import describe, prepare


def main():
    plan, text = describe(for_stills=True)
    ass, fonts = prepare(plan, text)
    plan['ass'] = str(ass.relative_to(PROJECT))
    plan['fontsdir'] = os.path.relpath(fonts, PROJECT)
    print(json.dumps(plan, ensure_ascii=False))


if __name__ == '__main__':
    main()
