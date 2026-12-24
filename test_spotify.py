"""Checks esp32/spotify.py on the Mac with made-up replies, then its certificate checks against the real hosts.

  python test_spotify.py
"""
import io, json, os, socket, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "esp32"))
import spotify

OLD, NEW, ACCESS, ACCESS2 = "old-refresh-xyz", "new-refresh-xyz", "access-aaa", "access-bbb"
SECRETS = OLD, NEW, ACCESS, ACCESS2
replies, sent = [], []


def fake_open(method, host, path, headers="", body=b""):
    sent.append((method, host, path, headers, body))
    status, head, reply = replies.pop(0)
    return status, head, io.BytesIO(reply if isinstance(reply, bytes) else json.dumps(reply).encode())


real_open, spotify._open = spotify._open, fake_open
login = tempfile.mktemp(suffix=".json")


def fresh():
    with open(login, "w") as f:
        json.dump({"client_id": "abc123", "refresh_token": OLD}, f)
    return spotify.Spotify(login)


def token(access=ACCESS, refresh=None):
    d = {"access_token": access, "token_type": "Bearer", "expires_in": 3600}
    if refresh:
        d["refresh_token"] = refresh
    return 200, {}, d


def track(playing=True):
    return 200, {}, {"is_playing": playing, "currently_playing_type": "track", "item": {
        "type": "track", "id": "t1", "uri": "spotify:track:t1", "name": "Song", "artists": [{"name": "Band"}, {"name": "Guest"}],
        "album": {"images": [{"url": "https://i.scdn.co/image/big", "width": 640},
                             {"url": "https://i.scdn.co/image/small", "width": 64}]}}}


def fails(call, kind, text):
    try:
        call()
    except kind as e:
        assert text in str(e), e
        assert not any(t in str(e) or t in repr(e) for t in SECRETS), e
        return
    raise AssertionError("no %s from %s" % (kind.__name__, call))


# playing: refreshes first, sends the right form and token, file left alone when no new refresh token
s = fresh()
mtime = os.stat(login).st_mtime_ns
replies[:] = [token(), track()]
assert s.now_playing() == ("t1", "Song", "Band", "https://i.scdn.co/image/small")
method, host, path, headers, body = sent[0]
assert (method, host, path) == ("POST", "accounts.spotify.com", "/api/token")
assert body == b"grant_type=refresh_token&refresh_token=old-refresh-xyz&client_id=abc123", body
assert sent[1][1] == "api.spotify.com" and "additional_types=track,episode" in sent[1][2]
assert sent[1][3] == "Authorization: Bearer %s\r\n" % ACCESS
assert os.stat(login).st_mtime_ns == mtime and json.load(open(login))["refresh_token"] == OLD

# the token is kept until it is about to expire
replies[:] = [track(False)]
assert s.now_playing() is None  # paused
replies[:] = [(204, {}, b"")]
assert s.now_playing() is None
replies[:] = [(200, {}, {"is_playing": True, "currently_playing_type": "ad", "item": None})]
assert s.now_playing() is None
replies[:] = [(200, {}, {"is_playing": True, "currently_playing_type": "episode", "item": {
    "type": "episode", "id": "e1", "uri": "spotify:episode:e1", "name": "Ep 5", "images": [],
    "show": {"name": "The Show", "images": [{"url": "https://i.scdn.co/image/s640"}, {"url": "https://i.scdn.co/image/s64"}]}}})]
assert s.now_playing() == ("e1", "Ep 5", "The Show", "https://i.scdn.co/image/s64")
replies[:] = [(200, {}, {"is_playing": True, "item": {"type": "track", "id": None, "uri": "spotify:local:a:b:c:1",
                                                      "name": "Local", "artists": [{"name": "Me"}], "album": {"images": []}}})]
assert s.now_playing() == ("spotify:local:a:b:c:1", "Local", "Me", None)
replies[:] = [(200, {}, {"is_playing": True, "item": {"type": "track"}})]
fails(s.now_playing, ValueError, "unexpected")
assert len([r for r in sent if r[1] == "accounts.spotify.com"]) == 1 and not replies

# about to expire: refreshes, and a rotated refresh token is saved at once
s.expires = time.time() + 10 - 60
sent.clear()
replies[:] = [token(ACCESS2, NEW), track()]
assert s.now_playing()[0] == "t1"
assert json.load(open(login)) == {"client_id": "abc123", "refresh_token": NEW}
assert not os.path.exists(login + ".tmp")
assert NEW.encode() not in sent[0][4] and sent[1][3].endswith(ACCESS2 + "\r\n")
replies[:] = [token(ACCESS2, NEW)]  # same refresh token again: no write
mtime = os.stat(login).st_mtime_ns
s._refresh()
assert os.stat(login).st_mtime_ns == mtime and b"refresh_token=" + NEW.encode() in sent[-1][4]

