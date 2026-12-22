"""Makes Blip's animations: idle.gif, night.gif and morning.gif. Needs Pillow.

  python blip/animate.py   # after changing anything here or in draw.py
"""
import io, math, os
from PIL import Image
from draw import blip, n, SPARK, Z
GLASS, PALM, EDGE = (150, 200, 255), (175, 185, 212), (10, 12, 24)
CRACKS = [[(6, 20), (9, 16), (8, 12), (12, 8)], [(6, 20), (2, 16), (0, 17)], [(9, 16), (14, 15)], [(26, 19), (22, 15), (24, 10), (21, 5)], [(26, 19), (30, 14), (31, 14)],
          [(22, 15), (17, 17), (14, 15)], [(6, 20), (10, 25), (9, 31)], [(26, 19), (23, 25), (25, 31)], [(12, 8), (10, 3), (12, 0)], [(21, 5), (25, 1)], [(17, 17), (16, 23), (18, 28)]]
def line(p, a, b, c, keep=lambda x: True):
    k = n(max(abs(b[0] - a[0]), abs(b[1] - a[1]), 1))
    for i in range(k + 1):
        x, y = n(a[0] + (b[0] - a[0]) * i / k), n(a[1] + (b[1] - a[1]) * i / k)
        if keep(x): p.dot(x, y, c)
