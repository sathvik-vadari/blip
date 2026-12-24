"""Blip's scenes. setup_blip.py turns them into what the board and the display play.

  python blip/animate.py   # draws docs/blip.gif and, for a quick look, preview-<scene>.png
"""
import io, math, os, random, struct
from PIL import Image
from draw import blip, n, Pic, DARK, EYE, HEART, LIGHT, SHADE, SPARK, WHITE, Z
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
GREEN, RED, CLOUD, GLOW = (0, 210, 100), (255, 50, 60), (95, 105, 135), (190, 255, 90)


def frame(hands=(), cracks=0, wiped=-1, burst=(), shake=(0, 0), zs=0, behind=None, front=None, turned=0, white=False, **pose):
    p = Pic()
    if behind: behind(p)
    if pose.get("s", 1): blip(on=p, **pose)
    if turned: p.im = p.im.rotate(turned); p.px = p.im.load()
    for path in CRACKS[:cracks]:
        for a, b in zip(path, path[1:]): line(p, a, b, GLASS, lambda x: x > wiped)
    for h in hands: palm(p, *h)
    if front: front(p)
    for x, y, r in burst:
        for i in range(8):
            a = math.pi * (i + .5) / 4; u, v = math.cos(a), math.sin(a)
            line(p, (x + u * r, y + v * r), (x + u * (r + 3 + i % 2 * 2), y + v * (r + 3 + i % 2 * 2)), SPARK)
    for x, y in ((25, 10), (27, 5), (24, 0))[:zs]:
        for i in range(4): p.dot(x + i, y, Z); p.dot(x + i, y + 3, Z)
        p.dot(x + 2, y + 1, Z); p.dot(x + 1, y + 2, Z)
    out = Image.new("RGB", (32, 32), SPARK if white else (0, 0, 0))
    if not white: out.paste(p.im, shake)
    return out


# A scene is a list of steps: milliseconds, brightness (0 to 1) and what frame() needs.
def f(ms, bright=1, **k): return ms, bright, k
def both(x, y): return (x, y), (x, y)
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
STRETCH = ([f(260, arms=both(7, -2), eyes="half", mouth="flat"), f(220, arms=both(7, -9), eyes="shut", mouth="flat"), f(220, arms=both(6, -17), tall=1, eyes="shut", mouth="o")]
    + [f(100, arms=both(6, -19), tall=3, c=16 + i % 2, eyes="shut", mouth="o") for i in range(7)]
    + [f(450, arms=both(6, -19), tall=3, tilt=-2, c=15, eyes="shut", mouth="o"), f(450, arms=both(6, -19), tall=3, tilt=2, c=17, eyes="shut", mouth="o"), f(160, arms=both(7, -9), tall=1, eyes="shut", mouth="flat"),
       f(260, arms=both(5, 4), tall=-2, eyes="happy"), f(800, eyes="happy"), f(300)])
AWAY = [f(230, s=k, floor=fl - i % 2, step=(-1) ** i) for i, (k, fl) in enumerate(((.9, 30), (.8, 29), (.7, 27), (.6, 25)))]
COME = AWAY[::-1]
SCENES = {}

ASLEEP = dict(eyes="sleep", mouth="flat", awake=False, cap=True)
SCENES["night"] = ([f(700)] + WAVE + [f(400), f(500, eyes="half", mouth="flat")] + STRETCH[:-3] + [f(500, eyes="half", mouth="flat"), f(500, arms=("down", (4, -13)), eyes="half", mouth="flat"), f(700, cap=True, eyes="half", mouth="smile"), f(300, cap=True, eyes="shut", mouth="flat", nod=1),
    f(400, cap=True, eyes="half", mouth="flat"), f(600, cap=True, eyes="shut", mouth="flat", nod=1)] + [f(700, b, zs=z, nod=1, tall=z % 2, **ASLEEP) for z, b in ((0, 1), (1, 1), (2, 1), (3, 1), (0, 1), (1, .85), (2, .7), (3, .5), (0, .35), (1, .2), (2, .1))] + [f(300, 0)])
