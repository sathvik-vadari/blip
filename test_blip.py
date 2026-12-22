"""Checks on the Mac that Blip's GIFs are what the display needs.

  python test_blip.py
"""
import io, struct, sys, zlib
from PIL import Image
from setup_blip import packets

sys.path.insert(0, "esp32")
import ticker

for name, seconds in (("idle", ticker.IDLE_SECONDS), ("night", ticker.NIGHT_SECONDS), ("morning", ticker.MORNING_SECONDS)):
    with open(f"blip/{name}.gif", "rb") as f:
        data = f.read()
    img = Image.open(io.BytesIO(data))
    length = 0
    for n in range(img.n_frames):
        img.seek(n)
        length += img.info["duration"]
    # it holds the last picture for a while, so that it can't start again before the next thing shows
    last = 0 if name == "idle" else img.info["duration"]
    assert img.size == (32, 32) and length - last <= seconds * 1000 + 700 and seconds * 1000 < length, (name, length, last)
    # take the packets apart as the display does
    sent, joined, at = packets(data, 13), b"", 0
    while at < len(sent):
        size, kind, _, more, total, crc, _, place = struct.unpack_from("<HBBBIIHB", sent, at)
        assert (kind, place, more) == (1, 13, 2 if at else 0) and size <= 4112
        joined += sent[at + 16:at + size]
        at += size
    assert joined == data and total == len(data) and crc == zlib.crc32(data)
print("ok: Blip")
