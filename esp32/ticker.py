"""Stock charts on an iDotMatrix 32x32 display, from an ESP32 running MicroPython.

Starts by itself whenever the board has power. Settings are in config.py; the Wi-Fi login is in
wifi_login.py, which setup_board.py writes to the board only.
Any failure it can't handle restarts the board, so it recovers without help.
"""
import binascii, os, random, struct, sys, time

SIZE = 32
ROW = 1 + SIZE * 3  # one PNG scanline: filter byte, then RGB
# tune to taste: LEDs look brighter than screens
GREEN, RED, AMBER = (0, 190, 90), (230, 50, 50), (230, 150, 0)
DIM, MID, WHITE = (28, 28, 28), (110, 110, 110), (230, 230, 230)

# 3x5 pixel font: one octal digit per row, 4 = left pixel, 2 = middle, 1 = right
LETTERS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ.-%^+"
FONT = ("7555726227717477131755711747177475771111757577571725755656563444365556746477464434553557557222711152"
        "556554444757755655552555265644255636565534216722225555755552557755525555222712470000400700512452500002720")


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
        at = LETTERS.find(ch) * 5
        for r, bits in enumerate(FONT[at:at + 5] if at >= 0 else ""):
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


def chart(ticker, closes, prev_close, top_mover=False):
    """Draws the slide. The line comes one column at a time: each yield is the height it is at."""
    buf = blank()
    price, top = closes[-1], 15
    color = GREEN if price >= prev_close else RED
    if top_mover:
        text(buf, 1, 1, "AI", AMBER)
        text(buf, 12, 1, ticker, MID)
        text(buf, 1, 8, percent(price, prev_close), color)
    else:
        text(buf, 1, 1, ticker, MID)
        x = 1
        if "^" not in ticker and "." not in ticker:  # not for an index or another country's stock, such as TCS.NS
            text(buf, 0, 8, "S", MID)  # with a stroke above and below, a dollar sign
            pixel(buf, 1, 7, MID)
            pixel(buf, 1, 13, MID)
            x = 4 - (100 <= price < 1000)  # a little closer, so that Blip has room at the end of the line
        text(buf, x, 8, "%.2f" % price if price < 1000 else "%.0f" % price, WHITE)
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
        yield now


def render(*args):
    for _ in chart(*args):
        pass
    return PICTURE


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


# Every slide has a part that goes online, and one that shows what it got.
def show_stock(display, ticker, got, top_mover=False):
    import tiny
    closes, before = got
    display.perform(tiny.on_chart(chart(ticker, closes, before, top_mover), (closes[-1] / before - 1) * 100))


def fetch_index(watchlist):
    return fetch_prices([t for t, weight in watchlist.STOCKS])


def show_index(display, watchlist, prices):
    """First Blip dances or has a mishap, with today's percentage under him, then the numbers."""
    label, new, old = changes(watchlist.STOCKS, watchlist.BASE, prices)[0]
    play(display, pick("up_" if new >= old else "down_"), percent(new, old), GREEN if new >= old else RED)
    summary(watchlist.STOCKS, watchlist.BASE, prices)
    display.show()
    display.pause(3000)


def fetch_top_mover(tickers):
    prices = fetch_prices(tickers)
    best = max(prices, key=lambda t: prices[t][0] / prices[t][1])
    prices = None
    return best, fetch(best)


