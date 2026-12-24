"""Two remotes with an On and an Off button: http://blip.local at home, and the website's /remote from anywhere,
where the board asks now and then which button was pressed."""
import json, socket, time

PAGE = """HTTP/1.0 200 OK\r\nContent-Type: text/html\r\nCache-Control: no-store\r\n\r\n<!doctype html><meta name=viewport content="width=device-width">
<title>Blip</title><style>body{font:700 24px system-ui;text-align:center;background:#181d38;color:#fff;padding-top:20vh}
button{font:inherit;width:40%%;height:90px;margin:8px;border:0;border-radius:45px}</style>
<p>Blip is %s</p><form method=post><button formaction=/on>On</button><button formaction=/off>Off</button></form>"""


class Remote:
    def __init__(self):
        self.server = socket.socket()
        self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server.bind(("0.0.0.0", 80))
        self.server.listen(2)
        self.server.setblocking(False)

    def serve(self, display):
        """Answers one visitor, if there is one. It is called many times a second."""
        try:
            visitor, _ = self.server.accept()
        except OSError:  # nobody
            return
        try:
            visitor.settimeout(0.5)  # phones also open connections that never ask for anything
            ask = visitor.readline(200)
            for _ in range(40):  # the rest of the request doesn't matter
                if visitor.readline(1000) in (b"\r\n", b""):
                    break
            if ask.startswith((b"POST /on ", b"POST /off ")):
                display.switch(ask.startswith(b"POST /on "))
                visitor.write(b"HTTP/1.0 303 See Other\r\nLocation: /\r\n\r\n")
            elif ask.startswith(b"GET / "):
                visitor.write((PAGE % ("off" if display.resting() else "on")).encode())
            else:
                visitor.write(b"HTTP/1.0 404 Not Found\r\n\r\n")
        except OSError:
            pass
        finally:
            visitor.close()


class Website:
    """site/api/blip.mjs. website.json comes from setup_remote.py: the site's host and the key."""

    def __init__(self, path="website.json"):
        with open(path) as f:
            login = json.load(f)
        self.host, self.key, self.next = login["host"], login["key"], 0

    def due(self):
        return time.time() >= self.next

    def check_in(self, display):
        import https
        self.next = time.time() + 60  # if this fails
        status, head, s = https.request("POST", self.host, "/api/blip", "Authorization: Bearer %s\r\n" % self.key,
                                        b"off" if display.resting() else b"on")
        try:
            pressed = s.read(3) if status == 200 else None
        finally:
            s.close()
        if status != 200:
            raise OSError("website: HTTP %d" % status)
        if pressed:
            display.switch(pressed == b"on")
        self.next = time.time() + (5 if display.resting() else 15)  # nobody sees him stop for it while he is off
