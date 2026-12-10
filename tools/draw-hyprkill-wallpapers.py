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
        # Red halftone behind an asymmetric skull cut from steel plates.
        for y in range(3, 43):
            for x in range(20, 100):
                r = math.hypot((x-60)*.48, y-22)
                if 18.1 < r < 18.9 or 15.9 < r < 16.3 and (x+y)%3 == 0:
                    put(x, y, '+', 2)
                elif r < 18 and (x*7+y*13)%11 < 2:
                    put(x, y, '.', 0)

        def plate(points, weight, glyphs):
            mask = Image.new("1", (COLUMNS, ROWS))
            ImageDraw.Draw(mask).polygon(points, fill=1)
            for x in range(33, 89):
                for y in range(4, 41):
                    if mask.getpixel((x, y)):
                        if weight is not None:
                            put(x, y, glyphs[(x*17+y*11+x*y)%len(glyphs)], weight)
                        else:
                            cells.pop((x,y), None)

        # Broad forehead, slanted cheek plates, split jaw.
        plate([(45,8),(57,5),(72,6),(81,11),(84,18),(82,24),(76,27),
               (75,34),(68,39),(53,38),(46,34),(45,27),(37,23),(35,15)], 3, '#%&@')
        plate([(58,6),(72,6),(81,11),(84,18),(82,24),(76,27),(75,34),
               (68,39),(66,28),(69,20)], 2, '#*+%')
        plate([(39,15),(49,9),(56,8),(53,13),(42,17)], 4, '#@&')
        plate([(38,19),(43,16),(55,16),(58,20),(53,24),(44,24),(40,22)], None, '')
        plate([(65,17),(76,15),(81,17),(80,22),(73,24),(65,22)], None, '')
        plate([(60,21),(64,26),(59,28),(56,26)], None, '')
        plate([(47,28),(52,29),(61,28),(69,29),(75,27),(73,33),
               (68,35),(54,35),(48,32)], None, '')
        for x in (51,54,57,60,63,66,69,72):
            put(x, 30 if x%2 else 31, '|', 4 if x < 64 else 2)
            put(x, 34, 'I', 3 if x < 64 else 2)
        label(68, 20, '[##]', 5)
        label(45, 20, '::', 2)
        label(68, 9, '//', 0)
        trace(29, 22, 33, 22, '=', 2)
        trace(87, 22, 91, 22, '=', 2)
        label(6, 8, 'SIGNAL / ACTIVE', 2)
        label(95, 35, '+--[ 01 ]', 2)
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
            'foundry': ('#632329','#7a5150','#c62c39','#c8aaa0','#ffdbc0','#ff4934'),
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
