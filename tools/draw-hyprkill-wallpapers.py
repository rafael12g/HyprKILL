#!/usr/bin/env python3
"""Render six hand-designed ASCII compositions. Requires Pillow and JetBrains Mono."""

import argparse
from pathlib import Path
import math
import shutil
import subprocess

from PIL import Image, ImageDraw, ImageFont

OUTPUT = Path(__file__).resolve().parents[1] / 'common/hyprkill/wallpapers'
SCENES = ('foundry', 'reactor', 'vector', 'terminal', 'horizon', 'monolith')
COLUMNS, ROWS = 120, 45


def artwork(scene):
    cells = {}

    def put(x, y, char, weight=1):
        if 0 <= x < COLUMNS and 0 <= y < ROWS:
            cells[x, y] = char, weight

    def trace(x1, y1, x2, y2, char, weight=1):
        steps = max(abs(x1-x2), abs(y1-y2), 1)
        for i in range(steps + 1):
            t = i / steps
            put(round(x1+(x2-x1)*t), round(y1+(y2-y1)*t), char, weight)

    def label(x, y, value, weight=2):
        for i, char in enumerate(value):
            if char != ' ':
                put(x+i, y, char, weight)

    if scene == 'foundry':
        # Fine engraved lines gather into a sweep on the lower right.
        marks = '._-~=+'
        for x in range(10, COLUMNS):
            t = (x - 10) / (COLUMNS - 10)
            bend = 10 * math.sin(t * math.pi) ** 2
            center = 36 - 17 * t - bend + 5 * t**4
            spacing = .35 + 1.24 * math.sin(t * math.pi) ** 2
            for line in range(13):
                k = line - 6
                y = center + k * spacing + .11 * k * k * t
                if x < 23 + abs(k) or x > 118 - abs(k):
                    continue
                slope = -.38 * math.sin(2 * math.pi * t) + .09 * k * math.sin(2 * math.pi * t) - .15
                char = '/' if slope < -.21 else chr(92) if slope > .21 else marks[(x+line) % len(marks)]
                tone = 2 if line in (3, 4) and .30 < t < .82 else 1 if line in (5, 6, 7, 8) and .39 < t < .91 else 0
                put(x, round(y), char, tone)
    elif scene == 'reactor':
        for y in range(7, 40):
            for x in range(20, 100):
                r = math.hypot((x-60)*.55, y-24)
                if 12 < r < 15 or 8 < r < 9:
                    put(x, y, '#:+='[(x*9+y*7)%4], 2 if 12 < r < 13 else 1)
        label(54, 24, '[  CORE  ]', 2)
    elif scene == 'vector':
        for i in range(9):
            x = 20 + i*8
            trace(x, 38, x+20, 12, '/' if i%2 else '+', 2 if i%3==0 else 1)
            trace(x+20, 12, x+28, 12, '_')
    elif scene == 'terminal':
        trace(29, 13, 91, 13, '-')
        trace(29, 35, 91, 35, '-')
        for x in (29, 91):
            trace(x, 14, x, 34, '|')
        for x in range(34, 86):
            put(x, 25 + round(3*math.sin(x*.31)*math.sin(x*.12)), '=', 2)
        label(34, 17, '> SIGNAL', 1)
    elif scene == 'horizon':
        for x in range(8, 112):
            y = 33 + round(2*math.sin(x*.22)+math.cos(x*.43))
            put(x, y, '_')
            if x%13==0:
                trace(x, y, x, y-4-(x%6), '|', 2)
                label(x+1, y-4, '//', 1)
        for offset in range(3):
            trace(7, 38+offset, 112, 38+offset, '.', 0)
    else:
        for y in range(13, 33):
            trace(54, y, 66, y, '/' if y%2 else '#', 1)
        trace(54, 12, 66, 12, '=', 2)
        trace(41, 34, 79, 34, '-', 0)

    if scene != 'foundry':
        label(5, 3, 'H Y P R K I L L', 2)
        label(5, ROWS-4, '+-- ' + scene.upper(), 1)
        label(101, ROWS-4, '::::  ////', 1)
    return cells


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font', type=Path)
    args = parser.parse_args()
    font = args.font
    if font is None and shutil.which('fc-match'):
        font = Path(subprocess.check_output(['fc-match', '-f', '%{file}', 'JetBrains Mono'], text=True))
    for number, scene in enumerate(SCENES, 1):
        ink = {
            'foundry': ('#514945','#b6a89b','#984b55'),
            'monolith': ('#272727','#505050','#929292'),
        }.get(scene, ('#282423','#57504c','#a65446'))
        for width, height in ((1920,1080),(2560,1440)):
            canvas = Image.new('RGB',(width,height),'#0c0b0b')
            draw = ImageDraw.Draw(canvas)
            glyph = ImageFont.truetype(str(font), round(width/COLUMNS*1.35))
            for (x,y),(char,level) in artwork(scene).items():
                draw.text((x*width/COLUMNS,y*height/ROWS),char,font=glyph,fill=ink[level])
            canvas.save(OUTPUT / f'{number:02d}-{scene}-{height}.jpg',quality=92,optimize=True,progressive=True)


if __name__ == '__main__':
    main()
