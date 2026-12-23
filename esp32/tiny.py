"""Tiny Blip, 8 by 9 pixels, who walks on the charts, and a bigger one with headphones for the music.

The functions that move him are generators: each yield is one picture to show, for that many milliseconds."""
import random
from ticker import PICTURE, ROW, SIZE, pixel, text

COLORS = {"#": (245, 245, 240), ".": (14, 18, 38), "+": (130, 140, 170), "o": (255, 214, 90), "H": (255, 60, 85), "*": (255, 95, 50), "~": (80, 160, 255)}
WIDE, HIGH = 8, 9
UNDER = bytearray(12 * 11 * 3)  # the pixels under him, with room for his arms
area = None  # where UNDER came from: x, y, width, height

# His parts have one letter each, and everything is a string: that takes the least memory.
# Pixels are digit pairs, x + 1 and y. Eyes: open, shut, happy, sad, dizzy.
EYES = {"o": "32336263", "-": "3363", "h": "22325262", "s": "22337263", "d": "2242628233537393"}
# Arms: down, up, left up, right up, out
ARMS = {"d": "16178687", "u": "041594850393", "l": "0415038687", "r": "1617948593", "o": "06168696"}
# Legs: stand, two for walking, sit, swing
LEGS = {"s": "3868", "1": "2868", "2": "3878", "i": "7787", "w": "7778"}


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


def put(x, y, eyes="o", arms="d", legs="s"):
    """Moves him to x, y: his top left corner."""
    global area
    lift()
    left, top = max(0, x - 1), max(0, y - 1)
    w, h = min(SIZE, x + WIDE + 1) - left, min(SIZE, y + HIGH) - top
    if w > 0 and h > 0:
        area = left, top, w, h
        for j in range(h):
            i = (top + j) * ROW + 1 + left * 3
            UNDER[j * w * 3:(j + 1) * w * 3] = PICTURE[i:i + w * 3]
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
            put(at, min(ys[at + 2:min(x, at + 5) + 1]) - HIGH, "o", "d", "1" if x % 4 == 1 else "2")
            yield 0
            lift()
    x = SIZE - WIDE
    y = min(ys[x + 2:x + 6]) - HIGH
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
SIT = " 0+1odi45 0+1odw45 0+1odi45 0+1-dw15 0+1odw30"
SAD = " 0+0sds90 0+0-ds20 1+0sds30 0+0sds30 0+0sos70"
SULK = " 0+1sdi90 0+1-dw40 0+1sdi90 0+1sdw50"
FALL = " 1+0oo120 0+0su218 0-1du115 0+3du20 0+7du10 011du20 015du10 019du20 023du10 040dus90 020sus06 016sus06 012sus06 0+8sus06 0+4sus06 0+0dos90"


# With headphones, beside a cover that is on the left. He gets columns 19 to 31 and rows 0 to 19.
HEAD = "   *****/  *#####*/ *#######*/*#.......#*/**.......**/**.......**/*#.......#*/  #######"
JAM_EYES = {"o": "44844585", "-": "4585", "h": "354455758495"}
# Head down, lean + 1, eyes, left hand and right hand up
JAMS = "11-00 01-00 11-00 01o00", "10h40 01h22 12h04 01h22", "11h05 01h03 11h05 01h03", "11h55 01h44 10h55 02h44"


def clear():
    for y in range(20):
        i = y * ROW + 1 + 18 * 3
        PICTURE[i:i + 14 * 3] = bytes(14 * 3)


def jam():
    """One round of moves to the music."""
    global area
    area = None
    if random.randrange(4) == 0:  # a run across the cover and back
        clear()
        for x in list(range(24, -10, -3)) + list(range(-9, 25, 3)):
            put(x, 9 - (x // 3) % 2, "h", "o", "1" if x % 2 else "2")
            yield 0
        lift()
    moves = random.choice(JAMS).split()
    for i in range(16):
        down, lean, eyes, left, right = moves[i % 4]
        left, right = int(left), int(right)
        clear()
        x, y = 19 + int(lean), 4 + int(down)
        art(22, 12, "  ###/ #H#H#/ #HHH#/  #H#/  ###/ +   +")
        for hand, side, step in ((left, 22, -1), (right, 28, 1)):  # the hand goes up from beside the body
            for k in range(3):
                pixel(PICTURE, side + step * (k > 0), 15 - (hand * k + 1) // 2 if hand else 14 + k, COLORS["+"])
        art(x, y, HEAD)
        spots(x, y, JAM_EYES[eyes], "o")
        art(19 + 9 * (i // 8 % 2), 3 - i % 8 // 2, "  ~~/  ~/~~~/~~")
        yield 190
