# pixel-ticker

Live stock charts on a 32×32 iDotMatrix pixel display.

![AAPL, NVDA and TSLA as shown on the display](docs/preview.png)

Each screen shows the ticker, the current price and today's chart. The line is green
if the price is up on yesterday's close and red if it is down. The dotted line is
yesterday's close.

The display only has Bluetooth, so something else has to fetch the prices and send it
the picture. There are two ways to do that:

- **From a computer:** `stockmatrix.py`
- **On its own, 24/7:** an ESP32 board running `esp32/main.py`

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
   pip install esptool mpremote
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

For one more slide that follows your list as a single index, create `esp32/watchlist.py`.
It replaces the tickers in `config.py`, and git ignores it:

```python
STOCKS = [("AAPL", 0.2), ("NVDA", 0.3)]  # ticker, weight
BASE = 100                               # the index value to measure from
```

## Tests

`python test_esp32.py` checks that the board's program draws exactly the same pixels as
the computer version. It needs an internet connection and `pip install requests`.

## Credits

The display's Bluetooth commands come from
[python3-idotmatrix-library](https://github.com/derkalle4/python3-idotmatrix-library).
Prices come from Yahoo Finance's public chart endpoint, which is unofficial and may change.
