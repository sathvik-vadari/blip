// The private remote: it asks for the key once, then leaves wishes for the board at /api/blip.
import { Display, wait } from "/display.js";

const $ = (id) => document.getElementById(id);
const blip = new Display($("blip"));
let key = localStorage.getItem("blip-key"), wish = null, mood = "";

async function ask(body) {
  const answer = await fetch("/api/blip", {
    method: body ? "POST" : "GET",
    headers: { Authorization: `Bearer ${key}`, "Content-Type": "application/json" },
    body: body && JSON.stringify(body),
  });
  const said = await answer.json().catch(() => ({ error: "The site didn't answer. Try again." }));
  return { status: answer.status, ...said };
}

async function show(next) {
  if (next === mood) return;
  mood = next;
  const turn = ++blip.turn;
  if (next === "asleep") while (await blip.play("snore", { turn }));
  else blip.picture("looks", next === "awake" ? 17 : 7); // happy, or just looking at you
}

function door(message = "") {
  $("door").hidden = false;
  $("room").hidden = true;
  $("wrong").textContent = message;
  show("");
  blip.picture("looks", 7);
}

const since = (s) => (s < 90 ? "a moment ago" : s < 5400 ? `${Math.round(s / 60)} minutes ago` : s < 129600 ? `${Math.round(s / 3600)} hours ago` : `${Math.round(s / 86400)} days ago`);

function tell({ state, ago, wish: waiting }) {
  const [is, ...note] = (state ?? "").split(" ");
  wish = waiting;
  for (const button of document.querySelectorAll("[data-wish]")) button.disabled = button.dataset.wish === waiting;
  if (ago === null) {
    $("state").textContent = "Blip hasn't called yet";
    $("note").textContent = "Run setup_remote.py with the board plugged in, so he knows this address.";
    return show("quiet");
  }
  if (ago > 120) {
    $("state").textContent = "Blip isn't answering";
    $("note").textContent = `He last checked in ${since(ago)}. ${waiting ? "He'll get your wish if he's back within 15 minutes." : "Is the board on?"}`;
    return show("quiet");
  }
  $("state").textContent = waiting ? (waiting === "wake" ? "Waking him up" : "Sending him to sleep") : `Blip is ${is}`;
  $("note").textContent = waiting ? "He checks in every 10 to 20 seconds." : note.join(" ");
  show(is);
}

async function look() {
  const said = await ask().catch(() => ({ status: 0, error: "No connection. Is this phone online?" }));
  if (said.status === 200) tell(said);
  else if (said.status === 401 || said.status === 429) {
    localStorage.removeItem("blip-key");
    key = null;
    door(said.error);
  } else {
    $("state").textContent = "Something's wrong";
    $("note").textContent = said.error;
  }
  return said.status;
}

$("door").addEventListener("submit", async (e) => {
  e.preventDefault();
  key = $("key").value.trim();
  if ((await look()) !== 200) return key && door($("note").textContent);
  localStorage.setItem("blip-key", key);
  $("key").value = "";
  enter();
});
for (const button of document.querySelectorAll("[data-wish]")) button.addEventListener("click", async () => {
  button.disabled = true;
  await ask({ wish: button.dataset.wish }).catch(() => {});
  look();
});
$("leave").addEventListener("click", () => {
  localStorage.removeItem("blip-key");
  key = null;
  door();
});

function enter() {
  $("door").hidden = true;
  $("room").hidden = false;
}
if (key) { enter(); look(); } else door();
while (true) {
  await wait(wish ? 2000 : 6000);
  if (key && !document.hidden && !$("room").hidden) await look();
}
