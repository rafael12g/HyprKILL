"""Canonical colours and tokens for the HyprKILL presentation."""

import json
from pathlib import Path

from engine import HEX, TOKEN, contrast, readable, rgb, validate_palette


class Design:
    def __init__(self, root=None):
        self.root = root or Path(__file__).resolve().parent / 'design'
        self.system = json.loads((self.root / 'system.json').read_text())
        self.themes = tuple(self.system['themes'])

    def palette(self, variant):
        return dict(self.system['palette'], **self.system['themes'][variant or 'inferno'])

    def validate(self, palette):
        validate_palette(palette, palette)
        if set(palette) != set(self.system['palette']):
            raise ValueError('Unexpected palette roles')
        for role in ('warning', 'error', 'success', 'accent', 'accent_alt'):
            if contrast(palette[role], palette['surface_alt']) < 4.5:
                raise ValueError(f'Insufficient contrast: {role}')

    def dynamic(self, extracted):
        palette = self.palette('inferno')
        for role in ('accent', 'accent_alt', 'border_focus', 'border_secondary', 'selection', 'workspace'):
            palette[role] = extracted[role]
        for role in ('accent', 'accent_alt'):
            palette[role] = readable(palette[role], palette['surface_alt'], 4.5)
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
        tokens.update({key: str(self.system['motion'][key]) for key in ('balanced', 'performance')})
        tokens['curve'] = '{ ' + ', '.join('{ ' + ', '.join(map(str, point)) + ' }' for point in points) + ' }'
        return TOKEN.sub(lambda match: tokens[match[1]], path.read_text())


def valid_accent(value):
    return value.lower() if HEX.fullmatch(value) else None