def show_top_mover(display, tickers, got):
    show_stock(display, *got, top_mover=True)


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
            self.lost = True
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

    # He is asleep from NIGHT's start to its end, and whenever he is sent to sleep from the phone.
    awake_until = asleep_until = 0
    stop = False  # what is playing should end, because he was sent to sleep
    remote = website = None

    def wake(self):
        import config
        self.asleep_until = 0
        self.awake_until = time.time() + config.AWAKE_MINUTES * 60

    def sleep(self):
        """Until he is woken, or until the morning."""
        import config
        now = time.time()
        left = ((config.NIGHT or (0, 8))[1] - config.UTC_OFFSET) * 3600 - now % 86400
        while left < 7200:  # not if the morning is nearly here: then he was just sent to sleep for the day
            left += 86400
        self.asleep_until, self.awake_until, self.stop = now + int(left), 0, True

    def resting(self):
        import config
        now = time.time()
        if now < self.asleep_until:
            return True
        self.asleep_until = 0
        return bool(config.NIGHT) and time.gmtime()[0] >= 2026 and now >= self.awake_until and is_night(local(now)[3], config.NIGHT)

    def state(self):
        """For the phone: "asleep" or "awake", and until when."""
        import config
        resting = self.resting()
        until = self.asleep_until
        if not until and config.NIGHT:
            night = is_night(local(time.time())[3], config.NIGHT)
            until = self.awake_until if night and not resting else 0
            if not until:
                return ("asleep" if resting else "awake"), "until %d:00" % config.NIGHT[resting]
        note = "until %d:%02d" % local(until)[3:5] if until else ""
        return ("asleep", note + ", or until you wake him") if resting else ("awake", note)

    def pause(self, ms):
        """Waits, and looks after the phone page meanwhile. Ends early if he is sent to sleep."""
        end = time.ticks_add(time.ticks_ms(), ms)
        while True:
            if self.remote:
                self.remote.serve(self)
            self.watchdog.feed()
            left = time.ticks_diff(end, time.ticks_ms())
            if left <= 0 or self.stop:
                return
            time.sleep_ms(min(left, 50))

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
        for _ in range(4):  # the first try often fails
            self.lost = False
            self.ble.gap_connect(self.addr[0], self.addr[1], 5000, 7500, 15000)  # talk every 7.5 to 15 ms: twice as fast
            self._wait(lambda: self.conn is not None or self.lost, 10, "connection")
            if self.conn is not None:
                break
            print("connecting again")
            time.sleep_ms(500)
        else:
            raise OSError("display: no connection")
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

    def frame(self, ms):
        """Sends PICTURE as the next one of a moving picture, and waits until it has shown for ms."""
        self.write(packet(), fast=True)
        self.pause(ms - time.ticks_diff(time.ticks_ms(), self.last))
        self.last = time.ticks_ms()

    def perform(self, moves, seconds=None):
        """Shows what a generator draws: it yields once for each picture, with its milliseconds.
        After the given seconds it stops, and the generator can go on another time."""
        start = self.last = None
        for ms in moves:
            if self.stop:
                break
            if start is None:
                self.show()
                start = self.last = time.ticks_ms()
            self.frame(ms)
            if seconds and time.ticks_diff(time.ticks_ms(), start) > seconds * 1000:
                break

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


def set_clock():
    if time.gmtime()[0] < 2026:  # it starts at 2000 when the board gets power
        import ntptime
        ntptime.host, ntptime.timeout = "time.google.com", 3
        ntptime.settime()


def now_playing(player):
    set_clock()  # certificates have dates, so the clock must be right
    return player.now_playing()


bags = {}


def pick(prefix):
    """The file of a random scene. None comes again before all the others had their turn."""
    if not bags.get(prefix):
        bags[prefix] = [name for name in os.listdir() if name.startswith(prefix)]
    bag = bags[prefix]
    return bag.pop(random.randrange(len(bag))) if bag else None