SCENES["bye"] = WAVE[:4] + [f(300, eyes="shut", mouth="flat", nod=1)] + [f(200, b, eyes="sleep", mouth="flat", awake=False, nod=1) for b in (1, .7, .4, .2, .08, 0)]
SCENES["wake"] = ([f(650, b, zs=z, nod=1, tall=z % 2, **ASLEEP) for z, b in ((3, .15), (2, .4), (1, .7), (0, 1))] + [f(400, cap=True, eyes="half", mouth="flat"), f(300, cap=True, eyes="shut", mouth="flat"), f(500, cap=True, eyes="half", mouth="flat"), f(300, eyes="half", mouth="flat")]
    + STRETCH + blink() + [f(300)] + WAVE + [f(600)])

SCENES["idle_walls"] = (COME + [f(900)] + blink() + [f(500), f(140, look=-.5), f(700, look=-1), f(140, look=-.5), f(140, look=.5), f(700, look=1), f(140, look=.5), f(300)]
    + walk(16, 11, -1) + bonk(-1) * 2 + [f(140, c=11, look=-.5), f(140, c=11), f(140, c=11, look=.5)] + walk(11, 21, 1, 170) + bonk(1) * 2
    + [f(140, c=21, look=.5), f(300, c=21, mouth="flat")] + walk(21, 16, -1) + [f(140, look=-.5), f(700, mouth="flat"), f(700, arms=both(7, -1), mouth="flat"), f(500)] + AWAY)
SCENES["idle_glass"] = (COME + [f(500), f(600, eyes="wide", mouth="o")]
    + [f(260, s=k, head=h, c=16 + (-1) ** i, step=(-1) ** i) for i, (k, h) in enumerate(((1.1, 6), (1.2, 5), (1.3, 3), (1.4, 2)))] + [f(300, **NEAR), f(450, hands=[(*L, 4), (*R, 4)], **NEAR)]
    + bang((0, 0)) + bang((0, 1), False, True) + bang((1, 2)) + bang((2, 4), False, True) + bang((4, 7), True, True) + bang((7, 11), True, True)
    + [f(900, hands=[(*L, 4), (*R, 4)], cracks=11, eyes="wide", mouth="flat", **NEAR), f(150, cracks=11, eyes="shut", mouth="flat", **NEAR), f(500, cracks=11, eyes="wide", mouth="flat", **NEAR)]
    + [f(200, s=1.8, head=1, cracks=11, mouth="o"), f(300, s=2.1, head=1, cracks=11, mouth="o"), f(160, s=2.1, head=1, look=-.3, cracks=11, mouth="o"), f(900, s=2.1, head=1, look=-.6, cracks=11, mouth="o"), f(130, s=2.1, head=1, cracks=11, mouth="o", eyes="shut"),
       f(160, s=2.1, head=1, look=.3, cracks=11, mouth="o"), f(900, s=2.1, head=1, look=.6, cracks=11, mouth="o"), f(300, s=2.1, head=1, cracks=11, mouth="flat"), f(200, s=1.8, head=1, cracks=11, mouth="flat"), f(500, cracks=11, mouth="flat", **NEAR)]
    + [f(130, hands=[(x, 15 + 5 * (i % 2 * 2 - 1), 5)], cracks=11, wiped=x + 3, look=(x - 16) / 30, **NEAR) for i, x in enumerate(range(0, 36, 3))]
    + [f(800, eyes="happy", **NEAR)] + [f(240, s=k, head=h, step=(-1) ** i) for i, (k, h) in enumerate(((1.35, 3), (1.25, 4), (1.1, 6)))] + WAVE + [f(500, eyes="happy")] + AWAY)

