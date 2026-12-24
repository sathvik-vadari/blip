# What's next for Blip

Blip is now part of every screen: he walks on the charts and reacts to them, acts out how the index is
doing, dances in front of the album cover, and plays six idle scenes in random order. It runs on the real
display.

## Still to see

- A real bedtime (23:00) and a real morning (8:00). Only sped-up ones have been tried.
- A whole night and day on a wall charger.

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
