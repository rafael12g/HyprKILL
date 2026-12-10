#!/usr/bin/env python3
"""Render an illustration as a full-bleed field of coloured ASCII glyphs."""

import argparse
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

COLUMNS, ROWS = 320, 120
GLYPHS = " .`':,-~;=+!*%&#@"
OUTPUT = Path(__file__).resolve().parents[1] / 'common/hyprkill/wallpapers'


def render(image, font_path, width, height):
    grid = ImageOps.fit(image.convert('RGB'), (COLUMNS, ROWS), Image.Resampling.LANCZOS)
    grid = ImageEnhance.Color(grid).enhance(1.40)
    cell_width = width / COLUMNS
    cell_height = height / ROWS
    font = ImageFont.truetype(font_path, round(cell_width * 1.65))
    canvas = Image.new('RGB', (width, height), '#0a0909')
    draw = ImageDraw.Draw(canvas)
    for y in range(ROWS):
        for x in range(COLUMNS):
            red, green, blue = grid.getpixel((x, y))
            brightness = (54*red + 183*green + 19*blue) / (256*255)
            mark = GLYPHS[min(len(GLYPHS)-1, round(brightness**.49 * (len(GLYPHS)-1)))]
            if mark == ' ':
                continue
            # Lift midtones enough for glyphs to read on matte displays.
            ink = tuple(min(255, round(11+263*(channel/255)**.65)) for channel in (red, green, blue))
            draw.text((x*cell_width, (y+.5)*cell_height), mark, font=font, fill=ink, anchor='lm')
    return canvas


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--font', default=None)
    args = parser.parse_args()
    font = args.font or subprocess.check_output(['fc-match','-f','%{file}','JetBrains Mono'],text=True)
    with Image.open(args.source) as source:
        for width, height in ((1920,1080),(2560,1440)):
            render(source, font, width, height).save(OUTPUT / f'07-duel-{height}.jpg',
                                                    quality=95, optimize=True, progressive=True)
