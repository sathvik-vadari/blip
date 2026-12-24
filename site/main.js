// Blip on the web. His scenes are the ones the real display plays: sheets of 32x32 pictures made by blip/web.py.
const $ = (id) => document.getElementById(id);
const calm = matchMedia("(prefers-reduced-motion: reduce)");
const wait = (ms) => new Promise((done) => setTimeout(done, ms));
const pick = (list) => list[Math.floor(Math.random() * list.length)];
const times = await (await fetch("/scenes/times.json")).json();

const sheets = {};
function sheet(name) {
  sheets[name] ??= new Promise((done, fail) => {
    const img = new Image();
    img.onload = () => done(img);
    img.onerror = fail;
    img.src = `/scenes/${name}.png`;
  });
  return sheets[name];
}

// ---- Letters, from esp32/ticker.py: five rows of three pixels each ----
const LETTERS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ.-%^+";
const FONT = "7555726227717477131755711747177475771111757577571725755656563444365556746477464434553557557222711152556554444757755655552555265644255636565534216722225555755552557755525555222712470000400700512452500002720";
function write(ctx, x, y, text, color) {
  ctx.fillStyle = color;
  for (const ch of text) {
    const at = LETTERS.indexOf(ch) * 5;
    for (let r = 0; at >= 0 && r < 5; r++) for (let c = 0; c < 3; c++) if ((FONT[at + r] >> (2 - c)) & 1) ctx.fillRect(x + c, y + r, 1, 1);
    x += ch === "." ? 2 : 4;
  }
}
const GREEN = "#00be5a", RED = "#e63232";

