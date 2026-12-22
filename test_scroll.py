"""Checks on the Mac that esp32/scroll.py builds the same text packet as the idotmatrix library.

  python test_scroll.py
"""
import sys, types
from PIL import Image
import idotmatrix.modules.text as library


def rows(ch):
    """A stand-in for the board's 8x8 font: any fixed pattern per character will do."""
    return bytes(0 if ch == " " else (ord(ch) * (2 * y + 1) * 73) & 255 for y in range(8))


class FrameBuffer:  # the part of MicroPython's framebuf that scroll.py uses
    def __init__(self, buf, w, h, fmt):
        self.buf = buf

    def fill(self, c):
        self.buf[:] = bytes(len(self.buf))

    def text(self, ch, x, y, c):
        self.buf[:] = rows(ch)


sys.modules["framebuf"] = types.SimpleNamespace(FrameBuffer=FrameBuffer, MONO_HLSB=0)
sys.path.insert(0, "esp32")
import scroll


class Font:
    """Lets the library draw the stand-in glyphs, doubled to 16x16, where it would draw a TrueType font."""
    def getbbox(self, text, *args, **kwargs):
        return 0, 0, 16, 16

    def getmask2(self, text, mode, **kwargs):
        glyph = Image.frombytes("1", (8, 8), rows(text)).resize((16, 16), Image.NEAREST)
        return glyph.convert("L").im, (0, 0)


library.ImageFont.truetype = lambda *args: Font()


def expected(text, color):
    lib = library.Text.__new__(library.Text)  # no Bluetooth connection
    bitmaps = lib._StringToBitmaps(text)
    return lib._buildStringPacket(bitmaps, text_mode=scroll.MODE, speed=scroll.SPEED, text_color=color,
                                  text_bg_mode=0, text_bg_color=(0, 0, 0))


def same(text, color=(230, 230, 230)):
    got = scroll.packet(text, color)
    assert got == expected(text, color), text
    assert len(got) <= 4096, len(got)
    return got


ascii = "".join(map(chr, range(33, 127)))  # all but space, which clean() strips at the ends
for part in (ascii[:59], ascii[59:], "Song title - Artist", "x"):
    same(part)
same("Hello", (255, 0, 128))

assert scroll.clean("Beyoncé – Señorita (Straße) “Live” …") == 'Beyonce - Senorita (Strasse) "Live" ...'
assert scroll.clean("Łódź  🔥  Æon\u00a0x") == "Lodz AEon x"
assert scroll.packet("🔥🎵", (255, 0, 0)) is None
assert scroll.packet("日本語 \u200b ", (255, 0, 0)) is None

long = scroll.clean("A very long title " * 10)
assert len(long) <= 59 and long.endswith("...") and not long.endswith(" ..."), long
same(long)

one = same("x")
assert one[16:18] == b"\x01\x00" and len(one) == 16 + 14 + 68
print("ok: identical to the idotmatrix library")
