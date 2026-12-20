"""Stock charts on an iDotMatrix 32x32 display, from an ESP32 running MicroPython."""
import binascii, struct, sys, time

SIZE = 32
ROW = 1 + SIZE * 3  # one PNG scanline: filter byte, then RGB
# tune to taste: LEDs look brighter than screens
GREEN, RED = (0, 190, 90), (230, 50, 50)
DIM, MID, WHITE = (28, 28, 28), (110, 110, 110), (230, 230, 230)

# 3x5 pixel font: one octal digit per row, 4 = left pixel, 2 = middle, 1 = right
FONT = dict(zip("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ.-%^", """
    75557 26227 71747 71317 55711 74717 74757 71111 75757 75717
    25755 65656 34443 65556 74647 74644 34553 55755 72227 11152 55655 44447 57755
    65555 25552 65644 25563 65655 34216 72222 55557 55552 55775 55255 55222 71247
    00004 00700 51245 25000""".split()))


def pixel(buf, x, y, color):
    if 0 <= x < SIZE and 0 <= y < SIZE:
        i = y * ROW + 1 + x * 3
        buf[i:i + 3] = bytes(color)


def text(buf, x, y, s, color):
    for ch in s.upper():
        for r, bits in enumerate(FONT.get(ch, "00000")):
            for c in range(3):
                if int(bits) >> (2 - c) & 1:
                    pixel(buf, x + c, y + r, color)
        x += 2 if ch == "." else 4
