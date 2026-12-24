// Blip at home: he looks at you, gets up to things when nobody moves, and answers when you knock on the glass.
import { Display, times, wait } from "/display.js";

const glass = document.getElementById("glass"), canvas = glass.querySelector("canvas"), blip = new Display(canvas);
const calm = matchMedia("(prefers-reduced-motion: reduce)");
const pointer = { x: innerWidth / 2, y: innerHeight / 2, at: 0 };
addEventListener("pointermove", (e) => Object.assign(pointer, { x: e.clientX, y: e.clientY, at: performance.now() }), { passive: true });

function gaze() { // which of the pictures in looks.png: 3 rows of 5
  const box = canvas.getBoundingClientRect(), side = (d, size) => Math.max(-1, Math.min(1, d / size));
  const x = Math.round(side(pointer.x - box.x - box.width / 2, innerWidth / 3) * 2);
  const y = Math.round(side(pointer.y - box.y - box.height / 2, innerHeight / 3));
  return (y + 1) * 5 + x + 2;
}

async function live(first) {
  const turn = ++blip.turn, mine = () => turn === blip.turn;
  let bag = [];
  await blip.play(first, { turn });
  while (mine()) {
    let still = performance.now();
    while (mine() && performance.now() - still < 4000) {
      if (performance.now() - pointer.at < 400) still = Math.max(still, performance.now() - 2500);
      await blip.seen;
      if (!mine()) return;
      await blip.picture("looks", Math.random() < 0.03 ? 15 : gaze()); // 15: he blinks
      await wait(110);
    }
    if (calm.matches) continue; // no scenes of his own if you asked for less motion
    if (!bag.length) bag = Object.keys(times).filter((name) => name.startsWith("idle_"));
    await blip.play(bag.splice(Math.floor(Math.random() * bag.length), 1)[0], { turn });
  }
}
glass.addEventListener("click", () => live("knock"));
live("wake");
