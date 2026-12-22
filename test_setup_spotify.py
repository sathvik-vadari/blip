"""Checks setup_spotify.py without Spotify or a board: python test_setup_spotify.py"""
import base64, builtins, contextlib, hashlib, io, json, os, socket, stat, threading, urllib.parse, urllib.request
from urllib.error import HTTPError
import setup_spotify as s

CLIENT_ID = "0123456789abcdef0123456789abcdef"
CODE, REFRESH, ACCESS = "CODE-sekrit-123", "REFRESH-sekrit-456", "ACCESS-sekrit-789"


def run(answers=(CLIENT_ID,), reply=None, stray=False, token_status=200):
    """Runs main() with fakes. reply(state) gives the callback query; returns (output, exit, seen)."""
    seen = {"board": []}
    answers = list(answers)

    def browser(link):
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(link).query))
        seen["challenge"] = q["code_challenge"]
        assert q["code_challenge_method"] == "S256" and q["scope"] == "user-read-currently-playing"
        assert q["redirect_uri"] == "http://127.0.0.1:8888/callback"

        def visit():
            base = "http://127.0.0.1:8888"
            if stray:
                try:
                    urllib.request.urlopen(base + "/favicon.ico", timeout=5)
                except HTTPError as e:
                    seen["stray"] = e.code
            query = (reply or (lambda st: {"code": CODE, "state": st}))(q["state"])
            seen["page"] = urllib.request.urlopen(base + "/callback?" + urllib.parse.urlencode(query), timeout=5).read()
        threading.Thread(target=visit, daemon=True).start()
        return True

    def token(url, data, timeout):
        form = dict(urllib.parse.parse_qsl(data.decode()))
        seen["verifier"] = form["code_verifier"]
        assert url == s.TOKEN and form["code"] == CODE and form["grant_type"] == "authorization_code"
        if token_status != 200:
            raise HTTPError(url, token_status, "Bad Request", {}, io.BytesIO(b'{"error":"invalid_grant"}'))
        return io.BytesIO(json.dumps({"access_token": ACCESS, "refresh_token": REFRESH}).encode())

    def board(*args, **options):
        seen["board"].append(args)
        if args[0] == "cp":
            seen["tmp"] = args[1]
            seen["mode"] = stat.S_IMODE(os.stat(args[1]).st_mode)
            seen["file"] = json.load(open(args[1]))

    s.webbrowser.open, s.urlopen, s.board = browser, token, board
    builtins.input = lambda prompt="": print(prompt) or answers.pop(0)
    out, exit = io.StringIO(), None
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        try:
            s.main()
        except SystemExit as e:
            exit = str(e.code)
    text = out.getvalue() + (exit or "")
    for secret in (CODE, REFRESH, ACCESS, seen.get("verifier", "never-set")):
        assert secret not in text, secret
    return text, exit, seen


# Success, with a stray /favicon.ico first and a bad Client ID typed before the right one.
text, exit, seen = run(answers=("not-an-id", CLIENT_ID), stray=True)
assert exit is None, exit
assert "isn't a Client ID" in text and seen["stray"] == 404
assert seen["file"] == {"client_id": CLIENT_ID, "refresh_token": REFRESH}
assert seen["mode"] == 0o600 and not os.path.exists(seen["tmp"])
assert seen["board"] == [("cp", seen["tmp"], ":spotify.json"), ("reset",)]
digest = hashlib.sha256(seen["verifier"].encode()).digest()
assert base64.urlsafe_b64encode(digest).rstrip(b"=").decode() == seen["challenge"]
assert b"close this tab" in seen["page"] and "6 months" in text

# Wrong state: refused before the token endpoint, nothing copied.
text, exit, seen = run(reply=lambda st: {"code": CODE, "state": "forged"})
assert "didn't match" in exit and "verifier" not in seen and not seen["board"]

# Cancel on Spotify's page.
text, exit, seen = run(reply=lambda st: {"error": "access_denied", "state": st})
assert "Cancel" in exit and not seen["board"]

# Token endpoint error.
text, exit, seen = run(token_status=400)
assert "HTTP 400" in exit and not seen["board"]

# Port already in use.
with socket.socket() as busy:
    busy.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    busy.bind(("127.0.0.1", 8888))
    busy.listen()
    text, exit, seen = run()
assert "already in use" in exit and not seen["board"]

print("All Spotify setup checks passed.")
