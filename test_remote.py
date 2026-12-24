"""Checks on the Mac when Blip is on or off, and both remotes.

  python test_remote.py
"""
import calendar, io, json, os, sys, tempfile, time

sys.path.insert(0, os.path.abspath("esp32"))
import config, https, remote, ticker

now = 0
ticker.time = remote.time = type("Clock", (), {"time": staticmethod(lambda: now), "gmtime": staticmethod(lambda s=None: time.gmtime(now if s is None else s))})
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


def visit(ask):
    page, visitor = remote.Remote.__new__(remote.Remote), Visitor(ask)
    page.server = type("Server", (), {"accept": lambda self: (visitor, None)})()
    page.serve(blip)
    assert visitor.closed
    return visitor.reply.decode()


blip = ticker.Display.__new__(ticker.Display)
at(24, 14); assert not blip.resting() and "Blip is on" in visit("GET / HTTP/1.1")
at(24, 23); assert blip.resting() and "Blip is off" in visit("GET / HTTP/1.1")
assert "303" in visit("POST /on HTTP/1.1") and not blip.resting()
at(24, 23, 11); assert blip.resting()  # and off again after 10 minutes
at(25, 8); assert not blip.resting()
visit("POST /off HTTP/1.1"); assert blip.stop and blip.resting()
at(28, 12); assert blip.resting()  # days later he is still off
for ask in ("GET /on HTTP/1.1", "POST /other HTTP/1.1", "GET /../wifi_login.py HTTP/1.1", ""):
    assert "404" in visit(ask) and blip.resting(), ask  # only the buttons do something
visit("POST /on HTTP/1.1"); assert not blip.resting() and not blip.stop

with tempfile.NamedTemporaryFile("w", suffix=".json") as f:
    json.dump({"host": "blip.example", "key": "secret"}, f)
    f.flush()
    site = remote.Website(f.name)
said, answers = [], [(200, b"off"), (200, b""), (401, b"no"), (200, b"on")]


def request(method, host, path, headers, body):
    assert (method, host, path) == ("POST", "blip.example", "/api/blip") and "Bearer secret" in headers
    said.append(body)
    status, reply = answers.pop(0)
    return status, {}, io.BytesIO(reply)


https.request = request
blip.website = site
site.check_in(blip); assert blip.resting() and blip.stop and not site.due()  # the site knows what it told him
now += 5; assert site.due()  # he calls more often while he is off
site.check_in(blip); assert said == [b"on", b"off"] and not site.due()
now += 5; assert site.due()
try:
    site.check_in(blip)
    raise AssertionError("a refusal must be an error")
except OSError as e:
    assert "secret" not in str(e)
now += 30; assert not site.due() and blip.resting()  # after a problem it waits a minute, and nothing changes
now += 30; site.check_in(blip); assert not blip.resting() and not site.due()
now += 5; assert not site.due()
blip.switch(False); assert site.due()  # switched off at home: the site should know at once
print("ok: remote")
