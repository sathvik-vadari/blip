"""Tells the board where Blip's website is, so that its private remote works from anywhere.

  python setup_remote.py

Run it after the site is on Vercel, with BLIP_KEY set and a database connected (see site/README.md).
Needs mpremote and the board plugged in.
"""
import getpass, json, re, subprocess, sys, tempfile, urllib.error, urllib.request


def try_key(host, key):
    """Asks the site itself, so that a typing mistake shows here and not on a dark display."""
    ask = urllib.request.Request(f"https://{host}/api/blip", headers={"Authorization": f"Bearer {key}", "User-Agent": "blip-setup"})
    try:
        with urllib.request.urlopen(ask, timeout=20) as answer:
            return None if answer.read(9) in (b"on", b"off", b"away") else "There's no remote at that address."
    except urllib.error.HTTPError as e:
        return e.read(200).decode() if e.code in (401, 429, 503) else f"There's no remote at that address (HTTP {e.code})."
    except (OSError, ValueError):
        return "The site didn't answer. Check the address."


def main():
    while True:
        host = re.sub(r"^https?://|/.*$", "", input("The site's address, such as blip-robot.vercel.app: ").strip().lower())
        key = getpass.getpass("Blip's key, the BLIP_KEY you set in Vercel (hidden): ").strip()
        problem = try_key(host, key)
        if not problem:
            break
        print(problem + " Try again, or press Ctrl-C to stop.\n")
    if not host.endswith(".vercel.app"):
        print("Note: the board only knows the certificates of vercel.app addresses. If he doesn't check in, use that one.")
    # The key is only stored on the board; this copy is private to you and deleted right after.
    with tempfile.NamedTemporaryFile("w", suffix=".json") as f:
        json.dump({"host": host, "key": key}, f)
        f.flush()
        done = subprocess.run([sys.executable, "-m", "mpremote", "cp", f.name, ":website.json", "+", "reset"], stdout=subprocess.DEVNULL)
    if done.returncode:
        sys.exit("Could not reach the board. Is it plugged into this Mac with a data cable?")
    print(f"Done. Open https://{host}/remote on your phone. Blip checks in within a minute.")


if __name__ == "__main__":
    main()
