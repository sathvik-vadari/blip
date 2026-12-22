"""Stock charts on an iDotMatrix 32x32 display, from an ESP32 running MicroPython.

Starts by itself whenever the board has power. Settings are in config.py; the Wi-Fi login is in
wifi_login.py, which setup_board.py writes to the board only.
Any failure it can't handle restarts the board, so it recovers without help.
"""
import binascii, struct, sys, time

SIZE = 32
ROW = 1 + SIZE * 3  # one PNG scanline: filter byte, then RGB
# tune to taste: LEDs look brighter than screens
GREEN, RED, AMBER = (0, 190, 90), (230, 50, 50), (230, 150, 0)
DIM, MID, WHITE = (28, 28, 28), (110, 110, 110), (230, 230, 230)

# 3x5 pixel font: one octal digit per row, 4 = left pixel, 2 = middle, 1 = right
FONT = dict(zip("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ.-%^+", """
    75557 26227 71747 71317 55711 74717 74757 71111 75757 75717
    25755 65656 34443 65556 74647 74644 34553 55755 72227 11152 55655 44447 57755
    65555 25552 65644 25563 65655 34216 72222 55557 55552 55775 55255 55222 71247
    00004 00700 51245 25000 02720""".split()))


# The packet for the display: a short header, then a PNG with its pixels stored uncompressed.
# There is one for the whole run, because the board has little memory. Everything is drawn in PICTURE.
PACKET = bytearray(57 + SIZE * ROW + 20)
PICTURE = memoryview(PACKET)[57:57 + SIZE * ROW]


def blank():
    for i in range(len(PICTURE)):
        PICTURE[i] = 0
    return PICTURE


def packet():
    """Completes PACKET around the pixels in PICTURE: headers, lengths and checksums."""
    n, out, end = len(PICTURE), PACKET, 57 + len(PICTURE)
    struct.pack_into("<HBBBI", out, 0, len(out) - 8, 0, 0, 0, len(out) - 9)
    out[9:25] = b"\x89PNG\r\n\x1a\n\0\0\0\x0dIHDR"
    struct.pack_into(">IIBBBBB", out, 25, SIZE, SIZE, 8, 2, 0, 0, 0)
    struct.pack_into(">I", out, 38, binascii.crc32(memoryview(out)[21:38]))
    struct.pack_into(">I", out, 42, n + 11)
    out[46:53] = b"IDAT\x78\x01\x01"
    struct.pack_into("<HH", out, 53, n, n ^ 0xFFFF)
    a, b = 1, 0
    for v in PICTURE:
        a = (a + v) % 65521
        b = (b + a) % 65521
    struct.pack_into(">HH", out, end, b, a)
    struct.pack_into(">I", out, end + 4, binascii.crc32(memoryview(out)[46:end + 4]))
    out[end + 8:] = b"\0\0\0\0IEND\xaeB`\x82"
    return out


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
    buf = blank()
    text(buf, 1, 13, s, MID)
    return buf


def percent(new, old):
    return "%+.2f%%" % ((new / old - 1) * 100)


def render(ticker, closes, prev_close, top_mover=False):
    buf = blank()
    price, top = closes[-1], 15
    color = GREEN if price >= prev_close else RED
    if top_mover:
        text(buf, 1, 1, "AI", AMBER)
        text(buf, 12, 1, ticker, MID)
        text(buf, 1, 8, percent(price, prev_close), color)
    else:
        text(buf, 1, 1, ticker, MID)
        text(buf, 1, 8, "%.2f" % price if price < 1000 else "%.0f" % price, WHITE)
    lo, hi = min(min(closes), prev_close), max(max(closes), prev_close)
    scale = (SIZE - 2 - top) / ((hi - lo) or 1)
    y = lambda v: top + round((hi - v) * scale)
    for x in range(0, SIZE, 2):
        pixel(buf, x, y(prev_close), DIM)  # yesterday's close, dotted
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


def changes(stocks, base, prices):
    """The watchlist as one index: how far it is from yesterday, and from its base value."""
    now = sum(weight * prices[t][0] for t, weight in stocks)
    return ("TODAY", now, sum(weight * prices[t][1] for t, weight in stocks)), ("TOTAL", now, base)


