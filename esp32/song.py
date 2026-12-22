"""The song screen: a small album cover with the name under it. Runs on the board and on a Mac."""
from ticker import MID, ROW, SIZE, WHITE, pixel, text

COVER = 18  # leaves room for two lines of text
GAP = 12  # pixels between the end of a scrolling name and its next start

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
    return 4 * len(s) - 2 * s.count(".") - 1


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


def still(rgb, both):
    """The picture with everything that stays still. rgb is the 32x32 cover, or None."""
    buf = bytearray(SIZE * ROW)
    left = (SIZE - COVER) // 2
    for y in range(COVER if rgb else 0):
        for x in range(COVER):
            # each pixel is the average of the 2x2 cover pixels it lands on
            i = (y * SIZE // COVER * SIZE + x * SIZE // COVER) * 3
            pixel(buf, left + x, y, [(rgb[i + c] + rgb[i + c + 3] + rgb[i + c + 96] + rgb[i + c + 99]) // 4 for c in range(3)])
    for n, (s, color) in enumerate(both):
        if width(s) <= SIZE:
            text(buf, (SIZE - width(s)) // 2, 20 + 6 * n, s, color)
    return buf


def steps(both):
    """The positions of one scroll, from just after the start round to the start again."""
    longest = max(width(s) for s, color in both)
    return range(2, longest + GAP + 2, 2) if longest > SIZE else ()


def frame(still, both, step):
    buf = bytearray(still)
    for n, (s, color) in enumerate(both):
        if width(s) > SIZE:
            way = width(s) + GAP
            for x in (-min(step, way), way - min(step, way)):  # the line, and its next round behind it
                text(buf, x, 20 + 6 * n, s, color)
    return buf
