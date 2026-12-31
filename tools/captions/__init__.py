"""Caption style helpers shared by subtitle rendering and review."""
import re
import math


def render_asset_paths(defaults, rows, overlays):
    """Collect files used by the effective main and supplemental caption styles."""
    styles = {row['id']: {**defaults, **row} for row in rows}
    for event in overlays:
        base = defaults if event.get('supplemental') else styles.get(event['id'], defaults)
        styles[event['id']] = {**base, **event}
    paths = set()
    for style in styles.values():
        if style.get('source_only'):
            continue
        if 'ink_mask_track' in style:
            paths.add(style['ink_mask_track'])
        plate = style.get('backplate', {})
        if 'stencil' in plate:
            paths.add(plate['stencil'])
    return sorted(paths)


def source_line_style(style):
    """A second line for spoken captions shares timing and effects with the translation."""
    if 'source_line' not in style or style.get('supplemental') or style.get('source_only'):
        return None
    line = style['source_line']
    if not isinstance(line, dict) or set(line) != {'font_role', 'fontsize', 'outline', 'y'}:
        raise ValueError('source_line requires font_role, fontsize, outline and y')
    return line


def font_runs(text, style, fonts, event_id):
    """Resolve character-count spans using the same roles and bold defaults."""
    runs = style.get('text_runs')
    if runs is None:
        if style.get('font_role') is None:
            return []
        runs = [{'length': len(text), 'font_role': style.get('font_role')}]
        if 'bold' in style:
            runs[0]['bold'] = style['bold']
    else:
        if ('line_breaks' in style or 'line_advance' in style
                or style.get('text_layout') == 'vertical'
                or style.get('effect') == 'typewriter'):
            raise ValueError(f'text_runs cannot combine with per-row layout or typewriter: {event_id}')
        if (not runs or any(type(r.get('length')) is not int or r['length'] < 1 for r in runs)
                or sum(r['length'] for r in runs) != len(text)):
            raise ValueError(f'Invalid text_runs for {event_id}')
    result, offset = [], 0
    for run in runs:
        role = run.get('font_role', style.get('font_role'))
        if fonts is not None and role not in fonts:
            raise ValueError(f'Unknown font role {role} in {event_id}')
        spec = (fonts or {}).get(role, {})
        end = offset + run['length']
        result.append({'text': text[offset:end], 'font_role': role,
                       'bold': run.get('bold', spec.get('bold', False))})
        if 'color' in run:
            if not isinstance(run['color'], str) or not re.fullmatch('[0-9a-fA-F]{6}', run['color']):
                raise ValueError(f'Invalid text_runs color for {event_id}')
            result[-1]['color'] = run['color']
        if 'fontsize' in run:
            size = run['fontsize']
            if type(size) not in (int, float) or not math.isfinite(size) or size <= 0:
                raise ValueError(f'Invalid text_runs fontsize for {event_id}')
            result[-1]['fontsize'] = size
        if 'spacing' in run:
            result[-1]['spacing'] = run['spacing']
        offset = end
    return result
