"""Draws the moving pictures for the README, with made-up prices and a made-up album cover.

  python blip/pictures.py
"""
import io, math, os, random, sys
from PIL import Image

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(HERE, "esp32"), os.path.join(HERE, "blip")]
import animate, song, ticker, tiny

SCALE = 6


def shot():
    raw = b"".join(bytes(ticker.PICTURE[y * ticker.ROW + 1:(y + 1) * ticker.ROW]) for y in range(32))
    return Image.frombytes("RGB", (32, 32), raw)


def film(moves):
    return [(shot(), ms or 130) for ms in moves]


def scene(name, percent):
    color = ticker.GREEN if percent > 0 else ticker.RED
    return film(ticker.scene(io.BytesIO(animate.board(animate.SCENES[name])), "%+.2f%%" % percent, color))


def side_by_side(name, films):
    """One GIF with several films next to each other. Each one holds its last picture until all are done."""
    step, length = 50, max(sum(ms for _, ms in f) for f in films) + 600
    size, gap = 32 * SCALE, 2 * SCALE
    frames = []
    for t in range(0, length, step):
        sheet = Image.new("RGB", (len(films) * (size + gap) - gap, size), (30, 32, 40))
        for i, f in enumerate(films):
            at = t
            for img, ms in f:
                if at < ms:
                    break
                at -= ms
            sheet.paste(img.resize((size, size), Image.NEAREST), (i * (size + gap), 0))
        if frames and frames[-1][0].tobytes() == sheet.tobytes():
            frames[-1][1] += step
        else:
            frames.append([sheet, step])
    colors = Image.new("RGB", (32 * len(films), 32 * len(frames)))
    for n, (sheet, _) in enumerate(frames):
        for i in range(len(films)):
            colors.paste(sheet.crop((i * (size + gap), 0, i * (size + gap) + size, size)).resize((32, 32), Image.NEAREST), (32 * i, 32 * n))
    palette = colors.quantize(128, dither=0)
    shown = [sheet.quantize(palette=palette, dither=0) for sheet, _ in frames]
    path = os.path.join(HERE, "docs", name + ".gif")
    shown[0].save(path, save_all=True, append_images=shown[1:], duration=[ms for _, ms in frames], loop=0)
    print(name, len(frames), "pictures", os.path.getsize(path) // 1024, "KB")


def day(seed, drift):
    random.seed(seed)
    price, closes = 100, []
    for _ in range(70):
        price += drift + random.uniform(-.5, .5)
        closes.append(price)
    return closes


def chart(name, seed, drift, luck):
    closes = day(seed, drift)
    random.seed(luck)
    return film(tiny.on_chart(ticker.chart(name, closes, 100), closes[-1] - 100))


def music():
    cover = bytearray()
    for y in range(32):
        for x in range(32):  # a sun over the sea
            sun = math.hypot(x - 16, y - 13) < 8
            cover += bytes((255, 190 - 5 * y, 70) if sun and y < 20 else (90 + 4 * y, 40, 120 - 2 * y) if y < 20 else (20, 60 + (x + y) % 3 * 25, 110 + (y % 2) * 40))
    both = song.lines("Sunset Drive", "Blip")
    song.draw(cover, both)
    random.seed(6)
    dance, out = ticker.jamming(both), []
    for ms in dance:
        out.append((shot(), ms or 130))
        if len(out) == 90:
            return out


if __name__ == "__main__":
    with open(os.path.join(HERE, "docs", "blip.gif"), "wb") as f:
        f.write(animate.gif(animate.STANDBY[:-1], SCALE))
    side_by_side("charts", [chart("UP", 3, .12, 2), chart("DOWN", 5, -.1, 8)])
    side_by_side("days", [scene("up_moon", 3.05), scene("down_rain", -1.2), scene("up_dance", 1.42), scene("down_faint", -4.23)])
    side_by_side("music", [music()])
    side_by_side("idle", [[(img, ms) for img, ms, _ in animate.pictures(animate.SCENES[n])] for n in ("idle_firefly", "idle_peek", "idle_ball", "idle_sneeze")])
