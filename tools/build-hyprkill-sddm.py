#!/usr/bin/env python3
"""Build a standalone HyprKILL Qt 6 greeter from the shared SDDM UI."""

import argparse
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'common' / name) for name in ('hyprkill', 'theme', 'locale')]
from design import Design
from catalogs import compile_greeter


def build(output, lrelease=None):
    if output.exists():
        raise ValueError(f'Output already exists: {output}')
    source = ROOT / 'common/sddm/themes/hyprixe-frosted'
    design = Design()
    palette = design.palette('inferno')
    shutil.copytree(source, output)
    for path in output.rglob('*.qml'):
        if path.name in ('DynamicTheme.qml', 'GlassPane.qml'):
            continue
        text = path.read_text().replace('HYPRIXE', 'HYPRKILL').replace('min_forest.jpg', 'foundry.jpg')
        text = re.sub(r'radius: [0-9]+', 'radius: 0', text)
        text = re.sub(r'\.paint\("([a-z_]+)", "#[0-9a-f]{6}"\)',
                      lambda match: f'.paint("{match[1]}", "{palette[match[1]]}")', text)
        text = re.sub(r'\.tint\("([a-z_]+)", ([0-9.]+), "#([0-9a-f]{2})[0-9a-f]{6}"\)',
                      lambda match: f'.tint("{match[1]}", {match[2]}, "#{match[3]}{palette[match[1]][1:]}")',
                      text)
        text = text.replace('#307ed6ff', palette['blood']).replace('font.weight: Font.Light', 'font.weight: Font.DemiBold')
        if path.name == 'Main.qml':
            text = text.replace('font.family: root.themeFont', f'font.family: "{design.system["type"]["ui"]}"')
            text = text.replace('font.letterSpacing: 4', 'font.letterSpacing: 2')
            text = text.replace(f'selectionColor: dynamicTheme.paint("accent", "{palette["accent"]}")',
                                f'selectionColor: "{palette["selection"]}"')
            text = text.replace(f'selectedTextColor: dynamicTheme.paint("background", "white")',
                                f'selectedTextColor: "{palette["foreground"]}"')
        path.write_text(text)
    (output / 'components/GlassPane.qml').write_text(f'''// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick

Rectangle {{
    property DynamicTheme theme
    property Item wallpaper
    property rect sampleRect: Qt.rect(0, 0, width, height)
    property real cornerRadius: 0
    color: "{palette['surface']}"
    border.color: "{palette['border']}"
    border.width: 1
}}
''')
    metadata = output / 'metadata.desktop'
    metadata.write_text(metadata.read_text().replace('Name=Hyprixe Frosted Glass', 'Name=HyprKILL')
                        .replace('Frosted Glass login screen for Hyprixe Debian', 'HyprKILL Qt 6 greeter')
                        .replace('Theme-Id=hyprixe-frosted', 'Theme-Id=hyprkill')
                        .replace('Author=Hyprixe contributors', 'Author=HyprKILL and Hyprixe contributors'))
    (output / 'theme.conf').write_text(
        f'[General]\nbackground=foundry.jpg\ndynamicPalette=\nfont={design.system["type"]["mono"]}\n')
    shutil.copyfile(ROOT / 'common/hyprkill/wallpapers/01-foundry-1080.jpg', output / 'foundry.jpg')
    if lrelease:
        compile_greeter(output / 'Main.qml', output / 'translations', lrelease)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--lrelease', default=shutil.which('lrelease') or shutil.which('lrelease-qt6'))
    args = parser.parse_args()
    build(args.output, args.lrelease)