def summary(stocks, base, prices):
    buf = blank()
    y = 3
    for label, new, old in changes(stocks, base, prices):
        text(buf, 1, y, label, MID)
        text(buf, 1, y + 7, percent(new, old), GREEN if new >= old else RED)
        y += 15
    return buf


def yahoo(path):
    import https, json
    # Public prices, so no certificate check: the charts then don't depend on the clock.
    status, head, s = https.request("GET", "query1.finance.yahoo.com", "/v8/finance/" + path.replace("^", "%5E"),
                                    "User-Agent: Mozilla/5.0\r\n", verify=False)
    try:
        if status != 200:
            raise OSError("HTTP %d" % status)
        return json.load(s)
    finally:
        s.close()


def fetch(ticker):
    """Today's 5-minute closes and yesterday's close."""
    d = yahoo("chart/" + ticker + "?range=1d&interval=5m")["chart"]["result"][0]
    closes = [c for c in d["indicators"]["quote"][0].get("close", []) if c is not None]
    return closes or [d["meta"]["regularMarketPrice"]], d["meta"]["chartPreviousClose"]


def fetch_prices(tickers):
    """{ticker: (price, yesterday's close)} for many stocks in one request."""
    prices = {}
    for t, d in yahoo("spark?range=1d&interval=1h&symbols=" + ",".join(tickers)).items():
        closes = [c for c in d.get("close") or [] if c is not None]
        if closes:
            prices[t] = closes[-1], d["chartPreviousClose"]
    return prices


def draw_stock(ticker):
    return render(ticker, *fetch(ticker))


def draw_summary(watchlist):
    return summary(watchlist.STOCKS, watchlist.BASE, fetch_prices([t for t, weight in watchlist.STOCKS]))


def draw_top_mover(tickers):
    prices = fetch_prices(tickers)
    best = max(prices, key=lambda t: prices[t][0] / prices[t][1])
    return render(best, *fetch(best), top_mover=True)


class Display:
    """The iDotMatrix over Bluetooth LE. Any failure raises OSError."""

    def __init__(self):
        import bluetooth
        self.uuid = bluetooth.UUID(0xFA02)
        self.conn = None
        self.ble = bluetooth.BLE()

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

    def off(self):
        """Frees Bluetooth's memory. The display keeps its picture; the next show() reconnects."""
        self.ble.active(False)
        self.conn = None

    def connect(self):
        import gc
        gc.collect()  # Bluetooth keeps some memory, see online()
        self.ble.active(True)
        self.ble.config(mtu=512)
        self.ble.irq(self._irq)
        self.addr = self.conn = self.handle = None
        self.searched, self.mtu = False, 0
        self.ble.gap_scan(20000, 60000, 30000, True)
        self._wait(lambda: self.addr, 20, "display in range")
        self.ble.gap_scan(None)
        self.ble.gap_connect(self.addr[0], self.addr[1], 5000, 7500, 15000)  # talk every 7.5 to 15 ms: twice as fast
        self._wait(lambda: self.conn is not None, 10, "connection")
        self.ble.gattc_exchange_mtu(self.conn)
        self._wait(lambda: self.mtu, 5, "packet size")
        self.ble.gattc_discover_characteristics(self.conn, 1, 0xFFFF, self.uuid)
        self._wait(lambda: self.searched and self.handle, 10, "image channel")
        print("display connected, packet size", self.mtu)

    def write(self, data, fast=False):
        """fast waits for a reply to the last piece only, for moving pictures."""
        for i in range(0, len(data), self.mtu - 3):
            self.acked = False
            wait = not fast or i + self.mtu - 3 >= len(data)
            while True:
                try:
                    self.ble.gattc_write(self.conn, self.handle, data[i:i + self.mtu - 3], 1 if wait else 0)
                    break
                except OSError:  # Bluetooth is still busy with the earlier pieces
                    if not fast or self.conn is None:
                        raise
                    time.sleep_ms(5)
            if wait:
                self._wait(lambda: self.acked, 5, "reply")

    def show(self):
        """Sends PICTURE."""
        if self.conn is None:
            self.connect()
        self.write(b"\x05\x00\x04\x01\x01")  # image mode
        self.write(packet())


