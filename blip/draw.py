"""Blip, drawn in hard-edged pixels at any distance. Sizes are rounded to whole pixels and every part is symmetric."""
from PIL import Image
WHITE, SHADE, STEEL, DARK, VISOR = (245, 245, 240), (150, 160, 190), (120, 130, 160), (60, 66, 92), (14, 18, 38)
EYE, HEART, LIGHT, DIM, SPARK, Z = (255, 214, 90), (255, 60, 85), (255, 95, 50), (110, 40, 50), (255, 255, 255), (120, 125, 190)
ROUND = {0: (), 1: (1,), 2: (2, 1), 3: (3, 1, 1), 4: (4, 2, 1, 1), 5: (5, 3, 2, 1, 1), 6: (6, 4, 3, 2, 1, 1), 7: (7, 5, 3, 2, 2, 1, 1), 8: (8, 5, 4, 3, 2, 1, 1, 1)}
class Pic:
    def __init__(self): self.im = Image.new("RGB", (32, 32)); self.px = self.im.load()
    def dot(self, x, y, c):
        if 0 <= x < 32 and 0 <= y < 32: self.px[x, y] = c
    def block(self, c, y, w, h, cut, color, shade=None, side=0, thick=0):
        """A rounded block, centred on the line between pixels c-1 and c. Its shaded side gives it depth."""
        half, cuts = max(1, round(w / 2)), ROUND[min(cut, 8, h // 2, max(1, round(w / 2)))]
        for j in range(h):
            k = min(j, h - 1 - j); inset = cuts[k] if k < len(cuts) else 0
            for x in range(c - half + inset, c + half - inset):
                far = (x >= c + half - inset - thick) if side > 0 else (x < c - half + inset + thick)
                self.dot(x, y + j, shade if shade and far else color)
def n(v): return int(v + 0.5) if v >= 0 else -int(-v + 0.5)
SOOT, CAP, POM, PHONES = (62, 62, 74), (70, 90, 220), (240, 240, 250), (255, 80, 60)
def blip(s=1.0, c=16, floor=31, head=None, look=0, nod=0, eyes="open", mouth="smile", arms=("down", "down"), step=0, awake=True, tilt=0, body=True,
         tall=0, soot=False, cap=False, back=False, on=None):
    """s: size (1 = standing, 2.4 = nose on the glass), c: centre line, look: -1 to 1, tilt: head sideways in pixels,
    tall: pixels of stretch, arms: a name, or where the hand is from the shoulder. on: a picture to draw him into."""
    p = on or Pic(); WHITE, SHADE = (SOOT, DARK) if soot else (globals()["WHITE"], globals()["SHADE"])
    W, H = 2 * n(10 * s), n(13 * s); bw, bh = 2 * n(6 * s), n(8 * s) + tall; leg = max(1, n(2 * s))
    top = floor - leg - bh - n(s) - H + 1 if head is None else head
    under = top + H
    if body:
        for k in (-1, 1):  # feet: the raised one is shorter
            p.block(c + k * n(3 * s), under + n(s) + bh - 1, 2 * n(1.6 * s), leg + 1 - (1 if step == k else 0), 0, STEEL)
        p.block(c, under - 1, 2 * n(2 * s), n(s) + 2, 0, DARK)
        p.block(c, under + n(s), bw, bh, n(2.2 * s), WHITE, SHADE, 1, n(1.6 * s))
        hw = max(1, n(s)); hy = under + n(s) + n(2 * s); red = HEART if awake else DIM
        for j, row in enumerate(((1, 1, 0, 0, 1, 1), (1, 1, 1, 1, 1, 1), (0, 1, 1, 1, 1, 0), (0, 0, 1, 1, 0, 0))):
            for i, v in enumerate(row):
                if v and not back:
                    for a in range(hw):
                        for b in range(hw): p.dot(c - 3 * hw + i * hw + a, hy + j * hw + b, red)
        for k, arm in zip((-1, 1), arms):
            aw, x, y = 2 * n(1.3 * s), c + k * n(8.3 * s), under + n(s) + n(s)
            if not isinstance(arm, str):
                x0, dx, dy = c + k * n(5.5 * s), k * n(arm[0] * s), n(arm[1] * s); m = max(abs(dx), abs(dy), 1)
                for i in range(m + 1): p.block(x0 + n(dx * i / m), y + n(dy * i / m), aw, max(2, n(1.8 * s)), 0, STEEL)
            elif arm == "down": p.block(x, y, aw, n(6 * s), 1, STEEL)
            elif arm in ("wave1", "wave2"):
                x = c + k * n((11 if arm == "wave1" else 13) * s)
                for i in range(min(c + k * n(5 * s), x), max(c + k * n(5 * s), x)): p.block(i, y, 2, n(2 * s), 0, STEEL)
                p.block(x, y - n(6 * s), aw, n(8 * s), 1, STEEL)
            elif arm == "up":
                x = c + k * n(12 * s)
                for i in range(min(c + k * n(5 * s), x), max(c + k * n(5 * s), x)): p.block(i, y, 2, n(2 * s), 0, STEEL)
                p.block(x, top + n(2 * s), aw, y + n(2 * s) - top - n(2 * s), 1, STEEL)
            elif arm == "out": p.block(c + k * n(9 * s), y, 2 * n(3 * s), n(2.4 * s), 1, STEEL)
    hc = c + tilt; side = -1 if look > 0 else 1; thick = n(1.7 * s) + n(abs(look) * 3 * s)
    if not cap:
        p.block(hc, top - max(1, n(1.4 * s)), 2 * n(s), max(1, n(1.4 * s)), 0, DARK)
        p.block(hc, top - max(1, n(1.4 * s)) - n(1.5 * s), 2 * n(s), max(1, n(1.5 * s)), 0, LIGHT if awake else DIM)
    p.block(hc, top, W, H, n(3.4 * s), WHITE, SHADE, side, thick)
    if cap:  # a nightcap that hangs to the right
        for j in range(4): p.block(hc + 2 * j - (j > 2), top - j, 2 * n((7.5 - 2 * j) * s), 1, 0, CAP)
        p.block(hc, top + 1, 2 * n(8.5 * s), 2, 0, POM); p.block(hc + n(9.5 * s), top - 2, 2, 5, 0, CAP); p.block(hc + n(9.5 * s), top + 3, 4, 3, 1, POM)
    if back: return p
    f = hc + n(look * 1.7 * s); vy = top + n(2.2 * s) + n(nod * s); vh = H - n(4.4 * s)
    p.block(f, vy, W - 2 * n(2.4 * s), vh, n(2 * s), VISOR)
    f += n(look * 0.9 * s); ew, gap = max(2, n(2 * s)), n(3.6 * s); ey = vy + n(1.4 * s); eh = n(3.6 * s)
    t = max(1, n(.8 * s))
    for k in (-1, 1):
        x0 = f + k * gap - (ew // 2 if ew % 2 == 0 else ew // 2 + (k > 0)) if ew % 2 == 0 else (f - gap - ew // 2 - 1 if k < 0 else f + gap - ew // 2)
        def bar(x, y, w, h):
            for i in range(w):
                for j in range(h): p.dot(x + i, y + j, EYE)
        if eyes == "open": bar(x0, ey, ew, eh)
        elif eyes == "wide": g = 1 if s >= 1 else 0; bar(x0 - g, ey - 1, ew + 2 * g, eh + 2)
        elif eyes == "half": bar(x0, ey + eh - eh // 2, ew, eh // 2)
        elif eyes == "shut": bar(x0 - 1, ey + eh - t, ew + 2, t)
        elif eyes == "happy": bar(x0, ey + eh - 2 * t - t, ew, t); bar(x0 - t, ey + eh - 2 * t, t, t); bar(x0 + ew, ey + eh - 2 * t, t, t)
        elif eyes == "dizzy":
            for i in range(3): bar(x0 - t + i * t, ey + i * t, t, t); bar(x0 + t - i * t, ey + i * t, t, t)
        elif eyes == "sleep": bar(x0, ey + eh - t, ew, t); bar(x0 - t, ey + eh - 2 * t, t, t); bar(x0 + ew, ey + eh - 2 * t, t, t)
    my = vy + vh - n(2.2 * s); mw = n(1.2 * s)
    def line(x, y, w, h):
        for i in range(w):
            for j in range(h): p.dot(x + i, y + j, EYE)
    if mouth == "smile": line(f - mw, my, 2 * mw, t); line(f - mw - t, my - t, t, t); line(f + mw, my - t, t, t)
    elif mouth == "flat": line(f - mw, my, 2 * mw, t)
    elif mouth == "o": line(f - mw, my - n(1.6 * s), 2 * mw, n(2.6 * s))
    return p
