"""Checks on the Mac that Blip's scenes reach the board and the display as they were drawn.

  python test_blip.py
"""
import io, random, struct, sys, zlib
from PIL import Image
from setup_blip import animate, packets

sys.path.insert(0, "esp32")
import ticker, tiny


def shown():
    return b"".join(bytes(ticker.PICTURE[y * ticker.ROW + 1:(y + 1) * ticker.ROW]) for y in range(ticker.SIZE))


for name, steps in animate.SCENES.items():
    drawn = animate.pictures(steps)
    times = []
    for (img, ms, bright), got in zip(drawn, ticker.scene(io.BytesIO(animate.board(steps)), None, None)):
        times.append(got == ms)
        if bright == 1:
            assert shown() == img.tobytes(), name
    assert all(times) and len(times) == len(drawn), name

# take the stored animation apart as the display does
data = animate.gif(animate.STANDBY)
sent, joined, at = packets(data, 0), b"", 0
while at < len(sent):
    size, kind, _, more, total, crc, _, place = struct.unpack_from("<HBBBIIHB", sent, at)
    assert (kind, place, more) == (1, 0, 2 if at else 0) and size <= 4112
    joined += sent[at + 16:at + size]
    at += size
assert joined == data and total == len(data) and crc == zlib.crc32(data)

# tiny Blip must leave the chart as it was, whatever he does on it
closes = [100 + i % 7 - i / 9 for i in range(60)]
ticker.render("TEST", closes, 99)
chart = shown()
for change in (5, 1, 0, -1, -5):
    for seed in range(6):
        random.seed(seed)
        for _ in tiny.on_chart(ticker.chart("TEST", closes, 99), change):
            pass
        tiny.lift()
        assert shown() == chart, (change, seed)
print("ok: Blip")
