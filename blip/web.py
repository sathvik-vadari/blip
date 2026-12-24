"""Draws the pictures for the website in site/: Blip's scenes as sheets of 32x32 pictures, 16 in a row.

  python blip/web.py   # after changing his scenes
"""
import json, os, sys
from PIL import Image

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(HERE, "blip")]
from animate import ASLEEP, L, NEAR, R, SCENES, WAVE, bang, f, frame, pictures

SITE = os.path.join(HERE, "site")
LOOKS = [f(100, look=x, nod=y) for y in (-1, 0, 1) for x in (-1, -.5, 0, .5, 1)] + [f(100, eyes="shut"), f(100, eyes="wide", mouth="o"), f(100, eyes="happy")]
KNOCK = ([f(350, eyes="wide", mouth="o"), f(130, eyes="shut", mouth="o"), f(300, eyes="wide", mouth="o")] + [f(190, s=k, head=h, step=(-1) ** i) for i, (k, h) in enumerate(((1.1, 6), (1.25, 4), (1.35, 3)))]
    + [f(350, hands=[(*L, 4), (*R, 4)], **NEAR)] + bang((0, 0)) + bang((0, 0), False, True) + bang((0, 0), True, True) + [f(500, hands=[(*L, 4), (*R, 4)], mouth="flat", **NEAR), f(700, eyes="happy", **NEAR)]
    + [f(190, s=k, head=h, step=(-1) ** i) for i, (k, h) in enumerate(((1.35, 3), (1.25, 4), (1.1, 6)))] + WAVE[:4])
SNORE = [f(800, .75, zs=z, nod=1, tall=z % 2, **ASLEEP) for z in (0, 1, 2, 3)]


def sheet(name, pics):
    pics = [im.point(lambda v: int(v * b)) if b < 1 else im for im, _, b in pics]
    out = Image.new("RGB", (32 * min(16, len(pics)), 32 * -(-len(pics) // 16)))
    for i, im in enumerate(pics):
        out.paste(im, (i % 16 * 32, i // 16 * 32))
    out = out.quantize(256, dither=0)
    out.save(os.path.join(SITE, "scenes", name + ".png"), optimize=True)


if __name__ == "__main__":
    times = {}
    scenes = {name: steps for name, steps in SCENES.items() if name == "wake" or name.startswith("idle_")}
    scenes.update(looks=LOOKS, knock=KNOCK, snore=SNORE)
    for name, steps in scenes.items():
        pics = pictures(steps) if name != "looks" else [[frame(**k), ms, b] for ms, b, k in steps]
        sheet(name, pics)
        times[name] = [ms for _, ms, _ in pics]
    with open(os.path.join(SITE, "scenes", "times.json"), "w") as out:
        json.dump(times, out, separators=(",", ":"))
    face = frame(eyes="happy", arms=("down", "wave1"))
    icon = Image.new("RGB", (32, 32), (14, 18, 38)); icon.paste(face, (0, 0), face.convert("L").point(lambda v: 255 if v else 0))
    icon.resize((192, 192), Image.NEAREST).save(os.path.join(SITE, "icon.png"), optimize=True)
    card = Image.new("RGB", (1200, 630), (185, 196, 228))
    near = frame(hands=[(*L, 4), (*R, 4)], **NEAR).resize((512, 512), Image.NEAREST)
    frame_ = Image.new("RGB", (560, 560), (14, 18, 38)); frame_.paste(near, (24, 24)); card.paste(frame_, (320, 35))
    card.save(os.path.join(SITE, "card.png"), optimize=True)
    print(sum(os.path.getsize(os.path.join(SITE, "scenes", n)) for n in os.listdir(os.path.join(SITE, "scenes"))) // 1024, "KB of scenes")
