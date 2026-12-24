"""Copies the program and settings to the ESP32 over USB, then restarts it.

  python setup_board.py --wifi   # first time, or when the Wi-Fi changes
  python setup_board.py          # after editing anything in esp32/

Needs mpremote and mpy-cross (pip install mpremote mpy-cross).
"""
import getpass, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
# Runs on the board: try the login for up to 20 seconds and say how it went.
CHECK = """
import network, time, wifi_login
w = network.WLAN(network.STA_IF)
w.active(False)
w.active(True)
w.connect(wifi_login.NAME, wifi_login.PASSWORD)
why = "no answer from the router"
for _ in range(200):
    if w.isconnected():
        break
    why = {201: "network not found", 202: "wrong password", 204: "wrong password"}.get(w.status(), why)
    time.sleep_ms(100)
print("connected" if w.isconnected() else why)
"""


def board(*args, **options):
    done = subprocess.run([sys.executable, "-m", "mpremote", *args], **options)
    if done.returncode:
        sys.exit("Could not reach the board. Is it plugged into this Mac with a data cable?")
    return done


while "--wifi" in sys.argv:
    name = input("Wi-Fi name (2.4 GHz): ")
    password = getpass.getpass("Wi-Fi password (hidden, you can paste it): ")
    # The password is only stored on the board; this copy is private to you and deleted right after.
    with tempfile.NamedTemporaryFile("w", suffix=".py") as f:
        f.write(f"NAME = {name!r}\nPASSWORD = {password!r}\n")
        f.flush()
        board("cp", f.name, ":wifi_login.py")
    print("Testing the login, up to 20 seconds...", flush=True)
    result = board("exec", CHECK, capture_output=True, text=True).stdout.strip()
    if result == "connected":
        print("Wi-Fi works.")
        break
    print(f"Didn't connect: {result}. Try again, or press Ctrl-C to stop.\n")
os.chdir(os.path.join(HERE, "esp32"))
files = [f for f in ("config.py", "watchlist.py", "main.py", "page.html") if os.path.exists(f)]  # watchlist.py is optional
with tempfile.TemporaryDirectory() as folder:
    for name in ("https", "jpeg", "remote", "roots", "song", "spotify", "ticker", "tiny"):  # compiled, to save the board's memory
        files.append(os.path.join(folder, name + ".mpy"))
        if subprocess.run([sys.executable, "-m", "mpy_cross", name + ".py", "-o", files[-1]]).returncode:
            sys.exit("Could not compile the program. Run: pip install mpy-cross")
    board("cp", *files, ":")
board("reset")
print("Done. Charts should appear on the display within a minute.")
