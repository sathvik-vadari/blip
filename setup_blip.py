"""Moves Blip, a little robot, into the display: between the charts, at bedtime and in the morning.

  python setup_blip.py

It DELETES ALL pictures stored in the display, including ones from the phone app, so that Blip
is its only screensaver. Needs mpremote, the board plugged in, and setup_board.py run before.
"""
import os, struct, subprocess, sys, tempfile, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
STORE, NOW = 0, 13  # the display keeps what goes to places 0 to 11, and shows what goes to 13
RUN = """
import os, ticker, time
d = ticker.Display()
d.connect()
d.write(b"\\x11\\x00\\x02\\x01\\x0c" + bytes(range(12)))  # empty all 12 places
time.sleep(1)
ticker.play(d, "idle", 0)
os.remove("idle.bin")
"""


def packets(data, place):
    """A GIF as the display takes it: at most 4096 bytes at a time, each part with a header."""
    parts = [data[i:i + 4096] for i in range(0, len(data), 4096)]
    return b"".join(struct.pack("<HBBBIIHB", len(part) + 16, 1, 0, 2 if n else 0, len(data), zlib.crc32(data), 5, place) + part
                    for n, part in enumerate(parts))


def main():
    with tempfile.TemporaryDirectory() as folder:
        files = []
        for name, place in (("idle", STORE), ("night", NOW), ("morning", NOW)):
            with open(os.path.join(HERE, "blip", name + ".gif"), "rb") as gif:
                files.append(os.path.join(folder, name + ".bin"))
                with open(files[-1], "wb") as f:
                    f.write(packets(gif.read(), place))
        code = os.path.join(folder, "run.py")
        with open(code, "w") as f:
            f.write(RUN)
        done = subprocess.run([sys.executable, "-m", "mpremote", "cp", *files, ":", "+", "run", code, "+", "reset"])
    if done.returncode:
        sys.exit("Could not store Blip. Is the board plugged in and the display on?")
    print("Blip has moved in.")


if __name__ == "__main__":
    main()
