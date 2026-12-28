"""Describe current libass output for incremental Loupe stills, without exporting video."""
import json
from ..paths import PROJECT
from ..subtitles.render_plan import describe, prepare


def main():
    plan, text = describe(for_stills=True)
    ass, fonts = prepare(plan, text)
    plan['ass'] = ass.relative_to(PROJECT).as_posix()
    plan['fontsdir'] = fonts.relative_to(PROJECT).as_posix()
    print(json.dumps(plan, ensure_ascii=False))


if __name__ == '__main__':
    main()
