"""Map the upstream KDE scheme and Kvantum artwork to opaque surfaces."""

import re
from engine import luminance, rgb


ROLES = {
    'BackgroundNormal': 'surface', 'BackgroundAlternate': 'surface_alt',
    'ForegroundNormal': 'foreground', 'ForegroundInactive': 'foreground_muted',
    'ForegroundActive': 'accent', 'ForegroundLink': 'accent_alt',
    'ForegroundVisited': 'accent_alt', 'ForegroundNegative': 'error',
    'ForegroundNeutral': 'warning', 'ForegroundPositive': 'success',
    'DecorationFocus': 'border_focus', 'DecorationHover': 'accent',
}


def kde_scheme(text, palette):
    group = ''
    result = []
    for line in text.splitlines():
        if line.startswith('['):
            group = line
        key = line.partition('=')[0]
        if group.startswith('[Colors:') and key in ROLES:
            role = ROLES[key]
            if group == '[Colors:Selection]' and key.startswith('Background'):
                role = 'selection'
            values = ','.join(str(round(channel * 255)) for channel in rgb(palette[role]))
            line = f'{key}={values}'
        result.append(line)
    return '\n'.join(result) + '\n'


def paint_color(color, palette, key=''):
    red, green, blue = rgb(color)
    if 'highlight' in key:
        return palette['foreground' if 'text' in key else 'selection']
    if 'text' in key:
        return palette['foreground_muted' if 'disabled' in key else 'foreground']
    if 'link' in key:
        return palette['accent_alt']
    if luminance(color) > .71:
        return palette['selection' if blue - red > .08 else 'surface']
    if red > .55 and red > green * 1.4:
        return palette['error']
    if blue > red + .1 and green > red + .1:
        return palette['border_focus']
    if luminance(color) > .29:
        return palette['border']
    if luminance(color) > .13:
        return palette['foreground_muted']
    return palette['foreground']


def kvantum(text, palette, extension):
    if extension == '.svg':
        # Paint literals only. SVG IDs, links and inherited geometry are kept.
        return re.sub(r'(?<=[=:"\s;])#[0-9a-fA-F]{6}(?![a-zA-Z0-9])',
                      lambda match: paint_color(match[0], palette), text)
    result = []
    for line in text.splitlines():
        key = line.partition('=')[0]
        if key in ('translucent_windows', 'blurring', 'popup_blurring', 'blur_translucent',
                   'transparent_dolphin_view', 'transparent_ktitle_label',
                   'transparent_pcmanfm_sidepane', 'transparent_menutitle'):
            line = f'{key}=false'
        line = re.sub(r'(?<==)#[0-9a-fA-F]{6}', lambda match: paint_color(match[0], palette, key), line)
        result.append(line)
    return '\n'.join(result) + '\n'
