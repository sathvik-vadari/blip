"""Signs in to Spotify once and stores the login on the ESP32, so it can show what you play.

  python setup_spotify.py

Needs mpremote (pip install mpremote), the board plugged in, and Spotify Premium.
"""
import base64, hashlib, http.server, json, re, secrets, subprocess, sys, tempfile, time, urllib.parse, webbrowser
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

PORT = 8888
REDIRECT = f"http://127.0.0.1:{PORT}/callback"
AUTHORIZE = "https://accounts.spotify.com/authorize"
TOKEN = "https://accounts.spotify.com/api/token"
PAGE = b"<!doctype html><title>Spotify</title><p>You can close this tab and go back to the terminal."
INTRO = f"""One-time Spotify setup. You need Spotify Premium: since February 2026 Spotify
only lets Premium accounts use apps in Development Mode.

1. Open https://developer.spotify.com/dashboard, log in and click "Create app".
2. Any app name and description.
3. Redirect URI, exactly: {REDIRECT}  (then click Add)
4. Under the APIs to use, tick "Web API".
5. Accept the terms, click Save, then copy the Client ID from the app's page.
   You don't need the client secret.
"""


def board(*args, **options):
    done = subprocess.run([sys.executable, "-m", "mpremote", *args], **options)
    if done.returncode:
        sys.exit("Could not reach the board. Is it plugged into this Mac with a data cable?")
    return done


def sign_in(client_id, verifier, wait=300):
    """Opens Spotify's sign-in page and returns the code it sends back to 127.0.0.1."""
    state = secrets.token_urlsafe(16)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    link = AUTHORIZE + "?" + urllib.parse.urlencode({
        "client_id": client_id, "response_type": "code", "redirect_uri": REDIRECT,
        "scope": "user-read-currently-playing", "state": state,
        "code_challenge_method": "S256", "code_challenge": challenge})
    reply = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        timeout = 5  # browsers open spare connections that never send anything

        def do_GET(self):
            url = urllib.parse.urlparse(self.path)
            query = dict(urllib.parse.parse_qsl(url.query))
            if url.path != "/callback" or not ("code" in query or "error" in query):
                self.send_error(404)  # /favicon.ico and other strays
                return
            reply.update(query)
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(PAGE)

        def log_message(self, *args):
            pass  # the default log prints the address, which holds the code

    try:
        server = http.server.HTTPServer(("127.0.0.1", PORT), Handler)
    except OSError:
        sys.exit(f"Port {PORT} is already in use. Close whatever uses it (or a previous run of this script) and try again.")
    with server:
        server.timeout = 1
        print("Opening Spotify in your browser. If it doesn't open, use this link:\n" + link, flush=True)
        webbrowser.open(link)
        deadline = time.monotonic() + wait
        while not reply and time.monotonic() < deadline:
            server.handle_request()
    if not reply:
        sys.exit("No answer from Spotify within 5 minutes. Run this again.")
    if reply.get("state") != state:
        sys.exit("The answer didn't match this sign-in, so it was ignored. Run this again.")
    if reply.get("error") == "access_denied":
        sys.exit("You clicked Cancel, so nothing was set up. Run this again to sign in.")
    if "error" in reply:
        sys.exit(f"Spotify refused the sign-in ({reply['error'][:40]}). Check the Client ID and Redirect URI.")
    return reply["code"]


def exchange(client_id, code, verifier):
    """Trades the one-time code for a refresh token the board can keep using."""
    data = urllib.parse.urlencode({
        "grant_type": "authorization_code", "code": code, "redirect_uri": REDIRECT,
        "client_id": client_id, "code_verifier": verifier}).encode()
    try:
        with urlopen(TOKEN, data, timeout=30) as answer:
            return json.load(answer)["refresh_token"]
    except HTTPError as e:
        sys.exit(f"Spotify refused the sign-in (HTTP {e.code}). Run this again.")
    except (URLError, OSError, KeyError, ValueError):
        sys.exit("Couldn't get a login from Spotify. Check the internet connection and run this again.")


def main():
    print(INTRO)
    client_id = input("Client ID: ").strip().lower()
    while not re.fullmatch(r"[0-9a-f]{32}", client_id):
        client_id = input("That isn't a Client ID (32 letters and digits). Client ID: ").strip().lower()
    verifier = secrets.token_urlsafe(64)
    token = exchange(client_id, sign_in(client_id, verifier), verifier)
    # The login is only stored on the board; this copy is private to you and deleted right after.
    with tempfile.NamedTemporaryFile("w", suffix=".json") as f:
        json.dump({"client_id": client_id, "refresh_token": token}, f)
        f.flush()
        board("cp", f.name, ":spotify.json")
    board("reset")
    print("Done. The board restarts and shows what you play on Spotify.\n"
          "Spotify logins last 6 months: run this again after that, or if the songs stop showing.")


if __name__ == "__main__":
    main()
