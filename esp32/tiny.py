"""Tiny Blip, 8 by 9 pixels, who walks on the charts, and dances to the music with headphones on.

The functions that move him are generators: each yield is one picture to show, for that many milliseconds."""
import random
from ticker import PICTURE, ROW, SIZE, pixel, text

COLORS = {"#": (245, 245, 240), ".": (14, 18, 38), "+": (130, 140, 170), "o": (255, 214, 90), "H": (255, 60, 85), "*": (255, 95, 50), "~": (80, 160, 255)}
WIDE, HIGH = 8, 9
UNDER = bytearray(15 * 15 * 3)  # the pixels under him
area = None  # where UNDER came from: x, y, width, height

# His parts have one letter each, and everything is a string: that takes the least memory.
# Pixels are digit pairs, x + 1 and y. Eyes: open, shut, happy, sad, dizzy.
EYES = {"o": "32336263", "-": "3363", "h": "22326272", "s": "22337263", "d": "2242628233537393"}
# Arms: down, up, left up, right up, out
ARMS = {"d": "16178687", "u": "041594850393", "l": "0415038687", "r": "1617948593", "o": "06168696"}
# Legs: stand, two for walking, none (he sits)
LEGS = {"s": "3868", "1": "2868", "2": "3878", "n": ""}


def spots(x, y, pairs, color):
    for i in range(0, len(pairs), 2):
        pixel(PICTURE, x + int(pairs[i]) - 1, y + int(pairs[i + 1]), COLORS[color])


def art(x, y, rows):
    for j, row in enumerate(rows.split("/")):
        for i, c in enumerate(row):
            if c != " ":
                pixel(PICTURE, x + i, y + j, COLORS[c])


def lift():
    """Takes him off the picture."""
    global area
    if area:
        x, y, w, h = area
        for j in range(h):
            i = (y + j) * ROW + 1 + x * 3
            PICTURE[i:i + w * 3] = UNDER[j * w * 3:(j + 1) * w * 3]
        area = None


def save(x, y, w, h):
    """Takes him off, and keeps what is under his next place."""
    global area
    lift()
    left, top = max(0, x), max(0, y)
    w, h = min(SIZE, x + w) - left, min(SIZE, y + h) - top
    if w > 0 and h > 0:
        area = left, top, w, h
        for j in range(h):
            i = (top + j) * ROW + 1 + left * 3
            UNDER[j * w * 3:(j + 1) * w * 3] = PICTURE[i:i + w * 3]


def put(x, y, eyes="o", arms="d", legs="s"):
    """Moves him to x, y: his top left corner."""
    save(x - 1, y - 1, WIDE + 2, HIGH + 1)
    art(x, y, "   **/ ######/#......#/#......#/#......#/ ######/  #HH#/  ####")
    spots(x, y, EYES[eyes], "o")
    spots(x, y, ARMS[arms] + LEGS[legs], "+")


def on_chart(columns, change):
    """He walks along the line while columns draws it, one column each time, and then reacts to
    the day's change in percent."""
    global area
    area = None
    ys = bytearray(SIZE)
    x = 0
    for x, y in enumerate(columns):
        ys[x] = y
        if x % 2 and x > 4:
            at = min(max(x - 4, 0), SIZE - WIDE)
            put(at, min(ys[at + 1:min(x, at + 6) + 1]) - HIGH, "o", "d", "1" if x % 4 == 1 else "2")
            yield 0
            lift()
    x = SIZE - WIDE
    y = min(ys[x + 1:x + 7]) - HIGH
    if change > 2.5:
        moves = random.choice((HOP * 4, SHUFFLE * 3))
    elif change > 0.3:
        moves = random.choice((HOP * 2 + GREET + REST, GREET + HOP * 2 + REST))
    elif change > -0.3:
        moves = SIT * 3
    elif change > -2.5:
        moves = random.choice((SAD * 2, SAD + SULK))
    else:
        moves = random.choice((FALL + SAD, SULK + FALL))
    for move in moves.split():
        put(x - int(move[0]), y + int(move[1:3]), *move[3:6])
        yield int(move[6:]) * 10


