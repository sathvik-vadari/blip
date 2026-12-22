"""Text that the iDotMatrix scrolls by itself, in its built-in text mode.

packet("Song title - Artist", (230, 230, 230)) gives the bytes to send to the display, or None
when the text has nothing it can show. The format follows idotmatrix/modules/text.py of
python3-idotmatrix-library.
"""
import binascii, framebuf, struct

MODE = 1  # marquee: scrolls on and on
SPEED = 95  # 5 to 100 in the phone app; tune on the display
# Each character is a 16x32 cell: a 4-byte marker, then 32 rows of 2 bytes, leftmost pixel in bit 0.
CELL = b"\x05\xff\xff\xff"
CELL_SIZE = 4 + 64
# 59 characters keep the packet under 4096 bytes, the most the display is known to take in one
# piece (bigger images go in parts). It is also a small share of the board's memory.
LIMIT = (4096 - 16 - 14) // CELL_SIZE

# Spotify titles: accented letters become plain ones, curly quotes and dashes straight ones.
ACCENTED = "ÀÁÂÃÄÅĀĂĄàáâãäåāăąÇĆČçćčĎďÈÉÊËĒĖĘĚèéêëēėęěÌÍÎÏĪĮìíîïīįıŁłÑŃŇñńňÒÓÔÕÖØŌŐòóôõöøōőŘřŚŠŞśšşŤťÙÚÛÜŪŮŰŲùúûüūůűųÝŸýÿŹŻŽźżž‘’‚′“”„″‐‑‒–—―−\xa0"
PLAIN = "AAAAAAAAAaaaaaaaaaCCCcccDdEEEEEEEEeeeeeeeeIIIIIIiiiiiiiLlNNNnnnOOOOOOOOooooooooRrSSSsssTtUUUUUUUUuuuuuuuuYYyyZZZzzz''''\"\"\"\"------- "
LONGER = {"ß": "ss", "Æ": "AE", "æ": "ae", "Œ": "OE", "œ": "oe", "…": "..."}


def clean(text):
    """The text in printable ASCII, which is all the board's font has; anything else is dropped."""
    out = []
    for ch in text:
        if " " <= ch <= "~":
            out.append(ch)
        elif ch in LONGER:
            out.append(LONGER[ch])
        elif ch in ACCENTED:
            out.append(PLAIN[ACCENTED.index(ch)])
    text = " ".join("".join(out).split())  # dropped emoji can leave double spaces
    return text if len(text) <= LIMIT else text[:LIMIT - 3].rstrip() + "..."


def packet(message, color):
    text = clean(message)
    if not text:
        return None
    n = len(text)
    data = bytearray(16 + 14 + n * CELL_SIZE)
    # settings: character count, 0, 1, mode, speed, colour mode 1 (RGB), colour, black background
    data[16:30] = bytes([n & 255, n >> 8, 0, 1, MODE, SPEED, 1, color[0], color[1], color[2], 0, 0, 0, 0])
    rows = bytearray(8)
    font = framebuf.FrameBuffer(rows, 8, 8, framebuf.MONO_HLSB)  # MicroPython's built-in 8x8 font
    for i in range(n):
        font.fill(0)
        font.text(text[i], 0, 0, 1)
        cell = 30 + i * CELL_SIZE
        data[cell:cell + 4] = CELL
        for y in range(8):
            wide = 0  # the row twice as wide: pixel x, leftmost in bit 7, fills columns 2x and 2x+1
            for x in range(8):
                if rows[y] >> (7 - x) & 1:
                    wide |= 3 << 2 * x
            at = cell + 4 + (8 + 2 * y) * 2  # twice as high, in rows 8 to 23: centred
            data[at] = data[at + 2] = wide & 255
            data[at + 1] = data[at + 3] = wide >> 8
    # header: total length, 3, 0, 0, length and CRC-32 of the rest, 0, 0, 12
    struct.pack_into("<HBBBIIBBB", data, 0, len(data), 3, 0, 0, len(data) - 16,
                     binascii.crc32(memoryview(data)[16:]), 0, 0, 12)
    return data