def online(display, work, *args):
    """work(*args), which goes online. Next to Bluetooth a secure connection can run out
    of memory, so the second try has Bluetooth off.

    A connection needs about 40 KB, which MicroPython borrows for other big jobs. gc.collect()
    returns it only if nothing kept is in there, so anything that stays is made at the start,
    or straight after a gc.collect()."""
    import gc
    for last_try in (False, True):
        gc.collect()
        try:
            return work(*args)
        except Exception as e:
            # an OSError or ValueError with a text is an answer, such as "HTTP 404": it won't change
            answer = isinstance(e, (OSError, ValueError)) and e.args and isinstance(e.args[0], str) \
                and "certificate" not in e.args[0]  # a check that ran out of memory says it isn't trusted
            if last_try or answer:
                raise
            print("retrying without bluetooth after", repr(e))
            display.off()


def now_playing(player):
    if time.gmtime()[0] < 2026:  # certificates have dates, so the clock must be right
        import ntptime
        ntptime.host, ntptime.timeout = "time.google.com", 3
        ntptime.settime()
    return player.now_playing()


def decode(cover):
    """The decoder is only in memory while it works."""
    import jpeg
    try:
        return jpeg.decode(cover)
    finally:
        del sys.modules["jpeg"]


def show_music(player, display, watchdog):
    """While something is playing, shows its cover and name. A name too wide for the screen scrolls."""
    import gc, song
    current = None
    while True:
        try:
            playing = online(display, now_playing, player)
        except Exception as e:  # music is an extra: carry on with the stocks
            print("spotify failed:", repr(e))
            return
        if not playing:
            return
        new = playing[0].encode() != current
        if new:
            gc.collect()
            current, both = playing[0].encode(), song.lines(playing[1], playing[2])  # copies, see online()
            try:
                rgb = decode(online(display, player.cover, playing[3]))
            except Exception as e:
                print("no cover:", repr(e))
                rgb = None
            song.draw(rgb, both)
            print("new song")
        playing = rgb = None
        if new or display.conn is None:
            display.show()
        time.sleep(5)
        for step in song.steps(both):
            song.scroll(both, step)
            display.write(packet(), fast=True)
            watchdog.feed()
        watchdog.feed()


def run():
    import config, gc, machine, network, wifi_login
    try:
        import watchlist
        slides = []
        for i in range(0, len(watchlist.STOCKS), 2):  # the index comes round after every two stocks
            slides += [(draw_stock, t) for t, weight in watchlist.STOCKS[i:i + 2]] + [(draw_summary, watchlist)]
    except ImportError:
        slides = [(draw_stock, t) for t in config.TICKERS]
    if config.AI_STOCKS:
        slides.append((draw_top_mover, config.AI_STOCKS))
    try:
        import song, spotify
        player = spotify.Spotify()
    except (ImportError, OSError, ValueError):
        player = None  # not set up: stocks only
    watchdog = machine.WDT(timeout=(config.SECONDS_PER_SLIDE + 150) * 1000)  # restarts the board if anything hangs
    display = Display()
    wifi = network.WLAN(network.STA_IF)
    wifi.active(True)
    wifi.connect(wifi_login.NAME, wifi_login.PASSWORD)
    for _ in range(60):
        if wifi.isconnected():
            break
        time.sleep_ms(500)
    else:
        message("NO WIFI")
        display.show()
        time.sleep(30)
        raise OSError("no Wi-Fi: run setup_board.py --wifi, and use the 2.4 GHz network")
    print("wifi connected")
    display.connect()
    failures = 0
    while failures < 10:
        for number, (draw, what) in enumerate(slides, 1):
            if player:
                show_music(player, display, watchdog)
            try:
                online(display, draw, what)
                failures = 0
            except Exception as e:
                failures += 1
                print("slide", number, "failed:", repr(e))
                time.sleep(2)
            watchdog.feed()
            if not failures:
                display.show()
                print("slide", number, "of", len(slides), "free memory", gc.mem_free())
                watchdog.feed()
                time.sleep(config.SECONDS_PER_SLIDE)
    raise OSError("10 slides failed in a row")


def start():
    try:
        run()
    except Exception as e:  # not Ctrl-C, so the board can still be stopped over USB
        import machine
        sys.print_exception(e)
        time.sleep(5)
        machine.reset()
