"""The song screen: the album cover with the names of the song and the artist, which take turns with
Blip dancing in front of it (see jam() in tiny.py). Runs on the board and on a Mac."""
from ticker import PICTURE, ROW, SIZE, blank, pixel

COVER = 22  # its size, and it is at the top
GAP = 12  # pixels between the end of a scrolling name and its next start

# Letters 4 pixels high for the song and 3 for the artist: one octal digit per row, 4 = left pixel
LETTERS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ.-+&',!?():/"
FONT = ("75576222612773175571761647577122775775712575665674476556764776447457575544441157565544477755655575577574"
        "7571756536167222555755525577522555227247000406002720272044000044440473022442422404041224")
SMALL = ("757627623737571326477711777771275677747656767764657575444157565447775755757774771665326722557552577525522623"
         "004060272272400044404623242424404124")
NARROW = {"I": 1, ".": 1, "'": 1, ",": 1, "!": 1, ":": 1, "1": 2, "-": 2, "(": 2, ")": 2, " ": 2}  # the rest are 3 wide

# Accented letters become plain ones, curly quotes and dashes straight ones.
ACCENTED = "ÀÁÂÃÄÅĀĂĄàáâãäåāăąÇĆČçćčĎďÈÉÊËĒĖĘĚèéêëēėęěÌÍÎÏĪĮìíîïīįıŁłÑŃŇñńňÒÓÔÕÖØŌŐòóôõöøōőŘřŚŠŞśšşŤťÙÚÛÜŪŮŰŲùúûüūůűųÝŸýÿŹŻŽźżž‘’‚′“”„″‐‑‒–—―−\xa0"
PLAIN = "AAAAAAAAAaaaaaaaaaCCCcccDdEEEEEEEEeeeeeeeeIIIIIIiiiiiiiLlNNNnnnOOOOOOOOooooooooRrSSSsssTtUUUUUUUUuuuuuuuuYYyyZZZzzz''''\"\"\"\"------- "
LONGER = {"ß": "ss", "Æ": "AE", "æ": "ae", "Œ": "OE", "œ": "oe", "…": "..."}


def clean(text):
    """The text in printable ASCII; other scripts and emoji are dropped, as the font has none."""
    out = []
    for ch in text:
        if " " <= ch <= "~":
            out.append(ch)
        elif ch in LONGER:
            out.append(LONGER[ch])
        elif ch in ACCENTED:
            out.append(PLAIN[ACCENTED.index(ch)])
    return " ".join("".join(out).split())  # dropped emoji can leave double spaces


def width(s):
    return sum(NARROW.get(ch, 3) + 1 for ch in s.upper()) - 1


# The two lines: row, height, font, color
LINES = (23, 4, FONT, (230, 230, 230)), (29, 3, SMALL, (150, 160, 190))


def names(title, artist):
    """What to write: the song without additions if it is long, and the artist."""
    title, artist = clean(title), clean(artist)
    for extra in (" - ", " ("):  # " - Remastered 2011", " (feat. Someone)"
        if width(title) > SIZE:
            title = title.split(extra)[0]
    return (title, artist) if title else (artist, "")  # the font can't write every title


def draw(rgb):
    """Fills PICTURE with the 32x32 cover, or nothing if rgb is None."""
    blank()
    left = (SIZE - COVER) // 2
    for y in range(COVER if rgb else 0):
        for x in range(COVER):
            # each pixel is the average of the 2x2 cover pixels it lands on
            i = (y * SIZE // COVER * SIZE + x * SIZE // COVER) * 3
            pixel(PICTURE, left + x, y, [(rgb[i + c] + rgb[i + c + 3] + rgb[i + c + 96] + rgb[i + c + 99]) // 4 for c in range(3)])


def write(both, step=0):
    """Writes the names under the cover. One that is too wide moves to the left by step pixels."""
    for i in range(COVER * ROW, SIZE * ROW):
        PICTURE[i] = 0
    for s, (y, high, font, color) in zip(both, LINES):
        w = width(s)
        way = w + GAP
        for x in ((SIZE - w) // 2,) if w <= SIZE else (-min(step, way), way - min(step, way)):  # it comes round again behind itself
            for ch in s.upper():
                if -3 < x < SIZE:  # skip what is off the screen
                    at = LETTERS.find(ch) * high
                    for r, bits in enumerate(font[at:at + high] if at >= 0 else ""):
                        for c in range(3):
                            if int(bits) >> (2 - c) & 1:
                                pixel(PICTURE, x + c, y + r, color)
                x += NARROW.get(ch, 3) + 1


def show(both):
    """Long enough to read the names. If one is too wide, both have scrolled round once at the end."""
    write(both)
    longest = max(width(s) for s in both)
    if longest <= SIZE:
        yield 6000
        return
    yield 2000
    for step in range(2, longest + GAP + 2, 2):
        write(both, step)
        yield 0
    yield 1000
