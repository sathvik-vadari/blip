"""Checks on the Mac that the board's program draws exactly what stockmatrix.py draws.

  python test_esp32.py
"""
import importlib.util, io, random
from PIL import Image
import stockmatrix as mac

spec = importlib.util.spec_from_file_location("board", "esp32/main.py")
board = importlib.util.module_from_spec(spec)
spec.loader.exec_module(board)


def same(ticker, closes, prev):
    data = board.png(board.render(ticker, closes, prev))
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
print("ok: identical to the Mac version")
