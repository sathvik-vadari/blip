<h1 align="center">Blip</h1>

<p align="center"><b>A tiny robot who lives inside a pixel display and really wants to get out.</b></p>

<p align="center"><img src="docs/blip.gif" alt="Blip wakes up and stretches, bonks into the walls, bangs on the glass until it cracks, then wipes it clean and waves"></p>

Blip has one room, 32 by 32 pixels. He walks on your charts, dances to your music, falls asleep at
bedtime and bangs on the glass when he's bored. He runs on a cheap little ESP32 board, with no computer
and no phone app: plug it in and he wakes up.

## What he gets up to

**He walks the market.** Charts draw themselves under his feet. When a stock is up he hops and waves.
When it drops, sometimes he does too.

<img src="docs/charts.gif" alt="Blip walks up a rising chart and cheers, and falls off a falling one">

**He takes the day personally.** A good day means disco, or a rocket to the moon. A bad one means rain,
lightning, a big red arrow on the head, or a white flag.

<img src="docs/days.gif" alt="Blip rides a rocket to the moon at plus 3 percent, gets struck by lightning at minus 1.2, dances at plus 1.4 and faints at minus 4.2">

**He hears your music.** Play something on Spotify, on any device, and the album cover goes up. Blip runs in
with his headphones on, wipes the names away, dances, and runs off again.

<img src="docs/music.gif" alt="An album cover with the names of the song and the artist, until Blip runs in with headphones on and dances in front of it">

**He can't sit still.** Six scenes in random order: chasing a firefly, peeking in from the edges, keeping a
ball in the air, sneezing hard enough to shake the screen, and testing every wall for a way out.

<img src="docs/idle.gif" alt="Blip watches a firefly, peeks in from the sides, plays with a ball and sneezes">

**He needs his sleep.** At 23:00 he puts on his nightcap and the display goes dark until 8:00. Switch it
off and on to wake him for 10 minutes. He'll stretch first. Music wakes him too.

**He comes with a remote.** Open `http://blip.local` on your phone, at home on the same Wi-Fi, to wake him up
or send him to sleep. Leaving the room? Tap Sleep, and he stays dark until you wake him or until morning.
Add the page to your home screen and it's one tap away. To reach him from outside, put his website on
Vercel: [site/README.md](site/README.md) has the steps.

## Move him in

You need:

- a **32×32 iDotMatrix** pixel display
- an **ESP32** with Wi-Fi and Bluetooth LE. The original one (WROOM-32) works. The ESP32-S2 has no
  Bluetooth and won't.
- a USB cable for each, and a computer with Python for the setup

**1. Put [MicroPython](https://micropython.org/download/ESP32_GENERIC/) on the board.** This erases it.

```bash
pip install esptool mpremote mpy-cross pillow
esptool erase-flash
esptool --baud 460800 write-flash 0x1000 ESP32_GENERIC-*.bin
```

**2. Copy the program over.** It asks for your Wi-Fi (2.4 GHz), checks that it works, and stores it only on
the board.

```bash
python setup_board.py --wifi
```

**3. Move Blip in.** Close the display's phone app first, because it takes one connection at a time. This
deletes all pictures stored in the display, so that Blip is its only screensaver.

```bash
python setup_blip.py
```

**4. Give him music (optional).** You need Spotify Premium. The script walks you through it, signs you in
through your browser, and stores the login only on the board. It can see what's playing and nothing else.
Spotify logins last 6 months, so run it again after that.

```bash
python setup_spotify.py
```

Then plug the board into any USB charger near the display. If anything goes wrong, it restarts by itself.

## Make him yours

Edit `esp32/config.py` for the tickers, the timing, bedtime and the time zone, then run
`python setup_board.py`.

To follow a list as a single index, create `esp32/watchlist.py`. Git ignores it. Every two stocks, Blip acts
out how the index is doing today.

```python
STOCKS = [("AAPL", 0.2), ("NVDA", 0.3)]  # ticker, weight
BASE = 100                               # the index value to measure from
```

To teach him new tricks, add a scene to `blip/animate.py`. A scene is a list of poses:

```python
SCENES["idle_hello"] = [f(500), f(300, eyes="happy", arms=("down", "wave1")), f(900, look=1)]
```

Anything that starts with `idle_`, `up_` or `down_` joins in by itself. Run `python blip/animate.py` for a
preview, then `python setup_blip.py`.

## How he fits

The whole show runs in about 50 KB of free memory, next to Wi-Fi, Bluetooth and encrypted connections.

| File | What it does |
| --- | --- |
| `blip/draw.py` | draws Blip at any size, from far away to nose on the glass |
| `blip/animate.py` | his scenes |
| `esp32/tiny.py` | the 8×9 pixel Blip on the charts, and the one with headphones |
| `esp32/ticker.py` | the main program: charts, scenes, the display's Bluetooth, bedtime |
| `esp32/song.py` | the song screen |
| `esp32/remote.py`, `page.html` | the phone page, and checking in with the website |
| `site/` | his website and private remote |
| `esp32/spotify.py`, `https.py`, `roots.py` | Spotify, over connections with checked certificates |
| `esp32/jpeg.py` | a small JPEG decoder, because the board has none |
| `stockmatrix.py` | the charts without Blip, straight from a computer |

What's next is in [PLAN.md](PLAN.md). The tests run on a computer, without the board:

```bash
pip install requests
for test in test_*.py; do python $test; done
```

## Thanks

The display's Bluetooth commands come from
[python3-idotmatrix-library](https://github.com/derkalle4/python3-idotmatrix-library) and
[idotmatrix-api-client](https://github.com/markusressel/idotmatrix-api-client). Prices come from Yahoo
Finance's public chart endpoint, which is unofficial and may change. None of this is financial advice:
Blip is a robot who walks into walls.