def up_from(h, **k): return dict(head=h, body=False, **k)
SCENES["idle_peek"] = ([f(500, s=0)] + [f(130, **up_from(h, nod=1)) for h in (31, 28, 24)] + [f(500, **up_from(21)), f(500, **up_from(21, look=-1)), f(500, **up_from(21, look=1)), f(350, **up_from(21, eyes="wide"))] + [f(80, **up_from(h, eyes="wide")) for h in (26, 32)] + [f(600, s=0)]
    + [f(120, c=c, tilt=1, look=1) for c in (-7, -4, -1)] + [f(700, c=1, tilt=1, look=1), f(130, c=1, tilt=1, look=1, eyes="shut"), f(400, c=1, tilt=1, look=1)] + [f(90, c=c, look=1) for c in (-4, -9)] + [f(500, s=0)]
    + [f(120, turned=180, **up_from(h)) for h in (30, 26, 22)] + [f(700, turned=180, **up_from(20)), f(400, turned=180, **up_from(20, look=1)), f(600, turned=180, **up_from(20, eyes="happy"))] + [f(90, turned=180, **up_from(h)) for h in (26, 32)] + [f(1100, s=0)]
    + [f(110, s=2.1, head=1, eyes="wide", mouth="o", burst=((16, 15, 13),), shake=(1, -1)), f(110, s=2.1, head=1, eyes="wide", mouth="o", shake=(-1, 1)), f(1000, s=2.1, head=1, eyes="happy")] + [f(200, s=k, head=h, eyes="happy") for k, h in ((1.6, 3), (1.3, 4))] + WAVE[:4] + AWAY)

def fly(x, y, big=False):
    def draw(p):
        for i, j in ((-1, 0), (1, 0), (0, -1), (0, 1)) if big else (): p.dot(x + i, y + j, (90, 130, 40))
        p.dot(x, y, GLOW)
    return draw
def watch(x, y, i=0, ms=130, **k): return f(ms, look=max(-1, min(1, (x - 16) / 10)), nod=max(-1, min(1, (y - 12) / 8)), front=fly(x, y, i % 2), **k)
PATH = [(n(16 + 15 * math.cos(i / 4.2)), n(9 + 8 * math.sin(i / 2.7))) for i in range(34)]
SCENES["idle_firefly"] = ([f(600)] + [watch(x, y, i) for i, (x, y) in enumerate(PATH)] + [watch(x, y, i) for i, (x, y) in enumerate(((14, 3), (15, 3), (16, 4)))] + [f(200, eyes="wide", mouth="o", nod=-1, front=fly(16, 4, i % 2)) for i in range(4)]
    + [f(250, eyes="wide", mouth="o", nod=-1, arms=both(7, -9), front=fly(16, 4)), f(300, eyes="wide", mouth="flat", nod=-1, arms=both(8, -16), front=fly(16, 4, 1)), f(130, eyes="shut", mouth="flat", arms=both(1, -19), burst=((16, 4, 2),)), f(500, eyes="open", mouth="o", nod=-1, arms=both(1, -19))]
    + [watch(x, y, i, mouth="flat") for i, (x, y) in enumerate(((31, 4), (29, 7), (26, 9), (23, 11), (20, 13), (18, 14)))] + [f(220, eyes="happy", front=fly(16, 15, i % 2)) for i in range(6)] + [watch(x, y, i) for i, (x, y) in enumerate(((19, 13), (22, 10), (26, 6), (30, 2)))] + WAVE[:4] + [f(500)] + AWAY)

def ball(x, y):
    def draw(p): p.block(x, y - 3, 4, 4, 1, LIGHT, WHITE, 1, 1)
    return draw
KICK = [(27, -4), (22, 0), (16, 0), (12, 0), (11, 0), (12, 0), (16, 0), (22, 0)]
SCENES["idle_ball"] = ([f(400, front=ball(25, 30), look=.6, nod=1), f(300, front=ball(25, 30), look=.6)] + [f(110, step=1 if i == 0 else 0, look=.6, nod=(y - 18) / 12, front=ball(25, y)) for _ in range(3) for i, (y, _x) in enumerate(KICK)]
    + [f(110, look=.5, nod=-1, front=ball(x, y)) for x, y in ((25, 24), (24, 16), (22, 8), (20, 3), (18, 0))] + [f(110, nod=-1, tall=-1 if y > 2 else 0, eyes="happy", front=ball(16, y)) for y in (3, 0, -3, 0, 3, 0, -3, -6)] + [f(500, nod=-1, mouth="o", eyes="wide")]
    + [f(110, nod=-1, eyes="wide", mouth="o", front=ball(16, 6)), f(130, eyes="shut", mouth="flat", tall=-2, front=ball(16, 14), burst=((16, 13, 4),), shake=(0, 2)), f(130, eyes="shut", mouth="flat", tall=-2, front=ball(19, 18), shake=(0, -1))] + [f(130, eyes="dizzy", mouth="o", tilt=(-1) ** i, front=ball(19 + 3 * i, 24 + 2 * i)) for i in range(5)]
    + [f(200, eyes="dizzy", mouth="flat", tilt=(-1) ** i) for i in range(4)] + [f(300, eyes="shut", mouth="flat"), f(900, eyes="happy", arms=("down", (3, -12)))] + AWAY)

