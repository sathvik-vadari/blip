"""Moves Blip, a little robot, into the display: between the charts, at bedtime and in the morning.

  python setup_blip.py

It DELETES ALL pictures stored in the display, including ones from the phone app, so that Blip
is its only screensaver. Needs Pillow and mpremote, the board plugged in, the display on, and setup_board.py run before.
"""
import os, struct, subprocess, sys, tempfile, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "blip"))
import animate

# Runs on the board: stores the animation that the display plays by itself.
RUN = """
import os, ticker, time
d = ticker.Display()
d.connect()
d.write(b"\\x11\\x00\\x02\\x01\\x0c" + bytes(range(12)))  # empty all 12 places
time.sleep(1)
with open("standby.bin", "rb") as f:
    while True:
        head = f.read(2)
        if not head:
            break
        d.write(head)
        left = (head[0] | head[1] << 8) - 2
        while left:
            piece = f.read(min(left, 509))
            d.write(piece)
            left -= len(piece)
        time.sleep_ms(100)  # the display needs up to 20 ms before the next part
os.remove("standby.bin")
"""


def packets(data, place):
    """A GIF as the display takes it: at most 4096 bytes at a time, each part with a header.
    Places 0 to 11 are kept, and 13 is shown at once."""
    parts = [data[i:i + 4096] for i in range(0, len(data), 4096)]
    return b"".join(struct.pack("<HBBBIIHB", len(part) + 16, 1, 0, 2 if n else 0, len(data), zlib.crc32(data), 5, place) + part
                    for n, part in enumerate(parts))


def main():
    print("Drawing Blip...", flush=True)
    with tempfile.TemporaryDirectory() as folder:
        contents = {name + ".blip": animate.board(steps) for name, steps in animate.SCENES.items()}
        contents["standby.bin"] = packets(animate.gif(animate.STANDBY), 0)
        contents["run.py"] = RUN.encode()
        for name, data in contents.items():
            with open(os.path.join(folder, name), "wb") as f:
                f.write(data)
        files = [os.path.join(folder, name) for name in contents if name != "run.py"]
        print("Moving him in. This takes about a minute...", flush=True)
        done = subprocess.run([sys.executable, "-m", "mpremote", "cp", *files, ":", "+", "run", os.path.join(folder, "run.py"), "+", "reset"],
                              stdout=subprocess.DEVNULL)
    if done.returncode:
        sys.exit("Could not store Blip. Is the board plugged in and the display on?")
    print("Blip has moved in.")


if __name__ == "__main__":
    main()