// ---- A display. Only one thing plays at a time, and nothing plays while nobody can see it. ----
class Display {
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

// ---- At home: he looks at you, and gets up to things when nobody moves ----
const home = new Display(document.querySelector("#home canvas"));
const remote = new Display($("remote"));
const pointer = { x: innerWidth / 2, y: innerHeight, at: 0 };
addEventListener("pointermove", (e) => Object.assign(pointer, { x: e.clientX, y: e.clientY, at: performance.now() }), { passive: true });
let awake = true;

function gaze(canvas) {
  const box = canvas.getBoundingClientRect();
  const side = (d, size) => Math.max(-1, Math.min(1, d / size));
  const x = Math.round(side(pointer.x - box.x - box.width / 2, innerWidth / 3) * 2);
  const y = Math.round(side(pointer.y - box.y - box.height / 2, innerHeight / 3));
  return (y + 1) * 5 + x + 2; // the pictures in looks.png: 3 rows of 5
}

async function live(first) {
  const turn = ++home.turn;
  const mine = () => turn === home.turn;
  if (first) await home.play(first, { turn });
  let bag = [];
  while (mine()) {
    let calmFor = performance.now();
    while (mine() && performance.now() - calmFor < 5000) {
      if (performance.now() - pointer.at < 400) calmFor = Math.max(calmFor, performance.now() - 3500);
      await home.seen;
      if (!mine()) return;
      await home.picture("looks", Math.random() < 0.03 ? 15 : gaze(home.ctx.canvas));
      await wait(110);
    }
    if (calm.matches) continue; // no scenes on their own if you asked for less motion
    if (!bag.length) bag = Object.keys(times).filter((name) => name.startsWith("idle_"));
    await home.play(bag.splice(Math.floor(Math.random() * bag.length), 1)[0], { turn });
  }
}
async function knock() {
  if (!awake) return lights(true);
  live("knock");
  document.querySelector(".hero").scrollIntoView({ block: "nearest" });
}
document.querySelector("#home").addEventListener("click", knock);
$("knock").addEventListener("click", knock);

async function lights(on) {
  awake = on;
  document.documentElement.dataset.lights = on ? "on" : "off";
  $("lights").textContent = on ? "Lights off" : "Lights on";
  $("state").textContent = on ? "Blip is awake" : "Blip is asleep";
  phone();
  if (on) return live("wake");
  const turn = ++home.turn;
  await home.play("night", { turn });
  while (await home.play("snore", { turn }));
}
async function phone() {
  const turn = ++remote.turn;
  if (awake) return remote.picture("looks", 17);
  while (await remote.play("snore", { turn }));
}
$("lights").addEventListener("click", () => lights(!awake));
$("wake").addEventListener("click", () => awake || lights(true));
$("sleep").addEventListener("click", () => awake && lights(false));

// ---- Good days and bad days ----
const mood = new Display($("mood"));
let acting = 0;
async function day() {
  const value = Number($("today").value), text = `${value < 0 ? "-" : "+"}${Math.abs(value).toFixed(1)}%`;
  $("percent").textContent = text;
  const mine = ++acting;
  const after = (ctx) => {
    ctx.fillStyle = "#000";
    ctx.fillRect(0, 25, 32, 7);
    const wide = text.length * 4 - 2;
    write(ctx, Math.floor((33 - wide) / 2), 26, text, value < 0 ? RED : GREEN);
  };
  const scene = value >= 2.5 ? "up_moon" : value >= 0 ? "up_dance" : value > -2 ? "down_rain" : value > -4 ? "down_arrow" : "down_faint";
  if (scene === mood.scene && mood.playing) return void (mood.after = after); // only the number changes
  Object.assign(mood, { scene, after, playing: true });
  const turn = ++mood.turn;
  do await mood.play(scene, { after: (ctx) => mood.after(ctx), turn });
  while (turn === mood.turn && !calm.matches);
  if (mine === acting) mood.playing = false;
}
$("today").addEventListener("input", day);
day();

// ---- Music: a homemade tune, and a robot who can't help dancing ----
const jam = new Display($("jam"));
const NAMES = 0, ENTER = 1; // pictures in music.png: first the names, then he runs in
let sound = null;
const LEAD = "e5 . g5 a5 . g5 e5 d5 c5 . d5 e5 . . . . e5 . g5 a5 . c6 b5 g5 a5 . g5 e5 . . d5 .".split(" ");
const BASS = "a2 a3 . a3 f2 f3 . f3 c3 c4 . c4 g2 g3 . g3".split(" ");
const pitch = (note) => 440 * 2 ** (({ c: -9, d: -7, e: -5, f: -4, g: -2, a: 0, b: 2 })[note[0]] / 12 + Number(note[1]) - 4);
function tune() {
  const audio = new AudioContext(), out = audio.createGain();
  out.gain.value = 0.16;
  out.connect(audio.destination);
  const beep = (type, note, at, length, loud) => {
    const wave = audio.createOscillator(), gain = audio.createGain();
    wave.type = type;
    wave.frequency.value = pitch(note);
    gain.gain.setValueAtTime(loud, at);
    gain.gain.exponentialRampToValueAtTime(0.001, at + length);
    wave.connect(gain).connect(out);
    wave.start(at);
    wave.stop(at + length);
  };
  const note = 0.19; // seconds, as long as one picture of his dance
  let step = 0, next = audio.currentTime + 0.08;
  const timer = setInterval(() => {
    for (; next < audio.currentTime + 0.25; step++, next += note) {
      const lead = LEAD[step % LEAD.length], bass = BASS[Math.floor(step / 2) % BASS.length];
      if (lead !== ".") beep("square", lead, next, 0.22, 0.5);
      if (step % 2 === 0 && bass !== ".") beep("triangle", bass, next, 0.24, 1);
    }
  }, 60);
  return { stop() { clearInterval(timer); audio.close(); } };
}
async function music(on) {
  sound?.stop();
  sound = on ? tune() : null;
  $("play").textContent = on ? "Stop the tune" : "Play the tune";
  $("play").setAttribute("aria-pressed", on);
  const turn = ++jam.turn;
  if (on) while (await jam.play("music", { from: ENTER, turn }));
  else jam.picture("music", NAMES);
}
$("play").addEventListener("click", () => music(!sound));
addEventListener("pagehide", () => sound && music(false));
jam.picture("music", NAMES);

// ---- The chart: tiny Blip, drawn as in esp32/tiny.py ----
const COLORS = { "#": "#f5f5f0", ".": "#0e1226", "+": "#828caa", o: "#ffd65a", H: "#ff3c55", "*": "#ff5f32" };
const TINY = ["   **", " ######", "#......#", "#......#", "#......#", " ######", "  #HH#", "  ####"];
const EYES = { o: "32336263", "-": "3363", h: "22326272", s: "22337263", d: "2242628233537393" };
const ARMS = { d: "16178687", u: "041594850393", r: "1617948593", o: "06168696" };
const LEGS = { s: "3868", 1: "2868", 2: "3878" };
function tiny(ctx, x, y, eyes = "o", arms = "d", legs = "s") {
  const dot = (i, j, c) => { ctx.fillStyle = COLORS[c]; ctx.fillRect(x + i, y + j, 1, 1); };
  TINY.forEach((row, j) => [...row].forEach((c, i) => c !== " " && dot(i, j, c)));
  const spots = (pairs, c) => { for (let i = 0; i < pairs.length; i += 2) dot(pairs[i] - 1, +pairs[i + 1], c); };
  spots(EYES[eyes], "o");
  spots(ARMS[arms] + LEGS[legs], "+");
}

const strip = $("chart"), pen = strip.getContext("2d"), ROWS = 34, TOP = 11, LOW = ROWS - 3;
let line = [], cell = 10, walk = null, seenStrip = false;
const CHARTS = {
  up: (k) => 0.92 - 0.8 * k ** 1.5 + 0.05 * Math.sin(k * 40),
  down: (k) => (k < 0.35 ? 0.2 - 0.25 * k : 0.12 + 0.95 * (k - 0.35) ** 0.8) + 0.05 * Math.sin(k * 34),
  wild: (k) => 0.5 + 0.28 * Math.sin(k * 13) + 0.18 * Math.sin(k * 31 + 1),
  first: (k) => 0.75 - 0.45 * k + 0.13 * Math.sin(k * 15) + 0.06 * Math.sin(k * 41),
};
const row = (v) => Math.round(TOP + Math.max(0, Math.min(1, v)) * (LOW - TOP));
function chart(kind) {
  line = Array.from({ length: strip.width }, (_, x) => row(CHARTS[kind](x / (strip.width - 1))));
  begin();
}
function measure() {
  const wide = document.documentElement.clientWidth, old = line;
  cell = wide < 700 ? 8 : wide < 1200 ? 10 : 12;
  if (Math.ceil(wide / cell) === strip.width && old.length) return;
  strip.width = Math.ceil(wide / cell);
  strip.height = ROWS;
  strip.style.width = `${strip.width * cell}px`;
  strip.style.height = `${ROWS * cell}px`;
  strip.parentElement.style.setProperty("--led", `${cell}px`);
  if (old.length) line = Array.from({ length: strip.width }, (_, x) => old[Math.floor((x * old.length) / strip.width)]);
  else chart("first");
  begin();
}
const ground = (x) => Math.min(...line.slice(Math.max(0, x + 1), Math.max(1, x + 7)), LOW) - 9;
function begin() { walk = { x: -8, y: ground(0), fall: 0, step: 0, end: 0 }; }

function paint() {
  const w = walk, tip = w.x + 5, start = line[0];
  pen.fillStyle = "#000";
  pen.fillRect(0, 0, strip.width, ROWS);
  pen.fillStyle = "#2a3048";
  for (let x = 0; x < strip.width; x += 2) pen.fillRect(x, start, 1, 1);
  for (let x = 0; x < line.length; x++) {
    const a = line[Math.max(0, x - 1)], b = line[x];
    pen.fillStyle = x > tip ? "#4a5478" : b <= start ? GREEN : RED;
    pen.fillRect(x, Math.min(a, b), 1, Math.abs(a - b) + 1);
  }
  const now = line[Math.max(0, Math.min(line.length - 1, tip))], change = ((start - now) / (LOW - TOP)) * 30;
  write(pen, 3, 3, `BLIP ${change < 0 ? "-" : "+"}${Math.abs(change).toFixed(1)}%`, now <= start ? GREEN : RED);
  const slope = now - line[Math.max(0, tip - 6)], air = w.y < ground(w.x);
  let eyes = "o", arms = "d", legs = w.step % 2 ? "1" : "2", y = w.y;
  if (w.end) {
    if (now <= start) { eyes = "h"; arms = w.end % 4 < 2 ? "u" : "o"; y -= [0, 2, 3, 2][w.end % 4]; legs = y < w.y ? "1" : "s"; }
    else { eyes = w.end % 12 === 5 ? "-" : "s"; legs = "s"; arms = w.end > 12 && w.end % 8 < 4 ? "o" : "d"; }
  } else if (air) { eyes = "d"; arms = "u"; }
  else if (slope > 5) eyes = "s";
  else if (slope < -4) eyes = "h";
  tiny(pen, w.x, y, eyes, arms, legs);
}
function step() {
  const w = walk, floor = ground(w.x);
  if (w.y < floor) { w.fall += 0.6; w.y = Math.min(floor, w.y + Math.ceil(w.fall)); } // down he goes
  else { w.fall = 0; w.y = Math.max(floor, w.y - 3); } // up is a climb
  if (w.x >= strip.width - 9) { if (++w.end > 34) begin(); }
  else if (w.y - floor < 4 && w.y >= floor - 3) { w.x++; w.step++; }
}
new IntersectionObserver(([entry]) => (seenStrip = entry.isIntersecting)).observe(strip);
(async () => {
  measure();
  addEventListener("resize", measure);
  if (calm.matches) { walk.x = Math.floor(strip.width / 2); walk.y = ground(walk.x); }
  while (true) {
    if (seenStrip && !document.hidden) {
      if (!calm.matches) step();
      paint();
    }
    await wait(85);
  }
})();
let last = null;
function draw(e) {
  const box = strip.getBoundingClientRect();
  const x = Math.floor((e.clientX - box.x) / cell), y = Math.max(TOP, Math.min(LOW, Math.floor((e.clientY - box.y) / cell)));
  const from = last ?? { x, y }, n = Math.max(1, Math.abs(x - from.x));
  for (let i = 0; i <= n; i++) {
    const at = Math.round(from.x + ((x - from.x) * i) / n);
    if (at >= 0 && at < line.length) line[at] = Math.round(from.y + ((y - from.y) * i) / n);
  }
  last = { x, y };
}
strip.addEventListener("pointerdown", (e) => { strip.setPointerCapture(e.pointerId); last = null; draw(e); });
strip.addEventListener("pointermove", (e) => last && draw(e));
for (const end of ["pointerup", "pointercancel"]) strip.addEventListener(end, () => (last = null));
for (const button of document.querySelectorAll("[data-chart]")) button.addEventListener("click", () => chart(button.dataset.chart));

// ---- Out of the display: he comes to wherever you point ----
new Display($("broken")).picture("broken", 0);
const free = $("free"), body = free.getContext("2d");
let place = null, seenFree = false;
new IntersectionObserver(([entry]) => (seenFree = entry.isIntersecting)).observe($("out"));
$("out").addEventListener("pointerdown", (e) => Object.assign(pointer, { x: e.clientX, at: performance.now() }));
(async () => {
  const img = await sheet("out"); // stand, blink, left, left, right, right, wave, wave, arms up, arms down
  for (let i = 0; ; i++) {
    if (seenFree && !document.hidden) {
      const wide = free.clientWidth, most = document.documentElement.clientWidth - wide;
      place ??= most * 0.62;
      const goal = calm.matches || !pointer.at ? place : Math.max(0, Math.min(most, pointer.x - wide / 2)), gap = goal - place;
      const moving = Math.abs(gap) > wide * 0.12;
      if (moving) place += Math.sign(gap) * Math.min(Math.abs(gap), wide * 0.075);
      const n = moving ? (gap < 0 ? 2 : 4) + (i % 2) : i % 60 < 24 ? 6 + (Math.floor(i / 3) % 2) : i % 60 === 40 ? 1 : 0;
      body.clearRect(0, 0, 32, 32);
      body.drawImage(img, n * 32, 0, 32, 32, 0, 0, 32, 32);
      free.style.transform = `translateX(${Math.round(place)}px)`;
    }
    await wait(95);
  }
})();

phone();
live("wake");