# Moves: how far left, down (+ or -), eyes, arms, legs, hundredths of a second
REST = " 0+0ods90 0+0-ds13 0+0ods90"
HOP = " 0+0hos12 0-2hu112 0-3hu216 0-2hu110 0+0hds20"
SHUFFLE = " 2+0hl120 1-1hos12 0+0hr220 1-1hos12 1+0hus20 1+0hds15"
GREET = " 0+0hrs22 0+0hos18" * 3
SIT = " 0+1odn70 0+1-dn13 0+1odn50 0+1hrn22 0+1hon22"
SAD = " 0+0sds90 0+0-ds20 1+0sds30 0+0sds30 0+0sos70"
SULK = " 0+1sdn90 0+1-dn40 0+1sdn90 0+1son50"
FALL = " 1+0oo120 0+0su218 0-1du115 0+3du20 0+7du10 011du20 015du10 019du20 023du10 040dus90 020sus06 016sus06 012sus06 0+8sus06 0+4sus06 0+0dos90"


# With headphones he is bigger, 11 by 14 pixels, and dances in front of the cover.
STAGE = 22  # the first row under the cover
HEAD = "   *****/  *#####*/ *#######*/*#.......#*/**.......**/**.......**/*#.......#*/  #######"
JAM_EYES = {"o": "44458485", "-": "4585", "h": "354455758495"}
# Each move: a step (< left, > right, . none), head down or up, lean + 1, eyes, left hand and right hand up, legs
JAMS = (".d1-00s .u1-00s .d1-00s .u1o00s", ".d0h40s .u1h22s .d2h04s .u1h22s", ".d1h05s .u1h03s .d1h05s .u1h03s", ".d1h55s .u1h44s .d0h55s .u2h44s",
        "<d0h401 <u1h22s <d0h401 <u1h22s >d2h042 >u1h22s >d2h042 >u1h22s", ">d1h551 >u1h442 >d1h551 >u1h442 <d1h551 <u1h442 <d1h551 <u1h442")


def dancer(x, down, lean, eyes, left, right, legs):
    y = SIZE - 14
    save(x - 1, y, 14, 14)
    art(x + 2, y + 8, "  ###/ #H#H#/ #HHH#/  #H#/  ###")
    for hand, side, step in ((left, x + 2, -1), (right, x + 8, 1)):  # the hand goes up from beside the body
        for k in range(3):
            pixel(PICTURE, side + step * (k > 0), y + 11 - (hand * k + 1) // 2 if hand else y + 10 + k, COLORS["+"])
    for i in (3 - (legs == "1"), 7 + (legs == "2")):
        pixel(PICTURE, x + i, y + 13, COLORS["+"])
    art(x + lean, y + down, HEAD)
    spots(x + lean, y + down, JAM_EYES[eyes], "o")


def wipe(start, end):
    """Clears the columns from start to end under the cover."""
    start, end = max(0, start), min(SIZE, end)
    for y in range(STAGE, SIZE):
        i = y * ROW + 1
        PICTURE[i + start * 3:i + end * 3] = bytes(max(0, end - start) * 3)


def jam():
    """He runs in and wipes the names away, dances, and runs off."""
    global area
    area = None
    way = random.choice((-1, 1))
    x = -12 if way > 0 else SIZE + 1
    while x != 11 - way * 2 and (x - 11) * way < 0:
        lift()
        wipe(0 if way > 0 else x + 6, x + 6 if way > 0 else SIZE)
        dancer(x, 0, 0, "h", 0 if way > 0 else 3, 3 if way > 0 else 0, "1" if x // 3 % 2 else "2")
        yield 0
        x += 3 * way
    x = 10
    lift()
    wipe(0, SIZE)
    for _ in range(2):
        moves = random.choice(JAMS).split()
        for i in range(16):
            step, down, lean, eyes, left, right, legs = moves[i % len(moves)]
            x = max(1, min(SIZE - 12, x + (step == ">") - (step == "<")))
            lift()
            wipe(0, 5)
            wipe(27, SIZE)
            art(0 if i % 16 < 8 else 28, 28 - i % 8, "  ~~/  ~/~~~/~~" if i % 8 < 6 else "")
            dancer(x, down == "d", int(lean) - 1, eyes, int(left), int(right), legs)
            yield 190
    while -13 < x < SIZE + 2:
        lift()
        wipe(0, SIZE)
        dancer(x, 0, 0, "h", 5 if way < 0 else 0, 5 if way > 0 else 0, "1" if x // 3 % 2 else "2")
        yield 0
        x += 3 * way
    lift()
