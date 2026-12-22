# Blip

Blip is a little robot who lives in a 32×32 iDotMatrix pixel display. He shares it with live stock
charts and the song playing on Spotify.

![Blip bonks into the walls, bangs on the glass until it cracks, wipes it clean and waves](docs/blip.gif)

![AAPL, NVDA and TSLA as shown on the display](docs/preview.png)

Each screen shows the ticker, the current price and today's chart. The line is green
if the price is up on yesterday's close and red if it is down. The dotted line is
yesterday's close.

The display only has Bluetooth, so something else has to fetch the prices and send it
the picture. There are two ways to do that:

- **From a computer:** `stockmatrix.py`
- **On its own, 24/7:** an ESP32 board running `esp32/ticker.py`

## From a computer

```bash
pip install bleak pillow
pip install --no-deps idotmatrix
python stockmatrix.py
```

Close the iDotMatrix phone app first, because the display accepts one connection at a
time. `python stockmatrix.py --preview` writes PNG previews without using Bluetooth.
Tickers and colours are set at the top of the file.

## From an ESP32

You need an original ESP32 (WROOM-32), or any ESP32 with both Wi-Fi and Bluetooth LE.
The ESP32-S2 has no Bluetooth and won't work.

1. Download [MicroPython for the ESP32](https://micropython.org/download/ESP32_GENERIC/)
   and install it. This erases the board.

   ```bash
   pip install esptool mpremote mpy-cross
   esptool erase-flash
   esptool --baud 460800 write-flash 0x1000 ESP32_GENERIC-*.bin
   ```

2. Copy the program over. It asks for your Wi-Fi name and password, which are stored
   only on the board, and checks that they work. Use a 2.4 GHz network.

   ```bash
   python setup_board.py --wifi
   ```

3. Move the board to any USB charger near the display. It starts by itself, and
   restarts if something goes wrong.

The board shows one slide per stock of interest, then the AI or chip stock that is up the
most today. To change the lists or the timing, edit `esp32/config.py` and run
`python setup_board.py`.

For a slide that follows your list as a single index, create `esp32/watchlist.py`. The slide
comes after every two stocks. The file replaces the tickers in `config.py`, and git ignores it:

```python
STOCKS = [("AAPL", 0.2), ("NVDA", 0.3)]  # ticker, weight
BASE = 100                               # the index value to measure from
```

### Spotify

With Spotify Premium, the board can also show the song you are playing on any of your
devices: the album cover with the name under it. A name too long for the screen scrolls.
When you pause, the charts come back.

```bash
python setup_spotify.py
```

It explains how to create a free app on Spotify's developer site, signs you in through your
browser, and stores the login only on the board. It can read what is playing and nothing
else. Spotify logins last 6 months, so run it again after that.

### Blip and the night

```bash
python setup_blip.py
```

This moves Blip in: he shows up twice in every round of charts, falls asleep at bedtime and wakes up in
the morning. It deletes all pictures stored in the display, including ones from the phone app, so that
he is its only screensaver.

From 23:00 to 8:00 the display is dark. Switch it off and on to wake it for 10 minutes. The hours and
the time zone are in `esp32/config.py`. What comes next is in [PLAN.md](PLAN.md).

## Tests

- `python test_esp32.py`: the board draws exactly the same pixels as the computer version
- `python test_blip.py`: Blip's animations are what the display needs
- `python test_jpeg.py`: album covers come out like Pillow's
- `python test_song.py`: the song screen's layout and scrolling
- `python test_spotify.py`: Spotify's replies, logins and certificate checks
- `python test_setup_spotify.py`: the sign-in, without contacting Spotify

They need `pip install requests pillow` and an internet connection.

## Credits

The display's Bluetooth commands come from
[python3-idotmatrix-library](https://github.com/derkalle4/python3-idotmatrix-library).
Prices come from Yahoo Finance's public chart endpoint, which is unofficial and may change.
