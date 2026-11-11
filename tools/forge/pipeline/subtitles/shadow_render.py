"""Render layered outlines and soft black shadows while keeping ink sharp.

Pass the production render_event function as the third argument. Coordinates,
timings, wrapping, font selection and animation remain owned by that renderer.
"""
def render_with_shadow(event, fonts, render_event):
    spec = event.get('soft_shadow')
    outer = event.get('outer_outline')
    if not spec and not outer:
        return render_event(event, fonts)
    base = {k: v for k, v in event.items() if k not in ('soft_shadow', 'outer_outline')}
    layer = base.get('layer', 1 if base.get('supplemental') else 0)
    result = ''
    if spec:
        shadow = {
            **base, 'color': '000000', 'outline_color': '000000',
            'outline': spec['spread'], 'shadow': 0, 'blur': spec['blur'],
            'x': base['x'] + spec['x'], 'y': base['y'] + spec['y'],
            'layer': layer - (2 if outer else 1),
            'extra_tags': base.get('extra_tags', '') + fr"\alpha&H{spec['alpha']}&",
        }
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
