"""Checks on the Mac that the board's program draws exactly what stockmatrix.py draws.

  python test_esp32.py
"""
import io, random, struct, sys
from PIL import Image
import stockmatrix as mac

sys.path.insert(0, "esp32")
import ticker as board


def same(ticker, closes, prev):
    board.render(ticker, closes, prev)
    data = bytes(board.packet())
    assert data[:9] == struct.pack("<HBBBI", len(data) - 8, 0, 0, 0, len(data) - 9)  # the display's header
    data = data[9:]
    img = Image.open(io.BytesIO(data))
    img.load()  # decodes, so it also checks the PNG's checksums
    assert img.mode == "RGB" and len(data) <= 4096, (img.mode, len(data))
    assert img.tobytes() == mac.render(ticker, closes, prev).tobytes(), (ticker, closes, prev)


same("UP", [1, 2, 3], 1)
same("FLAT", [5], 5)
same("BRK-B", [100, 100.5, 3], 3000)
same("^NSEI", [24000.5, 24100, 23900], 24050)
random.seed(1)
for _ in range(300):
    base = random.choice([0.5, 20, 340, 60000])
    same("TEST", [base * random.uniform(0.9, 1.1) for _ in range(random.randint(1, 78))], base)
for t in mac.TICKERS:
    closes, prev = board.fetch(t)
    same(t, closes, prev)
    print(t, closes[-1], prev, len(closes), "points")

assert [h for h in range(24) if board.is_night(h, (23, 8))] == [0, 1, 2, 3, 4, 5, 6, 7, 23]
assert [h for h in range(24) if board.is_night(h, (1, 3))] == [1, 2]

prices = {"A": (11, 10), "B": (6, 5)}  # weights 2 and 1: the index is 28, was 25, base 20
got = [(label, board.percent(new, old)) for label, new, old in board.changes([("A", 2), ("B", 1)], 20, prices)]
assert got == [("TODAY", "+12.00%"), ("TOTAL", "+40.00%")], got
prices = board.fetch_prices(["NVDA", "AMD", "^NSEI"])
assert set(prices) == {"NVDA", "AMD", "^NSEI"} and all(new > 0 and old > 0 for new, old in prices.values()), prices
print("ok: identical to the Mac version")
