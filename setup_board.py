"""Copies the program and settings to the ESP32 over USB, then restarts it.

  python setup_board.py --wifi   # first time, or when the Wi-Fi changes
  python setup_board.py          # after editing esp32/config.py or esp32/main.py

Needs mpremote (pip install mpremote).
"""
import getpass, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def board(*args):
    if subprocess.run([sys.executable, "-m", "mpremote", *args]).returncode:
        sys.exit("Could not reach the board. Is it plugged into this Mac with a data cable?")


files = [os.path.join(HERE, "esp32", f) for f in ("config.py", "main.py")]
if "--wifi" in sys.argv:
    name = input("Wi-Fi name (2.4 GHz): ")
    password = getpass.getpass("Wi-Fi password (hidden while you type): ")
    # The password is only stored on the board; this copy is private to you and deleted right after.
    with tempfile.NamedTemporaryFile("w", suffix=".py") as f:
        f.write(f"NAME = {name!r}\nPASSWORD = {password!r}\n")
        f.flush()
        board("cp", f.name, ":wifi_login.py")
board("cp", *files, ":")
board("reset")
print("Done. Charts should appear on the display within a minute.")
