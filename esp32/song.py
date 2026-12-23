"""The song screen: a small album cover with the name under it. Runs on the board and on a Mac."""
from ticker import MID, PICTURE, ROW, SIZE, WHITE, blank, pixel

COVER = 18  # leaves room for two lines of text
GAP = 12  # pixels between the end of a scrolling name and its next start

# 4-pixel-high letters, smaller than the charts' font: one octal digit per row, 4 = left pixel
LETTERS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ.-+&',!?():/"
FONT = ("75576222612773175571761647577122775775712575665674476556764776447457575544441157565544477755655575577574"
        "7571756536167222555755525577522555227247000406002720272044000044440473022442422404041224")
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


def text(buf, x, y, s, color):
    for ch in s.upper():
        if -3 < x < SIZE:  # skip what is off the screen
            at = LETTERS.find(ch) * 4
            for r, bits in enumerate(FONT[at:at + 4] if at >= 0 else ""):
                for c in range(3):
                    if int(bits) >> (2 - c) & 1:
                        pixel(buf, x + c, y + r, color)
        x += NARROW.get(ch, 3) + 1


def lines(title, artist):
    """Two (text, color) lines: the name over both if it fits that way, else the name and the artist."""
    title, artist = clean(title), clean(artist)
    for extra in (" - ", " ("):  # " - Remastered 2011", " (feat. Someone)"
        if width(title) > SIZE:
            title = title.split(extra)[0]
    if width(title) > SIZE:
        words = title.split()
        for i in range(1, len(words)):
            a, b = " ".join(words[:i]), " ".join(words[i:])
            if width(a) <= SIZE and width(b) <= SIZE:
                return (a, WHITE), (b, WHITE)
    return (title, WHITE), (artist, MID)


def draw(rgb, both):
    """Fills PICTURE with the cover, on the left to leave room for Blip, and the start of the text. rgb is the 32x32 cover, or None."""
    blank()
    for y in range(COVER if rgb else 0):
        for x in range(COVER):
            # each pixel is the average of the 2x2 cover pixels it lands on
            i = (y * SIZE // COVER * SIZE + x * SIZE // COVER) * 3
            pixel(PICTURE, x, y, [(rgb[i + c] + rgb[i + c + 3] + rgb[i + c + 96] + rgb[i + c + 99]) // 4 for c in range(3)])
    for n, (s, color) in enumerate(both):
        if width(s) <= SIZE:
            text(PICTURE, (SIZE - width(s)) // 2, 20 + 6 * n, s, color)
    scroll(both, 0)


def steps(both):
    """The positions of one scroll, from just after the start round to the start again."""
    longest = max(width(s) for s, color in both)
    return range(2, longest + GAP + 2, 2) if longest > SIZE else ()


def scroll(both, step):
    """Moves the lines that are too wide to the given step."""
    for n, (s, color) in enumerate(both):
        if width(s) > SIZE:
            y = 20 + 6 * n
            for i in range(y * ROW, (y + 4) * ROW):
                PICTURE[i] = 0
            way = width(s) + GAP
            for x in (-min(step, way), way - min(step, way)):  # the line, and its next round behind it
                text(PICTURE, x, y, s, color)
