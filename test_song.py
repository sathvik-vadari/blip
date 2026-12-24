"""Checks on the Mac how esp32/song.py lays out the song screen.

  python test_song.py
"""
import random, sys

sys.path.insert(0, "esp32")
import song, tiny
from ticker import ROW, SIZE

assert song.names("Halo", "Beyonc\u00e9") == ("Halo", "Beyonce")
assert song.names("Help! - Remastered 2009", "X") == ("Help!", "X")
assert song.names("Stay (with Justin Bieber)", "X") == ("Stay", "X")
assert song.names("(I Can't Get No) Satisfaction", "X")[0] == "(I Can't Get No) Satisfaction"
assert song.names("D\u00e9j\u00e0 vu \u2728", "X") == ("Deja vu", "X")
assert song.names("\u591c\u306b\u99c6\u3051\u308b", "YOASOBI") == ("YOASOBI", "")  # the font has no Japanese
assert len(song.FONT) == 4 * len(song.LETTERS) and len(song.SMALL) == 3 * len(song.LETTERS)

cover = bytearray(bytes((200, 40, 90)) * SIZE * SIZE)
rows = lambda: [bytes(song.PICTURE[y * ROW + 1:(y + 1) * ROW]) for y in range(SIZE)]
black = [bytes(SIZE * 3)] * (SIZE - song.COVER)
song.draw(cover)
art = rows()
assert art == [bytes(15) + bytes((200, 40, 90)) * song.COVER + bytes(15)] * song.COVER + black
for both in (("Halo", "Beyonce"), ("Never Gonna Give You Up", "Rick Astley"), ("Halo", "A Very Long Artist Name"), ("", "")):
    song.write(both)
    start, seen = rows(), []
    for _ in song.show(both):
        assert rows()[:song.COVER] == art[:song.COVER]  # the names never touch the cover
        seen.append(rows())
    assert seen[0] == start and (len(seen) == 1 or seen[-1] == start)  # it ends where it began
    assert (len(seen) > 1) == (max(song.width(s) for s in both) > SIZE), both
    for seed in range(12):
        random.seed(seed)
        song.write(both)
        for _ in tiny.jam():
            pass
        assert rows() == art  # Blip took the names away, and left the cover as it was
        assert not any(song.PICTURE[::ROW])  # the PNG filter bytes stay 0
song.draw(None)  # no cover
print("ok: song screen")
