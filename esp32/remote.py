"""Two ways to wake Blip or send him to sleep: a small page on the home network, http://blip.local, and the
website's private remote, where the phone leaves a wish that the board picks up."""
import json, socket, time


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
            self.answer(visitor, display)
        except OSError:
            pass
        finally:
            visitor.close()

    def answer(self, visitor, display):
        ask = visitor.readline(200).split()
        for _ in range(40):  # the rest of the request doesn't matter
            if visitor.readline(1000) in (b"\r\n", b"\n", b""):
                break
        if len(ask) < 2:
            return
        if ask[0] == b"POST" and ask[1] in (b"/wake", b"/sleep"):
            print("remote:", ask[1].decode())
            if ask[1] == b"/wake":
                display.wake()
            else:
                display.sleep()
            visitor.write(b"HTTP/1.0 303 See Other\r\nLocation: /\r\nContent-Length: 0\r\n\r\n")
        elif ask[0] == b"GET" and ask[1] == b"/":
            state, note = display.state()
            visitor.write(b"HTTP/1.0 200 OK\r\nContent-Type: text/html; charset=utf-8\r\nCache-Control: no-store\r\n\r\n")
            with open("page.html") as page:
                for line in page:
                    visitor.write(line.replace("STATE", state).replace("NOTE", note).encode())
        else:
            visitor.write(b"HTTP/1.0 404 Not Found\r\nContent-Length: 0\r\n\r\n")


class Website:
    """site/api/blip.mjs. website.json comes from setup_remote.py: the site's host and the key."""

    def __init__(self, path="website.json"):
        with open(path) as f:
            login = json.load(f)
        self.host, self.key, self.next = login["host"], login["key"], 0

    def due(self):
        return time.time() >= self.next

    def check_in(self, display):
        """Tells the site how he is, and does what the phone wished for."""
        import https
        self.next = time.time() + 60  # if this fails
        status, head, s = https.request("POST", self.host, "/api/blip", "Authorization: Bearer %s\r\nContent-Type: application/json\r\n" % self.key,
                                        json.dumps({"state": " ".join(display.state())}).encode())
        try:
            if status != 200:
                raise OSError("website: HTTP %d" % status)
            wish = json.load(s).get("wish")
        finally:
            s.close()
        self.next = time.time() + (0 if wish else 15)  # after a wish, tell the phone at once that it's done
        if wish:
            print("website:", wish)
            (display.wake if wish == "wake" else display.sleep)()
