// What both pages need: Blip's scenes, and a display that plays them.
export const wait = (ms) => new Promise((done) => setTimeout(done, ms));
export const times = await (await fetch("/scenes/times.json")).json();

const sheets = {};
export function sheet(name) {
  sheets[name] ??= new Promise((done, fail) => {
    const img = new Image();
    img.onload = () => done(img);
    img.onerror = fail;
    img.src = `/scenes/${name}.png`;
  });
  return sheets[name];
}

// ---- A display. Only one thing plays at a time, and nothing plays while nobody can see it. ----
export class Display {
  constructor(canvas) {
    this.ctx = canvas.getContext("2d");
    this.turn = 0;
    this.hide();
    new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) this.appear();
      else if (this.shown) this.hide();
    }).observe(canvas);
  }
  hide() {
    this.shown = false;
    this.seen = new Promise((done) => (this.appear = () => { this.shown = true; done(); }));
  }
  async picture(name, n, after) {
    const img = await sheet(name);
    this.ctx.clearRect(0, 0, 32, 32);
    this.ctx.drawImage(img, (n % 16) * 32, Math.floor(n / 16) * 32, 32, 32, 0, 0, 32, 32);
    after?.(this.ctx);
  }
  // Resolves to true at the end, and to false if something else took over.
  async play(name, { from = 0, after, turn = ++this.turn } = {}) {
    await sheet(name);
    for (let n = from; n < times[name].length; n++) {
      await this.seen;
      if (turn !== this.turn) return false;
      await this.picture(name, n, after);
      await wait(times[name][n]);
    }
    return turn === this.turn;
  }
  stop() { this.turn++; }
}