def spray(r):
    rnd = random.Random(4); dots = [(rnd.uniform(-1.1, 1.1), rnd.uniform(.5, 1)) for _ in range(26)]
    def draw(p):
        for a, k in dots: p.dot(n(16 + math.sin(a) * r * k), n(18 + math.cos(a) * r * k * .7), GLASS)
    return draw
SCENES["idle_sneeze"] = ([f(900), f(250, eyes="half", mouth="flat"), f(350, eyes="half", mouth="o", nod=-1, tall=1), f(250, eyes="half", mouth="flat"), f(500), f(250, eyes="half", mouth="o", nod=-1, tall=1), f(500, eyes="shut", mouth="o", nod=-1, tall=3, arms=both(6, -4))]
    + [f(120, s=1.5, head=4, eyes="shut", mouth="o", front=spray(8), shake=(0, 3)), f(110, s=1.5, head=4, eyes="shut", mouth="o", front=spray(15), shake=(-2, -2)), f(110, s=1.4, head=4, eyes="shut", mouth="o", front=spray(22), shake=(2, 1)), f(110, s=1.2, head=5, eyes="shut", mouth="flat", front=spray(28), shake=(-1, 0))]
    + [f(300, eyes="shut", mouth="flat"), f(500, eyes="wide", mouth="flat"), f(500, eyes="wide", mouth="flat", look=-.6), f(500, eyes="wide", mouth="flat", look=.6), f(900, eyes="happy", arms=("down", (3, -12)))] + AWAY)

