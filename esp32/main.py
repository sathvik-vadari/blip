"""Stock charts on an iDotMatrix 32x32 display, from an ESP32 running MicroPython.

Starts by itself whenever the board has power. Settings are in config.py; the Wi-Fi login is in
wifi_login.py, which setup_board.py writes to the board only.
Any failure it can't handle restarts the board, so it recovers without help.
"""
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


def message(s):
    buf = bytearray(SIZE * ROW)
    text(buf, 1, 13, s, MID)
    return buf


def render(ticker, closes, prev_close):
    buf = bytearray(SIZE * ROW)
    price, top = closes[-1], 15
    text(buf, 1, 1, ticker, MID)
    text(buf, 1, 8, "%.2f" % price if price < 1000 else "%.0f" % price, WHITE)
    lo, hi = min(min(closes), prev_close), max(max(closes), prev_close)
    scale = (SIZE - 2 - top) / ((hi - lo) or 1)
    y = lambda v: top + round((hi - v) * scale)
    for x in range(0, SIZE, 2):
        pixel(buf, x, y(prev_close), DIM)  # yesterday's close, dotted
    color = GREEN if price >= prev_close else RED
    last = None
    for x in range(SIZE):
        # the day's points are stretched across the width, so a morning chart fills the panel
        now = y(closes[round(x * (len(closes) - 1) / (SIZE - 1))])
        if last is None:
            last = now
        n, step = abs(now - last), 1 if now > last else -1
        for i in range(n + 1):  # join to the previous column, half of the climb in each
            pixel(buf, x if 2 * i >= n else x - 1, last + i * step, color)
        last = now
    return buf


def png(raw):
    """The smallest valid PNG writer: the board has no compressor, so the data is stored as is."""
    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", binascii.crc32(body))
    a, b = 1, 0
    for v in raw:
        a = (a + v) % 65521
        b = (b + a) % 65521
    stored = (b"\x78\x01\x01" + struct.pack("<HH", len(raw), len(raw) ^ 0xFFFF) + bytes(raw)
              + struct.pack(">I", b << 16 | a))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", stored) + chunk(b"IEND", b""))


def packet(image):
    """An image as the display wants it. One packet holds up to 4096 bytes; a 32x32 image is about 3200."""
    return struct.pack("<HBBBI", len(image) + 1, 0, 0, 0, len(image)) + image


def fetch(ticker):
    """Today's 5-minute closes and yesterday's close, from Yahoo's chart endpoint."""
    import requests
    # ponytail: MicroPython's requests doesn't check certificates. Fine for public prices,
    # not for anything with a login (Spotify): pass an ssl context with a CA there.
    r = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/"
                     + ticker.replace("^", "%5E") + "?range=1d&interval=5m",
                     headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
    try:
        if r.status_code != 200:
            raise OSError("HTTP %d" % r.status_code)
        d = r.json()["chart"]["result"][0]
    finally:
        r.close()
    closes = [c for c in d["indicators"]["quote"][0].get("close", []) if c is not None]
    return closes or [d["meta"]["regularMarketPrice"]], d["meta"]["chartPreviousClose"]


class Display:
    """The iDotMatrix over Bluetooth LE. Any failure raises OSError."""

    def __init__(self):
        import bluetooth
        self.uuid = bluetooth.UUID(0xFA02)
        self.conn = None
        self.ble = bluetooth.BLE()
        self.ble.active(True)
        self.ble.config(mtu=512)
        self.ble.irq(self._irq)

    def _irq(self, event, data):
        if event == 5 and b"IDM-" in bytes(data[4]):  # scan result
            self.addr = (data[0], bytes(data[1]))
        elif event == 7:  # connected
            self.conn = data[0]
        elif event == 8:  # disconnected
            self.conn = None
        elif event == 11:  # characteristic found
            self.handle = data[2]
        elif event == 12:  # characteristic search finished
            self.searched = True
        elif event == 17:  # write acknowledged
            self.acked = data[2] == 0
        elif event == 21:  # packet size agreed
            self.mtu = data[1]

    def _wait(self, done, seconds, what):
        end = time.ticks_add(time.ticks_ms(), seconds * 1000)
        while not done():
            if time.ticks_diff(end, time.ticks_ms()) < 0:
                raise OSError("display: no " + what)
            time.sleep_ms(10)

    def connect(self):
        self.addr = self.conn = self.handle = None
        self.searched, self.mtu = False, 0
        self.ble.gap_scan(20000, 60000, 30000, True)
        self._wait(lambda: self.addr, 20, "display in range")
        self.ble.gap_scan(None)
        self.ble.gap_connect(*self.addr)
        self._wait(lambda: self.conn is not None, 10, "connection")
        self.ble.gattc_exchange_mtu(self.conn)
        self._wait(lambda: self.mtu, 5, "packet size")
        self.ble.gattc_discover_characteristics(self.conn, 1, 0xFFFF, self.uuid)
        self._wait(lambda: self.searched and self.handle, 10, "image channel")
        print("display connected, packet size", self.mtu)

    def write(self, data):
        for i in range(0, len(data), self.mtu - 3):
            self.acked = False
            self.ble.gattc_write(self.conn, self.handle, data[i:i + self.mtu - 3], 1)
            self._wait(lambda: self.acked, 5, "reply")

    def show(self, buf):
        if self.conn is None:
            self.connect()
        self.write(b"\x05\x00\x04\x01\x01")  # image mode
        self.write(packet(png(buf)))


def run():
    import config, gc, machine, network, wifi_login
    watchdog = machine.WDT(timeout=(config.SECONDS_PER_TICKER + 150) * 1000)  # restarts the board if anything hangs
    display = Display()
    wifi = network.WLAN(network.STA_IF)
    wifi.active(True)
    wifi.connect(wifi_login.NAME, wifi_login.PASSWORD)
    for _ in range(60):
        if wifi.isconnected():
            break
        time.sleep_ms(500)
    else:
        display.show(message("NO WIFI"))
        time.sleep(30)
        raise OSError("no Wi-Fi: run setup_board.py --wifi, and use the 2.4 GHz network")
    print("wifi connected")
    failures = 0
    while failures < 10:
        for ticker in config.TICKERS:
            gc.collect()
            try:
                closes, prev = fetch(ticker)
                failures = 0
            except Exception as e:
                failures += 1
                print(ticker, "fetch failed:", repr(e))
                time.sleep(5)
                watchdog.feed()
                continue
            display.show(render(ticker, closes, prev))
            print(ticker, closes[-1], "free memory", gc.mem_free())
            watchdog.feed()
            time.sleep(config.SECONDS_PER_TICKER)
    raise OSError("10 price fetches failed in a row")


if __name__ == "__main__":
    try:
        run()
    except Exception as e:  # not Ctrl-C, so the board can still be stopped over USB
        import machine
        sys.print_exception(e)
        time.sleep(5)
        machine.reset()
