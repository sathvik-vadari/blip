# Desktop test for esp32/jpeg.py: compares with Pillow's decode shrunk 2x.
# Limits are mean abs error per channel; subsampled chroma is upsampled by
# nearest neighbour here but smoothly by Pillow, hence the looser ones.
# Run: python3 test_jpeg.py
import io
import os
import random
import sys

from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "esp32"))
import jpeg  # noqa: E402

rnd = random.Random(1)


def images():
    grad = Image.new("RGB", (64, 64))
    grad.putdata([(x * 4, y * 4, 255 - x * 2 - y * 2) for y in range(64) for x in range(64)])
    blocks = Image.new("RGB", (64, 64))
    cols = [(230, 30, 40), (20, 200, 60), (30, 40, 220), (250, 240, 30), (0, 0, 0), (255, 255, 255)]
    blocks.putdata([cols[(x // 13 + y // 17 * 2) % 6] for y in range(64) for x in range(64)])
    noise = Image.frombytes("RGB", (64, 64), bytes(rnd.getrandbits(8) for _ in range(64 * 64 * 3)))
    smooth = noise.resize((8, 8)).resize((64, 64), Image.BICUBIC)
    grey = smooth.convert("L")
    return {"gradient": (grad, 4), "blocks": (blocks, 15), "noise": (noise, 20),
            "smooth": (smooth, 2), "grey": (grey, 1)}


def encode(im, **kw):
    b = io.BytesIO()
    im.save(b, "JPEG", **kw)
    return b.getvalue()


def mean_err(data):
    out = jpeg.decode(data)
    assert isinstance(out, bytearray) and len(out) == 32 * 32 * 3
    ref = Image.open(io.BytesIO(data)).convert("RGB").reduce(2).tobytes()
    return sum(abs(a - b) for a, b in zip(out, ref)) / len(ref)


def raises(data):
    try:
        jpeg.decode(data)
    except (ValueError, IndexError):
        return True
    return False


worst = 0
valid = []
for name, (im, limit) in images().items():
    for sub in (0, 1, 2):  # 4:4:4, 4:2:2, 4:2:0
        for q in (30, 75, 95):
            for opt in (False, True):
                data = encode(im, quality=q, subsampling=sub, optimize=opt)
                e = mean_err(data)
                assert e < limit, (name, sub, q, opt, e)
                worst = max(worst, e / limit)
                valid.append(data)
print("decode ok, %d cases, worst error %.0f%% of limit" % (len(valid), worst * 100))

# a 63-pixel-wide cover occurs in the wild; it decodes with the padding column
im63 = images()["smooth"][0].crop((0, 0, 63, 64))
assert len(jpeg.decode(encode(im63, quality=90))) == 3072

# unsupported: progressive, wrong size, CMYK, restart intervals
small = images()["gradient"][0]
for data in (encode(small, progressive=True),
             encode(small.resize((300, 300))),
             encode(small.resize((32, 32))),
             encode(small.convert("CMYK")),
             encode(small, restart_marker_blocks=1)):
    assert raises(data)

# truncated, corrupt and random input must fail cleanly or decode to something
for data in valid[::5]:
    for cut in (2, 20, len(data) // 2, len(data) - 40):
        assert raises(data[:cut]), cut
    for _ in range(20):
        bad = bytearray(data)
        for _ in range(4):
            bad[rnd.randrange(len(bad) // 2, len(bad))] = rnd.getrandbits(8)
        try:
            jpeg.decode(bytes(bad))
        except (ValueError, IndexError):
            pass
for _ in range(200):
    assert raises(bytes(rnd.getrandbits(8) for _ in range(rnd.randrange(1, 3000))))
    assert raises(b"\xff\xd8" + bytes(rnd.getrandbits(8) for _ in range(500)))
print("bad input ok")
