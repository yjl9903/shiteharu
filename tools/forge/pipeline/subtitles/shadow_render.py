"""Render layered outlines and colored shadows while keeping ink sharp.

Pass the production render_event function as the third argument. Coordinates,
timings, wrapping, font selection and animation remain owned by that renderer.
"""
import re
from .build import line, rgb, slide_zoom_tags
from ..paths import path, read_config


def render_backplate(event, layer):
    plate = event['backplate']
    width, height = plate['width'], plate['height']
    color, alpha = plate['color'], plate.get('alpha', '00')
    if (width <= 0 or height <= 0 or not re.fullmatch('[0-9a-fA-F]{6}', color)
            or not re.fullmatch('[0-9a-fA-F]{2}', alpha)):
        raise ValueError(f'Invalid backplate dimensions or color: {event["id"]}')
    # Align the rectangle to the same ASS anchor as the caption, in canvas pixels.
    column = (event['align'] - 1) % 3
    row = (event['align'] - 1) // 3
    dx = plate.get('x_offset', 0) - column * width / 2
    dy = plate.get('y_offset', 0) - (2 - row) * height / 2
    first, last = event.get('_slide_scale', (100, 100))
    x, y = event['x'] + dx * last / 100, event['y'] + dy * last / 100
    effect = event.get('effect', 'none')
    transform = fr'\pos({x:g},{y:g})'
    if effect == 'slide':
        x0 = event.get('from_x', event['x'] + 180) + dx * first / 100
        y0 = event.get('from_y', event['y']) + dy * first / 100
        transform = fr'\move({x0:g},{y0:g},{x:g},{y:g},0,{event.get("in_ms",220)})'
    elif effect == 'fade':
        transform += fr'\fad({event.get("in_ms",120)},{event.get("out_ms",100)})'
    elif effect not in ('none', 'distress'):
        raise ValueError(f'Unsupported backplate effect {effect}: {event["id"]}')
    transform += ''.join(re.findall(r'\\(?:i?clip|fad|fade)\([^()]*\)', event.get('extra_tags', '')))
    tags = fr'\an7{transform}\bord0\shad0\1c{rgb(color)}\1a&H{alpha}&\p1'
    if 'color_ramp' in plate:
        ramp = plate['color_ramp']
        duration, accel = ramp['ms'], ramp.get('accel', 1)
        if duration <= 0 or accel <= 0 or not re.fullmatch('[0-9a-fA-F]{6}', ramp['start']):
            raise ValueError(f'Invalid backplate color ramp: {event["id"]}')
        elapsed = event.get('_slide_offset_ms', 0)
        if elapsed < duration:
            tags += fr'\1c{rgb(ramp["start"])}\t({-elapsed},{duration-elapsed},{accel},\1c{rgb(color)})'
    tags += slide_zoom_tags(event)
    if 'stencil' in plate:
        groups = read_config(path(plate['stencil']))['fills']
        result = []
        elapsed = event.get('_slide_offset_ms', 0)
        for group in groups:
            paint = fr'\1c{rgb(group["color"])}'
            previous = 0
            for ms, shade in group.get('color_keys', []):
                if ms <= previous:
                    raise ValueError(f'Stencil color times must increase: {event["id"]}')
                target = fr'\1c{rgb(shade)}'
                paint += target if ms <= elapsed else fr'\t({previous-elapsed},{ms-elapsed},{target})'
                previous = ms
            result.append(line(event, group['drawing'], tags + paint, layer))
        return ''.join(result)
    return line(event, f'm 0 0 l {width} 0 {width} {height} 0 {height}', tags, layer)


def render_with_shadow(event, fonts, render_event):
    if 'chromatic_offset' in event and not event.get('source_only'):
        # Print the narrow displaced colour edges inside the original black outline.
        base = event.copy()
        distance = base.pop('chromatic_offset')
        result = render_with_shadow(base, fonts, render_event)
        for dx, color in [(-distance, 'FF9C18'), (distance, '319EEA'), (0, base['color'])]:
            result += render_event({**base, 'x': base['x'] + dx, 'outline': 0,
                                    'color': color, 'shadow': 0}, fonts)
        return result
    if 'slide_keyframes' in event and not event.get('source_only'):
        base = event.copy()
        keys = base.pop('slide_keyframes')
        duration = round((base['end'] - base['start']) * 1000)
        if (base.get('effect') != 'slide' or len(keys) < 2 or keys[0]['ms'] != 0
                or keys[-1]['ms'] != duration or any(not 0 <= k['alpha'] <= 255 for k in keys)):
            raise ValueError(f'Invalid slide_keyframes for {base["id"]}')
        scaled = any('scale' in key for key in keys)
        if scaled and any(key.get('scale', -1) < 0 for key in keys):
            raise ValueError(f'Each slide keyframe needs a nonnegative scale for {base["id"]}')
        result = ''
        for first, last in zip(keys, keys[1:]):
            ms = last['ms'] - first['ms']
            if ms <= 0:
                raise ValueError(f'Slide keyframes must advance in time: {base["id"]}')
            a, b = first['alpha'], last['alpha']
            segment = {**base, 'start': base['start'] + first['ms'] / 1000,
                       'end': base['start'] + last['ms'] / 1000,
                       'from_x': first['x'], 'x': last['x'], 'in_ms': ms, '_slide_offset_ms': first['ms'],
                       'from_y': first.get('y', base['y']), 'y': last.get('y', base['y']),
                       'extra_tags': base.get('extra_tags', '') + fr'\fade({a},{b},{b},0,{ms},{ms},{ms})'}
            if scaled:
                segment['_slide_scale'] = (first['scale'], last['scale'])
            result += render_with_shadow(segment, fonts, render_event)
        return result
    spec = event.get('soft_shadow')
    outer = event.get('outer_outline')
    if event.get('source_only') or not (spec or outer or event.get('backplate')):
        return render_event(event, fonts)
    base = {k: v for k, v in event.items() if k not in ('soft_shadow', 'outer_outline')}
    layer = base.get('layer', 1 if base.get('supplemental') else 0)
    result = render_backplate(event, layer - int(bool(outer)) - int(bool(spec))) if event.get('backplate') else ''
    if spec:
        color = spec.get('color', '000000')
        if not isinstance(color, str) or len(color) != 6 or any(ch not in '0123456789abcdefABCDEF' for ch in color):
            raise ValueError(f'Invalid soft_shadow color for {base["id"]}')
        shadow = {
            **base, 'color': color, 'outline_color': color,
            'outline': spec['spread'], 'shadow': 0, 'blur': spec['blur'],
            'x': base['x'] + spec['x'], 'y': base['y'] + spec['y'],
            'layer': layer - (2 if outer else 1),
            'extra_tags': base.get('extra_tags', '') + fr"\alpha&H{spec['alpha']}&",
        }
        if 'text_runs' in shadow:
            shadow['text_runs'] = [{**run, 'color': color} for run in shadow['text_runs']]
        shadow.pop('ink_mask_track', None)
        for key, delta in [('from_x', spec['x']), ('from_y', spec['y'])]:
            if key in shadow:
                shadow[key] += delta
        result += render_event(shadow, fonts)
    if outer:
        if outer['width'] <= base['outline']:
            raise ValueError(f'Outer outline must be wider than inner outline: {base["id"]}')
        result += render_event({**base, 'outline_color': outer['color'],
            'outline': outer['width'], 'shadow': 0, 'blur': 0, 'layer': layer - 1}, fonts)
    ink = {**base, 'layer': layer}
    if spec:
        ink.update(shadow=0, blur=0)
    return result + render_event(ink, fonts)