def scene(f, caption, color):
    colors = f.read(48)
    data = bytearray(512)  # two pixels in each byte
    while True:
        head = f.read(3)
        if not head:
            return
        f.readinto(data)
        bright = head[2] + 1
        table = [bytes(v * bright >> 8 for v in colors[i:i + 3]) for i in range(0, 48, 3)]
        i = 1
        for n, two in enumerate(data):
            PICTURE[i:i + 3] = table[two >> 4]
            PICTURE[i + 3:i + 6] = table[two & 15]
            i += 6 if n % 16 != 15 else 7  # skips the filter byte before the next row
        if caption:
            for i in range(25 * ROW, SIZE * ROW):
                PICTURE[i] = 0
            text(PICTURE, (SIZE + 1 - 4 * len(caption) + 2) // 2, 26, caption, color)
        yield head[0] | head[1] << 8


def play(display, name, caption=None, color=None):
    """One of Blip's scenes, from blip/animate.py. Does nothing without setup_blip.py."""
    try:
        f = open(name or "", "rb")
    except OSError:
        return
    with f:
        display.perform(scene(f, caption, color))


def local(seconds):
    import config
    return time.gmtime(seconds + int(config.UTC_OFFSET * 3600))


def is_night(hour, night):
    start, end = night
    return start <= hour < end if start < end else hour >= start or hour < end


def check_in(display):
    """Asks the website now and then if the phone wants something, see remote.py."""
    if display.website and display.website.due():
        try:
            set_clock()
            online(display, display.website.check_in, display)
        except Exception as e:  # the show goes on without it
            print("website failed:", repr(e))


def rest(display, player, watchdog):
    """Keeps the display black while Blip is asleep. What wakes him: the phone page, music (unless he was
    sent to sleep), the board's BOOT button, and switching the display off and on. Returns whether he slept.

    Black rather than the screen-off command, after which the display's power button would only
    light the screen: it wouldn't restart, and that is the only sign of a button the board gets."""
    import machine
    boot = machine.Pin(0, machine.Pin.IN, machine.Pin.PULL_UP)
    rounds, stretch = 0, True
    display.stop = False
    while display.resting():
        if rounds == 0:
            print("good night")
            play(display, "bye.blip" if display.asleep_until else "night.blip")
        if display.conn is None:  # it was switched off, and this waits until it is on again
            display.connect()
            display.wake()
            stretch = False  # when the display starts, it shows Blip waking up by itself
        elif not boot.value():
            display.wake()
        elif player and not display.asleep_until and rounds % 40 == 39:  # every 20 seconds
            try:
                if online(display, now_playing, player):
                    display.awake_until = time.time() + 60  # show_music() goes on from here
                    stretch = False
            except Exception as e:
                print("spotify failed:", repr(e))
            if display.conn is None:  # that was online(), not the power button
                display.show()
        elif rounds % 60 == 0:  # every 30 seconds, in case its other button lit up its own screens
            blank()
            display.show()
        elif display.website and display.website.due():
            check_in(display)
            if display.conn is None:
                display.show()
        rounds += 1
        display.stop = False
        display.pause(500)
    if rounds:
        print("good morning")
        if stretch:
            play(display, "wake.blip")
    return rounds > 0


def decode(cover):
    """The decoder is only in memory while it works."""
    import jpeg
    try:
        return jpeg.decode(cover)
    finally:
        del sys.modules["jpeg"]


def jamming(both):
    """Endless: the names of the song and the artist, then Blip dancing, and so on."""
    import song, tiny
    while True:
        yield from song.show(both)
        yield from tiny.jam()


def show_music(player, display, watchdog):
    """While something is playing, shows its cover and names, and Blip dancing."""
    import gc, song
    current = None
    while True:
        if rest(display, player, watchdog):
            current = None  # draw the song again
        try:
            playing = online(display, now_playing, player)
        except Exception as e:  # music is an extra: carry on with the stocks
            print("spotify failed:", repr(e))
            return
        if not playing:
            return
        display.awake_until = max(display.awake_until, time.time() + 60)  # he stays up for the music
        check_in(display)
        new = playing[0].encode() != current
        if new:
            gc.collect()
            current, both = playing[0].encode(), song.names(playing[1], playing[2])  # copies, see online()
            dance = jamming(both)
            try:
                rgb = decode(online(display, player.cover, playing[3]))
            except Exception as e:
                print("no cover:", repr(e))
                rgb = None
            song.draw(rgb)
            print("new song")
        playing = rgb = None
        gc.collect()  # the dance keeps some memory too, see online()
        display.perform(dance, 9)


def run():
    import config, gc, machine, network, remote, tiny, wifi_login
    machine.freq(240000000)  # full speed, for the moving pictures
    gc.threshold(6000)  # tidy up often: when memory looks full, MicroPython borrows more before it tidies up, see online()
    try:
        import watchlist
        slides = []
        for i in range(0, len(watchlist.STOCKS), 2):  # the index comes round after every two stocks
            slides += [(fetch, show_stock, t) for t, weight in watchlist.STOCKS[i:i + 2]] + [(fetch_index, show_index, watchlist)]
    except ImportError:
        slides = [(fetch, show_stock, t) for t in config.TICKERS]
    if config.AI_STOCKS:
        slides.append((fetch_top_mover, show_top_mover, config.AI_STOCKS))
    try:
        import song, spotify
        player = spotify.Spotify()
    except (ImportError, OSError, ValueError):
        player = None  # not set up: stocks only
    watchdog = machine.WDT(timeout=(config.SECONDS_PER_SLIDE + 150) * 1000)  # restarts the board if anything hangs
    display = Display()
    display.watchdog = watchdog
    network.hostname("blip")  # the phone page is at blip.local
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
    print("wifi connected, phone page at http://blip.local or http://" + wifi.ifconfig()[0])
    display.remote = remote.Remote()
    try:
        display.website = remote.Website()
    except OSError:
        pass  # setup_remote.py wasn't run
    try:
        set_clock()
    except OSError as e:
        print("clock:", repr(e))  # now_playing() tries again
    display.connect()
    display.wake()  # the display or the board was just switched on, so show something
    display.write(b"\x05\x00\x07\x01\x01")  # it may still be asleep from before a restart
    failures = 0
    while failures < 10:
        for number, (get, show, what) in enumerate(slides, 1):
            check_in(display)
            rest(display, player, watchdog)
            if player:
                show_music(player, display, watchdog)
            try:
                got = online(display, get, what)
                failures = 0
            except Exception as e:
                failures += 1
                print("slide", number, "failed:", repr(e))
                time.sleep(2)
            watchdog.feed()
            if not failures:
                start = time.ticks_ms()
                show(display, what, got)
                got = None  # see online()
                print("slide", number, "of", len(slides), "free memory", gc.mem_free())
                display.pause(max(3000, config.SECONDS_PER_SLIDE * 1000 - time.ticks_diff(time.ticks_ms(), start)))
            if number in (len(slides) // 2, len(slides)):
                play(display, pick("idle_"))
    raise OSError("10 slides failed in a row")


def start():
    try:
        run()
    except Exception as e:  # not Ctrl-C, so the board can still be stopped over USB
        import machine
        sys.print_exception(e)
        time.sleep(5)
        machine.reset()
