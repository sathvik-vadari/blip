#!/usr/bin/env python3
"""Intraday stock charts on an iDotMatrix display, sent over Bluetooth.

  python stockmatrix.py            # cycle the tickers on the display
  python stockmatrix.py --preview  # no Bluetooth: write preview-<TICKER>.png files
"""
import asyncio, json, logging, os, sys, tempfile, urllib.parse, urllib.request
from PIL import Image, ImageDraw

TICKERS = ["AAPL", "NVDA", "TSLA"]
SIZE = 32                # your panel: 16, 32 or 64 pixels
SECONDS_PER_TICKER = 30
# tune to taste: LEDs look brighter than screens
GREEN, RED = (0, 190, 90), (230, 50, 50)
DIM, MID, WHITE = (28, 28, 28), (110, 110, 110), (230, 230, 230)

# 3x5 pixel font: one octal digit per row, 4 = left pixel, 2 = middle, 1 = right
FONT = dict(zip("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ.-%^", """
    75557 26227 71747 71317 55711 74717 74757 71111 75757 75717
    25755 65656 34443 65556 74647 74644 34553 55755 72227 11152 55655 44447 57755
    65555 25552 65644 25563 65655 34216 72222 55557 55552 55775 55255 55222 71247
    00004 00700 51245 25000""".split()))


def text(d, x, y, s, fill):
    for ch in s.upper():
        for r, bits in enumerate(FONT.get(ch, "00000")):
            d.point([(x + c, y + r) for c in range(3) if int(bits) >> (2 - c) & 1], fill=fill)
        x += 2 if ch == "." else 4


def fetch(ticker):
    """Today's 5-minute closes and yesterday's close, from Yahoo's chart endpoint."""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(ticker)}?range=1d&interval=5m"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    r = json.load(urllib.request.urlopen(req, timeout=15))["chart"]["result"][0]
    closes = [c for c in r["indicators"]["quote"][0]["close"] if c is not None]
    return closes, r["meta"]["chartPreviousClose"]


def render(ticker, closes, prev_close):
    img = Image.new("RGB", (SIZE, SIZE))
    d = ImageDraw.Draw(img)
    price, top = closes[-1], 1
    if SIZE >= 32:  # 16px is too small for text
        text(d, 1, 1, ticker, MID)
        x = 1
        if "^" not in ticker and "." not in ticker:  # not for an index or another country's stock, such as TCS.NS
            text(d, 0, 8, "S", MID)  # with a stroke above and below, a dollar sign
            d.point([(1, 7), (1, 13)], fill=MID)
            x = 4 - (100 <= price < 1000)
        text(d, x, 8, f"{price:.2f}" if price < 1000 else f"{price:.0f}", WHITE)
        top = 15
    lo, hi = min(closes + [prev_close]), max(closes + [prev_close])
    scale = (SIZE - 2 - top) / ((hi - lo) or 1)
    y = lambda v: top + round((hi - v) * scale)
    n = len(closes)
    d.point([(x, y(prev_close)) for x in range(0, SIZE, 2)], fill=DIM)  # yesterday's close, dotted
    # ponytail: the day's points are stretched across the width, so a morning chart fills the panel
    d.line([(x, y(closes[round(x * (n - 1) / (SIZE - 1))])) for x in range(SIZE)],
           fill=GREEN if price >= prev_close else RED)
    return img


async def run():
    from idotmatrix import ConnectionManager, Image as Upload
    logging.getLogger().setLevel(logging.INFO)  # the library turns on DEBUG for everything
    conn = ConnectionManager()
    for _ in range(4):  # each scan lasts 5s and can miss the display's advert
        await conn.connectBySearch()
        if conn.address:
            break
    else:
        sys.exit("No iDotMatrix found. Is it on, and is the phone app closed? (it takes the only connection)")
    png = os.path.join(tempfile.gettempdir(), "stockmatrix.png")
    while True:
        for t in TICKERS:
            try:
                closes, prev = fetch(t)
            except Exception as e:
                print(f"{t}: fetch failed: {e}")
                continue
            if not closes:
                continue
            render(t, closes, prev).save(png)
            await Upload().setMode(1)
            if await Upload().uploadProcessed(png, pixel_size=SIZE) is False:
                print(f"{t}: upload failed")
            await asyncio.sleep(SECONDS_PER_TICKER)


def preview():
    up, down = render("T", [1, 2, 3], 1), render("T", [3, 2, 1], 3)
    assert up.getpixel((SIZE - 1, 15 if SIZE >= 32 else 1)) == GREEN and down.getpixel((SIZE - 1, SIZE - 2)) == RED
    assert SIZE < 32 or up.getpixel((1, 8)) == WHITE  # top of the "3" in the price 3.00
    for t in TICKERS:
        closes, prev = fetch(t)
        render(t, closes, prev).resize((SIZE * 10, SIZE * 10), Image.NEAREST).save(f"preview-{t}.png")
        print(f"preview-{t}.png  last {closes[-1]:.2f}  prev close {prev:.2f}")


if __name__ == "__main__":
    preview() if "--preview" in sys.argv else asyncio.run(run())
