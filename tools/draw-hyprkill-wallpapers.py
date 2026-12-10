#!/usr/bin/env python3
"""Draw original static HyprKILL wallpapers. Requires Pillow to regenerate."""

from pathlib import Path
import math
import random

from PIL import Image, ImageDraw

OUTPUT = Path(__file__).resolve().parents[1] / 'common/hyprkill/wallpapers'
SCENES = ('foundry', 'reactor', 'vector', 'terminal', 'horizon', 'monolith')


def draw_scene(scene, width, height):
    scale = width / 1600
    image = Image.new('RGB', (width, height), '#0c0b0c')
    painter = ImageDraw.Draw(image)
    rng = random.Random(400 + scene)
    accent = ('#d02f3d', '#a34032', '#c52237', '#984849', '#ac412b', '#a5a39a')[scene]
    muted = ('#402029', '#392a28', '#472029', '#382124', '#352925', '#363638')[scene]

    def poly(points, fill, outline=None):
        painter.polygon([(round(x*scale), round(y*scale)) for x, y in points], fill, outline)

    def rect(x, y, w, h, fill, outline=None):
        poly([(x,y), (x+w,y), (x+w,y+h), (x,y+h)], fill, outline)

    def line(points, fill, weight=1):
        painter.line([(round(x*scale), round(y*scale)) for x, y in points], fill, max(1, round(weight*scale)))

    for y in range(0, 900, 3):
        value = 10 + round(11 * math.exp(-((y-450)/280)**2))
        rect(0,y,1600,3,(value+3,value,value+1) if scene < 5 else (value,)*3)
    if scene == 0:
        vanishing = (850, 495)
        for depth in (1.45, 1.13, .87, .64, .46, .32, .22, .14):
            def perspective(x, y):
                return (vanishing[0]+x*depth, vanishing[1]+y*depth)
            for sign in (-1, 1):
                poly([perspective(sign*x,y) for x,y in [(230,-220),(445,-325),(445,300),(230,153)]],
                     '#21191d' if sign == -1 else '#291b20', muted)
                for y in (-206,-183,-160):
                    line([perspective(sign*245,y), perspective(sign*432,y-95)], accent, 3)
            poly([perspective(x,y) for x,y in [(-230,-220), (230,-220), (445,-325), (-445,-325)]], '#301e23')
            line([perspective(-235,-217),perspective(235,-217)], accent, 4)
        for x in range(-400,2000,110):
            line([vanishing,(x,900)], muted)
        rect(823,430,54,132,'#23141b',accent)
    elif scene == 1:
        for i in range(12):
            x = i * 147 - 50
            y = rng.randrange(105,265)
            poly([(x,900),(x,y+95),(x+34,y),(x+108,y),(x+139,y+54),(x+139,900)], '#242023',muted)
            rect(x+31,y+137,83,320,'#181619',muted)
            rect(x+35,y+160,4,270,accent)
            for j in range(8):
                rect(x+55,y+174+j*30,40,3,'#45404a')
        for y in (222,575,643):
            poly([(0,y),(1600,y-76),(1600,y-46),(0,y+43)], '#321e23', '#6a333c')
    elif scene == 2:
        for i in range(9):
            x = i*114 + 270
            poly([(x-320,900),(x,370),(x+380,130),(x+445,130),(x+70,394),(x-220,900)],
                 '#49131e' if i%2 else '#701725', muted)
            line([(x-220,900),(x+70,394),(x+445,130)], accent if i%3==0 else '#50232a', 2)
        poly([(0,720),(580,720),(816,900),(0,900)], '#141216', muted)
    elif scene == 3:
        rect(340,190,920,520,'#151215',muted)
        rect(340,190,920,4,accent)
        rect(363,219,874,461,'#0e0c0f','#2b1d21')
        for y in range(245,669,14):
            line([(380,y),(1220,y)], '#1c1418')
        for i in range(40):
            x=392+i*20
            if i in (0,39) or i%5==0:
                line([(x,310),(x,620)], muted)
        points = [(392+i*20,467+round(math.sin(i*.62)*30 + math.sin(i*2.7)*11)) for i in range(40)]
        line(points,accent,3)
        rect(382,252,174,3,accent)
        rect(382,264,111,2,muted)
    elif scene == 4:
        for i in range(5):
            y=440+i*74
            points=[(x,y+rng.randint(-48,44)) for x in range(0,1700,75)]
            poly([*points,(1650,900),(0,900)], (36-i*4,25-i*3,26-i*3))
        for i in range(28):
            x=rng.randint(0,1599)
            y=rng.randint(425,605)
            rect(x,y,rng.randint(14,50),rng.randint(26,80),'#171519')
            if i%3==0:
                rect(x+3,y+3,4,2,accent)
        line([(0,661),(580,625),(1120,704),(1600,685)], muted, 5)
    else:
        poly([(680,685),(750,195),(915,173),(932,669),(812,726)], '#202023', muted)
        poly([(750,195),(798,234),(812,726),(680,685)], '#171719')
        line([(798,234),(915,173)], accent)
        line([(812,726),(932,669)], '#4d4d4b')
        line([(470,746),(1130,746)], muted)
    for i in range(15000 if scene != 5 else 6000):
        x,y=rng.uniform(0,1600),rng.uniform(0,900)
        px,py=min(width-1,int(x*scale)),min(height-1,int(y*scale))
        color=image.getpixel((px,py))
        offset=rng.choice((-7,-4,4,8))
        image.putpixel((px,py),tuple(max(0,min(255,c+offset)) for c in color))
    for sign in (1,-1):
        x=32 if sign==1 else 1568
        line([(x,68),(x,32),(x+56*sign,32)],muted)
        line([(x,832),(x,868),(x+56*sign,868)],muted)
    return image


if __name__ == '__main__':
    OUTPUT.mkdir(exist_ok=True, parents=True)
    for i, name in enumerate(SCENES):
        if name == 'foundry':
            continue  # The default foundry image is a separately generated artwork.
        for width, height in ((1920,1080),(2560,1440)):
            draw_scene(i,width,height).save(OUTPUT / f'{i+1:02d}-{name}-{height}.jpg',
                                            quality=89, optimize=True, progressive=True)
