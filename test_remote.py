"""Checks on the Mac when Blip sleeps, and the page that wakes him.

  python test_remote.py
"""
import calendar, os, sys

sys.path.insert(0, os.path.abspath("esp32"))
os.chdir("esp32")  # the page is read from the current folder, as on the board
import config, remote, ticker

now = 0
ticker.time = type("Clock", (), {"time": staticmethod(lambda: now), "gmtime": staticmethod(lambda s=None: __import__("time").gmtime(now if s is None else s))})
config.NIGHT, config.UTC_OFFSET, config.AWAKE_MINUTES = (23, 8), 5.5, 10


def at(day, hour, minute=0):
    global now
    now = calendar.timegm((2026, 12, day, hour, minute, 0)) - 19800


class Visitor:
    def __init__(self, ask):
        self.lines, self.reply = [(ask + "\r\n").encode(), b"Host: blip.local\r\n", b"\r\n"], b""

    def settimeout(self, s): pass
    def readline(self, most): return self.lines.pop(0) if self.lines else b""
    def write(self, data): self.reply += data
    def close(self): self.closed = True


def visit(display, ask):
    page, visitor = remote.Remote.__new__(remote.Remote), Visitor(ask)
    page.server = type("Server", (), {"accept": lambda self: (visitor, None)})()
    page.serve(display)
    assert visitor.closed
    return visitor.reply.decode()


blip = ticker.Display.__new__(ticker.Display)
at(24, 14); assert not blip.resting() and blip.state() == ("awake", "until 23:00")
at(24, 23); assert blip.resting() and blip.state() == ("asleep", "until 8:00")
assert "303" in visit(blip, "POST /wake HTTP/1.1") and blip.state() == ("awake", "until 23:10")
at(24, 23, 11); assert blip.resting()  # and back to sleep after 10 minutes
at(25, 8); assert not blip.resting()
at(25, 14); visit(blip, "POST /sleep HTTP/1.1")  # on the way out
assert blip.stop and blip.state() == ("asleep", "until 8:00, or until you wake him")
at(26, 7, 59); assert blip.resting()
at(26, 8); assert not blip.resting() and blip.asleep_until == 0
at(26, 7, 30); blip.sleep(); at(26, 12); assert blip.resting()  # not woken half an hour later
blip.wake(); assert not blip.resting()
page = visit(blip, "GET / HTTP/1.1")
assert "Blip is awake" in page and 'body class="awake"' in page and "STATE" not in page and "NOTE" not in page
before = blip.state()
for ask in ("GET /sleep HTTP/1.1", "POST /other HTTP/1.1", "GET /../wifi_login.py HTTP/1.1", ""):
    assert "200" not in visit(blip, ask) and blip.state() == before, ask  # only the buttons do something
print("ok: remote")
