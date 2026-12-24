const $ = (id) => document.getElementById(id);
let pressed = null;

async function ask(method, body) {
  const answer = await fetch("/api/blip", { method, body, headers: { Authorization: `Bearer ${localStorage.blip}` } });
  const text = await answer.text(), wrong = answer.status === 401;
  if (wrong) delete localStorage.blip;
  $("door").hidden = !wrong;
  $("buttons").hidden = wrong;
  if (!answer.ok) throw text;
  return text;
}

async function look() {
  if (!localStorage.blip) return ($("door").hidden = false);
  try {
    const state = await ask("GET");
    if (state === pressed) pressed = null;
    $("state").textContent = pressed ? `Turning him ${pressed}` : state === "away" ? "Blip isn't answering" : `Blip is ${state}`;
  } catch (problem) {
    $("state").textContent = typeof problem === "string" ? problem : "No connection";
  }
}

$("door").onsubmit = (e) => {
  e.preventDefault();
  localStorage.blip = $("key").value.trim();
  look();
};
$("buttons").onclick = async ({ target: { value } }) => {
  if (!value) return;
  pressed = value;
  $("state").textContent = `Turning him ${value}`;
  await ask("PUT", value).catch(() => (pressed = null));
};
look();
(async () => {
  while (true) {
    await new Promise((done) => setTimeout(done, pressed ? 1000 : 3000));
    if (!document.hidden && localStorage.blip) await look();
  }
})();
