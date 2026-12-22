# What's next for Blip

Works today: charts, the watchlist index, Spotify, going dark from 23:00 to 8:00 and waking when the
display is switched off and on, and Blip's three animations (idle, night, morning).

## Next: make Blip part of every screen

1. **Better stretching.** Arms rise slowly above his head, his body gets taller and trembles, he leans
   left and right, then relaxes with a happy face.
2. **Wake up first.** The animation stored in the display plays while the board is still connecting, so
   it should begin with him asleep and waking, not with him running in. Then the board doesn't need to
   play "morning" after a restart, only at 8:00.
3. **Tiny Blip on the charts** (about 8x9 pixels). The chart draws itself and he walks along the line as
   it grows. He ends at the right edge, where there is no text, and reacts: hops and cheers when the
   stock is up, dances when it is up a lot, looks sad or falls off the line when it is down, sits and
   swings his legs when it barely moved.
4. **The index slide.** Before the numbers he plays a scene with today's percentage under him.
   Up: a disco dance, or surfing a green arrow to the moon. Down: a red arrow drops on his head, a small
   cloud rains on him and lightning hits his umbrella, or he faints and waves a white flag.
5. **Music.** The cover moves to the left and he jams next to it with headphones on and notes floating
   up. Sometimes he runs across in front of the cover.
6. **More scenes, in random order,** so it isn't a loop: bonking the walls, banging on the glass, peeking in
   from the edges, chasing a firefly, keeping a ball in the air, and a sneeze that shakes the screen.
7. **Bedtime:** a nightcap.

## How

- Send every scene from the board as pictures, as the scrolling song names already do (about 6 a second),
  instead of as GIFs. Switching the display to a GIF shows its stored animation for a moment first.
- Keep scenes on the board's flash: 16 colors, 512 bytes a picture, plus how long it shows and how bright.
- The board has little memory. Draw in the one picture buffer, and keep only the few pixels under tiny Blip.

## Known facts about the display

- Its brightness button switches to its own screens and isn't reported over Bluetooth. The next slide
  takes over again.
- After the screen-off command, its power button only lights the screen. So "off" is a black picture.
- Sending the clock command once makes it show a clock at power-on, until something is stored again.