# 401: refresh once and retry; a second 401 is an error
s = fresh()
s.token, s.expires = ACCESS, time.time() + 3000
sent.clear()
replies[:] = [(401, {}, b""), token(ACCESS2), track()]
assert s.now_playing()[1] == "Song"
assert [r[1] for r in sent] == ["api.spotify.com", "accounts.spotify.com", "api.spotify.com"]
assert sent[2][3].endswith(ACCESS2 + "\r\n")
replies[:] = [(401, {}, b""), token(), (401, {}, b"")]
fails(s.now_playing, OSError, "HTTP 401")
assert not replies

# 429: errors without asking again until Retry-After has passed
replies[:] = [(429, {"retry-after": "2"}, b"")]
fails(s.now_playing, OSError, "rate limited")
n = len(sent)
fails(s.now_playing, OSError, "rate limited")
assert len(sent) == n
time.sleep(2.1)
replies[:] = [track()]
assert s.now_playing()[0] == "t1"

# invalid_grant and other login failures, without tokens in the message
s = fresh()
replies[:] = [(400, {}, {"error": "invalid_grant", "error_description": "Invalid refresh token " + OLD})]
fails(s.now_playing, OSError, "log in again")
replies[:] = [(400, {}, {"error": "invalid_client"})]
fails(s.now_playing, OSError, "login HTTP 400")
replies[:] = [(503, {}, b"<html>busy</html>")]
fails(s.now_playing, OSError, "login HTTP 503")
replies[:] = [token(), (500, {}, b"oops")]
fails(s.now_playing, OSError, "HTTP 500")

# covers
replies[:] = [(200, {"content-length": "5"}, b"\xff\xd8jpg")]
assert s.cover("https://i.scdn.co/image/small") == b"\xff\xd8jpg" and sent[-1][1:3] == ("i.scdn.co", "/image/small")
replies[:] = [(200, {"content-length": str(spotify.MAX_COVER + 1)}, b"")]
fails(lambda: s.cover("https://i.scdn.co/image/x"), ValueError, "too big")
replies[:] = [(200, {}, bytes(spotify.MAX_COVER + 1))]
fails(lambda: s.cover("https://i.scdn.co/image/x"), ValueError, "too big")
replies[:] = [(200, {"content-length": "10"}, b"short")]
fails(lambda: s.cover("https://i.scdn.co/image/x"), OSError, "cut short")
fails(lambda: s.cover("https://evil.example/image/x"), ValueError, "i.scdn.co")
os.remove(login)
fails(lambda: spotify.Spotify(login), OSError, "")
print("ok: replies, tokens and errors")

# real hosts: the roots accept the three, and nothing else
import hashlib, https

notes = open("esp32/https.py").read()
for name in [*https.ROOTS.values(), https.OTHERS]:
    with open(f"esp32/roots/{name}.der", "rb") as f:
        assert hashlib.sha256(f.read()).hexdigest().upper() in notes, name
spotify._open = real_open
for host, path in [("accounts.spotify.com", "/api/token"), ("api.spotify.com", spotify.PLAYING),
                   ("i.scdn.co", "/image/none")]:
    status, head, f = spotify._open("GET", host, path)
    f.close()
    print(host, "verified, HTTP", status)
for host in ["github.com", "wrong.host.badssl.com"]:
    fails(lambda: spotify._open("GET", host, "/"), OSError, "verify failed")  # ssl.SSLError is an OSError
    print(host, "rejected")
# a certificate from a trusted root, but for another name: api.spotify.com's server asked for i.scdn.co
getaddrinfo, root = socket.getaddrinfo, https.ROOTS["i.scdn.co"]
https.ROOTS["i.scdn.co"] = https.ROOTS["api.spotify.com"]
socket.getaddrinfo = lambda host, *a: getaddrinfo("api.spotify.com", *a)
try:
    fails(lambda: spotify._open("GET", "i.scdn.co", "/"), OSError, "Hostname mismatch")
finally:
    socket.getaddrinfo, https.ROOTS["i.scdn.co"] = getaddrinfo, root
print("wrong name on a trusted certificate rejected\nok: certificates")
