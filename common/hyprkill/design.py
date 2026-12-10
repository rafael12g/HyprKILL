"""Canonical colours and tokens for the HyprKILL presentation."""

import json
import os
from pathlib import Path
import re

from hyprixe_i18n import _

from engine import HEX, TOKEN, contrast, hexcolor, rgb


HIDEABLE = {'cpu', 'memory', 'custom/temperature', 'bluetooth', 'backlight',
            'custom/discharge', 'wlr/taskbar', 'custom/traylauncher'}


class Design:
    def __init__(self, root=None, config=None):
        self.root = root or Path(__file__).resolve().parent / 'design'
        self.system = json.loads((self.root / 'system.json').read_text())
        self.themes = tuple(self.system['themes'])
        self.system['hidden_modules'] = []
        default_config = Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config')
        self.preferences = (default_config if config is None else config) / 'hyprkill/appearance.json'
        try:
            custom = json.loads(self.preferences.read_text())
        except FileNotFoundError:
            return
        if not isinstance(custom, dict) or set(custom) - {'fonts', 'palette', 'hidden_modules'}:
            raise ValueError(_('Invalid arguments'))
        fonts = custom.get('fonts', {})
        palette = custom.get('palette', {})
        hidden = custom.get('hidden_modules', [])
        if (not isinstance(hidden, list)
                or not all(isinstance(item, str) and item in HIDEABLE for item in hidden)):
            raise ValueError(_('Invalid arguments'))
        if (not isinstance(fonts, dict) or set(fonts) - {'ui', 'heading', 'mono'}
                or not all(isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 ._-]{0,59}', value)
                           for value in fonts.values())):
            raise ValueError(_('Invalid arguments'))
        if (not isinstance(palette, dict) or set(palette) - set(self.system['palette'])
                or not all(isinstance(value, str) and valid_accent(value) for value in palette.values())):
            raise ValueError(_('Invalid arguments'))
        self.system['type'].update(fonts)
        self.system['hidden_modules'] = hidden
        self.system['themes']['inferno'].update({role: color.lower() for role, color in palette.items()})
        self.validate(self.palette('inferno'))

    def palette(self, variant):
        return dict(self.system['palette'], **self.system['themes'][variant or 'inferno'])

    def validate(self, palette):
        if set(palette) != set(self.system['palette']):
            raise ValueError('Unexpected palette roles')
        for color in palette.values():
            rgb(color)
        for surface in ('background', 'carbon', 'surface', 'surface_alt', 'selection', 'workspace'):
            if contrast(palette['foreground'], palette[surface]) < 4.5:
                raise ValueError(f'Insufficient foreground contrast: {surface}')
        for role in ('foreground_muted', 'warning', 'error', 'success', 'accent', 'accent_alt'):
            for surface in ('background', 'surface', 'surface_alt'):
                if contrast(palette[role], palette[surface]) < 4.5:
                    raise ValueError(f'Insufficient contrast: {role}/{surface}')

    def dynamic(self, extracted):
        palette = self.palette('inferno')
        for role in ('accent', 'accent_alt', 'border_focus', 'border_secondary', 'selection', 'workspace'):
            palette[role] = extracted[role]
        for role in ('accent', 'accent_alt'):
            palette[role] = legible(palette[role], palette)
        self.validate(palette)
        return palette

    def render(self, path, palette=None):
        palette = self.palette('inferno') if palette is None else palette
        self.validate(palette)
        tokens = dict(palette)
        for key, value in palette.items():
            tokens[key + '_hex'] = value[1:]
            tokens[key + '_rgb'] = ', '.join(str(round(channel * 255)) for channel in rgb(value))
        for group in ('type', 'geometry'):
            tokens.update({('border_width' if key == 'border' else key): str(value)
                           for key, value in self.system[group].items()})
        points = self.system['motion']['curve']
        tokens.update({key: str(self.system['motion'][key]) for key in ('balanced', 'performance', 'transition')})
        tokens['curve'] = '{ ' + ', '.join('{ ' + ', '.join(map(str, point)) + ' }' for point in points) + ' }'
        return TOKEN.sub(lambda match: tokens[match[1]], path.read_text())


def legible(color, palette):
    surfaces = [palette[role] for role in ('background', 'surface', 'surface_alt')]
    target = palette['foreground']
    for step in range(21):
        weight = step / 20
        candidate = hexcolor(a + (b - a) * weight for a, b in zip(rgb(color), rgb(target)))
        if all(contrast(candidate, surface) >= 4.5 for surface in surfaces):
            return candidate
    return target


def valid_accent(value):
    return value.lower() if HEX.fullmatch(value) else None
