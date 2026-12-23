# What's next for Blip

Blip is now part of every screen: he walks on the charts and reacts to them, acts out how the index is
doing, jams next to the album cover, and plays six idle scenes in random order. All of that was tested on
the board with a pretend display that accepts everything, but not yet on the real one.

## First: see it on the real display

1. Switch the display on, then run `python setup_blip.py`. It replaces the old Blip stored in the display.
   The new one starts by waking up.
2. Watch one round. Is the walk on the charts smooth enough? Are the scenes too fast or too slow?
   Most pictures take about 0.2 seconds, because sending one takes about 0.1.
3. Play a song: the cover should be on the left, with Blip and his headphones on the right.
4. Look at a real bedtime (23:00) and a real morning (8:00).

## Ideas for later

- A camera that recognizes people at the door, so that Blip can greet them with their pixel portrait. This
  needs a second board, with an ESP32-S3.
- Speck, a tiny pet or sidekick for Blip.
- A yawn or two after 22:00.

## Known facts about the display

- Its brightness button switches to its own screens and isn't reported over Bluetooth. The next picture
  takes over again.
- After the screen-off command, its power button only lights the screen. So "off" is a black picture.
- Sending the clock command once makes it show a clock at power-on, until something is stored again.
- Switching it from drawing mode to a GIF shows its stored animation for a moment first. That's why the
  board sends every scene as pictures.
