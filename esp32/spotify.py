"""What is playing on Spotify, from any of the user's devices. Runs on the board and on a Mac.

spotify.json holds {"client_id": ..., "refresh_token": ...} from a PKCE login (no client secret).
Set the board's clock (ntptime.settime()) before the first request: https.py checks certificates.
Every failure raises OSError or ValueError, with a message that never contains a token.
"""
import json, os, time
from https import request as _open

PLAYING = "/v1/me/player/currently-playing?additional_types=track,episode&market=from_token"  # a market drops the long market lists
MAX_COVER = 20 * 1024

def _quote(s):
    return "".join(c if c.isalpha() or c.isdigit() or c in "-._~" else "%%%02X" % ord(c) for c in s)


class Spotify:
    def __init__(self, path="spotify.json"):
        self.path = path
        with open(path) as f:
            self.login = json.load(f)
        if not (self.login.get("client_id") and self.login.get("refresh_token")):
            raise ValueError(path + ": needs client_id and refresh_token")
        self.token, self.expires, self.wait_until = None, 0, 0

    def _refresh(self):
        body = "grant_type=refresh_token&refresh_token=%s&client_id=%s" % (
            _quote(self.login["refresh_token"]), _quote(self.login["client_id"]))
        status, head, s = _open("POST", "accounts.spotify.com", "/api/token",
                                "Content-Type: application/x-www-form-urlencoded\r\n", body.encode())
        try:
            reply = json.load(s) if status in (200, 400, 401) else {}
        finally:
            s.close()
        if reply.get("error") == "invalid_grant":  # revoked, or an old refresh token
            raise OSError("spotify: log in again")
        if status != 200 or not reply.get("access_token"):
            raise OSError("spotify: login HTTP %d" % status)
        self.token = reply["access_token"]
        self.expires = time.time() + reply.get("expires_in", 3600) - 60
        new = reply.get("refresh_token")
        if new and new != self.login["refresh_token"]:
            # the old one stops working now: save straight away, and so that a crash can't leave half a file
            self.login["refresh_token"] = new
            with open(self.path + ".tmp", "w") as f:
                json.dump(self.login, f)
            os.rename(self.path + ".tmp", self.path)

    def _get(self):
        if not self.token or time.time() > self.expires:
            self._refresh()
        return _open("GET", "api.spotify.com", PLAYING, "Authorization: Bearer %s\r\n" % self.token)

    def now_playing(self):
        """(track_id, title, artist, cover_url), or None when nothing is playing."""
        if time.time() < self.wait_until:
            raise OSError("spotify: rate limited")
        status, head, s = self._get()
        if status == 401:  # token revoked or expired early: refresh once
            s.close()
            self.token = None
            status, head, s = self._get()
        try:
            if status == 204:
                return None
            if status == 429:
                self.wait_until = time.time() + int(head.get("retry-after") or 30)
                raise OSError("spotify: rate limited")
            if status != 200:
                raise OSError("spotify: HTTP %d" % status)
            d = json.load(s)
        finally:
            s.close()
        item = d.get("item")
        if not d.get("is_playing") or not item:  # paused, or an advert
            return None
        try:
            if item["type"] == "episode":
                artist, images = item["show"]["name"], item.get("images") or item["show"]["images"]
            else:
                artist, images = item["artists"][0]["name"], item["album"]["images"]
            # images come widest first; local files have no id and no images
            return item["id"] or item["uri"], item["name"], artist, images[-1]["url"] if images else None
        except (KeyError, IndexError, TypeError):
            raise ValueError("spotify: unexpected reply")

    def cover(self, url):
        """The JPEG bytes of a cover from now_playing()."""
        if not url.startswith("https://i.scdn.co/"):
            raise ValueError("cover: not from i.scdn.co")
        status, head, s = _open("GET", "i.scdn.co", url[17:])
        try:
            if status != 200:
                raise OSError("cover: HTTP %d" % status)
            size = int(head.get("content-length") or MAX_COVER + 1)
            if size > MAX_COVER:
                raise ValueError("cover: too big")
            data = s.read(size)
        finally:
            s.close()
        if len(data) > MAX_COVER:
            raise ValueError("cover: too big")
        if "content-length" in head and len(data) != size:
            raise OSError("cover: cut short")
        return data