def palm(p, x, y, size):
    for grow, c in ((1, EDGE), (0, PALM)):
        w, h = 2 * size + 2 * grow, 2 * size - 1 + 2 * grow
        p.block(x, y - size + 1 - grow, w, h, 1 + size // 3, c)
        for k in (-1, 0, 1): p.block(x + k * n(size * .8), y - size - n(size * .7) - grow, 2 + 2 * grow, n(size * 1.1) + 2 * grow, 0, c)
def frame(hands=(), cracks=0, wiped=-1, burst=None, shake=(0, 0), zs=0, fade=1, **pose):
    p = blip(**pose)
    for path in CRACKS[:cracks]:
        for a, b in zip(path, path[1:]): line(p, a, b, GLASS, lambda x: x > wiped)
    for h in hands: palm(p, *h)
    if burst:
        for x, y, r in burst:
            for i in range(8):
                a = math.pi * (i + .5) / 4; u, v = math.cos(a), math.sin(a)
                line(p, (x + u * r, y + v * r), (x + u * (r + 3 + i % 2 * 2), y + v * (r + 3 + i % 2 * 2)), SPARK)
    for x, y in ((25, 10), (27, 5), (24, 0))[:zs]:
        for i in range(4): p.dot(x + i, y, Z); p.dot(x + i, y + 3, Z)
        p.dot(x + 2, y + 1, Z); p.dot(x + 1, y + 2, Z)
    out = Image.new("RGB", (32, 32)); out.paste(p.im, shake)
    return out.point(lambda v: int(v * fade)) if fade < 1 else out
def f(ms, **k): return ms, k
def blink(**k): return [f(130, **k, eyes="shut")]
def walk(c0, c1, look, ms=190):
    way = range(c0, c1, 1 if c1 > c0 else -1); return [f(ms, c=c, look=look, step=(-1) ** i, floor=31 - i % 2) for i, c in enumerate(way)]
def bonk(side):
    c = 16 + side * 5; k = dict(look=side)
    hit = f(150, c=c + side, tilt=side, eyes="shut", mouth="flat", shake=(side, 0), burst=((31 if side > 0 else 0, 13, 3),), **k)
    return [f(260, c=c - side, **k), hit, f(100, c=c - side, eyes="shut", mouth="flat", shake=(-2 * side, 0), **k), f(260, c=c, mouth="flat", **k)]
L, R = (6, 21), (26, 21)
NEAR = dict(s=1.45, head=2)
def bang(cracks, left=True, right=False):
    small, big = [], []
    for on, at in ((left, L), (right, R)): small.append((*at, 3 if on else 4)); big.append((*at, 6 if on else 4))
    b = tuple((*at, 7) for on, at in ((left, L), (right, R)) if on); d = 2 if left and not right else -2 if right and not left else 0
    k = dict(mouth="o", **NEAR)
    return [f(230, hands=small, cracks=cracks[0], **k), f(110, hands=big, cracks=cracks[1], burst=b, shake=(d, -2), eyes="shut", **k), f(80, hands=big, cracks=cracks[1], shake=(-d // 2, 2), eyes="shut", **k), f(210, hands=[(*L, 4), (*R, 4)], cracks=cracks[1], **k)]
WAVE = [f(240, eyes="happy", arms=("down", a)) for a in ("wave1", "wave2") * 3]
IDLE = ([f(230, s=k, floor=fl - i % 2, step=(-1) ** i) for i, (k, fl) in enumerate(((.6, 25), (.65, 26), (.7, 27), (.75, 28), (.8, 29), (.9, 30)))]
    + [f(1100)] + blink() + [f(600), f(140, look=-.5), f(800, look=-1), f(140, look=-.5), f(140, look=.5), f(800, look=1), f(140, look=.5), f(400)]
    + walk(16, 11, -1) + bonk(-1) * 2 + [f(140, c=11, look=-.5), f(140, c=11), f(140, c=11, look=.5)] + walk(11, 21, 1, 170) + bonk(1) * 2
    + [f(140, c=21, look=.5), f(300, c=21, mouth="flat")] + walk(21, 16, -1) + [f(140, look=-.5), f(700, mouth="flat"), f(600, eyes="wide", mouth="o")]
    + [f(260, s=k, head=h, c=16 + (-1) ** i, step=(-1) ** i) for i, (k, h) in enumerate(((1.1, 6), (1.2, 5), (1.3, 3), (1.4, 2)))] + [f(300, **NEAR), f(450, hands=[(*L, 4), (*R, 4)], **NEAR)]
    + bang((0, 0)) + bang((0, 1), False, True) + bang((1, 2)) + bang((2, 4), False, True) + bang((4, 7), True, True) + bang((7, 11), True, True)
    + [f(900, hands=[(*L, 4), (*R, 4)], cracks=11, eyes="wide", mouth="flat", **NEAR), f(150, cracks=11, eyes="shut", mouth="flat", **NEAR), f(500, cracks=11, eyes="wide", mouth="flat", **NEAR)]
    + [f(200, s=1.8, head=1, cracks=11, mouth="o"), f(300, s=2.1, head=1, cracks=11, mouth="o"), f(160, s=2.1, head=1, look=-.3, cracks=11, mouth="o"), f(900, s=2.1, head=1, look=-.6, cracks=11, mouth="o"), f(130, s=2.1, head=1, cracks=11, mouth="o", eyes="shut"),
       f(160, s=2.1, head=1, look=.3, cracks=11, mouth="o"), f(900, s=2.1, head=1, look=.6, cracks=11, mouth="o"), f(300, s=2.1, head=1, cracks=11, mouth="flat"), f(200, s=1.8, head=1, cracks=11, mouth="flat"), f(500, cracks=11, mouth="flat", **NEAR)]
    + [f(130, hands=[(x, 15 + 5 * (i % 2 * 2 - 1), 5)], cracks=11, wiped=x + 3, look=(x - 16) / 30, **NEAR) for i, x in enumerate(range(0, 36, 3))]
    + [f(800, eyes="happy", **NEAR)] + [f(240, s=k, head=h, step=(-1) ** i) for i, (k, h) in enumerate(((1.35, 3), (1.25, 4), (1.1, 6)))] + WAVE + [f(700, eyes="happy"), f(1200)] + blink() + [f(1500)])
YAWN = [f(300, eyes="half", mouth="flat", arms=("out", "out")), f(1300, eyes="shut", mouth="o", arms=("up", "up")), f(300, eyes="half", mouth="flat", arms=("out", "out"))]
SLEEP = dict(eyes="sleep", mouth="flat", awake=False)
NIGHT = ([f(800)] + WAVE + [f(500, mouth="flat"), f(500, eyes="half", mouth="flat")] + YAWN + [f(700, eyes="half", mouth="flat"), f(300, eyes="shut", mouth="flat", nod=1), f(400, eyes="half", mouth="flat"), f(500, eyes="shut", mouth="flat", nod=1)]
    + [f(650, zs=z, nod=1, fade=d, **SLEEP) for z, d in ((0, 1), (1, 1), (2, 1), (3, 1), (1, .8), (2, .6), (3, .4), (1, .25), (2, .12))] + [f(8000, fade=0)])
MORNING = ([f(600, zs=z, nod=1, fade=d, **SLEEP) for z, d in ((3, .15), (1, .4), (2, .7), (0, 1))] + [f(500, eyes="shut", mouth="flat"), f(400, eyes="half", mouth="flat"), f(200, eyes="shut", mouth="flat"), f(500, eyes="half", mouth="flat")] + YAWN + [f(500)]
    + blink() + [f(240, s=k, head=h, step=(-1) ** i) for i, (k, h) in enumerate(((1.1, 6), (1.25, 4), (1.35, 3)))] + [f(900, eyes="happy", **NEAR)] + [f(240, s=k, head=h, step=(-1) ** i) for i, (k, h) in enumerate(((1.35, 3), (1.25, 4), (1.1, 6)))] + WAVE + [f(6000)])
def gif(steps):
    pics = []
    for ms, k in steps:
        im = frame(**k)
        if pics and pics[-1][0].tobytes() == im.tobytes(): pics[-1][1] += ms
        else: pics.append([im, ms])
    colors = sorted({c for im, _ in pics for _, c in im.getcolors(1024)}); size = 2
    while size < len(colors): size *= 2
    assert size <= 256, len(colors)
    at = {c: i for i, c in enumerate(colors)}; table = [v for c in colors for v in c] + [0] * 3 * (size - len(colors)); q = []
    for im, _ in pics:
        i = Image.new("P", (32, 32)); i.putpalette(table); i.putdata([at[c] for c in im.convert("RGB").getdata()]); q.append(i)
    out = io.BytesIO(); q[0].save(out, "GIF", save_all=True, append_images=q[1:], duration=[ms for _, ms in pics], loop=0, optimize=False, disposal=1)
    return out.getvalue(), pics, size
if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    for name in ("IDLE", "NIGHT", "MORNING"):
        data, pics, size = gif(globals()[name])
        with open(os.path.join(here, name.lower() + ".gif"), "wb") as out:
            out.write(data)
        print(name, len(pics), "frames,", sum(ms for _, ms in pics) / 1000, "s,", len(data), "bytes,", size, "colors")