# The next ones leave the bottom rows free: the board writes today's percentage there.
S = dict(s=.8, floor=23)
def tiles(i):
    def draw(p):
        for x in range(32): p.dot(x, 24, (LIGHT, EYE, GREEN, GLASS)[(x // 4 + i) % 4])
    return draw
def confetti(i):
    rnd = random.Random(7); dots = [(rnd.randrange(32), rnd.randrange(24), rnd.choice((LIGHT, EYE, GREEN, GLASS))) for _ in range(26)]
    def draw(p):
        tiles(i)(p)
        for x, y, c in dots: p.dot(x, (y + 2 * i) % 24, c)
    return draw
HIGH, LOW = (7, -10), (5, 3)
SPIN = [dict(look=.5), dict(look=1), dict(back=True), dict(look=-1), dict(look=-.5)]
SCENES["up_dance"] = ([f(230, c=16 + 3 * d, tilt=d, step=d, eyes="happy", arms=(LOW, HIGH) if d > 0 else (HIGH, LOW), behind=tiles(i), **S) for i, d in enumerate((1, -1) * 4)] + [f(110, behind=tiles(i // 2), eyes="happy" if "back" not in k else "open", arms=both(7, -1), **k, **S) for i, k in enumerate(SPIN * 2)]
    + [f(200, c=16 + 4 * d, tall=-(i % 2), eyes="happy", arms=both(7, -9) if i % 2 else both(6, 2), behind=tiles(i), **S) for i, d in enumerate((-1, -1, 0, 0, 1, 1, 0, 0))] + [f(180, eyes="happy", tall=i % 2, arms=both(6, -14 if i % 2 else -11), behind=confetti(i), **S) for i in range(12)])
def disc(p, x, y, r, c, shade):
    for j in range(-r, r + 1):
        for i in range(-r, r + 1):
            if i * i + j * j <= r * r + r * .6: p.dot(x + i, y + j, shade if i + j > r * .7 else c)
def sky(i, moon=0, slant=1):
    rnd = random.Random(3); stars = [(rnd.randrange(32), rnd.randrange(25), rnd.choice((1, 2))) for _ in range(16)]
    def draw(p):
        for x, y, v in stars: p.dot((x - i * v * 2 * slant) % 32, (y + i * v * 2) % 25, SPARK if v > 1 else CLOUD)
        if moon: disc(p, 31 - moon // 3, moon // 3, moon, WHITE, CLOUD); p.dot(30 - moon // 2, moon // 2, CLOUD); p.dot(31 - moon // 4, moon - 2, CLOUD)
    return draw
def rocket(cx, cy, tilt=45, flame=0):
    """A white rocket with an orange nose and fins. tilt: degrees to the right."""
    a, b = math.sin(math.radians(tilt)), math.cos(math.radians(tilt))
    def draw(p):
        for y in range(32):
            for x in range(32):
                dx, dy = x - cx + .01, cy - y; u, v = dx * a + dy * b, dx * b - dy * a; w = abs(v)
                if flame and -7 - flame < u <= -7 and w < 2.4 * (1 + (u + 7) / flame) + .3: p.dot(x, y, EYE if w < 1.2 and u > -5 - flame else LIGHT)
                elif -8 <= u < -3 and 2.6 < w < 2.8 + (-2.5 - u) * .75: p.dot(x, y, LIGHT)
                elif -7 < u <= 4 and w <= 2.8 or 4 < u < 9.5 and w <= 2.8 * (1 - (u - 4) / 6): p.dot(x, y, LIGHT if u > 5 else GLASS if (u - 1.5) ** 2 + v * v < 2.6 else SHADE if v > 1.4 else WHITE)
    return draw
def together(*draws):
    def draw(p):
        for d in draws: d(p)
    return draw
def smoke(i):
    def draw(p):
        rnd = random.Random(5 + i)
        for _ in range(7): x = 20 + rnd.randrange(-9, 10); disc(p, x, 23, rnd.choice((1, 2)), CLOUD, SHADE)
    return draw
def moonwalk(i):
    def draw(p):
        disc(p, 16, 41, 21, WHITE, CLOUD)
        for x, y in ((7, 23), (8, 23), (20, 22), (21, 22), (22, 22), (14, 24), (28, 24)): p.dot(x, y, CLOUD)
        disc(p, 4, 4, 2, GLASS, GREEN); p.dot(12, 3, SPARK); p.dot(20, 6, SPARK); p.dot(29, 2, CLOUD); p.dot(1, 13, CLOUD)
        line(p, (26, 9), (26, 21), SHADE)
        for a in range(5):
            for b in range(4): p.dot(27 + a, 9 + b + (i + a // 2) % 2, GREEN)
    return draw
RIDE = dict(s=.55, eyes="happy")
SCENES["up_moon"] = ([f(500, c=6, floor=23, behind=rocket(20, 13, 0), **RIDE), f(220, c=6, floor=23, arms=("down", (5, -9)), behind=rocket(20, 13, 0), **RIDE), f(220, c=6, floor=23, arms=("down", (7, -5)), behind=rocket(20, 13, 0), **RIDE), f(220, c=6, floor=23, arms=("down", (5, -9)), behind=rocket(20, 13, 0), **RIDE)]
    + [f(130, s=0, behind=together(rocket(20 + i % 2, 13, 0, 3 + i % 3), smoke(i))) for i in range(7)] + [f(110, s=0, behind=together(rocket(20, y, 0, 8), smoke(i))) for i, y in enumerate((11, 7, 1, -7, -16))]
    + [f(130, c=11 - (i % 4 == 1), floor=16 + (i % 4 == 2), arms=((5, -7 + i % 2 * 3), (6, 1)), behind=sky(i, max(0, i - 6) // 2), front=rocket(17 - (i % 4 == 1), 16 + (i % 4 == 2), 45, 5 + i % 3), **RIDE) for i in range(22)]
    + [f(200, s=.65, c=13, floor=21 - (0, 2, 3, 2)[i % 4], eyes="happy", arms=both(6, -10) if i % 4 in (1, 2) else both(5, 3), behind=moonwalk(i // 2)) for i in range(12)])
def arrow(y):
    def draw(p):
        p.block(16, y - 9, 4, 6, 0, RED)
        for j in range(5): p.block(16, y - 4 + j, 10 - 2 * j, 1, 0, RED)
    return draw
def halo(i):
    def draw(p):
        for k in range(3): a = i * .7 + k * 2.1; p.dot(n(16 + 11 * math.cos(a)), n(5 + 3 * math.sin(a)), EYE)
    return draw
SCENES["down_arrow"] = ([f(700, eyes="happy", **S), f(400, **S), f(500, eyes="wide", mouth="o", nod=-1, **S)] + [f(90, eyes="wide", mouth="o", nod=-1, front=arrow(y), **S) for y in (-2, 3)]
    + [f(130, eyes="shut", mouth="flat", tall=-3, front=arrow(8), burst=((16, 7, 5),), shake=(0, 3), **S), f(100, eyes="shut", mouth="flat", tall=-3, front=arrow(8), shake=(0, -2), **S), f(200, eyes="dizzy", mouth="flat", tall=-2, front=arrow(6), **S)] + [f(110, eyes="dizzy", mouth="flat", tall=-1, look=.2, front=lambda p, i=i: line(p, (20 + 5 * i, 4 + 5 * i), (24 + 5 * i, 6 + 5 * i), RED), **S) for i in range(3)]
    + [f(170, eyes="dizzy", mouth="o", tilt=(0, 1, 0, -1)[i % 4], front=halo(i), **S) for i in range(14)] + [f(400, eyes="half", mouth="flat", **S), f(900, mouth="flat", arms=both(7, -1), **S), f(500, eyes="half", mouth="flat", **S)])
def weather(x, i, rain=True):
    rnd = random.Random(9); drops = [(rnd.randrange(-7, 8), rnd.randrange(18)) for _ in range(12)]
    def draw(p):
        for a, b in drops if rain else (): y = 5 + (b + 3 * i) % 18; p.dot(x + a, y, GLASS); p.dot(x + a, y + 1, GLASS)
        p.block(x, 1, 18, 5, 2, CLOUD); p.block(x - 2, 0, 8, 3, 1, CLOUD)
    return draw
T = dict(s=.65, floor=23)
def bolt(p): weather(16, 0, False)(p); [line(p, a, b, EYE) for a, b in (((18, 5), (14, 9)), ((14, 9), (18, 9)), ((18, 9), (15, 13)))]
SCENES["down_rain"] = ([f(700, eyes="happy", **T)] + [f(150, look=.6 - i / 12, nod=-1, front=weather(34 - 3 * i, i), **T) for i in range(7)] + [f(140, eyes="half" if i > 5 else "open", mouth="flat", nod=-.5 if i < 6 else .5, front=weather(16, i), **T) for i in range(16)]
    + [f(300, eyes="wide", mouth="flat", nod=-1, front=weather(16, 0, False), **T), f(90, white=True), f(110, soot=True, eyes="wide", mouth="o", front=bolt, shake=(1, 1), **T), f(70, white=True), f(130, soot=True, eyes="wide", mouth="o", front=bolt, shake=(-1, 0), **T)]
    + [f(700, soot=True, eyes="wide", mouth="flat", **T), f(130, soot=True, eyes="shut", mouth="flat", **T), f(300, soot=True, eyes="wide", mouth="flat", **T), f(130, soot=True, eyes="shut", mouth="flat", **T), f(700, soot=True, eyes="wide", mouth="flat", **T)]
    + [f(200, soot=True, eyes="wide", mouth="o", front=lambda p, i=i: [p.dot(15 + (i + j) % 3, 5 - j - i % 2, CLOUD) for j in range(5)], **T) for i in range(6)])
def lying(i, flag=0):
    def draw(p):
        im = blip(s=.8, eyes="dizzy", mouth="o", floor=27, step=1 if i % 2 else 0, arms=both(7, -4)).im.rotate(-90)
        for y in range(32):
            for x in range(32):
                c = im.getpixel((x, y))
                if c != (0, 0, 0): p.dot(x, y, c)
        if flag: line(p, (7, 10), (7, 10 - flag), DARK)
        for j in range(4 if flag > 6 else 0):
            for k in range(7): p.dot(8 + k, 10 - flag + j + (i + k // 2) % 2, WHITE)
        for x in range(32):
            for y in range(25, 32): p.dot(x, y, (0, 0, 0))
    return draw
SCENES["down_faint"] = ([f(600, **S), f(500, nod=1, **S), f(700, eyes="wide", mouth="o", **S), f(500, eyes="shut", mouth="o", arms=("down", (-1, -9)), tilt=1, **S), f(250, eyes="shut", mouth="o", arms=("down", (-1, -9)), tilt=-1, c=15, **S), f(250, eyes="shut", mouth="o", arms=("down", (-1, -9)), tilt=1, c=17, **S)]
    + [f(120, eyes="shut", mouth="o", turned=-35, **S), f(130, s=0, front=lying(0), shake=(0, 1)), f(900, s=0, front=lying(0)), f(150, s=0, front=lying(1)), f(150, s=0, front=lying(0)), f(150, s=0, front=lying(1)), f(500, s=0, front=lying(0))] + [f(140, s=0, front=lying(0, k)) for k in (3, 6, 9)] + [f(230, s=0, front=lying(i, 9)) for i in range(9)])
STANDBY = SCENES["wake"] + SCENES["idle_walls"] + SCENES["idle_glass"] + [f(1500, s=0)]


def pictures(steps):
    """[picture, milliseconds, brightness], with equal ones that follow each other joined."""
    pics = []
    for ms, bright, k in steps:
        im = frame(**k)
        if pics and pics[-1][2] == bright and pics[-1][0].tobytes() == im.tobytes(): pics[-1][1] += ms
        else: pics.append([im, ms, bright])
    return pics


def gif(steps, scale=1):
    pics = [(im.point(lambda v: int(v * b)) if b < 1 else im, ms) for im, ms, b in pictures(steps)]
    colors = sorted({c for im, _ in pics for _, c in im.getcolors(1024)}); size = 2
    while size < len(colors): size *= 2
    assert size <= 256, len(colors)
    at = {c: i for i, c in enumerate(colors)}; table = [v for c in colors for v in c] + [0] * 3 * (size - len(colors)); q = []
    for im, _ in pics:
        i = Image.new("P", (32, 32)); i.putpalette(table); i.putdata([at[im.getpixel((x, y))] for y in range(32) for x in range(32)]); q.append(i.resize((32 * scale, 32 * scale), Image.NEAREST))
    out = io.BytesIO(); q[0].save(out, "GIF", save_all=True, append_images=q[1:], duration=[ms for _, ms in pics], loop=0, optimize=False, disposal=1)
    return out.getvalue()


def board(steps):
    """What the board reads: 16 colors, then for each picture milliseconds, brightness and half a byte per pixel."""
    pics = pictures(steps); colors = sorted({c for im, _, _ in pics for _, c in im.getcolors(1024)}); assert len(colors) <= 16, len(colors)
    out = bytearray(v for c in colors for v in c) + bytes(3 * (16 - len(colors)))
    for im, ms, bright in pics:
        d = [colors.index(im.getpixel((x, y))) for y in range(32) for x in range(32)]
        out += struct.pack("<HB", ms, n(bright * 255)) + bytes(a << 4 | b for a, b in zip(d[::2], d[1::2]))
    return bytes(out)


if __name__ == "__main__":
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for name, steps in SCENES.items():
        pics = pictures(steps)
        print(f"{name:13} {len(pics):4} pictures {sum(p[1] for p in pics) / 1000:5.1f} s {len(board(steps)):6} bytes")
        sheet = Image.new("RGB", (14 * 100, -(-len(pics) // 14) * 100), (70, 70, 70))
        for i, (im, _, b) in enumerate(pics): sheet.paste(im.point(lambda v: int(v * b)).resize((96, 96), Image.NEAREST), (i % 14 * 100 + 2, i // 14 * 100 + 2))
        sheet.save(os.path.join(here, f"preview-{name}.png"))
    with open(os.path.join(here, "docs", "blip.gif"), "wb") as out: out.write(gif(STANDBY[:-1], 6))
