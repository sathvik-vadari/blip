"""Checks on the Mac how esp32/song.py lays out the song screen.

  python test_song.py             # checks only
  python test_song.py --preview   # also writes preview-song.png
"""
import sys
from PIL import Image

sys.path.insert(0, "esp32")
import song
from ticker import MID, ROW, SIZE, WHITE

names = lambda title, artist="Someone": [s for s, color in song.lines(title, artist)]
assert names("Halo", "Beyonc\u00e9") == ["Halo", "Beyonce"]
assert song.lines("Halo", "X") == ((("Halo", WHITE), ("X", MID)))
assert names("Blinding Lights") == ["Blinding", "Lights"]  # fits on two lines, so no scrolling
assert names("Help! - Remastered 2009") == ["Help!", "Someone"]
assert names("Stay (with Justin Bieber)") == ["Stay", "Someone"]
assert names("Never Gonna Give You Up") == ["Never Gonna Give You Up", "Someone"]
assert names("(I Can't Get No) Satisfaction")[0] == "(I Can't Get No) Satisfaction"
assert names("D\u00e9j\u00e0 vu \u2728") == ["Deja vu", "Someone"]
assert names("\u591c\u306b\u99c6\u3051\u308b", "YOASOBI") == ["", "YOASOBI"]

cover = bytearray(bytes((200, 40, 90)) * SIZE * SIZE)
rows = lambda buf: [bytes(buf[y * ROW + 1:(y + 1) * ROW]) for y in range(SIZE)]
for title in ("Halo", "Blinding Lights", "Never Gonna Give You Up", ""):
    both = song.lines(title, "Rick Astley")
    song.draw(cover, both)
    start = rows(song.PICTURE)
    assert not any(song.PICTURE[::ROW])  # the PNG filter bytes stay 0
    assert all(r == bytes(21) + bytes((200, 40, 90)) * song.COVER + bytes(21) for r in start[:song.COVER])
    steps = song.steps(both)
    assert bool(steps) == any(song.width(s) > SIZE for s, color in both), title
    seen = set()
    for step in steps:
        song.scroll(both, step)
        assert rows(song.PICTURE)[:20] == start[:20]  # only the text moves
        seen.add(bytes(song.PICTURE))
    assert len(seen) == len(steps)  # every step looks different
    assert rows(song.PICTURE) == start  # the last one is the start, so the next round follows without a jump
assert not song.steps(song.lines("Blinding Lights", "The Weeknd"))
song.draw(None, song.lines("Halo", "X"))  # no cover

if "--preview" in sys.argv:
    cover = bytearray(b"".join(bytes((x * 8, 60, y * 8)) for y in range(SIZE) for x in range(SIZE)))
    sheet = Image.new("RGB", (4 * 340, 330), (60, 60, 60))
    for i, (title, step) in enumerate((("Halo", 0), ("Blinding Lights", 0), ("Never Gonna Give You Up", 0), ("Never Gonna Give You Up", 40))):
        both = song.lines(title, "Rick Astley" if "Never" in title else "Beyonce")
        song.draw(cover, both)
        song.scroll(both, step)
        img = Image.frombytes("RGB", (SIZE, SIZE), b"".join(rows(song.PICTURE)))
        sheet.paste(img.resize((320, 320), Image.NEAREST), (i * 340 + 5, 5))
    sheet.save("preview-song.png")
print("ok: song screen")
